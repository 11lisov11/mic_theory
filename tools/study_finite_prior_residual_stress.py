"""Frozen bank stress on fresh seeds; generator-only prior/noise mismatch."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.study_finite_prior_residual_bank import (
    ROOT, FIXED, LABELS, NOISE_BANK, FinitePriorResidualBank, model_bias_directions,
    predicted_current_sensitivity, common_data, measured_window, hashes, choose_fixed,
    DT, DEFAULT_BUNDLE, nominal_motor, physical_covariance,
)
import numpy as np
from tools.analyze_finite_prior_residual_bank import summary


REGIMES = ("anchor_sd_x2", "class_sd_x2", "bias_sd_x2", "noise_r08_sx15")
METHODS = ("selected_fixed", "noise_bank", "always_reject")


def stress_data(common, regime, rho, scale):
    if regime not in REGIMES:
        raise ValueError("unknown stress regime")
    shared = dict(common)
    if regime == "anchor_sd_x2":
        shared["nuisance"] = common["nuisance"]*2.
    elif regime == "class_sd_x2":
        for key in ("delta_load", "delta_rs", "impulse"):
            shared[key] = common[key]*2.
    elif regime == "bias_sd_x2":
        for key in ("relative_rr_bias", "relative_lm_bias"):
            shared[key] = common[key]*2.
    else:
        rho, scale = .8, scale*1.5
    return shared, rho, scale


def paired(rows):
    grouped = {}
    for r in rows:
        if r["method"] != "always_reject":
            grouped.setdefault(r["seed"], {}).setdefault(r["method"], []).append(r["risk"])
    a = np.array([np.mean(grouped[s]["noise_bank"]) for s in sorted(grouped)])
    b = np.array([np.mean(grouped[s]["selected_fixed"]) for s in sorted(grouped)])
    samples = np.random.default_rng(97314).integers(0, len(a), (10000, len(a)))
    ci = np.quantile((a-b)[samples].mean(axis=1), [.005, .995]).tolist()
    return dict(candidate_risk=float(a.mean()), baseline_risk=float(b.mean()),
                difference=float((a-b).mean()), difference_interval=ci,
                confidence=.99, seed_clusters=len(a), improvement_screen_passed=ci[1] < 0.)


def case_names():
    return [f"{regime}_w{speed:g}_n{n}_rho{rho:g}_scale{scale:g}"
            for regime in REGIMES for speed in (3., 150.) for n in (16, 128)
            for rho in (0., .3, .6) for scale in (1., 1.5)]


def analyze(data):
    if data["failures"]:
        return dict(verdict="FAILED_WINDOWS_NO_SUPERIORITY_CLAIM", failures=data["failures"])
    rows = data["rows"]
    keys = [(r["seed"], r["scenario"], r["cause"], r["method"]) for r in rows]
    expected = {(s, c, label, m) for s in range(data["seed_offset"], data["seed_offset"]+data["seeds"])
                for c in case_names() for label in LABELS for m in METHODS}
    if data["seeds"] < 2 or len(keys) != len(set(keys)) or set(keys) != expected:
        raise ValueError("missing/duplicate stress trials or too few seeds")
    for r in rows:
        if r["regime"] not in REGIMES or not r["scenario"].startswith(r["regime"]+"_"):
            raise ValueError("invalid regime")
        expected_risk = .4 if r["action"] == "reject" else float(r["action"] != r["cause"])
        if r["action"] not in (*LABELS, "reject") or r["risk"] != expected_risk:
            raise ValueError("invalid risk")
        if r["posterior"] is not None:
            p = np.asarray(r["posterior"])
            if p.shape != (6,) or not np.all(np.isfinite(p)) or np.any(p < 0) or not np.isclose(p.sum(), 1.):
                raise ValueError("invalid posterior")
    primary = [dict(scope="whole stress grid", **paired(rows))]
    primary += [dict(scope=regime, **paired([r for r in rows if r["regime"] == regime])) for regime in REGIMES]
    aggregate = [dict(method=m, **summary([r for r in rows if r["method"] == m])) for m in METHODS]
    by_regime = [dict(regime=g, method=m, **summary([r for r in rows if r["regime"] == g and r["method"] == m]))
                 for g in REGIMES for m in METHODS]
    by_scenario = [dict(scenario=c, method=m, **summary([r for r in rows if r["scenario"] == c and r["method"] == m]))
                   for c in case_names() for m in METHODS]
    return dict(primary=primary, aggregate=aggregate, by_regime=by_regime, by_scenario=by_scenario,
                windows=len(rows)//len(METHODS), seed_clusters=data["seeds"], failures=[],
                verdict="DIAGNOSTIC_STRESS_NOT_CLOSED_LOOP")


def run(out, selection):
    sources = hashes()
    for file in (Path(__file__).resolve(), ROOT/"tools/analyze_finite_prior_residual_bank.py",
                 ROOT/"docs/finite_prior_residual_stress_protocol.md"):
        sources[str(file)] = hashlib.sha256(file.read_bytes()).hexdigest()
    bundle_hash = hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest()
    training = json.loads(selection.read_text(encoding="utf-8"))
    if (training["stage"] != "train" or training["failures"] or training["source_sha256"] != hashes()
            or training["bundle_sha256"] != bundle_hash or training["selected_fixed"] != choose_fixed(training["rows"])[0]):
        raise ValueError("invalid frozen training selection")
    fixed = FIXED.index(training["selected_fixed"])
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
            for regime in REGIMES:
                for rho in (0., .3, .6):
                    for scale in (1., 1.5):
                        case = f"{regime}_w{speed:g}_n{n}_rho{rho:g}_scale{scale:g}"
                        for seed in range(85200, 85300):
                            shared, true_rho, true_scale = stress_data(common_data(seed), regime, rho, scale)
                            for cause in LABELS:
                                try:
                                    measured = measured_window(motor, estimated, commands, cause, shared, true_rho, true_scale)
                                    grid = model.log_likelihoods(measured)
                                    evaluations = dict(selected_fixed=model.infer(grid, noise_indices=[fixed]),
                                                       noise_bank=model.infer(grid),
                                                       always_reject=dict(action="reject", posterior=None))
                                    for method, result in evaluations.items():
                                        action = result["action"]
                                        rows.append(dict(seed=seed, regime=regime, scenario=case, cause=cause, method=method,
                                            risk=.4 if action == "reject" else float(action != cause), **result))
                                except (FloatingPointError, ValueError, OverflowError, np.linalg.LinAlgError) as error:
                                    failures.append(dict(seed=seed, scenario=case, cause=cause, error=str(error)))
                print(f"speed={speed}; n={n}; {regime}: {len(rows)//3} windows; failures={len(failures)}", flush=True)
    changed = [p for p, h in sources.items() if hashlib.sha256(Path(p).read_bytes()).hexdigest() != h]
    if changed or hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise AssertionError("source/input changed during stress run")
    data = dict(rows=rows, failures=failures, seeds=100, seed_offset=85200,
                selected_fixed=training["selected_fixed"], noise_bank=NOISE_BANK,
                source_sha256=sources, bundle_sha256=bundle_hash,
                training_sha256=hashlib.sha256(selection.read_bytes()).hexdigest(),
                runtime_s=time.perf_counter()-started, hardware_claim=False, closed_loop_claim=False)
    out.mkdir(parents=True, exist_ok=True)
    source = out/"results.json"
    source.write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf-8")
    result = analyze(data)
    result["provenance"] = dict(results_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                                source_input_match=True, training_match=True)
    (out/"analysis.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    if not failures:
        for key in ("aggregate", "by_regime", "by_scenario"):
            fields = sorted(set().union(*(r.keys() for r in result[key])))
            with (out/f"{key}.csv").open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                writer.writerows(result[key])
    print(json.dumps({k: result.get(k) for k in ("windows", "primary", "by_regime", "failures", "provenance")}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.out, args.selection)


if __name__ == "__main__":
    main()
