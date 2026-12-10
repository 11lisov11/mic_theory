"""Complete-grid descriptive pilot screening; never label a pilot confirmation."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np


METRICS = ("tracking_mae_rad_s", "peak_current_a", "copper_energy_j",
           "steady_torque_std_nm", "steady_current_std_a", "runtime_s")


def analyze(result):
    seeds, cases, methods, rows = (result[k] for k in ("seeds", "cases", "methods", "rows"))
    if any(not values or len(set(values)) != len(values) for values in (seeds, cases, methods)):
        raise ValueError("nonempty unique seeds/cases/methods required")
    if "direct" not in methods or result["stage"] != "exploratory pilot/training":
        raise ValueError("direct adaptive reference and exploratory contract required")
    lookup = {(r["seed"], r["scenario"], r["method"]): r for r in rows}
    expected = {(s, c, m) for s in seeds for c in cases for m in methods}
    if len(lookup) != len(rows) or set(lookup) != expected:
        raise ValueError("incomplete or duplicate common-seed grid")
    for s in seeds:
        for c in cases:
            reference = lookup[(s, c, "direct")]
            for m in methods:
                row = lookup[(s, c, m)]
                for key in ("actual_initial_parameters", "load_start_s", "load_level_nm", "duration_s"):
                    if row[key] != reference[key]:
                        raise ValueError("exogenous physical pairing changed")
                if row["torque_limit_nm"] != .6:
                    raise ValueError("common torque cap changed")
    aggregates, comparisons = [], []
    for c in cases:
        for m in methods:
            group = [lookup[(s, c, m)] for s in seeds]
            complete = all(r["failure"] is None and r["completed_steps"] ==
                           round(r["duration_s"]/result["settings"]["dt_s"]) for r in group)
            a = dict(scenario=c, method=m, trials=len(group), complete=complete,
                     failures=sum(r["failure"] is not None for r in group),
                     current_breaches=sum(r["current_limit_violated"] for r in group),
                     recovery_censored=sum(r["recovery_s"] is None for r in group))
            for key in METRICS:
                values = [r[key] for r in group]
                a[key] = float(np.mean(values)) if complete and all(v is not None and np.isfinite(v) for v in values) else None
            aggregates.append(a)
            if m == "direct":
                continue
            metrics = {}
            for key in METRICS:
                base = [lookup[(s, c, "direct")][key] for s in seeds]
                values = [r[key] for r in group]
                baseline_complete = all(lookup[(s, c, "direct")]["failure"] is None and
                    lookup[(s, c, "direct")]["completed_steps"] ==
                    round(lookup[(s, c, "direct")]["duration_s"]/result["settings"]["dt_s"])
                    for s in seeds)
                valid = complete and baseline_complete and all(v is not None and np.isfinite(v) for v in base+values)
                if valid:
                    ratios = np.array(values)/np.maximum(base, 1e-12)
                    metrics[key] = dict(candidate_mean=float(np.mean(values)), baseline_mean=float(np.mean(base)),
                        ratio=float(np.mean(values)/max(float(np.mean(base)), 1e-12)),
                        individual_seed_ratios=ratios.tolist())
                else:
                    metrics[key] = None
            comparisons.append(dict(scenario=c, candidate=m, baseline="direct", metrics=metrics))
    screen = []
    for method in (m for m in methods if m.startswith("projected_")):
        selected = {(r["scenario"], r["candidate"]): r for r in comparisons}
        required = ("nominal", "parameter_drift", "composite")
        eligible = all((c, method) in selected and selected[(c, method)]["metrics"]["tracking_mae_rad_s"] is not None
                       and selected[(c, method)]["metrics"]["peak_current_a"] is not None for c in required)
        all_healthy = all(r["failure"] is None and not r["current_limit_violated"] for r in rows if r["method"] == method)
        practical = eligible and all_healthy
        if eligible:
            practical = practical and all(selected[(c, method)]["metrics"]["tracking_mae_rad_s"]["ratio"] <= .8
                and selected[(c, method)]["metrics"]["peak_current_a"]["ratio"] <= 1.05
                for c in ("parameter_drift", "composite"))
            practical = practical and selected[("nominal", method)]["metrics"]["tracking_mae_rad_s"]["ratio"] <= 1.1
        screen.append(dict(method=method, eligible=eligible, practical_screen_pass=bool(practical),
                           statistically_confirmed=False))
    return dict(aggregates=aggregates, comparisons=comparisons, screens=screen,
        seed_clusters=len(seeds), inference="exploratory means and paired individual ratios; no significance claim",
        holdout_opened=False, verdict="TRAINING REQUIRED" if any(s["practical_screen_pass"] for s in screen)
        else "REJECTED BY PRESPECIFIED PILOT SCREEN")


def plot(analysis, directory):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11})
    cases = list(dict.fromkeys(r["scenario"] for r in analysis["aggregates"]))
    methods = list(dict.fromkeys(r["method"] for r in analysis["aggregates"]))
    labels = dict(direct="Direct adaptive", joint_only="Joint / nominal FOC", diagonal="Diagonal confidence",
                  projected_bias="Projected / unknown bias", projected_known="Projected / known bias")
    colors, hatches = ["white", ".8", ".6", ".35", ".15"], ["//", "", "..", "xx", ""]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    fig.subplots_adjust(left=.07, right=.985, bottom=.19, top=.73, wspace=.29)
    for ax, metric, title in zip(axes, METRICS[:2], ["Speed MAE (rad/s)", "Mean trial peak current (A)"]):
        for j, m in enumerate(methods):
            group = [next(r for r in analysis["aggregates"] if r["scenario"] == c and r["method"] == m) for c in cases]
            y = [np.nan if r[metric] is None else r[metric] for r in group]
            ax.bar(np.arange(len(cases))+(j-(len(methods)-1)/2)*.16, y, width=.15,
                   color=colors[j], hatch=hatches[j], edgecolor="black", label=labels[m])
        ax.set_xticks(range(len(cases)), [c.replace("_", "\n") for c in cases])
        ax.set_ylabel(title)
        ax.grid(axis="y", alpha=.2)
        ax.set_axisbelow(True)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(.5, .925),
               ncol=3, frameon=False)
    fig.suptitle("Information-projected coupling: exploratory common-seed pilot", y=.98)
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
    matches = all(Path(p).exists() and hashlib.sha256(Path(p).read_bytes()).hexdigest() == h
                  for p, h in result["source_sha256"].items())
    if not matches:
        raise RuntimeError("frozen experiment source hashes no longer match")
    analysis["provenance"] = dict(raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        source_match=matches, analyzer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.directory/"analysis.json").write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding="utf-8")
    with (args.directory/"aggregate.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(analysis["aggregates"][0]))
        writer.writeheader()
        writer.writerows(analysis["aggregates"])
    lines = ["# Causal information-projected coupling pilot", "", analysis["verdict"], "",
        f"{len(result['rows'])} trials, {analysis['seed_clusters']} paired seeds; exploratory ONLY.",
        "Direct joint-EKF parameter coupling is the primary reference, not a fixed-model straw man.", "",
        "| Case | Arm vs direct | MAE change % | Peak change % | Copper change % | Torque SD change % | Runtime ratio |",
        "|---|---|---:|---:|---:|---:|---:|"]
    for comparison in analysis["comparisons"]:
        changes = [comparison["metrics"][k] for k in (*METRICS[:4], "runtime_s")]
        values = ["invalid" if v is None else f"{100*(v['ratio']-1):.2f}" for v in changes[:4]]
        values.append("invalid" if changes[-1] is None else f"{changes[-1]['ratio']:.2f}")
        lines.append(f"| {comparison['scenario']} | {comparison['candidate']} | "+" | ".join(values)+" |")
    lines += ["", "Pilot screen: >=20% MAE reduction in BOTH drift/composite, peak<=+5%, no failures/current breaches,",
        "nominal MAE<=+10%. No confirmation seeds opened; two seeds cannot establish significance.", "",
        "Local information reduction is not control gain or calibrated global uncertainty.",
        "Averaged linear plant, fitted F2 prior, fixed leakage assumptions, no switching-level or hardware validation.",
        "JSON retains individual seed ratios, censoring, failures, information counts and causal-window diagnostics.",
        "Raw/source/analyzer SHA256 provenance is stored in analysis.json."]
    (args.directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    plot(analysis, args.directory)
    print(json.dumps(dict(verdict=analysis["verdict"], screens=analysis["screens"], provenance=analysis["provenance"])))


if __name__ == "__main__":
    main()
