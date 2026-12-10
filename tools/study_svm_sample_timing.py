"""Fresh-seed ADC timing benchmark on identical holding-SVM trajectories."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from scipy.integrate import solve_ivp
from control.holding_voltage_probe import holding_plans
from control.svm_sample_timing import (
    FIXED, JITTER_BOUND, feasible_times, aperture_nodes, temporal_covariance, settling_features,
    prediction, fixed_positions, greedy_positions, update_design, estimate,
)
from models.energy_saturated_induction import dynamics, energy_and_currents
from tools.study_energy_probe import (
    ROOT, DEFAULT_BUNDLE, cases, make_case, actual_initial, independent_history, source_hashes as previous_hashes,
)


def hashes():
    result = previous_hashes()
    for path in ("control/holding_voltage_probe.py", "control/svm_sample_timing.py",
                 "tools/study_svm_sample_timing.py", "docs/svm_sample_timing_protocol.md"):
        result[str(ROOT/path)] = hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
    return result


def common_data(seed, n):
    physical = np.random.default_rng(seed+740000).normal(size=10)
    rng = np.random.default_rng(seed+840000)
    amplitudes = rng.normal(0., .03, 2)
    jitter = rng.uniform(-JITTER_BOUND, JITTER_BOUND, n)
    jitter[0] = 0.
    return physical, amplitudes, jitter, rng.normal(size=(n, 2))


def independent_samples(initial, motor, plan, times):
    """DOP853 dense output, averaged within each ADC acquisition aperture."""
    edges = np.r_[0., np.cumsum(plan["dwells"])]
    state = np.asarray(initial).copy()
    solutions = []
    for voltage, dwell in zip(plan["voltages"], plan["dwells"]):
        solution = solve_ivp(lambda _, x: dynamics(x, voltage, motor), (0., float(dwell)), state,
                             method="DOP853", rtol=1e-10, atol=1e-12, dense_output=True)
        if not solution.success:
            raise FloatingPointError("independent integration failed")
        state = solution.y[:, -1]
        solutions.append(solution)
    samples = []
    for pair in aperture_nodes(times):
        values = []
        for t in pair:
            j = min(int(np.searchsorted(edges[1:], t, side="right")), len(solutions)-1)
            if not 0 <= t <= edges[-1]+1e-12:
                raise ValueError("sample outside waveform")
            x = solutions[j].sol(float(t-edges[j]))
            values.append(energy_and_currents(x[:4], motor)[1][:2])
        samples.append(np.mean(values, axis=0))
    return np.array(samples)


def choose_fixed(rows):
    selected, scores = {}, {}
    for stratum in ("nominal_scale", "drift"):
        scores[stratum] = {}
        for name in FIXED:
            values = [r["normalized_loss"] for r in rows if r["stratum"] == stratum
                      and r["method"] == name and r["energized"]]
            if not values or not np.all(np.isfinite(values)):
                raise ValueError("all fixed rules require finite energized scores")
            scores[stratum][name] = float(np.mean(values))
        selected[stratum] = min(FIXED, key=lambda name: scores[stratum][name])
    return selected, scores


def run(stage, out, selection=None):
    sources, bundle_hash = hashes(), hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest()
    selected, training_hash = None, None
    if stage == "test":
        if selection is None:
            raise ValueError("frozen training required")
        training_hash = hashlib.sha256(selection.read_bytes()).hexdigest()
        training = json.loads(selection.read_text(encoding="utf-8"))
        if (training["stage"] != "train" or training["failures"] or training["source_sha256"] != sources
                or training["bundle_sha256"] != bundle_hash or training["selected_fixed"] != choose_fixed(training["rows"])[0]):
            raise ValueError("invalid training/source/input provenance")
        selected = training["selected_fixed"]
    seeds, offset = (20, 92200) if stage == "train" else (100, 93200)
    rows, failures, timings = [], [], []
    started = time.perf_counter()
    for case in cases():
        motor, anchor, covariance = make_case(case)
        _, plan = holding_plans(anchor, motor)
        times = feasible_times(plan)
        planning_start = time.perf_counter()
        model = prediction(anchor, motor, plan, times)
        greedy = greedy_positions(model, covariance)
        calibration = greedy_positions(model, covariance, calibration_weight=.15)
        positions = {name: fixed_positions(times, name) for name in FIXED}
        observers = {name: update_design(model, covariance, pos) for name, pos in positions.items()}
        observers["greedy"] = update_design(model, covariance, greedy)
        observers["calibration_greedy"] = update_design(model, covariance, calibration)
        timings.append(dict(case=case["name"], pool_count=len(times), planning_s=time.perf_counter()-planning_start,
                            times=times.tolist(), selected={name: times[pos].tolist() for name, pos in dict(positions, greedy=greedy, calibration_greedy=calibration).items()}))
        waveform_hash = hashlib.sha256(plan["voltages"].tobytes()+plan["dwells"].tobytes()).hexdigest()
        for stratum in ("nominal_scale", "drift"):
            if stage == "train":
                methods = dict(observers)
            else:
                methods = dict(selected_fixed=observers[selected[stratum]], greedy=observers["greedy"],
                               calibration_greedy=observers["calibration_greedy"],
                               fixed_naive=update_design(model, covariance, positions[selected[stratum]], naive=True))
            sensor_decay = 2e-6 if stratum == "nominal_scale" else 4e-6
            noise_time = 12e-6 if stratum == "nominal_scale" else 24e-6
            for seed in range(offset, offset+seeds):
                latent, amplitudes, jitter, white = common_data(seed, len(times))
                try:
                    actual, initial = actual_initial(motor, anchor, latent, stratum)
                    actual_times = times+jitter
                    measured = independent_samples(initial, actual, plan, actual_times)
                    measured += settling_features(actual_times, plan, sensor_decay)*amplitudes
                    temporal = np.linalg.cholesky(temporal_covariance(actual_times, noise_time))
                    measured += temporal@white@np.linalg.cholesky(covariance).T
                    _, costs = independent_history(initial, plan, actual)
                    for method, observer in methods.items():
                        update = estimate(observer, measured)
                        phase = .1*(update[0]-latent[0]) if case["flux"] > 0 else None
                        speed = 2.*(update[1]-latent[1])
                        rows.append(dict(seed=seed, case=case["name"], stratum=stratum, method=method,
                            energized=case["flux"] > 0,
                            normalized_loss=float((speed/2.)**2+((phase/.1)**2 if phase is not None else 0.)),
                            flux_phase_error_rad=float(phase) if phase is not None else None,
                            speed_error_rad_s=float(speed), phase_variance=float(observer["posterior"][0, 0]),
                            adc_conversions=len(observer["selected"]), waveform_sha256=waveform_hash, **costs))
                except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
                    failures.append(dict(seed=seed, case=case["name"], stratum=stratum, error=str(error)))
        print(f"{case['name']}: {len(rows)} decisions; failures={len(failures)}", flush=True)
    if sources != hashes() or bundle_hash != hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest():
        raise AssertionError("source/input changed during run")
    if selection is not None and training_hash != hashlib.sha256(selection.read_bytes()).hexdigest():
        raise AssertionError("frozen training changed")
    if stage == "train" and not failures:
        selected, scores = choose_fixed(rows)
    else:
        scores = None
    data = dict(stage=stage, rows=rows, timings=timings, failures=failures, selected_fixed=selected,
                training_scores=scores, source_sha256=sources, bundle_sha256=bundle_hash,
                training_sha256=training_hash, seeds=seeds, seed_offset=offset,
                runtime_s=time.perf_counter()-started, hardware_claim=False, closed_loop_claim=False,
                contract="unchanged SVM waveform; seven ADC conversions; predictions/nominal timings only, not truth")
    out.mkdir(parents=True, exist_ok=True)
    (out/"results.json").write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(stage=stage, selected_fixed=selected, decisions=len(rows), failures=len(failures), runtime_s=data["runtime_s"])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("train", "test"), required=True)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.stage, args.out, args.selection)
