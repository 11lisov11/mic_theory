"""Build complete tables and monochrome scientific figures from frozen trials."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.analyze_current_only_speed_loop import METRICS, compare


LABELS = {
    "full_covariance_ekf": "PI",
    "full_covariance_load_ff": "F0",
    "fixed_load_q_0001": "F1",
    "fixed_load_q_001": "F2",
    "fixed_load_q_01": "F3",
    "coherence_load_gate": "C",
    "energy_load_gate": "E",
    "energy_bounded_gate": "Ecap",
}


def build(directory):
    path = directory / "results.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data["rows"]
    if any(row["failure"] or row["completed_steps"] != round(row["duration_s"]/data["dt_s"])
           for row in rows):
        raise ValueError("incomplete study: do not build a success report")
    methods = list(dict.fromkeys(row["method"] for row in rows))
    seeds = sorted({row["seed"] for row in rows})
    scenarios = sorted({row["scenario"] for row in rows})
    summary = []
    for scenario in ["all", *scenarios]:
        for method in methods:
            selected = [row for row in rows if row["method"] == method
                        and (scenario == "all" or row["scenario"] == scenario)]
            summary.append({"scenario": scenario, "method": method,
                            **{metric: float(np.mean([row[metric] for row in selected]))
                               for metric in METRICS},
                            "gate_active_fraction": float(np.mean([row["gate_active_fraction"] for row in selected]))})
    comparisons = [compare(rows, candidate, baseline)
                   for candidate in ("coherence_load_gate", "energy_load_gate", "energy_bounded_gate")
                   for baseline in ("full_covariance_load_ff", "fixed_load_q_001", "fixed_load_q_01")]
    comparisons.append(compare(rows, "full_covariance_load_ff", "full_covariance_ekf"))
    artifact = {"result_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "trials": len(rows), "seed_clusters": len(seeds), "scenarios": scenarios,
                "summary": summary, "comparisons": comparisons,
                "inference": "paired pointwise 95% bootstrap CI over seed clusters, not simultaneous superiority"}
    (directory / "analysis.json").write_text(json.dumps(artifact, indent=2, allow_nan=False), encoding="utf-8")
    with (directory / "summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    lines = ["# Frozen current-only AIR56B2 speed-loop results", "",
             f"{len(rows)} trials; {len(seeds)} seed clusters; {len(scenarios)} scenarios; no failed trials.", "",
             "## Aggregate Means", "",
             "| Method | Speed MAE (rad/s) | Estimation MAE (rad/s) | Peak current (A) | Steady torque SD (Nm) | Steady current SD (A) |",
             "|---|---:|---:|---:|---:|---:|"]
    for row in summary:
        if row["scenario"] == "all":
            values = [f"{row[metric]:.6f}" for metric in METRICS]
            lines.append("| " + " | ".join([row["method"], *values]) + " |")
    lines += ["", "## Paired Comparisons", "",
              "Ratios below one favor the candidate. CI is pointwise, not multiplicity-adjusted.", ""]
    for comparison in comparisons:
        lines += [f"### {comparison['candidate']} / {comparison['baseline']}", ""]
        for metric, value in comparison["metrics"].items():
            lo, hi = value["ratio_ci95"]
            lines.append(f"- {metric}: ratio {value['ratio']:.4f}, CI95 [{lo:.4f}, {hi:.4f}].")
        lines.append("")
    lines += ["## Scope", "",
              "Averaged-voltage linear plant; uncertain simulation-prior parameters, not identified hardware.",
              "Absolute mechanical angle, PWM deadtime, switching losses, saturation, field weakening, ADC delay, fault safety and MCU runtime are not certified.",
              "Current is alpha-beta vector magnitude, not line RMS. Steady deviations are finite-window SD, not switching ripple or THD."]
    (directory / "results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
                         "font.size": 11, "axes.grid": True, "grid.alpha": .2,
                         "svg.fonttype": "none"})
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), constrained_layout=True)
    plotted = ("tracking_mae_rad_s", "peak_current_a", "steady_torque_std_nm", "steady_current_std_a")
    titles = ("Speed tracking MAE (rad/s)", "Peak current magnitude (A)",
              "Steady torque standard deviation (Nm)", "Steady current standard deviation (A)")
    samples = np.random.default_rng(94101).integers(0, len(seeds), (10000, len(seeds)))
    for ax, metric, title in zip(axes.flat, plotted, titles):
        for index, method in enumerate(methods):
            values = np.array([np.mean([r[metric] for r in rows if r["method"] == method and r["seed"] == seed])
                               for seed in seeds])
            low, high = np.quantile(values[samples].mean(axis=1), [.025, .975])
            ax.errorbar(index, values.mean(), yerr=[[values.mean()-low], [high-values.mean()]],
                        fmt="o", color="black", capsize=4, markersize=4)
        ax.set_xticks(range(len(methods)), [LABELS[m] for m in methods])
        ax.set_title(title)
        ax.set_xlim(-.6, len(methods)-.4)
    fig.savefig(directory / "aggregate.png", dpi=220)
    fig.savefig(directory / "aggregate.svg")
    plt.close(fig)
    fig, axes = plt.subplots(3, 1, figsize=(9, 8), sharex=True, constrained_layout=True)
    styles = ["-", "--", "-.", ":"]
    for method, style in zip(("fixed_load_q_001", "fixed_load_q_01", "energy_bounded_gate", "coherence_load_gate"), styles):
        with (directory / f"anisotropic_noise_{method}.csv").open(encoding="utf-8") as handle:
            trace = list(csv.DictReader(handle))
        t = np.array([float(r["time_s"]) for r in trace])
        for ax, metric in zip(axes, ("speed_true", "current_a", "load_estimated")):
            ax.plot(t, [float(r[metric]) for r in trace], style, color="black", linewidth=1.3, label=LABELS[method])
    axes[0].plot(t, [float(r["speed_reference"]) for r in trace], color=".55", linewidth=1, label="Reference")
    axes[2].plot(t, [float(r["load_true"]) for r in trace], color=".55", linewidth=1, label="Applied load")
    for ax, label in zip(axes, ("Speed (rad/s)", "Current magnitude (A)", "Load torque (Nm)")):
        ax.set_ylabel(label)
        ax.legend(loc="best", ncol=3, frameon=False)
    axes[-1].set_xlabel("Time (s)")
    fig.savefig(directory / "trace.png", dpi=220)
    fig.savefig(directory / "trace.svg")
    plt.close(fig)
    print(json.dumps({"trials": len(rows), "seed_clusters": len(seeds),
                      "aggregate": [r for r in summary if r["scenario"] == "all"]}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    build(parser.parse_args().directory)
