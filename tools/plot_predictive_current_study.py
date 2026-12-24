"""Monochrome validation figure with seed uncertainty and actual peak ranges."""

import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from control.current_basis import OCTOBER_ALPHA_BETA_MARKER_A

import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    a = json.loads((args.directory/"analysis.json").read_text(encoding="utf-8"))
    raw = json.loads((args.directory/"results.json").read_text(encoding="utf-8"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11})
    cases = raw["cases"]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.5))
    fig.subplots_adjust(left=.075, right=.98, bottom=.21, top=.73, wspace=.3)
    refs = ("none_f0_q00001_on", "ramp_100ms_f0_q00001_on", "none_f80_q00001_on")
    labels = ("No excitation", "Fast burst only", "80 Hz flux only")
    for j, (reference, label, marker) in enumerate(zip(refs, labels, ("o", "s", "^"))):
        ratios, low, high = [], [], []
        for case in cases:
            row = next(r for r in a["comparisons"] if r["case"] == case and r["reference"] == reference)
            m = row["metrics"]["tracking_mae_rad_s"]
            ratios.append(np.nan if m is None else m["ratio"])
            low.append(np.nan if m is None else m["interval_975"][0])
            high.append(np.nan if m is None else m["interval_975"][1])
        ratios = np.array(ratios)
        axes[0].errorbar(np.arange(len(cases))+(j-1)*.2, ratios,
            yerr=np.array([ratios-low, high-ratios]), fmt=marker, color="black", mfc="white" if j < 2 else ".5",
            capsize=3, label=label)
    axes[0].axhline(1., color=".5", lw=1)
    axes[0].axhline(.8, color=".3", lw=1, ls="--")
    axes[0].set_ylabel("Candidate / reference speed MAE\nPaired seed bootstrap 97.5% intervals")
    peak_methods = ("none_f0_q00001_on", a["frozen_candidate"], "ramp_100ms_f80_q00001_off")
    for j, (method, label, marker) in enumerate(zip(peak_methods, ("Projected no excitation", "Projected candidate", "Unfiltered candidate"), ("o", "s", "^"))):
        means, lower, upper = [], [], []
        for case in cases:
            values = [r["peak_current_a"] for r in raw["rows"] if r["scenario"] == case and r["method"] == method]
            means.append(np.mean(values))
            lower.append(np.mean(values)-min(values))
            upper.append(max(values)-np.mean(values))
        axes[1].errorbar(np.arange(len(cases))+(j-1)*.2, means, yerr=[lower, upper], fmt=marker,
            color="black", mfc="white" if j < 2 else ".5", capsize=3, label=label)
    axes[1].axhline(OCTOBER_ALPHA_BETA_MARKER_A, label="October simulation marker", color=".3", ls="--", lw=1)
    axes[1].set_ylabel("Actual trial peak current (A)\nMean and observed seed min--max (not CI)")
    axes[0].legend(loc="lower left", bbox_to_anchor=(-.05, 1.02), frameon=False, fontsize=10)
    axes[1].legend(loc="lower left", bbox_to_anchor=(-.05, 1.02), frameon=False, fontsize=10)
    for ax in axes:
        ax.set_xticks(range(len(cases)), [c.replace("_", "\n") for c in cases])
        ax.grid(axis="y", alpha=.2)
        ax.set_axisbelow(True)
    fig.suptitle("Frozen shared candidate: eight fresh simulation seeds", y=.98)
    fig.savefig(args.directory/"validation.png", dpi=180)
    fig.savefig(args.directory/"validation.svg")
    plt.close(fig)


if __name__ == "__main__":
    main()
