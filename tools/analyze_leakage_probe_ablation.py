"""Complete-grid, paired descriptive analysis of the leakage/probe factorial."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from tools.analyze_control_relevant_probe import METRICS, complete, comparison
from tools.study_leakage_probe_ablation import METHODS


def analyze(result):
    seeds, cases, rows = (result[k] for k in ("seeds", "cases", "rows"))
    if (result["methods"] != list(METHODS) or not seeds or not cases or
            len(set(seeds)) != len(seeds) or len(set(cases)) != len(cases) or
            result["stage"] != "exploratory leakage/probe factorial" or result["confirmation_holdout_opened"]):
        raise ValueError("frozen exploratory factorial contract changed")
    lookup = {(r["seed"], r["scenario"], r["method"]): r for r in rows}
    if len(lookup) != len(rows) or set(lookup) != {(s, c, m) for s in seeds for c in cases for m in METHODS}:
        raise ValueError("incomplete/duplicate common-seed factorial")
    dt = result["settings"]["dt_s"]
    for s in seeds:
        for c in cases:
            ref = lookup[(s, c, "joint9_none")]
            for m in METHODS:
                row = lookup[(s, c, m)]
                for key in ("actual_initial_parameters", "load_start_s", "load_level_nm", "duration_s"):
                    if row[key] != ref[key]:
                        raise ValueError("physical exogenous pairing changed")
                if row["torque_limit_nm"] != .6 or row["base_method"] != "joint_coupled":
                    raise ValueError("strong direct adaptive baseline changed")
                if m.endswith("none") and row["probe_voltage_energy_v2s"] != 0.:
                    raise ValueError("no-probe arm has extra excitation")
    aggregates, parameter_diagnostics = [], []
    for c in cases:
        for m in METHODS:
            group = [lookup[(s, c, m)] for s in seeds]
            healthy = all(complete(r, dt) for r in group)
            a = dict(scenario=c, method=m, complete=healthy,
                failures=sum(r["failure"] is not None for r in group),
                current_breaches=sum(r["current_limit_violated"] for r in group),
                recovery_censored=sum(r["recovery_s"] is None for r in group),
                clipped_steps=sum(r["probe_clipped_steps"] for r in group))
            for metric in METRICS:
                values = [r[metric] for r in group]
                a[metric] = float(np.mean(values)) if healthy and all(v is not None and np.isfinite(v) for v in values) else None
            aggregates.append(a)
            if healthy:
                errors = {k: [] for k in ("rs", "rr", "lm", "leakage")}
                for r in group:
                    # Actual parameters are read HERE in evaluation only.
                    actual = r["actual_initial_parameters"]
                    true = dict(rs=actual["rs"]*(1. if c == "nominal" else 1.3), rr=actual["rr"], lm=actual["lm"],
                                leakage=actual["ls"]-actual["lm"]**2/actual["lr"])
                    for k in errors:
                        errors[k].append(abs(r["estimated_motor"][k]/true[k]-1.))
                parameter_diagnostics.append(dict(scenario=c, method=m,
                    mean_absolute_relative_error={k: float(np.mean(v)) for k, v in errors.items()}))
    pairs = (("joint10_none", "joint9_none"), ("joint9_d_axis", "joint9_none"),
             ("joint10_d_axis", "joint10_none"), ("joint10_d_axis", "joint9_d_axis"))
    comparisons = [comparison(lookup, seeds, c, a, b, dt) for c in cases for a, b in pairs]
    required = []
    for c in ("parameter_drift", "composite"):
        compare = next((r for r in comparisons if r["case"] == c and r["candidate"] == "joint10_d_axis"
                        and r["reference"] == "joint10_none"), None)
        valid = compare is not None and compare["valid"] and all(compare["metrics"][k] is not None for k in METRICS[:4])
        passed = valid and compare["metrics"]["tracking_mae_rad_s"]["ratio"] <= .8
        if valid:
            for metric, limit in (("peak_current_a", 1.05), ("copper_energy_j", 1.01), ("steady_torque_std_nm", 1.1)):
                passed = passed and compare["metrics"][metric]["ratio"] <= limit
        required.append(dict(case=c, practical_screen_pass=bool(passed)))
    nominal = next((r for r in comparisons if r["case"] == "nominal" and r["candidate"] == "joint10_d_axis"
                    and r["reference"] == "joint10_none"), None)
    nominal_pass = nominal is not None and nominal["metrics"]["tracking_mae_rad_s"] is not None and nominal["metrics"]["tracking_mae_rad_s"]["ratio"] <= 1.1
    healthy = all(complete(r, dt) and not r["current_limit_violated"] for r in rows if r["method"] == "joint10_d_axis")
    passed = healthy and nominal_pass and all(r["practical_screen_pass"] for r in required)
    return dict(aggregates=aggregates, comparisons=comparisons, parameter_diagnostics=parameter_diagnostics,
        screens=required, nominal_pass=bool(nominal_pass), candidate_all_healthy=healthy,
        practical_screen_pass=bool(passed), statistically_confirmed=False, holdout_opened=False,
        seed_clusters=len(seeds), verdict="TRAINING REQUIRED" if passed else "MIXED / DIAGNOSTIC ONLY",
        contract="additional leakage freedom and fixed probe factorial; two-seed exploration is not novelty or confirmation")


def plot(analysis, directory):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11})
    cases = list(dict.fromkeys(r["scenario"] for r in analysis["aggregates"]))
    labels = ["Joint9 / no probe", "Joint10 / no probe", "Joint9 / d-axis probe", "Joint10 / d-axis probe"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    fig.subplots_adjust(left=.075, right=.985, bottom=.2, top=.76, wspace=.28)
    for ax, metric, title in zip(axes, ("tracking_mae_rad_s", "steady_torque_std_nm"), ("Speed MAE (rad/s)", "Steady torque SD (Nm)")):
        for j, m in enumerate(METHODS):
            values = [next(r[metric] for r in analysis["aggregates"] if r["scenario"] == c and r["method"] == m) for c in cases]
            ax.bar(np.arange(len(cases))+(j-1.5)*.2, [np.nan if v is None else v for v in values], width=.19,
                color=["white", ".75", ".4", ".1"][j], hatch=["//", "", "..", ""][j], edgecolor="black", label=labels[j])
        ax.set_xticks(range(len(cases)), [c.replace("_", "\n") for c in cases])
        ax.set_ylabel(title)
        ax.grid(axis="y", alpha=.2)
        ax.set_axisbelow(True)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(.5, .915), ncol=2, frameon=False)
    fig.suptitle("Leakage freedom and probing: independent-seed factorial pilot", y=.98)
    fig.savefig(directory/"pilot.png", dpi=180)
    fig.savefig(directory/"pilot.svg")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    path = args.directory/"results.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    analysis = analyze(result)
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in result["source_sha256"].items()):
        raise RuntimeError("frozen source hashes changed")
    from tools.study_parameter_adaptive_speed import DEFAULT_BUNDLE
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != result["bundle_sha256"]:
        raise RuntimeError("bundle changed")
    analysis["provenance"] = dict(raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source_match=True,
        bundle_match=True, analyzer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.directory/"analysis.json").write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding="utf-8")
    with (args.directory/"aggregate.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(analysis["aggregates"][0]))
        writer.writeheader()
        writer.writerows(analysis["aggregates"])
    lines = ["# Leakage/probe factorial pilot", "", analysis["verdict"], "",
        f"{len(result['rows'])} trajectories, {analysis['seed_clusters']} paired seeds, no statistical confirmation.", "",
        "| Case | Candidate / reference | MAE change % | Peak change % | Copper change % | Torque SD change % |",
        "|---|---|---:|---:|---:|---:|"]
    for r in analysis["comparisons"]:
        values = [r["metrics"][k] for k in METRICS[:4]]
        changes = ["invalid" if v is None else f"{100*(v['ratio']-1):.2f}" for v in values]
        lines.append(f"| {r['case']} | {r['candidate']} / {r['reference']} | "+" | ".join(changes)+" |")
    lines += ["", "Primary reference for probe usefulness: joint10_none, not the misspecified joint9 probe.",
        "All arms and costs, final parameter-error diagnostics, failures/current breaches and recovery censoring in JSON/CSV.",
        "Extra state is one common leakage scale; true leakage parameters NEVER enter the algorithm.",
        "This stress family fits that leakage representation; generalization to different leakage ratios/nonlinear motors untested.",
        "No holdout, absolute shaft-angle, switching-level, new-law or hardware claim."]
    (args.directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    plot(analysis, args.directory)
    print(json.dumps(dict(verdict=analysis["verdict"], screens=analysis["screens"], provenance=analysis["provenance"])))


if __name__ == "__main__":
    main()
