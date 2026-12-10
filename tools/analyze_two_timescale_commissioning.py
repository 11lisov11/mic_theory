"""Actual-control screening and strong common-grid fixed references, not oracle policy."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from tools.analyze_leakage_commissioning import derive
from tools.analyze_control_relevant_probe import complete
from tools.study_two_timescale_commissioning import METHODS, FREQUENCIES, DENSITIES, FAST


METRICS = ("tracking_mae_rad_s", "late_speed_mae_trace_rad_s", "peak_current_a", "copper_energy_j",
           "steady_torque_std_nm", "steady_current_std_a", "actual_flux_peak_wb", "final_leakage_relative_error",
           "final_rs_relative_error", "final_rr_relative_error", "final_lm_relative_error", "runtime_s")


def compare(lookup, seeds, case, candidate, reference, dt):
    a, b = ([lookup[(s, case, m)] for s in seeds] for m in (candidate, reference))
    valid = all(complete(r, dt) for r in a+b)
    metrics = {}
    for key in METRICS:
        av, bv = [r[key] for r in a], [r[key] for r in b]
        usable = valid and all(v is not None and np.isfinite(v) for v in av+bv)
        metrics[key] = (dict(candidate_mean=float(np.mean(av)), reference_mean=float(np.mean(bv)),
            ratio=float(np.mean(av)/max(float(np.mean(bv)), 1e-12)),
            paired_seed_ratios=(np.array(av)/np.maximum(bv, 1e-12)).tolist()) if usable else None)
    return dict(case=case, candidate=candidate, reference=reference, valid=valid, metrics=metrics)


def analyze(result, nominal):
    seeds, cases, raw = (result[k] for k in ("seeds", "cases", "rows"))
    if (result["methods"] != list(METHODS) or not seeds or not cases or len(set(seeds)) != len(seeds)
            or len(set(cases)) != len(cases) or result["stage"] != "exploratory two-timescale commissioning"
            or result["confirmation_holdout_opened"] or result["settings"]["rs_densities"] != DENSITIES
            or result["settings"]["frequencies_hz"] != list(FREQUENCIES)):
        raise ValueError("frozen two-timescale factorial contract changed")
    keys = {(r["seed"], r["scenario"], r["method"]) for r in raw}
    if len(keys) != len(raw) or keys != {(s, c, m) for s in seeds for c in cases for m in METHODS}:
        raise ValueError("incomplete/duplicate common-seed factorial")
    rows = derive(result, nominal)
    dt = result["settings"]["dt_s"]
    for row in rows:
        actual = row["actual_initial_parameters"]
        if complete(row, dt):
            for k in ("rs", "rr", "lm"):
                true = actual[k]*(1.3 if k == "rs" and row["scenario"] != "nominal" else 1.)
                row["final_"+k+"_relative_error"] = abs(row["estimated_motor"][k]/true-1.)
        else:
            for k in ("rs", "rr", "lm"):
                row["final_"+k+"_relative_error"] = None
    lookup = {(r["seed"], r["scenario"], r["method"]): r for r in rows}
    for s in seeds:
        for c in cases:
            ref = lookup[(s, c, "none_f0_q00001")]
            for m in METHODS:
                row = lookup[(s, c, m)]
                for key in ("actual_initial_parameters", "load_start_s", "load_level_nm", "duration_s"):
                    if row[key] != ref[key]:
                        raise ValueError("physical exogenous pairing changed")
                p, f, q = m.rsplit("_", 2)
                frequency = int(f[1:])
                if (row["profile"] != p or row["frequency_hz"] != frequency or row["rs_process_density"] != DENSITIES[q]
                        or row["torque_limit_nm"] != .6 or row["base_method"] != "joint_coupled"):
                    raise ValueError("fast/slow/density configuration changed")
                if p == "none" and row["probe_voltage_energy_v2s"] != 0.:
                    raise ValueError("no-fast reference received a voltage probe")
                if complete(row, dt):
                    expected = .000153125 if frequency else 0.
                    if (not np.isclose(row["flux_reference_norm_budget_wb2s"], expected, rtol=1e-9, atol=1e-12)
                            or abs(row["flux_reference_deviation_integral_wbs"]) > 1e-10
                            or row["max_flux_reference_deviation_wb"] > .0175+1e-12):
                        raise ValueError("declared slow-reference mean/RMS/amplitude budget changed")
    aggregates = []
    for c in cases:
        for m in METHODS:
            group = [lookup[(s, c, m)] for s in seeds]
            valid = all(complete(r, dt) for r in group)
            a = dict(scenario=c, method=m, complete=valid, failures=sum(r["failure"] is not None for r in group),
                current_breaches=sum(r["current_limit_violated"] for r in group),
                recovery_censored=sum(r["recovery_s"] is None for r in group),
                identification_censored=sum(r["leakage_identification_s"] is None for r in group),
                clipped_steps=sum(r["probe_clipped_steps"] for r in group))
            for metric in (*METRICS, "probe_voltage_energy_v2s", "flux_reference_norm_budget_wb2s"):
                values = [r[metric] for r in group]
                a[metric] = float(np.mean(values)) if valid and all(v is not None and np.isfinite(v) for v in values) else None
            aggregates.append(a)
    within_grid = [compare(lookup, seeds, c, f"{p}_f{f}_{q}", f"{p}_f0_{q}", dt)
                   for c in cases for p in FAST for f in FREQUENCIES if f for q in DENSITIES]
    fast_effect = [compare(lookup, seeds, c, f"ramp_100ms_f{f}_{q}", f"none_f{f}_{q}", dt)
                   for c in cases for f in FREQUENCIES for q in DENSITIES]
    selected, selected_comparisons = {}, []
    for c in cases:
        choices = {}
        for kind in ("no_slow", "slow"):
            eligible = []
            for m in METHODS:
                p, f, q = m.rsplit("_", 2)
                if (int(f[1:]) == 0) != (kind == "no_slow"):
                    continue
                group = [lookup[(s, c, m)] for s in seeds]
                comparison = compare(lookup, seeds, c, m, "none_f0_q00001", dt)
                metrics = comparison["metrics"]
                if (comparison["valid"] and metrics["tracking_mae_rad_s"] is not None and metrics["peak_current_a"] is not None
                        and metrics["peak_current_a"]["ratio"] <= 1.05 and not any(r["current_limit_violated"] for r in group)):
                    eligible.append((metrics["tracking_mae_rad_s"]["candidate_mean"], m))
            choices[kind] = min(eligible)[1] if eligible else None
        selected[c] = choices
        if all(choices.values()):
            comparison = compare(lookup, seeds, c, choices["slow"], choices["no_slow"], dt)
            group = [lookup[(s, c, choices["slow"])] for s in seeds]
            constraints = (("late_speed_mae_trace_rad_s", 1.05), ("peak_current_a", 1.05),
                           ("copper_energy_j", 1.01), ("steady_torque_std_nm", 1.1), ("actual_flux_peak_wb", 1.05))
            costs = comparison["valid"] and all(comparison["metrics"][k] is not None and comparison["metrics"][k]["ratio"] <= limit for k, limit in constraints)
            costs = costs and all(complete(r, dt) and not r["current_limit_violated"] and r["probe_clipped_steps"] == 0 for r in group)
            mae = comparison["metrics"]["tracking_mae_rad_s"]
            comparison["costs_pass"] = bool(costs)
            comparison["control_screen_pass"] = bool(costs and mae is not None and mae["ratio"] <= .8)
            selected_comparisons.append(comparison)
    degraded = [next((r for r in selected_comparisons if r["case"] == c), None) for c in ("parameter_drift", "composite")]
    nominal_comparison = next((r for r in selected_comparisons if r["case"] == "nominal"), None)
    nominal_pass = nominal_comparison is not None and nominal_comparison["metrics"]["tracking_mae_rad_s"] is not None and nominal_comparison["metrics"]["tracking_mae_rad_s"]["ratio"] <= 1.1
    practical = nominal_pass and all(r is not None and r["control_screen_pass"] for r in degraded)
    return dict(aggregates=aggregates, within_common_fast_and_q=within_grid, fast_effect=fast_effect,
        training_selection=selected, selected_slow_vs_strong_no_slow=selected_comparisons,
        practical_screen_pass=bool(practical), seed_clusters=len(seeds), statistically_confirmed=False, holdout_opened=False,
        verdict="TRAINING REQUIRED" if practical else "MIXED / NO PRESPECIFIED CONTROL PASS",
        contract="per-case best FIXED training cells; no adaptive scheduling/novelty or confirmation claim")


def plot(analysis, directory):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11})
    cases = list(analysis["training_selection"])
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    fig.subplots_adjust(left=.075, right=.985, bottom=.2, top=.78, wspace=.28)
    for ax, metric, title in zip(axes, ("tracking_mae_rad_s", "peak_current_a"), ("Dense speed MAE (rad/s)", "Mean trial peak current (A)")):
        for j, kind in enumerate(("no_slow", "slow")):
            values = []
            for c in cases:
                m = analysis["training_selection"][c][kind]
                values.append(next((r[metric] for r in analysis["aggregates"] if r["scenario"] == c and r["method"] == m), None))
            ax.bar(np.arange(len(cases))+(j-.5)*.3, [np.nan if v is None else v for v in values], width=.28,
                   color="white" if j == 0 else ".4", hatch="//" if j == 0 else "", edgecolor="black",
                   label="Best no-slow training cell" if j == 0 else "Best slow training cell")
        ax.set_xticks(range(len(cases)), [c.replace("_", "\n") for c in cases])
        ax.set_ylabel(title)
        ax.grid(axis="y", alpha=.2)
        ax.set_axisbelow(True)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(.5, .91), ncol=2, frameon=False)
    fig.suptitle("Two-timescale commissioning: strong fixed training references", y=.98)
    fig.savefig(directory/"pilot.png", dpi=180)
    fig.savefig(directory/"pilot.svg")
    plt.close(fig)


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
    dependency = Path(__file__).with_name("analyze_leakage_commissioning.py")
    analysis["provenance"] = dict(raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source_match=True, bundle_match=True,
        analyzer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), derive_sha256=hashlib.sha256(dependency.read_bytes()).hexdigest())
    (args.directory/"analysis.json").write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding="utf-8")
    with (args.directory/"aggregate.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(analysis["aggregates"][0]))
        writer.writeheader()
        writer.writerows(analysis["aggregates"])
    lines = ["# Two-timescale commissioning factorial", "", analysis["verdict"], "",
        f"{len(result['rows'])} trajectories, {analysis['seed_clusters']} paired seeds: TRAINING, not confirmed.",
        "Equal 5% reference amplitude/RMS/mean for nonzero frequencies; this is not equality of actual electrical energy.", "",
        "| Case | Selected slow / strong no-slow | Dense MAE change % | Peak change % | Copper change % | Torque SD change % | Flux peak change % |",
        "|---|---|---:|---:|---:|---:|---:|"]
    for r in analysis["selected_slow_vs_strong_no_slow"]:
        values = [r["metrics"][k] for k in ("tracking_mae_rad_s", "peak_current_a", "copper_energy_j", "steady_torque_std_nm", "actual_flux_peak_wb")]
        rendered = ["invalid" if v is None else f"{100*(v['ratio']-1):.2f}" for v in values]
        lines.append(f"| {r['case']} | {r['candidate']} / {r['reference']} | "+" | ".join(rendered)+" |")
    lines += ["", "All fast/slow/Q cells, common-grid contrasts, final parameter errors, late sampled MAE, budgets and censoring are retained in JSON/CSV.",
        "Per-case training winners do NOT form an operational adaptive policy. No holdout or novelty claim.",
        "No true angle/speed/physical flux enters the controller; actual flux is measured only in the evaluation closure.",
        "Local four-target information is a separate audit, not a control-gain or posterior-calibration theorem."]
    (args.directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    plot(analysis, args.directory)
    print(json.dumps(dict(selection=analysis["training_selection"], practical_screen_pass=analysis["practical_screen_pass"], provenance=analysis["provenance"])))


if __name__ == "__main__":
    main()
