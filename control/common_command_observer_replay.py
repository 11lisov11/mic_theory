"""Causal offline observer comparison using only received currents and commands."""

from dataclasses import asdict
import hashlib
import json
import math

import numpy as np

from control.current_only_induction_ekf import ObserverMotor
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF
from control.voltage_bias_induction_ekf import VoltageBiasInductionEKF
from control.timestamped_current_observer import TimestampedCurrentObserver

MODES = ('joint10', 'joint12_constant')


def converter_drop(current):
    value = np.asarray(current)
    norm = math.hypot(*value)
    return np.zeros(2) if norm < 1e-12 else (1.+.05*norm)*value/norm


def initial_record(replay):
    obs = replay.observer
    return dict(nominal=asdict(obs.nominal), x=obs.x.tolist(), p=obs.p.tolist(),
        q_spectral=obs.q_spectral.tolist(), r=obs.r.tolist(),
        history_steps=replay.history_steps, robust_nis_limit=replay.robust_nis_limit)


def prediction_record(replay, current, sample_index):
    """Score the timestamp prior BEFORE current correction or robust inflation."""
    x, p = replay.priors[sample_index]
    error = np.asarray(current)-x[:2]
    s = p[:2, :2]+replay.observer.r
    np.linalg.cholesky(s)
    sign, logdet = np.linalg.slogdet(s)
    if sign != 1:
        raise ValueError('positive predictive covariance required')
    nis = float(error@np.linalg.solve(s, error))
    return [sample_index, replay.index, float(error@error), nis,
        .5*(nis+logdet+2*math.log(2*math.pi))]


def record_digest(records):
    return hashlib.sha256(json.dumps(records, allow_nan=False,
        separators=(',', ':')).encode('utf-8')).hexdigest()


def validate_tape(tape):
    if set(tape) != {'initial', 'steps'}:
        raise ValueError('working tape accepts no labels or hidden state')
    initial = tape['initial']
    if set(initial) != {'nominal', 'x', 'p', 'q_spectral', 'r', 'history_steps', 'robust_nis_limit'}:
        raise ValueError('only registered nominal observer configuration allowed')
    ObserverMotor(**initial['nominal'])
    for name, shape in (('x', (10,)), ('p', (10, 10)), ('q_spectral', (10,)), ('r', (2, 2))):
        a = np.asarray(initial[name], dtype=float)
        if a.shape != shape or not np.all(np.isfinite(a)):
            raise ValueError('finite registered initial prior required')
    p, r = np.asarray(initial['p']), np.asarray(initial['r'])
    if (not np.allclose(p, p.T) or np.linalg.eigvalsh(p).min() < -1e-10
            or not np.allclose(r, r.T) or np.linalg.eigvalsh(r).min() <= 0
            or np.any(np.asarray(initial['q_spectral']) < 0)):
        raise ValueError('valid assumed covariance/process density required')
    history, threshold = initial['history_steps'], initial['robust_nis_limit']
    if (type(history) is not int or history < 1
            or threshold is not None and (not math.isfinite(threshold) or threshold <= 0)):
        raise ValueError('registered history and robust threshold required')
    if not isinstance(tape['steps'], list) or not tape['steps']:
        raise ValueError('nonempty chronological tape required')
    last = -1
    for k, step in enumerate(tape['steps']):
        if set(step) != {'index', 'dt', 'command', 'measurement'} or type(step['index']) is not int or step['index'] != k:
            raise ValueError('contiguous known input history required')
        if not math.isfinite(step['dt']) or step['dt'] != .0001:
            raise ValueError('registered 100us interval required')
        command = np.asarray(step['command'], dtype=float)
        if command.shape != (2,) or not np.all(np.isfinite(command)):
            raise ValueError('finite commanded voltage2 required')
        m = step['measurement']
        if m is not None:
            if set(m) != {'sample_index', 'received_index', 'current'}:
                raise ValueError('only received measured current allowed')
            s, received = m['sample_index'], m['received_index']
            value = np.asarray(m['current'], dtype=float)
            if (type(s) is not int or type(received) is not int or received != k
                    or s <= last or s > received or s < max(0, k-history)
                    or value.shape != (2,) or not np.all(np.isfinite(value))):
                raise ValueError('finite unique causal retained sample required')
            last = s
    return tape


def replay_tape(tape, mode, *, stop_index=None):
    """No plant access, case labels, true speed, angle, or nuisance input."""
    if mode not in MODES:
        raise ValueError('fixed preregistered observer required')
    validate_tape(tape)
    if stop_index is None:
        stop_index = len(tape['steps'])
    if type(stop_index) is not int or not 1 <= stop_index <= len(tape['steps']):
        raise ValueError('nonempty causal prefix required')
    initial = tape['initial']
    nominal = ObserverMotor(**initial['nominal'])
    obs = LeakageAdaptiveInductionEKF(nominal, initial['r']) if mode == 'joint10' else VoltageBiasInductionEKF(nominal, initial['r'])
    x, p, q = (np.asarray(initial[k], dtype=float).copy() for k in ('x', 'p', 'q_spectral'))
    if mode == 'joint10':
        obs.x, obs.p, obs.q_spectral = x, p, q
    else:
        obs.restore_joint10(x, p, q)
    replay = TimestampedCurrentObserver(obs, history_steps=initial['history_steps'],
        robust_nis_limit=initial['robust_nis_limit'])
    records, snapshots = [], []
    failure = None
    try:
        for step in tape['steps'][:stop_index]:
            m = step['measurement']
            if m is not None:
                records.append(prediction_record(replay, m['current'], m['sample_index']))
                replay.correct(tuple(m['current']), m['sample_index'])
            u = np.asarray(step['command'])-converter_drop(obs.x[:2])
            replay.predict(tuple(u), step['dt'])
            if replay.index % 1000 == 0:
                snapshots.append(dict(index=replay.index, estimated_speed=float(obs.x[4]),
                    parameter_logs=obs.x[6:10].tolist(),
                    estimated_bias=obs.x[10:12].tolist() if mode == 'joint12_constant' else None))
    except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
        failure = str(error)
    selected = [r for r in records if r[0] >= 8000]
    scores = dict(scored_samples=len(selected), measured_prediction_rms_a=None,
        mean_raw_nis=None, mean_gaussian_nll=None, high_nis_fraction=None)
    if selected:
        a = np.asarray(selected)
        scores.update(measured_prediction_rms_a=float(np.sqrt(np.mean(a[:, 2]))),
            mean_raw_nis=float(np.mean(a[:, 3])), mean_gaussian_nll=float(np.mean(a[:, 4])),
            high_nis_fraction=float(np.mean(a[:, 3] > 25)))
    return dict(mode=mode, completed_steps=replay.index, failure=failure,
        received_samples=len(records), prediction_records_sha256=record_digest(records),
        final_x=obs.x.tolist(), final_p=obs.p.tolist(),
        downweighted_samples=replay.downweighted, replay_steps=replay.replay_steps,
        snapshots=snapshots, scores=scores)
