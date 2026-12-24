"""Fresh host-only switched-plant ADC / cause-discrimination pilot."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace, asdict
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
from importlib.metadata import version

os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from control.current_basis import OCTOBER_DQ_COMMAND_BUDGET_A, report_current
from control.real_edge_adc import Acquisition, PHASE, CLARKE, duties, edges, gate, adc_options, update_wrap_history, finish_history, choose_option
from control.current_fault_bank import CurrentFaultBank, NAMES, derivative
from control.leakage_adaptive_induction_ekf import motor_from_logs
from control.current_only_speed_foc import CurrentOnlySpeedFOC, SpeedFocConfig
from models.switched_induction_pilot import SwitchedInduction
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE, nominal_motor

SEEDS = tuple(range(140200, 140204))
CASES = ('nominal', 'motor_Rs', 'motor_Rr', 'motor_Lm', 'inverter_constant',
         'inverter_phase', 'mixed', 'inverter_resistive')
PROFILES = ('normal', 'low_speed')
ARMS = ('boundary_motor', 'adaptive_motor', 'adaptive_selected')
CONFIG = Acquisition()
DURATION = 1.2


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prepare(nominal, seed, case):
    rng = np.random.default_rng(seed)
    strength = rng.uniform(.9, 1.1)
    motor = replace(nominal, inertia=nominal.inertia*rng.uniform(.95, 1.05),
                    friction=nominal.friction*rng.uniform(.95, 1.05))
    logs = np.zeros(4)
    if case == 'motor_Rs': logs[0] = math.log(1+.3*strength)
    if case == 'motor_Rr': logs[1] = math.log(1+.25*strength)
    if case in ('motor_Lm', 'mixed'): logs[2] = math.log(1-.15*strength)
    motor = motor_from_logs(motor, logs)
    return motor, dict(constant=(np.array([1.5, -1.])*strength).tolist() if case == 'inverter_constant' else [0., 0.],
                       phase_drop=1.5*strength if case in ('inverter_phase', 'mixed') else 0.,
                       resistive_drop=.3*strength*nominal.rs if case == 'inverter_resistive' else 0.)


def reference(t, profile):
    target = 150. if profile == 'normal' else 3.
    return target*min(1., max(0., (t-.2)/.4))


def run_trial(nominal, seed, case, profile, arm, *, duration=DURATION, max_step=25e-6, trace=True,
              series_mode="october"):
    """Keep the registered October protocol reproducible. Use effective for the new bank."""
    if case not in CASES or profile not in PROFILES or arm not in ARMS:
        raise ValueError('registered scenario/arm required')
    started = time.perf_counter()
    actual, errors = prepare(nominal, seed, case)
    plant = SwitchedInduction(actual, **errors)
    bank = CurrentFaultBank(nominal, series_mode=series_mode)
    cfg = SpeedFocConfig(current_limit=OCTOBER_DQ_COMMAND_BUDGET_A, torque_limit=.6, preflux_s=.2,
                         speed_bandwidth=40., current_bandwidth=400., load_feedforward=True)
    controller = CurrentOnlySpeedFOC(nominal, cfg)
    period, vdc = CONFIG.period, 325.
    steps = round(duration/period)
    # Each cycle/phase noise and jitter are generated even if conversion drops.
    # Common draws across arms; no selected-time-dependent RNG consumption.
    rng = np.random.default_rng(seed+920000)
    noise = rng.normal(size=(steps, 6, 3))
    times = np.array([1.2, 5., 10., 15., 20., 25.])*1e-6
    for j in range(1, 6):
        rho = math.exp(-(times[j]-times[j-1])/12e-6)
        noise[:, j] = rho*noise[:, j-1]+math.sqrt(1-rho*rho)*noise[:, j]
    jitter = np.random.default_rng(seed+930000).uniform(-CONFIG.jitter, CONFIG.jitter, size=steps)
    dropout = np.random.default_rng(seed+940000).random(steps) < .01
    last_edges = np.full(3, -math.inf)
    previous_d = np.zeros(3)
    received = missed = complete = selected_cycles = switches = 0
    speed_error = []; observer_error = [[] for _ in NAMES]
    traces = []; decisions = []; measured_sq = 0.; adc_times = []
    max_command = 0.0
    command_excess_steps = 0
    tape_hash = hashlib.sha256()
    failure = None
    pending = None; pending_count = 0; active_index = 1
    try:
        for k in range(steps):
            t = k*period
            decision = bank.decision()
            requested_index = int(bank.weights.argmax()) if arm == 'adaptive_selected' and decision['label'] != 'uncertain' else 1
            pending_count = pending_count+1 if pending == requested_index else 1
            pending = requested_index
            if pending_count >= 100 and requested_index != active_index:
                active_index = requested_index; switches += 1
            selected_cycles += int(active_index != 1)
            estimated = bank.x[active_index, :6].copy()
            controller.motor = motor_from_logs(nominal, bank.x[active_index, 6:10])
            u = np.array(controller.command(estimated, speed_reference=reference(t, profile),
                       vdc=vdc, time_s=t, dt=period))
            norm_command = math.hypot(*controller.last_reference)
            max_command = max(max_command, norm_command)
            command_excess_steps += int(norm_command > cfg.current_limit + 1e-10)
            if active_index != 1:
                # Estimated inverter correction only, no physical current input.
                u -= bank.x[active_index, 10:12]
                if NAMES[active_index].endswith('phase'):
                    u += bank.x[active_index, 12]*(np.tanh(PHASE@estimated[:2]/.05)@CLARKE.T)
            u *= min(1., .95*vdc/math.sqrt(3)/max(float(np.linalg.norm(u)), 1e-12))
            d = duties(u, vdc)
            last_edges = update_wrap_history(previous_d, d, t, last_edges, CONFIG)
            options = adc_options(d, t, last_edges, CONFIG, adaptive=arm != 'boundary_motor')
            option = choose_option(options)
            if dropout[k]: option = None
            load = (0.08 if profile == 'normal' else .015) if t >= .75 else 0.
            schedule = [0., period]+[v for v, _ in edges(d, period)]
            if option:
                center = option['time']
                obs_start, obs_end = center-CONFIG.aperture/2, center+CONFIG.aperture/2
                real_start, real_end = obs_start+jitter[k], obs_end+jitter[k]
                # Fixed bounded delivery time reveals no physical trigger jitter.
                receive = obs_end+CONFIG.jitter
                schedule += [obs_start, obs_end, receive]
                adc_times.append(center)
            schedule = sorted(set(schedule))
            consumed = False
            for a, b in zip(schedule[:-1], schedule[1:]):
                if b-a < 1e-16: continue
                if option and abs(a-obs_start) < 1e-15:
                    bank.begin_aperture()
                mid = .5*(a+b)
                voltage = CLARKE@gate(d, mid, period)*vdc
                observer_ap = option is not None and obs_start <= mid < obs_end
                physical_schedule = [a, b]
                if option:
                    physical_schedule += [v for v in (real_start, real_end) if a < v < b]
                physical_schedule = sorted(set(physical_schedule))
                for pa, pb in zip(physical_schedule[:-1], physical_schedule[1:]):
                    if option and abs(pa-real_start) < 1e-15:
                        plant.x[6:8] = 0.
                    physical_ap = option is not None and real_start <= .5*(pa+pb) < real_end
                    parts = max(1, math.ceil((pb-pa)/max_step)); h = (pb-pa)/parts
                    for _ in range(parts):
                        plant.step(voltage, load, h, aperture_active=physical_ap, aperture=CONFIG.aperture)
                # The observer has no access to physical integration steps,
                # jitter boundaries, labels, or the physical current.
                bank.predict(voltage, b-a, aperture_active=observer_ap, aperture=CONFIG.aperture)
                if option and not consumed and b >= receive-1e-15:
                    true_average = plant.x[6:8].copy()
                    pair = list(option['pair'])
                    phase_measurement = PHASE[pair]@true_average+option['sigma']*noise[k, option['time_index'], pair]
                    quantized = CONFIG.quantization*np.round(phase_measurement/CONFIG.quantization)
                    measured = option['inverse']@quantized
                    # Conservative jitter covariance from current-derivative at
                    # the measured low-vector interval, using only bank prior.
                    di = derivative(bank.x, voltage, nominal)[0][1, :2]
                    r = option['covariance']+CONFIG.jitter**2/3*np.outer(di, di)
                    bank.correct_aperture(measured, r, score=t >= .35)
                    if trace == 'debug':
                        traces.append(dict(k=k, kind='sample', true_average=true_average.tolist(),
                            measured=measured.tolist(), r=r.tolist(), d=d.tolist(),
                            state=bank.x[1].tolist(), covariance=bank.p[1].tolist()))
                    measured_sq += float(np.sum((measured-true_average)**2))
                    received += 1; consumed = True
                    tape_hash.update(np.asarray([k, center, *pair, *quantized], '<f8').tobytes())
            tape_hash.update(np.asarray([k, *d], '<f8').tobytes())
            missed += int(option is None)
            last_edges = finish_history(d, t, last_edges, CONFIG)
            previous_d = d
            complete += 1
            if t >= .6:
                speed_error.append(abs(plant.x[4]-reference(t+period, profile)))
                for j in range(len(NAMES)):
                    observer_error[j].append(abs(plant.x[4]-bank.x[j, 4]))
            if k % 100 == 99:
                decision = bank.decision()
                decisions.append(dict(time_s=t+period, **decision))
                if trace and trace != 'debug':
                    traces.append(dict(time_s=t+period, true_speed=float(plant.x[4]),
                        reference=reference(t+period, profile), current=float(np.linalg.norm(plant.x[:2])),
                        model_speeds=bank.x[:, 4].tolist(), weights=bank.weights.tolist(),
                        decision=decision['label'], reason=decision['reason'], active_model=NAMES[active_index]))
    except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as e:
        failure = str(e)
    votes = [q['label'] for q in decisions if q['time_s'] >= duration-.2-1e-10]
    counts = {key: votes.count(key) for key in ('nominal', 'motor', 'inverter', 'mixed', 'uncertain')}
    candidate = max(counts, key=counts.get) if votes else 'uncertain'
    classification = candidate if votes and counts[candidate]/len(votes) >= .8 else 'uncertain'
    true_family = ('motor' if case.startswith('motor') else 'inverter' if case.startswith('inverter') else case)
    row = dict(seed=seed, series_mode=bank.series_mode, scenario=case, profile=profile, arm=arm, true_family=true_family,
        classification=classification, final_decision=bank.decision(), vote_counts=counts,
        failure=failure, completed_steps=complete, expected_steps=steps,
        tracking_mae_rad_s=float(np.mean(speed_error)) if speed_error else None,
        observer_mae_rad_s=[float(np.mean(v)) if v else None for v in observer_error],
        peak_current_a=plant.peak,  # compatible peak field for October tools
        dq_command_budget_a=cfg.current_limit, dq_command_peak_a=max_command,
        dq_command_excess_steps=command_excess_steps,
        **report_current(plant.peak, plant.copper, actual.rs, complete*period,
                         complete=failure is None and complete == steps),
        stator_copper_j=plant.copper, received_conversions=2*received,
        missed_fraction=missed/max(1, complete), measured_current_rmse_a=math.sqrt(measured_sq/max(1, received)),
        mean_adc_time_us=float(np.mean(adc_times))*1e6 if adc_times else None,
        model_prediction_rmse_a=np.sqrt(bank.squared_sum/max(1, bank.samples)).tolist(),
        model_mean_nll=(bank.nll_sum/max(1, bank.samples)).tolist(),
        bound_hits=bank.bound_hits.tolist(), selected_fraction=selected_cycles/max(1, complete),
        controller_switches=switches, tape_sha256=tape_hash.hexdigest(),
        runtime_s=time.perf_counter()-started)
    return row, traces


def execute(job):
    return run_trial(**job)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--jobs', type=int, default=8)
    args = p.parse_args()
    if args.out.exists(): p.error('fresh output directory required')
    paths = [ROOT/name for name in ('control/current_basis.py', 'control/real_edge_adc.py', 'control/current_fault_bank.py',
        'control/current_fault_kernels.py', 'tests/test_real_adc_faults.py',
        'models/switched_induction_pilot.py', 'models/switched_induction_kernels.py', 'tools/study_real_adc_faults.py',
        'control/current_only_induction_ekf.py', 'control/current_only_speed_foc.py',
        'control/leakage_adaptive_induction_ekf.py', 'control/parameter_adaptive_induction_ekf.py',
        'tools/study_current_only_speed_loop.py', 'docs/real_adc_fault_protocol_20261014.md')]
    paths += [DEFAULT_BUNDLE]
    prerequisite = ROOT/'experiments/real_adc_faults/prerequisites_v5_20261014.json'
    if not json.loads(prerequisite.read_text())['passed']:
        raise RuntimeError('numerical prerequisite must pass before fresh seeds')
    paths += [prerequisite]
    paths += [ROOT/'experiments/real_adc_faults/unit_checks_final_20261014.xml']
    paths += [ROOT/'requirements-real-adc.txt']
    hashes = {str(p): digest(p) for p in paths}
    nominal = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text()))
    jobs = [dict(nominal=nominal, seed=s, case=c, profile=f, arm=a)
            for s in SEEDS for c in CASES for f in PROFILES for a in ARMS]
    args.out.mkdir(parents=True)
    manifest = dict(current_schema='equivalent_y_line_amplitude_clarke_v2', seeds=SEEDS, cases=CASES, profiles=PROFILES, arms=ARMS,
        models=NAMES, duration_s=DURATION, acquisition=asdict(CONFIG), dc_bus_v=325.,
        max_physical_integration_step_s=25e-6, source_sha256=hashes, exploratory=True,
        worker_processes=args.jobs,
        package_versions={name: version(name) for name in ('numpy', 'numba', 'llvmlite', 'scipy', 'matplotlib', 'pytest')},
        holdout_opened=False, hardware_operated=False, expected_trials=len(jobs))
    (args.out/'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    started = time.perf_counter(); rows = []
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(execute, j) for j in jobs]
        for f in as_completed(futures):
            row, trace = f.result(); rows.append(row)
            with (args.out/'rows.jsonl').open('a', encoding='utf-8') as stream:
                stream.write(json.dumps(row, allow_nan=False)+'\n')
            filename = f'{row["seed"]}_{row["scenario"]}_{row["profile"]}_{row["arm"]}.json'
            (args.out/filename).write_text(json.dumps(trace, allow_nan=False), encoding='utf-8')
            print(f'{len(rows)}/{len(jobs)}; failures={sum(r["failure"] is not None for r in rows)}; last={filename}; {row["runtime_s"]:.1f}s', flush=True)
    if not all(digest(p) == h for p, h in hashes.items()):
        raise RuntimeError('registered source changed during experiment')
    result = dict(manifest, rows=rows, runtime_s=time.perf_counter()-started)
    (args.out/'results.json').write_text(json.dumps(result, allow_nan=False), encoding='utf-8')
    print(f'Finished {len(rows)} trials in {result["runtime_s"]:.1f}s', flush=True)


if __name__ == '__main__':
    main()
