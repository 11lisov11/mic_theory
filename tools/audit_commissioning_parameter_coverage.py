"""Diagnostic inclusion of actual parameters in nominal Gaussian EKF bands."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np


WINDOWS = dict(preflux=(0., .25), startup=(.25, .8), late=(1.7, 2.5))
PARAMETERS = ("logRs", "logRr", "logLm", "logLeakage")
Z95 = 1.959963984540054


def true_parameter_logs(actual, nominal, case, time_s):
    stator = (actual["ls"]-actual["lm"])/(nominal.ls-nominal.lm)
    rotor = (actual["lr"]-actual["lm"])/(nominal.lr-nominal.lm)
    if min(stator, rotor) <= 0 or not np.isclose(stator, rotor, rtol=1e-8, atol=1e-10):
        raise ValueError("actual motor does not fit the common-leakage diagnostic target")
    drift = .3*np.clip((time_s-.8)/1.2, 0., 1.) if case != "nominal" else 0.
    return np.log([actual["rs"]*(1.+drift)/nominal.rs, actual["rr"]/nominal.rr,
                   actual["lm"]/nominal.lm, stator])


def audit(result, nominal):
    rows = []
    expected = {(s, c, m) for s in result["seeds"] for c in result["cases"] for m in result["methods"]}
    keys = {(r["seed"], r["scenario"], r["method"]) for r in result["rows"]}
    if len(keys) != len(result["rows"]) or keys != expected:
        raise ValueError("complete unique common-seed grid required")
    for trial in result["rows"]:
        if trial["failure"] is not None or trial["completed_steps"] != round(trial["duration_s"]/result["settings"]["dt_s"]):
            raise ValueError("this coverage audit requires complete trials, not survivor-only evidence")
        samples = trial["estimated_parameter_samples"]
        expected_count = 1+(trial["completed_steps"]-1)//50
        times = np.array([sample["time_s"] for sample in samples])
        if len(samples) != expected_count or not np.allclose(times, np.arange(expected_count)*50*result["settings"]["dt_s"], rtol=0., atol=1e-10):
            raise ValueError("complete chronological five-ms estimated samples required")
        means = np.array([sample["parameter_logs"] for sample in samples])
        variance = np.array([sample["parameter_variances"] for sample in samples])
        if means.shape != (expected_count, 4) or variance.shape != means.shape or not np.all(np.isfinite(means)) or not np.all(np.isfinite(variance)) or np.any(variance < -1e-12):
            raise ValueError("finite four-parameter means and nonnegative variances required")
        truth = np.array([true_parameter_logs(trial["actual_initial_parameters"], nominal, trial["scenario"], t) for t in times])
        error = np.abs(means-truth)
        sd = np.sqrt(np.maximum(variance, 0.))
        included = error <= Z95*sd
        for window, (lo, hi) in WINDOWS.items():
            chosen = (times >= lo) & (times < hi)
            if not np.any(chosen):
                continue
            for j, parameter in enumerate(PARAMETERS):
                rows.append(dict(seed=trial["seed"], scenario=trial["scenario"], method=trial["method"],
                    window=window, parameter=parameter, observations=int(chosen.sum()),
                    inclusion_fraction=float(np.mean(included[chosen, j])),
                    mean_abs_log_error=float(np.mean(error[chosen, j])), mean_sd=float(np.mean(sd[chosen, j])),
                    standardized_abs_error=float(np.mean(error[chosen, j]/np.maximum(sd[chosen, j], 1e-15)))))
    aggregates = []
    for c in result["cases"]:
        for m in result["methods"]:
            for window in WINDOWS:
                for parameter in PARAMETERS:
                    group = [r for r in rows if (r["scenario"], r["method"], r["window"], r["parameter"]) == (c, m, window, parameter)]
                    if not group:
                        continue
                    aggregates.append(dict(scenario=c, method=m, window=window, parameter=parameter,
                        seed_clusters=len(group), per_seed_inclusion=[r["inclusion_fraction"] for r in group],
                        inclusion_fraction=float(np.mean([r["inclusion_fraction"] for r in group])),
                        mean_abs_log_error=float(np.mean([r["mean_abs_log_error"] for r in group])),
                        mean_sd=float(np.mean([r["mean_sd"] for r in group])),
                        standardized_abs_error=float(np.mean([r["standardized_abs_error"] for r in group]))))
    return dict(rows=rows, aggregates=aggregates, nominal_band=.95, z=Z95, statistically_confirmed=False,
        contract="nominal untruncated Gaussian marginal bands; descriptive inclusion per seed, correlated times are NOT independent trials")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    path = args.directory/"results.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in result["source_sha256"].items()):
        raise RuntimeError("frozen source hashes changed")
    from tools.study_parameter_adaptive_speed import DEFAULT_BUNDLE, nominal_motor
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != result["bundle_sha256"]:
        raise RuntimeError("bundle changed")
    analysis = audit(result, nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8"))))
    analysis["provenance"] = dict(raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source_match=True,
        bundle_match=True, audit_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.directory/"parameter_coverage_audit.json").write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding="utf-8")
    with (args.directory/"parameter_coverage_audit.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(analysis["aggregates"][0]))
        writer.writeheader()
        writer.writerows(analysis["aggregates"])
    lines = ["# Nominal Gaussian parameter-band inclusion audit", "", analysis["contract"], "",
        "This is NOT a calibrated posterior or a confidence proof; two seed paths, not hundreds of independent time samples.", "",
        "| Case | Profile | Late leakage inclusion % | Mean absolute log error | Mean log SD | Mean error / SD |",
        "|---|---|---:|---:|---:|---:|"]
    for r in analysis["aggregates"]:
        if r["window"] == "late" and r["parameter"] == "logLeakage":
            lines.append(f"| {r['scenario']} | {r['method']} | {100*r['inclusion_fraction']:.2f} | "
                f"{r['mean_abs_log_error']:.5f} | {r['mean_sd']:.5f} | {r['standardized_abs_error']:.2f} |")
    lines += ["", "All four parameter/window/per-seed diagnostics in JSON/CSV. Actual parameters enter this audit ONLY.",
        "A small EKF variance need not represent actual data-only identification under mismatch, clipping and correlated residuals."]
    (args.directory/"parameter_coverage_audit.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(json.dumps([r for r in analysis["aggregates"] if r["window"] == "late" and r["parameter"] == "logLeakage"]))


if __name__ == "__main__":
    main()
