"""Fresh-seed mixture motor/sensor uncertainty plus ADC acquisition co-design."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from control.holding_voltage_probe import holding_plans
from control.svm_sample_timing import (
    FIXED, feasible_times, fixed_positions, greedy_positions, update_design, estimate as single_estimate,
    settling_features, temporal_covariance,
)
from control.svm_mixture_timing import mixture_model, design, greedy, estimate, phase_interval
from tools.study_energy_probe import ROOT, DEFAULT_BUNDLE, cases, make_case, actual_initial, independent_history
from tools.study_svm_sample_timing import common_data, independent_samples, hashes as previous_hashes


def hashes():
    result = previous_hashes()
    for name in ("control/svm_mixture_timing.py", "tools/study_svm_mixture_timing.py", "docs/svm_mixture_timing_protocol.md"):
        result[str(ROOT/name)] = hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
    return result


def choose_fixed(rows):
    selected, scores = {}, {}
    for stratum in ("nominal_scale", "drift"):
        scores[stratum] = {}
        for name in FIXED:
            values = [r["normalized_loss"] for r in rows if r["stratum"] == stratum
                      and r["method"] == name and r["energized"]]
            if not values or not np.all(np.isfinite(values)):
                raise ValueError("all fixed mixture rules need finite energized training loss")
            scores[stratum][name] = float(np.mean(values))
        selected[stratum] = min(FIXED, key=lambda name: scores[stratum][name])
    return selected, scores


def run(stage, out, selection=None):
    sources, bundle = hashes(), hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest()
    selected, training_hash = None, None
    if stage == "test":
        if selection is None:
            raise ValueError("frozen mixture training required")
        training_hash = hashlib.sha256(selection.read_bytes()).hexdigest()
        training = json.loads(selection.read_text(encoding="utf-8"))
        if (training["stage"] != "train" or training["failures"] or training["source_sha256"] != sources
                or training["bundle_sha256"] != bundle or training["selected_fixed"] != choose_fixed(training["rows"])[0]):
            raise ValueError("training/source mismatch")
        selected = training["selected_fixed"]
    count, offset = (20, 94200) if stage == "train" else (100, 95200)
    rows, failures, timings = [], [], []
    started = time.perf_counter()
    for case in cases():
        motor, anchor, covariance = make_case(case)
        _, plan = holding_plans(anchor, motor)
        times = feasible_times(plan)
        planning_start = time.perf_counter()
        model = mixture_model(anchor, motor, plan, times, covariance)
        hybrid = greedy(model)
        fixed = {name: fixed_positions(times, name) for name in FIXED}
        observers = {name: design(model, pos) for name, pos in fixed.items()}
        observers["mixture_hybrid"] = design(model, hybrid)
        single_positions = greedy_positions(model["single_model"], covariance)
        single_greedy = update_design(model["single_model"], covariance, single_positions)
        timings.append(dict(case=case["name"], planning_s=time.perf_counter()-planning_start,
                            hybrid_times=times[hybrid].tolist(), single_greedy_times=times[single_positions].tolist()))
        waveform = hashlib.sha256(plan["voltages"].tobytes()+plan["dwells"].tobytes()).hexdigest()
        for stratum in ("nominal_scale", "drift"):
            mixtures = dict(observers) if stage == "train" else {
                "mixture_fixed": observers[selected[stratum]], "mixture_hybrid": observers["mixture_hybrid"]}
            singles = {} if stage == "train" else dict(single_greedy=single_greedy,
                single_fixed=update_design(model["single_model"], covariance, fixed[selected[stratum]]))
            decay = 2e-6 if stratum == "nominal_scale" else 4e-6
            noise_time = 12e-6 if stratum == "nominal_scale" else 24e-6
            for seed in range(offset, offset+count):
                latent, amplitudes, jitter, white = common_data(seed, len(times))
                try:
                    actual, initial = actual_initial(motor, anchor, latent, stratum)
                    actual_times = times+jitter
                    measured = independent_samples(initial, actual, plan, actual_times)
                    measured += settling_features(actual_times, plan, decay)*amplitudes
                    measured += np.linalg.cholesky(temporal_covariance(actual_times, noise_time))@white@np.linalg.cholesky(covariance).T
                    _, costs = independent_history(initial, plan, actual)
                    results = {}
                    for method, observer in mixtures.items():
                        posterior = estimate(observer, measured)
                        bounds = phase_interval(observer, posterior) if case["flux"] > 0 else None
                        results[method] = (posterior["mean"], posterior["posterior"][0, 0], bounds,
                                           posterior["component_weights"].tolist())
                    for method, observer in singles.items():
                        mean = single_estimate(observer, measured)
                        variance = observer["posterior"][0, 0]
                        bounds = [float(mean[0]-1.95996398454*np.sqrt(variance)),
                                  float(mean[0]+1.95996398454*np.sqrt(variance))] if case["flux"] > 0 else None
                        results[method] = (mean, variance, bounds, None)
                    for method, (mean, variance, bounds, weights) in results.items():
                        phase = .1*(mean[0]-latent[0]) if case["flux"] > 0 else None
                        speed = 2.*(mean[1]-latent[1])
                        rows.append(dict(seed=seed, case=case["name"], stratum=stratum, method=method,
                            energized=case["flux"] > 0, adc_conversions=7, waveform_sha256=waveform,
                            normalized_loss=float((speed/2.)**2+((phase/.1)**2 if phase is not None else 0.)),
                            flux_phase_error_rad=float(phase) if phase is not None else None,
                            speed_error_rad_s=float(speed), phase_variance=float(variance),
                            phase_covered95=bool(bounds[0] <= latent[0] <= bounds[1]) if bounds is not None else None,
                            phase_interval_width_rad=float(.1*(bounds[1]-bounds[0])) if bounds is not None else None,
                            component_weights=weights, **costs))
                except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
                    failures.append(dict(seed=seed, case=case["name"], stratum=stratum, error=str(error)))
        print(f"{case['name']}: {len(rows)} decisions; failures={len(failures)}", flush=True)
    if sources != hashes() or bundle != hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest():
        raise AssertionError("source/input changed")
    if selection is not None and training_hash != hashlib.sha256(selection.read_bytes()).hexdigest():
        raise AssertionError("frozen mixture training changed")
    if stage == "train" and not failures:
        selected, scores = choose_fixed(rows)
    else:
        scores = None
    data = dict(stage=stage, rows=rows, timings=timings, failures=failures, selected_fixed=selected,
                training_scores=scores, source_sha256=sources, bundle_sha256=bundle,
                training_sha256=training_hash, seeds=count, seed_offset=offset,
                runtime_s=time.perf_counter()-started, hardware_claim=False, closed_loop_claim=False,
                contract="joint normalized motor/sensor likelihoods; same SVM/seven two-axis sampling events")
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
