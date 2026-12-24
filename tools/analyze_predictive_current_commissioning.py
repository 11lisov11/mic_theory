"""Paired projection contrasts and full failure/envelope accounting."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from tools import analyze_two_timescale_commissioning as kernel
from tools.analyze_leakage_commissioning import derive
from tools.analyze_control_relevant_probe import complete
from tools.study_predictive_current_commissioning import METHODS, FREQUENCIES, DENSITIES, REFERENCE_LIMIT, PREDICTION_LIMIT, ACTUAL_ENVELOPE


EXTRA = ("prediction_residual_rms_a", "prediction_residual_max_a", "filter_limited_steps",
         "solver_unsuccessful_steps", "speed_antiwindup_steps", "voltage_correction_norm_v2s", "filter_runtime_s")


def analyze(result, nominal):
    if (result["stage"] != "exploratory predicted-current commissioning" or result["methods"] != list(METHODS)
            or result["settings"]["current_reference_limit_a"] != REFERENCE_LIMIT
            or result["settings"]["prediction_limit_a"] != PREDICTION_LIMIT
            or result["settings"]["actual_current_envelope_a"] != ACTUAL_ENVELOPE):
        raise ValueError("registered current-prediction contract changed")
    for row in result["rows"]:
        if (row["current_reference_limit_a"] != REFERENCE_LIMIT or row["prediction_limit_a"] != PREDICTION_LIMIT
                or row["actual_current_envelope_a"] != ACTUAL_ENVELOPE
                or row["projection_enabled"] != row["method"].endswith("_on")
                or row["actual_current_envelope_violated"] != (row["peak_current_a"] > ACTUAL_ENVELOPE)
                or bool(row["actual_envelope_breach_steps"]) != row["actual_current_envelope_violated"]
                or row["prediction_residual_steps"] != row["completed_steps"]
                or (row["filter_infeasible_events"] and row["failure"] is None)):
            raise ValueError("projection/residual/envelope metadata inconsistent")
    base_methods = [m[:-4] for m in METHODS if m.endswith("_off")]
    arms = {}
    for arm in ("off", "on"):
        suffix = "_"+arm
        def strip(record):
            return dict(record, method=record["method"][:-len(suffix)])
        dispatched = dict(result, stage="exploratory two-timescale commissioning", methods=base_methods,
            rows=[strip(r) for r in result["rows"] if r["method"].endswith(suffix)],
            traces=[strip(r) for r in result["traces"] if r["method"].endswith(suffix)])
        with patch.object(kernel, "METHODS", tuple(base_methods)), patch.object(kernel, "FREQUENCIES", FREQUENCIES), \
             patch.object(kernel, "DENSITIES", DENSITIES):
            analysis = kernel.analyze(dispatched, nominal)
        for comparison in analysis["selected_slow_vs_strong_no_slow"]:
            group = [r for r in dispatched["rows"] if r["scenario"] == comparison["case"]
                     and r["method"] in (comparison["candidate"], comparison["reference"])]
            envelope = all(not r["actual_current_envelope_violated"] and not r["filter_infeasible_events"] for r in group)
            comparison["actual_envelope_pass"] = envelope
            comparison["costs_pass"] = bool(comparison["costs_pass"] and envelope)
            comparison["control_screen_pass"] = bool(comparison["control_screen_pass"] and envelope)
        degraded = [r for r in analysis["selected_slow_vs_strong_no_slow"] if r["case"] in ("parameter_drift", "composite")]
        analysis["practical_screen_pass"] = bool(analysis["practical_screen_pass"] and len(degraded) == 2
            and all(r["control_screen_pass"] for r in degraded))
        analysis["verdict"] = "TRAINING REQUIRED" if analysis["practical_screen_pass"] else "MIXED / NO PRESPECIFIED CONTROL PASS"
        arms[arm] = analysis
    rows = derive(result, nominal)
    dt = result["settings"]["dt_s"]
    lookup = {(r["seed"], r["scenario"], r["method"]): r for r in rows}
    # No filtered-out failures: an incomplete pair has unavailable contrasts.
    contrasts, aggregates = [], []
    metrics = ("tracking_mae_rad_s", "late_speed_mae_trace_rad_s", "peak_current_a", "copper_energy_j",
               "steady_torque_std_nm", "actual_flux_peak_wb", *EXTRA)
    for case in result["cases"]:
        for base in base_methods:
            a, b = ([lookup[(s, case, base+"_"+arm)] for s in result["seeds"]] for arm in ("on", "off"))
            for ra, rb in zip(a, b):
                for key in ("actual_initial_parameters", "load_start_s", "load_level_nm", "duration_s"):
                    if ra[key] != rb[key]:
                        raise ValueError("physical on/off pairing changed")
            valid = all(complete(r, dt) for r in a+b)
            summary = dict(case=case, method=base, valid=valid, metrics={})
            for metric in metrics:
                av, bv = [r[metric] for r in a], [r[metric] for r in b]
                finite = valid and all(v is not None and np.isfinite(v) for v in av+bv)
                am, bm = (float(np.mean(v)) for v in (av, bv)) if finite else (None, None)
                summary["metrics"][metric] = (dict(on_mean=am, off_mean=bm,
                    ratio=am/bm if bm else None, difference=am-bm,
                    paired_differences=[x-y for x, y in zip(av, bv)]) if finite else None)
            contrasts.append(summary)
        for method in METHODS:
            group = [lookup[(s, case, method)] for s in result["seeds"]]
            valid = all(complete(r, dt) for r in group)
            summary = dict(scenario=case, method=method, complete=valid,
                failures=sum(r["failure"] is not None for r in group),
                infeasible_events=sum(r["filter_infeasible_events"] for r in group),
                actual_envelope_breach_trials=sum(r["actual_current_envelope_violated"] for r in group),
                actual_envelope_breach_steps=sum(r["actual_envelope_breach_steps"] for r in group))
            for metric in metrics:
                values = [r[metric] for r in group]
                summary[metric] = float(np.mean(values)) if valid and all(v is not None and np.isfinite(v) for v in values) else None
            aggregates.append(summary)
    return dict(arms=arms, on_off_contrasts=contrasts, aggregates=aggregates,
        failures=sum(r["failure"] is not None for r in rows),
        infeasible_events=sum(r["filter_infeasible_events"] for r in rows),
        actual_envelope_breaches={arm: sum(r["actual_current_envelope_violated"] for r in rows
            if r["method"].endswith("_"+arm)) for arm in ("off", "on")},
        seed_clusters=len(result["seeds"]), statistically_confirmed=False, holdout_opened=False,
        contract="raw complete unsafe cells retained; selected violating cells rejected, not silently replaced; two-seed training only")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    path = args.directory/"results.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in result["source_sha256"].items()):
        raise RuntimeError("frozen sources changed")
    from tools.study_parameter_adaptive_speed import DEFAULT_BUNDLE, nominal_motor
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != result["bundle_sha256"]:
        raise RuntimeError("bundle changed")
    analysis = analyze(result, nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8"))))
    analysis["provenance"] = dict(raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source_match=True, bundle_match=True,
        analyzer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.directory/"analysis.json").write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding="utf-8")
    with (args.directory/"aggregate.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(analysis["aggregates"][0]))
        writer.writeheader()
        writer.writerows(analysis["aggregates"])
    lines = ["# Paired predictive-current commissioning", "", "TRAINING ONLY: no confirmation/novelty/hardware guarantee.",
        f"{len(result['rows'])} trajectories; failures:{analysis['failures']}; infeasible:{analysis['infeasible_events']}; historical peak-marker counts (1.35 A):{analysis['actual_envelope_breaches']}.", "",
        "| Arm | Case | Selected slow / strong no-slow | Dense MAE change % | Peak change % | Costs pass |",
        "|---|---|---|---:|---:|---|"]
    for arm, data in analysis["arms"].items():
        for r in data["selected_slow_vs_strong_no_slow"]:
            v = [r["metrics"][k] for k in ("tracking_mae_rad_s", "peak_current_a")]
            changes = ["invalid" if m is None else f"{100*(m['ratio']-1):.2f}" for m in v]
            lines.append(f"| {arm} | {r['case']} | {r['candidate']} / {r['reference']} | "+" | ".join(changes)+f" | {r['costs_pass']} |")
    lines += ["", "One-step residuals, all on/off paired differences, host timing and rejected/failure cells are retained.",
        "Actual-current protection cannot be inferred from a point-estimate constraint. Reference norm is not actual current.",
        "Conditional training selections do not form a deployable law. Host SLSQP/expm timing is not MCU timing."]
    (args.directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(json.dumps({k: analysis[k] for k in ("failures", "infeasible_events", "actual_envelope_breaches", "provenance")}))


if __name__ == "__main__":
    main()
