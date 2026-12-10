"""Show diagnostic choices and LOCAL covariance ratios, not control gains."""

import argparse
import json
from pathlib import Path

import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    result = json.loads((args.directory/"results.json").read_text(encoding="utf-8"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11})
    cases = ("nominal", "parameter_drift", "composite", "slow_composite")
    starts = (.25, .35, .8, 1.3, 1.7)
    labels = [f"{c.replace('_', ' ')} / {s}" for c in cases for s in (108200, 108201)]
    lookup = {(r["scenario"], r["seed"], r["start_s"]): r for r in result["rankings"] if r["prior_multiplier"] == 1.}
    values = np.array([[lookup[(c, s, t)]["joint_task_choice"] for t in starts] for c in cases for s in (108200, 108201)])
    if np.any(values == None):
        raise ValueError("failed cells require a separate failure figure, not omission")
    encoded = np.vectorize({10: 0, 40: 1, 80: 2}.get)(values)
    fig, axes = plt.subplots(1, 2, figsize=(13.4, 5.8), gridspec_kw={"width_ratios": [1.3, 1.]})
    fig.subplots_adjust(left=.23, right=.98, bottom=.22, top=.8, wspace=.36)
    axes[0].imshow(encoded, cmap=ListedColormap([".96", ".88", ".77"]), vmin=0, vmax=2, aspect="auto")
    for i in range(8):
        for j in range(5):
            axes[0].text(j, i, str(values[i, j]), ha="center", va="center", color="black")
    axes[0].set_xticks(range(5), [str(t) for t in starts])
    axes[0].set_yticks(range(8), labels)
    axes[0].set_xticks(np.arange(-.5, 5, 1), minor=True)
    axes[0].set_yticks(np.arange(-.5, 8, 1), minor=True)
    axes[0].grid(which="minor", color="white", linewidth=2)
    axes[0].tick_params(which="minor", bottom=False, left=False)
    axes[0].set_xlabel("Observed input-window start (s)")
    axes[0].set_title("Chosen recorded-input frequency (Hz)\nSame prior, anchor and future task; prior scale = 1", fontsize=12, pad=14)
    summary = result["summary"]["by_prior"]
    bars = axes[1].bar(range(3), [r["local_task_ratio_mean"] for r in summary], color=".9", edgecolor="black", width=.55)
    for b, row, hatch in zip(bars, summary, ("//", "..", "xx")):
        b.set_hatch(hatch)
        axes[1].text(b.get_x()+b.get_width()/2, b.get_height()+.025, f"{row['local_task_ratio_mean']:.3f}", ha="center")
    axes[1].axhline(1., color="black", ls="--", lw=1)
    axes[1].set_ylim(0., 1.12)
    axes[1].set_xticks(range(3), [str(r["prior_multiplier"]) for r in summary])
    axes[1].set_xlabel("Assumed joint prior standard-deviation multiplier")
    axes[1].set_ylabel("Mean selected / 80 Hz LOCAL task variance\nNot a speed-error or efficiency improvement")
    axes[1].set_title("40 reused training anchors per prior\nNo confidence intervals or new control trials", fontsize=12, pad=14)
    axes[1].grid(axis="y", alpha=.2)
    axes[1].set_axisbelow(True)
    fig.suptitle("Joint state/parameter risk: known-input diagnostic prerequisite", fontsize=15, y=.98)
    fig.text(.5, .055, "Tasks omit controller/observer feedback; counterfactual replay currents can exceed the research limit.", ha="center", fontsize=11)
    fig.savefig(args.directory/"joint_task_audit.png", dpi=180)
    fig.savefig(args.directory/"joint_task_audit.svg")
    plt.close(fig)


if __name__ == "__main__":
    main()
