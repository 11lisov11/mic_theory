"""Prespecified frozen-candidate contrasts; bootstrap units are seed pairs."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from control.current_basis import OCTOBER_ALPHA_BETA_MARKER_A
from tools.analyze_control_relevant_probe import complete
from tools.analyze_leakage_commissioning import derive
from tools.study_predictive_current_validation import METHODS, CANDIDATE


METRICS = ("tracking_mae_rad_s", "late_speed_mae_trace_rad_s", "peak_current_a", "copper_energy_j",
           "steady_torque_std_nm", "actual_flux_peak_wb", "prediction_residual_rms_a", "prediction_residual_max_a")
REFERENCES = tuple(m for m in METHODS if m != CANDIDATE)


def bootstrap_ratio(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if a.shape != b.shape or a.ndim != 1 or len(a) < 2 or not np.all(np.isfinite(a+b)) or np.any(b <= 0):
        raise ValueError("finite positive-reference paired seed vectors required")
    indices = np.random.default_rng(121602).integers(0, len(a), size=(20000, len(a)))
    ratios = a[indices].mean(axis=1)/b[indices].mean(axis=1)
    return dict(ratio=float(a.mean()/b.mean()), interval_975=np.quantile(ratios, [.0125, .9875]).tolist(),
        candidate_mean=float(a.mean()), reference_mean=float(b.mean()), paired_seed_ratios=(a/b).tolist())


def analyze(result, nominal):
    seeds, cases, raw = (result[k] for k in ("seeds", "cases", "rows"))
    if (result["stage"] != "prospective eight-seed predicted-current validation"
            or result["frozen_candidate"] != CANDIDATE or result["methods"] != list(METHODS)
            or seeds != list(range(107202, 107210)) or result["confirmation_holdout_opened"]
            or len(set(cases)) != len(cases) or not cases):
        raise ValueError("frozen prospective candidate/seed contract changed")
    keys = {(r["seed"], r["scenario"], r["method"]) for r in raw}
    if len(keys) != len(raw) or keys != {(s, c, m) for s in seeds for c in cases for m in METHODS}:
        raise ValueError("complete unique common-seed grid required")
    if result["settings"] != dict(dt_s=.0001, duration_s=2.5, torque_limit_nm=.6,
        current_reference_limit_a=1.25, prediction_limit_a=1.25, actual_current_envelope_a=OCTOBER_ALPHA_BETA_MARKER_A):
        raise ValueError("current/torque/timing budget changed")
    rows = derive(result, nominal)
    dt = result["settings"]["dt_s"]
    lookup = {(r["seed"], r["scenario"], r["method"]): r for r in rows}
    for s in seeds:
        for c in cases:
            baseline = lookup[(s, c, METHODS[0])]
            for m in METHODS:
                r = lookup[(s, c, m)]
                base, arm = m.rsplit("_", 1)
                p, f, _ = base.rsplit("_", 2)
                for key in ("actual_initial_parameters", "load_start_s", "load_level_nm", "duration_s"):
                    if r[key] != baseline[key]:
                        raise ValueError("physical seed pairing changed")
                if (r["projection_enabled"] != (arm == "on") or r["profile"] != p
                        or r["frequency_hz"] != int(f[1:]) or r["rs_process_density"] != 1e-5
                        or r["current_reference_limit_a"] != 1.25 or r["prediction_limit_a"] != 1.25
                        or r["actual_current_envelope_a"] != OCTOBER_ALPHA_BETA_MARKER_A or r["torque_limit_nm"] != .6
                        or r["base_method"] != "joint_coupled"
                        or r["actual_current_envelope_violated"] != (r["peak_current_a"] > OCTOBER_ALPHA_BETA_MARKER_A)
                        or bool(r["actual_envelope_breach_steps"]) != r["actual_current_envelope_violated"]
                        or r["prediction_residual_steps"] != r["completed_steps"]
                        or (r["filter_infeasible_events"] and r["failure"] is None)
                        or (p == "none" and r["probe_voltage_energy_v2s"] != 0.)):
                    raise ValueError("frozen cell metadata inconsistent")
                if complete(r, dt) and (not np.isclose(r["flux_reference_norm_budget_wb2s"],
                    .000153125 if int(f[1:]) else 0., rtol=1e-9, atol=1e-12)
                    or abs(r["flux_reference_deviation_integral_wbs"]) > 1e-10
                    or r["max_flux_reference_deviation_wb"] > .0175+1e-12):
                    raise ValueError("mean/RMS flux budget changed")
    comparisons, aggregates = [], []
    for case in cases:
        for reference in REFERENCES:
            a, b = ([lookup[(s, case, m)] for s in seeds] for m in (CANDIDATE, reference))
            valid = all(complete(r, dt) for r in a+b)
            metrics = {k: bootstrap_ratio([r[k] for r in a], [r[k] for r in b]) if valid and
                all(r[k] is not None and np.isfinite(r[k]) and r[k] > 0 for r in a+b) else None for k in METRICS}
            costs = valid and all(metrics[k] is not None and metrics[k]["ratio"] <= bound
                for k, bound in (("late_speed_mae_trace_rad_s", 1.05), ("peak_current_a", 1.05),
                ("copper_energy_j", 1.01), ("steady_torque_std_nm", 1.1), ("actual_flux_peak_wb", 1.05)))
            costs = bool(costs and all(not r["actual_current_envelope_violated"] and not r["current_limit_violated"]
                and r["probe_clipped_steps"] == 0 and r["filter_infeasible_events"] == 0 for r in a))
            comparisons.append(dict(case=case, candidate=CANDIDATE, reference=reference, valid=valid,
                metrics=metrics, costs_pass=costs, point_control_screen_pass=bool(costs and metrics["tracking_mae_rad_s"] is not None
                    and metrics["tracking_mae_rad_s"]["ratio"] <= .8)))
        for method in METHODS:
            group = [lookup[(s, case, method)] for s in seeds]
            valid = all(complete(r, dt) for r in group)
            aggregate = dict(scenario=case, method=method, complete=valid, failures=sum(r["failure"] is not None for r in group),
                infeasible_events=sum(r["filter_infeasible_events"] for r in group),
                envelope_breach_trials=sum(r["actual_current_envelope_violated"] for r in group),
                envelope_breach_steps=sum(r["actual_envelope_breach_steps"] for r in group))
            for k in (*METRICS, "filter_limited_steps", "solver_unsuccessful_steps", "filter_runtime_s"):
                aggregate[k] = float(np.mean([r[k] for r in group])) if valid and all(r[k] is not None and np.isfinite(r[k]) for r in group) else None
            aggregates.append(aggregate)
    primary = [r for r in comparisons if r["case"] in ("parameter_drift", "composite")
        and r["reference"] in ("none_f0_q00001_on", "ramp_100ms_f0_q00001_on")]
    nominal = [r for r in comparisons if r["case"] == "nominal"
        and r["reference"] in ("none_f0_q00001_on", "ramp_100ms_f0_q00001_on")]
    nominal_ok = len(nominal) == 2 and all(r["metrics"]["tracking_mae_rad_s"] is not None
        and r["metrics"]["tracking_mae_rad_s"]["ratio"] <= 1.1 for r in nominal)
    point_pass = nominal_ok and len(primary) == 4 and all(r["point_control_screen_pass"] for r in primary)
    interval_pass = point_pass and all(r["metrics"]["tracking_mae_rad_s"]["interval_975"][1] <= .8 for r in primary)
    return dict(comparisons=comparisons, aggregates=aggregates, primary_point_screen_pass=bool(point_pass),
        exploratory_interval_screen_pass=bool(interval_pass), seed_clusters=len(seeds),
        statistically_confirmed=False, holdout_opened=False, frozen_candidate=CANDIDATE,
        verdict="PROSPECTIVE EXPLORATORY CHECK, NOT FINAL CONFIRMATION",
        contract="one shared candidate; all strong excited references retained; no future tuning on these seeds")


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
    lines = ["# Frozen candidate: prospective eight-seed validation", "", analysis["verdict"],
        f"Primary point screen:{analysis['primary_point_screen_pass']}; exploratory97.5%interval screen:{analysis['exploratory_interval_screen_pass']}.", "",
        "| Case | Fixed reference | DenseMAE change % | Ratio97.5% interval | Peak change % | Costs pass |",
        "|---|---|---:|---|---:|---|"]
    for r in analysis["comparisons"]:
        m, peak = (r["metrics"][k] for k in ("tracking_mae_rad_s", "peak_current_a"))
        values = ["invalid"]*3 if m is None or peak is None else [f"{100*(m['ratio']-1):.2f}",
            f"{m['interval_975'][0]:.3f}--{m['interval_975'][1]:.3f}", f"{100*(peak['ratio']-1):.2f}"]
        lines.append(f"| {r['case']} | {r['reference']} | "+" | ".join(values)+f" | {r['costs_pass']} |")
    lines += ["", "Eight independent seed pairs; correlated time samples are not replicates. All failures/breaches retained.",
        "This is an exploratory prospective check, not final confirmation/novelty or an actual-current guarantee."]
    (args.directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(json.dumps({k: analysis[k] for k in ("primary_point_screen_pass", "exploratory_interval_screen_pass", "provenance")}))


if __name__ == "__main__":
    main()
