"""Separate fixed12/14 nuisance replay; no plant or evaluation labels admitted."""

import numpy as np

from control.common_command_observer_replay import (
    validate_tape, converter_drop, prediction_record, record_digest,
)
from control.current_only_induction_ekf import ObserverMotor
from control.odd_voltage_induction_ekf import OddVoltageInductionEKF
from control.timestamped_current_observer import TimestampedCurrentObserver

MODES = ('joint12_odd', 'joint14_constant_odd')


def replay_tape(tape, mode, *, stop_index=None):
    if mode not in MODES:
        raise ValueError('fixed registered odd observer required')
    validate_tape(tape)
    if stop_index is None:
        stop_index = len(tape['steps'])
    if type(stop_index) is not int or not 1 <= stop_index <= len(tape['steps']):
        raise ValueError('nonempty causal prefix required')
    initial = tape['initial']
    obs = OddVoltageInductionEKF(ObserverMotor(**initial['nominal']), initial['r'],
        constant=mode == 'joint14_constant_odd')
    obs.restore_joint10(initial['x'], initial['p'], initial['q_spectral'])
    replay = TimestampedCurrentObserver(obs, history_steps=initial['history_steps'],
        robust_nis_limit=initial['robust_nis_limit'])
    records, snapshots, failure = [], [], None
    try:
        for step in tape['steps'][:stop_index]:
            m = step['measurement']
            if m is not None:
                record = prediction_record(replay, m['current'], m['sample_index'])
                if not np.all(np.isfinite(record)):
                    raise FloatingPointError('nonfinite predictive score')
                records.append(record)
                replay.correct(tuple(m['current']), m['sample_index'])
            u = np.asarray(step['command'])-converter_drop(obs.x[:2])
            replay.predict(tuple(u), step['dt'])
            if replay.index % 1000 == 0:
                snapshots.append(dict(index=replay.index, estimated_speed=float(obs.x[4]),
                    parameter_logs=obs.x[6:10].tolist(),
                    nuisance_coefficients=obs.x[10:].tolist()))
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
        final_x=np.where(np.isfinite(obs.x), obs.x, None).tolist(),
        final_p=np.where(np.isfinite(obs.p), obs.p, None).tolist(),
        downweighted_samples=replay.downweighted, replay_steps=replay.replay_steps,
        snapshots=snapshots, scores=scores)
