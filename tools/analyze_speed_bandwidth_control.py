"""Analyze a jointly tuned comparison without changing historical evidence."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.analyze_current_only_speed_loop import METRICS, compare
from tools.study_speed_bandwidth_control import FIXED, GATES


def analyze(directory):
    path = directory / "results.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["stage"] != "test":
        raise ValueError("confirmation cohort required")
    rows = [dict(row, method="fixed" if row["method"] in FIXED else row["method"])
            for row in data["rows"]]
    if any(r["failure"] or r["completed_steps"] != 25000 for r in rows):
        raise ValueError("incomplete trials must be investigated")
    methods = ("fixed", *GATES)
    summary = {method: {metric: float(np.mean([r[metric] for r in rows if r["method"] == method]))
                        for metric in METRICS} for method in methods}
    comparisons = [compare(rows, method, "fixed") for method in GATES]
    result = {"raw_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
              "trials": len(rows), "summary": summary, "comparisons": comparisons,
              "settings": {method: next(r["variant"] for r in rows if r["method"] == method) for method in methods}}
    (directory / "analysis.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    lines = ["# Jointly tuned speed-loop confirmation", "",
             f"{len(rows)} complete trials; 20 independent seed clusters, six scenarios, four trained settings.", "",
             "## Selected Settings", ""]
    lines += [f"- {method}: {setting}" for method, setting in result["settings"].items()]
    lines += ["", "## Aggregate Means", "",
              "| Method | Speed MAE rad/s | Estimation MAE rad/s | Mean trial peak A | Steady torque SD Nm | Steady current SD A |",
              "|---|---:|---:|---:|---:|---:|"]
    for method in methods:
        lines.append("| " + " | ".join([method, *[f"{summary[method][metric]:.6f}" for metric in METRICS]]) + " |")
    lines += ["", "## Paired Ratios To Trained Fixed Baseline", "",
              "CI95 is pointwise. CI99 is a conservative five-metric screen per comparison (bootstrap approximation), not correction over all three candidates or scenario subgroups.", ""]
    for comparison in comparisons:
        lines += [f"### {comparison['candidate']}", ""]
        for metric, values in comparison["metrics"].items():
            lo, hi = values["ratio_ci95"]
            l99, h99 = values["ratio_ci99"]
            lines.append(f"- {metric}: {values['ratio']:.4f}; CI95 [{lo:.4f}, {hi:.4f}]; CI99 [{l99:.4f}, {h99:.4f}].")
        lines.append("")
    lines += ["## Limits", "",
              "Averaged linear induction-machine simulation, not hardware or switching proof. Circuit/mechanical values are an AIR56B2 simulation prior. Current means alpha-beta magnitude, not line RMS. Finite-window steady deviations are not PWM THD.",
              "Hyperparameters are selected on seeds 75200--75203 only. Confirmation seeds 76200--76219 are not used for tuning. The search is a finite declared grid, not global optimization."]
    (directory / "results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
                         "font.size": 11, "svg.fonttype": "none"})
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.7), constrained_layout=True)
    labels = ("Fixed", "Coherence", "Energy", "Energy cap")
    for ax, metric, title in zip(axes, (METRICS[0], METRICS[2], METRICS[3]),
                                ("Speed MAE (rad/s)", "Peak current (A)", "Steady torque SD (Nm)")):
        seeds = sorted({r["seed"] for r in rows})
        samples = np.random.default_rng(94400).integers(0, len(seeds), (10000, len(seeds)))
        for i, method in enumerate(methods):
            values = np.array([np.mean([r[metric] for r in rows if r["method"] == method and r["seed"] == seed]) for seed in seeds])
            lo, hi = np.quantile(values[samples].mean(axis=1), [.025, .975])
            ax.errorbar(i, values.mean(), yerr=[[values.mean()-lo], [hi-values.mean()]], color="black", fmt="o", capsize=4)
        ax.set_xticks(range(4), labels, rotation=25)
        ax.set_title(title)
        ax.grid(alpha=.2)
    fig.savefig(directory / "confirmation.png", dpi=220)
    fig.savefig(directory / "confirmation.svg")
    plt.close(fig)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    analyze(parser.parse_args().directory)
