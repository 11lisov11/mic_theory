"""Train/freeze/test finite-prior noise-bank classification on fresh seeds."""

import argparse
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import sys
import time

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from control.finite_prior_residual_bank import LABELS, NOISE_BANK, FinitePriorResidualBank, model_bias_directions
from control.current_residual_evidence import WindowResidualEvidence
from control.current_residual_sensitivity import predicted_current_sensitivity
from tools.study_current_residual_evidence import currents, seed_data, SCALES
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE, DT, nominal_motor, physical_covariance, source_hashes


FIXED = ("fixed_r0_s1", "fixed_r0_s15", "fixed_r6_s1", "fixed_r6_s15")
METHODS = (*FIXED, "noise_bank", "bank_no_bias", "projected_iid", "always_reject")


def scenarios():
    return [f"w{speed:g}_n{n}_rho{rho:g}_scale{scale:g}" for speed in (3., 150.)
            for n in (16, 128) for rho in (0., .3, .6) for scale in (1., 1.5)]


def common_data(seed):
    common = seed_data(seed)
    bias = np.random.default_rng(seed+620000).normal(size=2)
    common["relative_rr_bias"], common["relative_lm_bias"] = .1*bias[0], .05*bias[1]
    return common


def measured_window(motor, estimated, commands, cause, common, rho, scale):
    shared = dict(common, innovations=common["innovations"]*scale)
    actual, generator_cause = motor, cause
    if cause == "model_bias":
        change = motor.lm*common["relative_lm_bias"]
        actual = replace(motor, rr=motor.rr*(1.+common["relative_rr_bias"]),
                         lm=motor.lm+change, ls=motor.ls+change, lr=motor.lr+change)
        generator_cause = "nominal"
    return currents(actual, estimated, commands, generator_cause, False, shared, rho)


def hashes():
    result = source_hashes()
    for name in ("control/finite_prior_residual_bank.py", "control/current_residual_sensitivity.py",
                 "control/current_residual_evidence.py", "tools/study_current_residual_evidence.py",
                 "tools/study_finite_prior_residual_bank.py"):
        path = ROOT/name
        result[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def choose_fixed(rows):
    scores = {method: float(np.mean([r["risk"] for r in rows if r["method"] == method])) for method in FIXED}
    return min(FIXED, key=lambda method: scores[method]), scores


def run(stage, out, selection_path=None):
    source_hashes_before = hashes()
    bundle_hash = hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest()
    selected, training_hash = None, None
    seeds, offset = (20, 82200) if stage == "train" else (100, 83200)
    if stage == "test":
        if selection_path is None:
            raise ValueError("training results required for test")
        training = json.loads(selection_path.read_text(encoding="utf-8"))
        if (training["source_sha256"] != source_hashes_before or training["bundle_sha256"] != bundle_hash
                or training["stage"] != "train" or training["failures"]):
            raise ValueError("training/source/input mismatch or failed training")
        selected = training["selected_fixed"]
        if selected not in FIXED or selected != choose_fixed(training["rows"])[0]:
            raise ValueError("invalid fixed-baseline selection")
        training_hash = hashlib.sha256(selection_path.read_bytes()).hexdigest()
    motor = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    rows, failures = [], []
    started = time.perf_counter()
    for speed in (3., 150.):
        estimated = np.array([.4, .2, .14, .05, speed, .03])
        for n in (16, 128):
            commands = np.tile([30., 10.], (n, 1))
            predicted, sensitivity = predicted_current_sensitivity(estimated, commands, DT, motor)
            bias = model_bias_directions(estimated, commands, DT, motor)
            model = FinitePriorResidualBank(predicted, sensitivity, bias, physical_covariance("anisotropic_noise"))
            projected = WindowResidualEvidence(predicted, sensitivity, physical_covariance("anisotropic_noise"), SCALES)
            for rho in (0., .3, .6):
                for scale in (1., 1.5):
                    scenario = f"w{speed:g}_n{n}_rho{rho:g}_scale{scale:g}"
                    for seed in range(offset, offset+seeds):
                        shared = common_data(seed)
                        for cause in LABELS:
                            try:
                                measured = measured_window(motor, estimated, commands, cause, shared, rho, scale)
                                grid = model.log_likelihoods(measured)
                                evaluations = {method: model.infer(grid, noise_indices=[i]) for i, method in enumerate(FIXED)}
                                evaluations["noise_bank"] = model.infer(grid)
                                evaluations["bank_no_bias"] = model.infer(grid, include_bias=False)
                                historical = projected.evaluate(measured)
                                evaluations["projected_iid"] = dict(action=historical["action"], posterior=historical["posterior"]+[0.])
                                evaluations["always_reject"] = dict(action="reject", posterior=None)
                                for method, result in evaluations.items():
                                    action = result["action"]
                                    rows.append(dict(seed=seed, scenario=scenario, cause=cause, method=method,
                                        risk=.4 if action == "reject" else float(action != cause), **result))
                            except (FloatingPointError, ValueError, OverflowError, np.linalg.LinAlgError) as error:
                                failures.append(dict(seed=seed, scenario=scenario, cause=cause, error=str(error)))
                    print(f"{scenario}: {len(rows)//len(METHODS)} windows, failures {len(failures)}", flush=True)
    if hashes() != source_hashes_before or hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise AssertionError("source/input changed during run")
    if stage == "train" and not failures:
        selected, fixed_scores = choose_fixed(rows)
    else:
        fixed_scores = None
    result = dict(stage=stage, rows=rows, failures=failures, seeds=seeds, seed_offset=offset,
        selected_fixed=selected, training_scores=fixed_scores, training_sha256=training_hash,
        source_sha256=source_hashes_before, bundle_sha256=bundle_hash,
        hardware_claim=False, closed_loop_claim=False, motor_identified=False,
        runtime_s=time.perf_counter()-started,
        settings=dict(dt_s=DT, noise_bank=NOISE_BANK, true_rho=[0., .3, .6], true_noise_sd_scale=[1., 1.5],
            nuisance_sd=[.005, .005, .001, .001, .2], target_sd=[.05, 1.], bias_relative_sd=[.1, .05],
            impulse_sd=.5, reject_cost=.4, label_prior="uniform", noise_prior="uniform", base_voltage=[30., 10.]),
        contract="measured historical currents; nominal anchor and sensitivities only; truth exclusive to generator/scorer")
    out.mkdir(parents=True, exist_ok=True)
    (out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(stage=stage, selected_fixed=selected, windows=len(rows)//len(METHODS), failures=len(failures), runtime_s=result["runtime_s"])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("train", "test"), required=True)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.stage, args.out, args.selection)


if __name__ == "__main__":
    main()
