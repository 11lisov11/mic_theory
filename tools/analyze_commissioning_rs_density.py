"""Strong common-grid observer calibration references before any probe claim."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from tools.analyze_leakage_commissioning import derive, compare, cost_pass, METRICS
from tools.analyze_control_relevant_probe import complete
from tools.study_commissioning_rs_density import METHODS, DENSITIES, PROFILES


def analyze(result, nominal):
    seeds, cases, raw = (result[k] for k in ("seeds", "cases", "rows"))
    if (result["methods"] != list(METHODS) or not seeds or not cases or len(set(seeds)) != len(seeds)
            or len(set(cases)) != len(cases) or result["stage"] != "exploratory commissioning/Rs-density factorial"
            or result["confirmation_holdout_opened"] or result["settings"]["rs_densities"] != DENSITIES):
        raise ValueError("frozen exploratory density grid changed")
    keys = {(r["seed"], r["scenario"], r["method"]) for r in raw}
    if len(keys) != len(raw) or keys != {(s, c, m) for s in seeds for c in cases for m in METHODS}:
        raise ValueError("incomplete/duplicate density/profile grid")
    rows = derive(result, nominal)
    lookup = {(r["seed"], r["scenario"], r["method"]): r for r in rows}
    dt = result["settings"]["dt_s"]
    for s in seeds:
        for c in cases:
            ref = lookup[(s, c, "none_q00001")]
            for m in METHODS:
                row = lookup[(s, c, m)]
                for key in ("actual_initial_parameters", "load_start_s", "load_level_nm", "duration_s"):
                    if row[key] != ref[key]:
                        raise ValueError("exogenous physical pairing changed")
                p, q = m.rsplit("_", 1)
                if (row["profile"] != p or row["rs_process_density"] != DENSITIES[q]
                        or row["torque_limit_nm"] != .6 or row["base_method"] != "joint_coupled"):
                    raise ValueError("common observer/torque/density configuration changed")
                if p == "none" and row["probe_voltage_energy_v2s"] != 0.:
                    raise ValueError("unprobed reference received additional excitation")
    aggregates = []
    for c in cases:
        for m in METHODS:
            group = [lookup[(s, c, m)] for s in seeds]
            valid = all(complete(r, dt) for r in group)
            a = dict(scenario=c, method=m, complete=valid,
                failures=sum(r["failure"] is not None for r in group),
                current_breaches=sum(r["current_limit_violated"] for r in group),
                recovery_censored=sum(r["recovery_s"] is None for r in group),
                identification_censored=sum(r["leakage_identification_s"] is None for r in group))
            for metric in METRICS:
                values = [r[metric] for r in group]
                a[metric] = float(np.mean(values)) if valid and all(v is not None and np.isfinite(v) for v in values) else None
            a["final_rs_relative_error"] = (float(np.mean([abs(r["estimated_motor"]["rs"]/
                (r["actual_initial_parameters"]["rs"]*(1. if c == "nominal" else 1.3))-1.) for r in group])) if valid else None)
            aggregates.append(a)
    within_grid = [compare(lookup, seeds, c, "ramp_100ms_"+q, "none_"+q, dt) for c in cases for q in DENSITIES]
    calibration = [compare(lookup, seeds, c, "none_"+q, "none_q00001", dt) for c in cases for q in DENSITIES if q != "q00001"]
    selected, selected_comparisons = {}, []
    for c in cases:
        choice = {}
        for p in PROFILES:
            eligible = []
            for q in DENSITIES:
                m = p+"_"+q
                group = [lookup[(s, c, m)] for s in seeds]
                comparison = compare(lookup, seeds, c, m, "none_q00001", dt)
                metrics = comparison["metrics"]
                if (comparison["valid"] and metrics["tracking_mae_rad_s"] is not None and metrics["peak_current_a"] is not None
                        and metrics["peak_current_a"]["ratio"] <= 1.05 and not any(r["current_limit_violated"] for r in group)):
                    eligible.append((metrics["tracking_mae_rad_s"]["candidate_mean"], m))
            choice[p] = min(eligible)[1] if eligible else None
        selected[c] = choice
        if all(choice.values()):
            comparison = compare(lookup, seeds, c, choice["ramp_100ms"], choice["none"], dt)
            group = [lookup[(s, c, choice["ramp_100ms"])] for s in seeds]
            costs = cost_pass(comparison, group, dt)
            metrics = comparison["metrics"]
            error = metrics["final_leakage_relative_error"]
            comparison["identification_cost_pass"] = bool(costs and error is not None and error["candidate_mean"] <= .02 and error["ratio"] <= .2)
            comparison["control_gain_pass"] = bool(costs and metrics["tracking_mae_rad_s"] is not None and metrics["tracking_mae_rad_s"]["ratio"] <= .8)
            comparison["costs_pass"] = bool(costs)
            selected_comparisons.append(comparison)
    return dict(aggregates=aggregates, within_common_density=within_grid, unprobed_calibration=calibration,
        training_selection=selected, selected_burst_vs_strong_unprobed=selected_comparisons,
        seed_clusters=len(seeds), statistically_confirmed=False, holdout_opened=False,
        verdict="TRAINING FACTORIAL; NO CONFIRMATION OR NEW-LAW CLAIM",
        contract="same tuning-grid access, same exogenous seeds; per-case selections are not an online scheduling policy")


def plot(analysis, directory):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11})
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.9))
    fig.subplots_adjust(left=.075, right=.985, bottom=.18, top=.75, wspace=.27)
    for ax, cases in zip(axes, [("nominal", "slow_composite"), ("parameter_drift", "composite")]):
        for j, c in enumerate(cases):
            for p, style in (("none", "-"), ("ramp_100ms", "--")):
                values = [next(r["tracking_mae_rad_s"] for r in analysis["aggregates"] if r["scenario"] == c and r["method"] == p+"_"+q) for q in DENSITIES]
                ax.plot(list(DENSITIES.values()), [np.nan if v is None else v for v in values],
                    linestyle=style, color="black" if j == 0 else ".5", linewidth=1.6,
                    label=c.replace("_", " ")+" / "+("no probe" if p == "none" else "100ms burst"))
        ax.set_xscale("log")
        ax.set_xlabel("Log-Rs process variance rate (1/s)")
        ax.set_ylabel("Dense speed MAE (rad/s)")
        ax.grid(alpha=.2)
    handles = []
    labels = []
    for ax in axes:
        h, l = ax.get_legend_handles_labels()
        handles.extend(h)
        labels.extend(l)
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(.5, .925), ncol=4, frameon=False, fontsize=9)
    fig.suptitle("Common Rs-density grid: strong adaptive references and commissioning", y=.98)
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
    analysis["provenance"] = dict(raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source_match=True,
        bundle_match=True, analyzer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        analysis_dependencies_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (Path(__file__).with_name("analyze_leakage_commissioning.py"),
                      Path(__file__).with_name("analyze_control_relevant_probe.py"))})
    (args.directory/"analysis.json").write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding="utf-8")
    with (args.directory/"aggregate.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(analysis["aggregates"][0]))
        writer.writeheader()
        writer.writerows(analysis["aggregates"])
    lines = ["# Equal Rs-density tuning grid and commissioning", "", analysis["verdict"], "",
        f"{len(result['rows'])} trajectories, {analysis['seed_clusters']} paired seeds; retrospective TRAINING selection.",
        "Observer calibration alone is not an input-policy innovation.", "",
        "| Case | Selected burst / strong unprobed | Dense MAE change % | Late sampled MAE change % | Leakage error % | Peak change % |",
        "|---|---|---:|---:|---:|---:|"]
    for r in analysis["selected_burst_vs_strong_unprobed"]:
        metrics = r["metrics"]
        values = [metrics[k] for k in ("tracking_mae_rad_s", "late_speed_mae_trace_rad_s", "final_leakage_relative_error", "peak_current_a")]
        rendered = ["invalid" if v is None else f"{100*v['candidate_mean']:.3f}" if j == 2 else f"{100*(v['ratio']-1):.2f}" for j, v in enumerate(values)]
        lines.append(f"| {r['case']} | {r['candidate']} / {r['reference']} | "+" | ".join(rendered)+" |")
    lines += ["", "All64cells and within-density/no-probe calibration comparisons are retained in JSON/CSV.",
        "Per-case best-density selection is training only, not a deployable adaptive law.",
        "No untouched confirmation seeds opened, novelty, absolute shaft-angle or hardware claim."]
    (args.directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    plot(analysis, args.directory)
    print(json.dumps(dict(selection=analysis["training_selection"], provenance=analysis["provenance"])))


if __name__ == "__main__":
    main()
