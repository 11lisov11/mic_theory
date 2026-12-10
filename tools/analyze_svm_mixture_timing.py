"""Single prespecified mixture-timing contrast and exact physical cost audit."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from tools.analyze_energy_probe import summarize as previous_summary
from tools.analyze_svm_sample_timing import COSTS
from tools.study_energy_probe import cases, DEFAULT_BUNDLE
from tools.study_svm_mixture_timing import choose_fixed


METHODS = ("mixture_fixed", "mixture_hybrid", "single_fixed", "single_greedy")


def summary(rows):
    result = previous_summary(rows)
    energized = [r for r in rows if r["energized"]]
    result["phase_coverage95"] = float(np.mean([r["phase_covered95"] for r in energized])) if energized else None
    result["mean_interval_width_rad"] = float(np.mean([r["phase_interval_width_rad"] for r in energized])) if energized else None
    weights = [r["component_weights"] for r in rows if r["component_weights"] is not None]
    if weights:
        result["mean_component_weights"] = np.mean(weights, axis=0).tolist()
    return result


def paired(rows, candidate="mixture_hybrid", baseline="mixture_fixed"):
    groups = {}
    for r in rows:
        if r["energized"] and r["method"] in (candidate, baseline):
            groups.setdefault(r["seed"], {}).setdefault(r["method"], []).append(r["normalized_loss"])
    a = np.array([np.mean(groups[s][candidate]) for s in sorted(groups)])
    b = np.array([np.mean(groups[s][baseline]) for s in sorted(groups)])
    samples = np.random.default_rng(101314).integers(0, len(a), (10000, len(a)))
    ci = np.quantile((a-b)[samples].mean(axis=1), [.025, .975]).tolist()
    return dict(candidate=candidate, baseline=baseline, candidate_loss=float(a.mean()), baseline_loss=float(b.mean()),
                difference=float((a-b).mean()), difference_interval=ci,
                relative_reduction_percent=float(100*(1-a.mean()/b.mean())), confidence=.95,
                seed_clusters=len(a), improvement_screen_passed=ci[1] < 0.)


def analyze(data):
    if data["failures"]:
        return dict(verdict="FAILED_TRIALS_NO_SUPERIORITY_CLAIM", failures=data["failures"])
    rows = data["rows"]
    info = {c["name"]: c for c in cases()}
    expected = {(s, c, t, m) for s in range(data["seed_offset"], data["seed_offset"]+data["seeds"])
                for c in info for t in ("nominal_scale", "drift") for m in METHODS}
    keys = [(r["seed"], r["case"], r["stratum"], r["method"]) for r in rows]
    if data["stage"] != "test" or data["seeds"] < 2 or len(keys) != len(set(keys)) or set(keys) != expected:
        raise ValueError("incomplete/duplicate mixture confirmation")
    ledger = {}
    for r in rows:
        energized = info[r["case"]]["flux"] > 0
        if r["energized"] != energized or r["adc_conversions"] != 7:
            raise ValueError("invalid mask or acquisition budget")
        phase = r["flux_phase_error_rad"]
        if (energized and (phase is None or not np.isfinite(phase))) or (not energized and phase is not None):
            raise ValueError("invalid/undefined flux phase")
        if not np.isfinite(r["speed_error_rad_s"]) or not np.isfinite(r["phase_variance"]) or r["phase_variance"] <= 0:
            raise ValueError("invalid error/variance")
        loss = (r["speed_error_rad_s"]/2.)**2+((phase/.1)**2 if phase is not None else 0.)
        if not np.isfinite(r["normalized_loss"]) or not np.isclose(loss, r["normalized_loss"]):
            raise ValueError("invalid loss")
        if energized:
            if not isinstance(r["phase_covered95"], bool) or not np.isfinite(r["phase_interval_width_rad"]) or r["phase_interval_width_rad"] <= 0:
                raise ValueError("invalid credible interval")
        elif r["phase_covered95"] is not None or r["phase_interval_width_rad"] is not None:
            raise ValueError("undefined phase cannot have scored interval")
        weights = r["component_weights"]
        if r["method"].startswith("mixture"):
            w = np.asarray(weights)
            if w.shape != (8,) or not np.all(np.isfinite(w)) or np.any(w < 0) or not np.isclose(w.sum(), 1.):
                raise ValueError("invalid mixture posterior weights")
        elif weights is not None:
            raise ValueError("single estimator must not have mixture weights")
        physical = (r["waveform_sha256"], *(r[k] for k in COSTS))
        if not all(np.isfinite(r[k]) for k in COSTS):
            raise ValueError("invalid physical cost")
        key = r["seed"], r["case"], r["stratum"]
        if ledger.setdefault(key, physical) != physical:
            raise ValueError("mixture arms have different waveform or costs")
    primary = paired(rows)
    return dict(primary=primary, aggregate=[dict(method=m, **summary([r for r in rows if r["method"] == m])) for m in METHODS],
                by_stratum=[dict(stratum=t, method=m, **summary([r for r in rows if r["stratum"] == t and r["method"] == m]))
                            for t in ("nominal_scale", "drift") for m in METHODS],
                by_case=[dict(case=c, method=m, **summary([r for r in rows if r["case"] == c and r["method"] == m]))
                         for c in info for m in METHODS],
                secondary=[paired(rows, candidate=a, baseline=b) for a, b in
                           (("mixture_fixed", "single_fixed"), ("mixture_hybrid", "single_greedy"))],
                decisions=len(rows), paired_trials=len(ledger), seed_clusters=data["seeds"], failures=[],
                waveform_and_cost_equality=True, novelty_claim=False, closed_loop_claim=False,
                verdict="MIXTURE_TIMING_GAIN" if primary["improvement_screen_passed"] else "NO_CONFIRMED_MIXTURE_TIMING_GAIN")


def report(result, out, data):
    p = result["primary"]
    lines = ["# Joint motor/sensor uncertainty plus acquisition timing", "", result["verdict"], "",
             f"{result['paired_trials']} paired scenarios; {result['decisions']} decisions; {result['seed_clusters']} common seed clusters; zero failures.",
             f"Training-selected fixed mixture timing: {data['selected_fixed']}.",
             f"Primary loss {p['baseline_loss']:.7f} -> {p['candidate_loss']:.7f}, reduction {p['relative_reduction_percent']:.3f}%; difference CI95 {p['difference_interval']}.", "",
             "| Method | Normalized loss | Flux phase RMSE rad | Speed RMSE rad/s | Exact-component coverage95 | Interval width rad |",
             "|---|---:|---:|---:|---:|---:|"]
    for r in result["aggregate"]:
        lines.append(f"| {r['method']} | {r['normalized_loss']:.7f} | {r['flux_phase_rmse_rad']:.6f} | {r['speed_rmse_rad_s']:.6f} | "
                     f"{r['phase_coverage95']:.4f} | {r['mean_interval_width_rad']:.6f} |")
    lines += ["", "Secondary comparisons (not multiplicity-adjusted primary endpoints):", json.dumps(result["secondary"], indent=2), "",
              "All physical waveforms and current/torque/copper/event cost ledgers match exactly between arms. Budget is seven two-axis sample events, fourteen scalar current values.",
              "Mixture credible endpoints are actual one-dimensional Gaussian-mixture quantiles, not moment-normal intervals. Empirical coverage still needs checking under nonlinear/mismatched physics.",
              "Absolute likelihood weighting includes full marginal covariance determinant and quadratic residual, not an unweighted average of estimators.",
              "Motor/noise/settling component families are favorable declared hypotheses around the generator; this is not universal unknown-damage robustness or a unique passport identification.",
              "Synthetic anchors, ideal switching and one 350 us window remain. No causal EKF/FOC, MCU deadlines or hardware sensor identification. No novelty claim.", "",
              "## Provenance", "", json.dumps(result["provenance"], indent=2)]
    (out/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


def plot(result, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    try:
        font_manager.findfont("Times New Roman", fallback_to_default=False)
        matplotlib.rcParams["font.family"] = "Times New Roman"
    except ValueError:
        matplotlib.rcParams["font.family"] = "DejaVu Serif"
    fig, axes = plt.subplots(1, 3, figsize=(14, 5))
    labels = ("Fixed + mixture", "Hybrid + mixture", "Fixed + single", "Timing + single")
    for ax, metric, title in zip(axes, ("flux_phase_rmse_rad", "speed_rmse_rad_s", "phase_coverage95"),
                                 ("Rotor-flux phase RMSE (rad)", "Initial speed RMSE (rad/s)", "Interval coverage")):
        for j, method in enumerate(METHODS):
            values = [next(r[metric] for r in result["by_stratum"] if r["stratum"] == t and r["method"] == method)
                      for t in ("nominal_scale", "drift")]
            ax.bar(np.arange(2)+(j-1.5)*.2, values, width=.18, color=(".7", ".15", "1.", ".45")[j],
                   edgecolor="black", hatch="//" if j == 2 else None, label=labels[j])
        ax.set_xticks([0, 1], ["Nominal-scale", "Drift"], fontsize=11)
        ax.set_title(title, fontsize=12)
        ax.spines[["top", "right"]].set_visible(False)
    axes[2].axhline(.95, color="black", linestyle=":", linewidth=1)
    axes[2].set_ylim(0., 1.02)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(.5, .89), ncol=4, frameon=False, fontsize=10)
    fig.suptitle("Joint uncertainty and timing: unchanged SVM, seven sample pairs", fontsize=14)
    fig.text(.5, .025, "100 independent seed clusters; synthetic priors; not closed-loop control or hardware evidence.", ha="center", fontsize=11)
    fig.tight_layout(rect=(0, .06, 1, .82))
    fig.savefig(out/"confirmation.png", dpi=170)
    fig.savefig(out/"confirmation.svg")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--selection", type=Path, required=True)
    args = parser.parse_args()
    source = args.directory/"results.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    training = json.loads(args.selection.read_text(encoding="utf-8"))
    changed = [p for p, sha in data["source_sha256"].items() if hashlib.sha256(Path(p).read_bytes()).hexdigest() != sha]
    if (changed or training["stage"] != "train" or training["failures"]
            or training["source_sha256"] != data["source_sha256"] or training["bundle_sha256"] != data["bundle_sha256"]
            or training["selected_fixed"] != choose_fixed(training["rows"])[0]
            or training["selected_fixed"] != data["selected_fixed"]
            or hashlib.sha256(args.selection.read_bytes()).hexdigest() != data["training_sha256"]
            or hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != data["bundle_sha256"]):
        raise ValueError("frozen source/input/training mismatch")
    result = analyze(data)
    result["provenance"] = dict(source_input_match=True, training_match=True,
                               raw_results_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    (args.directory/"analysis.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    if not result["failures"]:
        for key in ("aggregate", "by_stratum", "by_case"):
            fields = sorted(set().union(*(r.keys() for r in result[key])))
            with (args.directory/f"{key}.csv").open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                writer.writerows(result[key])
        report(result, args.directory, data)
        plot(result, args.directory)
    print(json.dumps({key: result.get(key) for key in ("verdict", "primary", "aggregate", "secondary", "provenance")}, indent=2))


if __name__ == "__main__":
    main()
