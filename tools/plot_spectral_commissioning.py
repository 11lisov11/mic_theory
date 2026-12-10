"""Observed paired-seed ranges, never labelled confidence intervals."""

import argparse
import json
from pathlib import Path

import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    analysis = json.loads((args.directory/"analysis.json").read_text(encoding="utf-8"))
    raw = json.loads((args.directory/"results.json").read_text(encoding="utf-8"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11})
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.6))
    fig.subplots_adjust(left=.075, right=.98, bottom=.22, top=.71, wspace=.34)
    methods = [m for m in raw["methods"] if m.startswith("adaptive")]
    labels = {"adaptive_information": "Parameter information",
              "adaptive_command": "Candidate-dependent task risk",
              "adaptive_common_command": "Common 80 Hz task risk"}
    lookup = {(r["scenario"], r["seed"], r["method"]): r for r in raw["rows"]}
    for j, (method, marker) in enumerate(zip(methods, ("o", "s", "^"))):
        x = np.arange(len(raw["cases"]))+(j-(len(methods)-1)/2)*.2
        ratios, lower, upper, peaks, peak_lower, peak_upper = [], [], [], [], [], []
        for case in raw["cases"]:
            comparison = next(r for r in analysis["comparisons"] if r["case"] == case
                and r["candidate"] == method and r["reference"] == "fixed80")
            mean = comparison["metrics"]["tracking_mae_rad_s"]["ratio"]
            values = [lookup[(case, s, method)]["tracking_mae_rad_s"]/lookup[(case, s, "fixed80")]["tracking_mae_rad_s"]
                      for s in raw["seeds"]]
            ratios.append(mean)
            lower.append(max(0., mean-min(values)))
            upper.append(max(0., max(values)-mean))
            values = [lookup[(case, s, method)]["peak_current_a"] for s in raw["seeds"]]
            peaks.append(np.mean(values))
            peak_lower.append(np.mean(values)-min(values))
            peak_upper.append(max(values)-np.mean(values))
        for ax, y, lo, hi in ((axes[0], ratios, lower, upper), (axes[1], peaks, peak_lower, peak_upper)):
            ax.errorbar(x, y, yerr=[lo, hi], fmt=marker, color="black", mfc="white" if j != 1 else ".6",
                        capsize=3, label=labels[method])
    axes[0].axhline(1., color=".5", lw=1)
    axes[0].axhline(.8, color=".3", lw=1, ls="--")
    axes[0].set_ylabel("Speed MAE / fixed 80 Hz MAE\nRatio of means; paired seed min--max (not CI)")
    axes[1].axhline(1.35, color=".3", lw=1, ls="--")
    axes[1].set_ylabel("Actual trial peak current (A)\nMean and seed min--max (not CI)")
    observed = [r["peak_current_a"] for r in raw["rows"] if r["method"] in methods and r["peak_current_a"] is not None]
    axes[1].set_ylim(max(0., min(observed)-.03), max(1.37, max(observed)+.03))
    for ax in axes:
        ax.set_xticks(range(len(raw["cases"])), [c.replace("_", "\n") for c in raw["cases"]])
        ax.legend(loc="lower left", bbox_to_anchor=(-.04, 1.02), frameon=False, fontsize=10)
        ax.grid(axis="y", alpha=.2)
        ax.set_axisbelow(True)
    fig.suptitle(f"Spectral commissioning: {len(raw['seeds'])} training seeds, {len(raw['rows'])} trials", y=.98)
    fig.savefig(args.directory/"spectral_comparison.png", dpi=180)
    fig.savefig(args.directory/"spectral_comparison.svg")
    plt.close(fig)


if __name__ == "__main__":
    main()
