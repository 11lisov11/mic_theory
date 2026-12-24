"""Fresh-seed full-startup fixed80 comparison under noise and model mismatch."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
import hashlib
import json
import math
from pathlib import Path
import time

import numpy as np

from control.current_basis import OCTOBER_ALPHA_BETA_MARKER_A
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF
from control.voltage_bias_induction_ekf import VoltageBiasInductionEKF
from control.voltage_bias_fixed80_foc import BiasAwareFixed80FOC, MODES
from control.timestamped_current_observer import TimestampedCurrentObserver
from tools.study_current_observer_stress import prepare
from tools.study_current_only_speed_loop import (
    nominal_motor, DEFAULT_BUNDLE, load_plant_module, calibrated_covariance, speed_reference,
)

ROOT = Path(__file__).resolve().parents[1]
CASES = ('nominal', 'parameter_drift', 'composite', 'slow_composite')
DISTORTIONS = ('none', 'constant', 'current_sign')
SEEDS = tuple(range(108204, 108210))
DT = .0001


def distortion_vector(seed):
    return np.random.default_rng(seed+430000).normal(size=2)


def extra_voltage(label, actual_current, vector):
    if label == 'none':
        return np.zeros(2)
    if label == 'constant':
        return np.asarray(vector, dtype=float)
    if label == 'current_sign':
        return np.tanh(np.asarray(actual_current)/.05)
    raise ValueError('registered evaluation-only distortion required')


def converter_drop(current):
    current = np.asarray(current)
    norm = math.hypot(*current)
    return np.zeros(2) if norm < 1e-12 else (1.+.05*norm)*current/norm


def run_trial(nominal, seed, case, distortion, mode, *, duration=2.5):
    if (case not in CASES or distortion not in DISTORTIONS or mode not in MODES
            or type(seed) is not int or duration <= 0 or duration > 2.5):
        raise ValueError('registered complete-loop job required')
    started = time.perf_counter()
    steps = round(duration/DT)
    actual, load_start, load_level, noise, impulses, dropouts, delay = prepare(seed, case, steps, nominal)
    module = load_plant_module()
    params = module.CurrentFluxMotorParams(actual.rs, actual.rr, actual.ls, actual.lr, actual.lm,
        actual.inertia, actual.friction, actual.pole_pairs, current_limit_a=20.)
    plant = module.CurrentFluxInductionMotorRk4(params)
    observer_class = LeakageAdaptiveInductionEKF if mode == 'joint10' else VoltageBiasInductionEKF
    observer = observer_class(nominal, calibrated_covariance('anisotropic_noise', 'full_covariance_ekf'))
    replay = TimestampedCurrentObserver(observer, history_steps=16, robust_nis_limit=25.)
    controller = BiasAwareFixed80FOC(observer, mode=mode)
    vector = distortion_vector(seed)
    scenario = 'very_low_speed' if case == 'slow_composite' else 'startup_load'
    measurements, tracking, estimation, torques, currents, trace = [], [], [], [], [], []
    failure, complete, breaches = None, 0, 0
    peak, copper, voltage_cost, residual_squared, residual_max = 0., 0., 0., 0., 0.
    coverage_hits, coverage_count, coverage_invalid = 0, 0, 0
    try:
        for k in range(steps):
            t = k*DT
            state = plant.state
            true_current = np.array([state.i_s_alpha_a, state.i_s_beta_a])
            measured = true_current+noise[k]+impulses[k]
            if case in ('composite', 'slow_composite'):
                measured = .002*np.round(measured/.002)
            measurements.append(measured)
            sample = k-delay
            if sample >= 0 and not dropouts[sample]:
                replay.correct(tuple(measurements[sample]), sample)
            controller.motor = observer.controller_motor()
            command = np.asarray(controller.command(observer.x[:6], speed_reference=speed_reference(t, scenario),
                vdc=325., time_s=t, dt=DT))
            predicted_voltage = command-converter_drop(observer.x[:2])
            # All true state/distortion is EVALUATION-PLANT ONLY, not policy input.
            disturbance = extra_voltage(distortion, true_current, vector)
            physical_voltage = command-converter_drop(true_current)+disturbance
            drift = .3*min(1., max(0., (t-.8)/1.2)) if case != 'nominal' else 0.
            plant.params = replace(params, rs_ohm=actual.rs*(1.+drift))
            output = plant.step(*physical_voltage, load_level if t >= load_start else 0., DT)
            replay.predict(tuple(predicted_voltage), DT)
            complete += 1
            peak = max(peak, output.current_abs_a)
            breaches += int(output.current_abs_a > OCTOBER_ALPHA_BETA_MARKER_A)
            copper += 1.5*plant.params.rs_ohm*output.current_abs_a**2*DT
            voltage_cost += float(command@command)*DT
            residual = np.array([output.state.i_s_alpha_a, output.state.i_s_beta_a])-controller.predicted_next_current
            residual_squared += float(residual@residual)
            residual_max = max(residual_max, float(np.linalg.norm(residual)))
            if t >= .8:
                tracking.append(abs(output.state.omega_m_rad_s-speed_reference(t+DT, scenario)))
                estimation.append(abs(observer.x[4]-output.state.omega_m_rad_s))
                if mode == 'bias_projected' and distortion in ('none', 'constant'):
                    bias_truth = vector if distortion == 'constant' else np.zeros(2)
                    error = bias_truth-observer.x[10:12]
                    try:
                        covariance = observer.p[10:12, 10:12]
                        np.linalg.cholesky(covariance)
                        mahalanobis = float(error@np.linalg.solve(covariance, error))
                        if not np.isfinite(mahalanobis):
                            raise ValueError('nonfinite evaluated ellipse')
                        coverage_hits += int(mahalanobis <= 5.991464547107979)
                        coverage_count += 1
                    except (ValueError, np.linalg.LinAlgError):
                        # Evaluation diagnostics must not interrupt the policy.
                        coverage_invalid += 1
            if t >= 1.7:
                torques.append(output.torque_nm)
                currents.append(output.current_abs_a)
            if k % 50 == 0:
                trace.append(dict(time_s=t+DT, speed_true=output.state.omega_m_rad_s,
                    speed_estimated=float(observer.x[4]), speed_reference=speed_reference(t+DT, scenario),
                    current_a=output.current_abs_a, torque_nm=output.torque_nm,
                    estimated_bias_v=observer.x[10:12].tolist() if mode == 'bias_projected' else None,
                    evaluated_extra_voltage_v=disturbance.tolist()))
    except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
        failure = str(error)
    row = dict(seed=seed, scenario=case, distortion=distortion, mode=mode, duration_s=duration,
        completed_steps=complete, failure=failure,
        tracking_mae_rad_s=float(np.mean(tracking)) if tracking else None,
        estimation_mae_rad_s=float(np.mean(estimation)) if estimation else None,
        peak_current_a=peak, criterion_breach_steps=breaches, criterion_violated=peak > OCTOBER_ALPHA_BETA_MARKER_A,
        copper_energy_j=copper, command_voltage_norm_integral_v2s=voltage_cost,
        steady_torque_std_nm=float(np.std(torques)) if torques else None,
        steady_current_std_a=float(np.std(currents)) if currents else None,
        actual_initial_parameters=asdict(actual), evaluated_constant_voltage_v=vector.tolist(),
        parameter_logs=observer.x[6:10].tolist() if np.all(np.isfinite(observer.x[6:10])) else None, bound_hits=observer.bound_hits,
        final_estimated_bias_v=observer.x[10:12].tolist() if mode == 'bias_projected' and np.all(np.isfinite(observer.x[10:12])) else None,
        bias_95_ellipse_occupancy=None if not coverage_count else coverage_hits/coverage_count,
        bias_ellipse_time_samples=coverage_count, bias_ellipse_invalid_samples=coverage_invalid,
        downweighted_samples=replay.downweighted, replay_steps=replay.replay_steps,
        prediction_residual_rms_a=(residual_squared/complete)**.5 if complete else None,
        prediction_residual_max_a=residual_max, runtime_s=time.perf_counter()-started)
    row.update(controller.constraint_diagnostics())
    row.update(controller.two_timescale_diagnostics())
    return row, trace


def execute(job):
    return run_trial(**job)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=8)
    args = parser.parse_args()
    if args.jobs < 1 or (args.out/'results.json').exists() or (args.out/'prerequisite.json').exists():
        parser.error('fresh evidence directory and positive worker count required')
    parent_path = ROOT/'experiments/voltage_bias_observer/repaired_20261006/results.json'
    parent = json.loads(parent_path.read_text(encoding='utf-8'))
    if digest(parent_path) != 'd7da8bde47ad84fc4fdb4750600cfeee4502fc9f1b8d0a2950122f8804b2d1c9' or any(
            digest(p) != h for p, h in parent['source_sha256'].items()) or digest(DEFAULT_BUNDLE) != parent['bundle_sha256']:
        raise RuntimeError('frozen dependencies or prior changed')
    hashes = dict(parent['source_sha256'])
    for relative in ('control/voltage_bias_fixed80_foc.py', 'tools/study_voltage_bias_full_loop.py',
                     'tools/analyze_voltage_bias_full_loop.py', 'tests/test_voltage_bias_full_loop.py',
                     'docs/voltage_bias_full_loop_protocol.md'):
        hashes[str(ROOT/relative)] = digest(ROOT/relative)
    nominal = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding='utf-8')))
    reference = json.loads((ROOT/'experiments/conditional_spectral_commissioning/pilot_20261006/results.json').read_text(encoding='utf-8'))
    args.out.mkdir(parents=True, exist_ok=True)
    from tools.analyze_voltage_bias_full_loop import summarize
    started = time.perf_counter()
    prerequisite = []
    for seed, case in ((108200, 'nominal'), (108201, 'composite')):
        row, _ = run_trial(nominal, seed, case, 'none', 'joint10')
        old = next(r for r in reference['rows'] if r['seed'] == seed and r['scenario'] == case and r['method'] == 'fixed80')
        fields = ('tracking_mae_rad_s', 'estimation_mae_rad_s', 'peak_current_a', 'copper_energy_j',
                  'steady_torque_std_nm', 'flux_reference_norm_budget_wb2s')
        matched = row['failure'] is None and all(np.isclose(row[k], old[k], rtol=1e-9, atol=1e-10) for k in fields)
        prerequisite.append(dict(seed=seed, scenario=case, matched=matched, metrics={k: row[k] for k in fields}))
    (args.out/'prerequisite.json').write_text(json.dumps(prerequisite, indent=2, allow_nan=False), encoding='utf-8')
    if not all(r['matched'] for r in prerequisite):
        raise RuntimeError('shadow baseline mismatch: no fresh seeds opened')
    print('OLD full-loop baseline identity passed; opening6registered fresh training seeds', flush=True)
    jobs = [dict(nominal=nominal, seed=s, case=c, distortion=d, mode=m) for c in CASES for d in DISTORTIONS for s in SEEDS for m in MODES]
    rows, traces = [], []
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for row, trace in pool.map(execute, jobs):
            rows.append(row)
            traces.append(dict(seed=row['seed'], scenario=row['scenario'], distortion=row['distortion'], mode=row['mode'], trace=trace))
            if len(rows) % 12 == 0:
                print(f'{len(rows)}/144 full-loop trials; failures{sum(r["failure"] is not None for r in rows)}', flush=True)
    if any(digest(p) != h for p, h in hashes.items()) or digest(DEFAULT_BUNDLE) != parent['bundle_sha256']:
        raise RuntimeError('sources or prior changed during run')
    result = dict(rows=rows, traces=traces, summary=summarize(rows), source_sha256=hashes,
        bundle_sha256=parent['bundle_sha256'], parent_raw_sha256=digest(parent_path),
        prerequisite_sha256=digest(args.out/'prerequisite.json'), runtime_s=time.perf_counter()-started,
        seeds=list(SEEDS), confirmation_holdout_opened=False, new_exploratory_seed_clusters=6,
        hardware_claim=False, novelty_claim=False, final_confirmation_claim=False,
        contract='preregistered fresh training seeds; full noisy startup; true state/distortion evaluation-only')
    (args.out/'results.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(result['summary']), flush=True)


if __name__ == '__main__':
    main()
