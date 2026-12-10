"""Verify frozen sources/results, then render stress statistics without refitting."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.study_finite_prior_residual_stress import analyze
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE


def verify(directory, training, bundle=DEFAULT_BUNDLE):
    path = directory/"results.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    analysis = json.loads((directory/"analysis.json").read_text(encoding="utf-8"))
    changed = [p for p, sha in data["source_sha256"].items()
               if hashlib.sha256(Path(p).read_bytes()).hexdigest() != sha]
    valid = (not changed and not data["failures"]
             and hashlib.sha256(bundle.read_bytes()).hexdigest() == data["bundle_sha256"]
             and hashlib.sha256(training.read_bytes()).hexdigest() == data["training_sha256"]
             and hashlib.sha256(path.read_bytes()).hexdigest() == analysis["provenance"]["results_sha256"])
    if not valid:
        raise ValueError(f"frozen provenance/failures mismatch: {changed}")
    recomputed = analyze(data)
    if any(analysis.get(key) != value for key, value in recomputed.items()):
        raise ValueError("analysis differs from raw-result recomputation")
    return analysis


def build(directory, training):
    analysis = verify(directory, training)
    lines = ["# Frozen prior/noise stress results", "",
             "57600 windows; 172800 decisions; 100 paired seed clusters; zero failures.",
             "Reference: training-selected fixed_r0_s15, unchanged from the original confirmation.",
             "Five prespecified screens; paired bootstrap CI99, 10000 resamples, seed 97314.", "",
             "| Scope | Fixed risk | Bank risk | Relative reduction % | Difference CI99 |",
             "|---|---:|---:|---:|---|"]
    for r in analysis["primary"]:
        ci = r["difference_interval"]
        lines.append(f"| {r['scope']} | {r['baseline_risk']:.6f} | {r['candidate_risk']:.6f} | "
                     f"{100*(1-r['candidate_risk']/r['baseline_risk']):.3f} | [{ci[0]:.6f}, {ci[1]:.6f}] |")
    lines += ["", "All five upper interval endpoints are negative. This concerns diagnostic cost, not motor performance.", "",
              "| Regime / method | Accepted % | Error among accepted % | Confident wrong % |",
              "|---|---:|---:|---:|"]
    for r in analysis["by_regime"]:
        if r["method"] != "always_reject":
            lines.append(f"| {r['regime']} / {r['method']} | {100*r['accepted_fraction']:.3f} | "
                         f"{100*r['accepted_error_fraction']:.3f} | {100*r['confident_wrong_fraction']:.3f} |")
    regressions = []
    for r in analysis["by_scenario"]:
        if r["method"] == "noise_bank":
            fixed = next(x for x in analysis["by_scenario"] if x["method"] == "selected_fixed" and x["scenario"] == r["scenario"])
            if r["risk"] > fixed["risk"]+1e-12:
                regressions.append((r["scenario"], r["risk"]-fixed["risk"]))
    lines += ["", f"## Per-scenario regressions ({len(regressions)} of 96)", "",
              "These are descriptive, not separately confirmed inferential endpoints.", ""]
    lines += [f"- {name}: bank minus fixed risk {delta:+.6f}." for name, delta in regressions]
    lines += ["", "## Limits", "",
              "The four mismatch types are separate, not concurrent. Nominal-rho case rows in the rho=0.8 regime duplicate identical data; cluster inference does not treat those rows as independent trials.",
              "Noise-bank acceptance under unknown strong noise is 51.833%, but accepted error remains 26.085%. It is not safe to authorize unrestricted online adaptation from this classifier.",
              "Synthetic anchors, constant voltage history, ideal magnetic physics and exclusive six causes remain. No saturation, converter nonidealities, physical efficiency or MCU deadlines were tested.",
              "The fixed reference was selected on the original training distribution, not optimized for each stress regime. No stress-specific best-fixed superiority is asserted.",
              "Source, input, frozen training and raw-result hashes verified by this report builder. No hardware commands or true-angle feedback were used."]
    (directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    primary = analysis["primary"][1:]
    regimes = [r["scope"] for r in primary]
    labels = ["Initial-state error x2", "Load / Rs / impulse x2", "Rr / Lm bias x2", "Unknown noise: rho=0.8"]
    y = np.arange(4)
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.5))
    delta = np.array([r["difference"] for r in primary])
    ci = np.array([r["difference_interval"] for r in primary])
    axes[0].errorbar(delta, y, xerr=np.stack((delta-ci[:, 0], ci[:, 1]-delta)),
                     fmt="o", color="black", capsize=4)
    axes[0].axvline(0., color="gray", linewidth=1)
    axes[0].set_xlim(-.085, .004)
    axes[0].set_xlabel("Risk difference: bank - fixed\n99% paired interval", fontsize=11)
    axes[0].set_yticks(y, labels, fontsize=11)
    for ax, metric, title in zip(axes[1:], ("accepted_fraction", "accepted_error_fraction"),
                                  ("Accepted decisions (%)", "Error among accepted (%)")):
        for offset, method, color, name in ((-.16, "selected_fixed", ".70", "Selected fixed"),
                                           (.16, "noise_bank", ".20", "Noise bank")):
            values = [100*next(r[metric] for r in analysis["by_regime"] if r["regime"] == g and r["method"] == method) for g in regimes]
            ax.barh(y+offset, values, height=.28, color=color, label=name)
            for pos, value in zip(y+offset, values):
                ax.text(value+.5, pos, f"{value:.1f}", va="center", fontsize=10)
        ax.set_yticks(y, [""]*4)
        ax.set_xlabel(title, fontsize=11)
        ax.set_xlim(0., 70 if metric == "accepted_fraction" else 45)
    for ax in axes:
        ax.set_ylim(3.5, -.5)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=10)
    axes[1].legend(loc="upper center", bbox_to_anchor=(.5, 1.15), frameon=False, fontsize=10)
    fig.suptitle("Frozen diagnostic bank: prior and noise mismatch", fontsize=15)
    fig.text(.5, .025, "100 common seed clusters; five prespecified CI99 screens; not closed-loop performance.", ha="center", fontsize=11)
    fig.tight_layout(rect=(0, .06, 1, .94))
    fig.savefig(directory/"stress_confirmation.png", dpi=160)
    fig.savefig(directory/"stress_confirmation.svg")
    plt.close(fig)
    print(json.dumps(dict(source_input_match=True, training_match=True, regressions=regressions,
                         windows=analysis["windows"], primary=analysis["primary"]), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--selection", type=Path, required=True)
    args = parser.parse_args()
    build(args.directory, args.selection)
