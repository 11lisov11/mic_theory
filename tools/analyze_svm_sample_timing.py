"""Frozen ADC timing comparisons with exact waveform/cost equality checks."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from tools.analyze_energy_probe import summarize
from tools.study_energy_probe import cases, DEFAULT_BUNDLE
from tools.study_svm_sample_timing import choose_fixed


METHODS = ("selected_fixed", "greedy", "calibration_greedy", "fixed_naive")
COSTS = ("current_rms_a", "sampled_peak_a", "sampled_torque_sd_nm", "copper_energy_j", "torque_impulse_nms", "events")


def paired(rows, candidate, baseline="selected_fixed", confidence=.975):
    groups = {}
    for row in rows:
        if row["energized"] and row["method"] in (candidate, baseline):
            groups.setdefault(row["seed"], {}).setdefault(row["method"], []).append(row["normalized_loss"])
    a = np.array([np.mean(groups[s][candidate]) for s in sorted(groups)])
    b = np.array([np.mean(groups[s][baseline]) for s in sorted(groups)])
    samples = np.random.default_rng(100314).integers(0, len(a), (10000, len(a)))
    alpha = (1.-confidence)/2.
    ci = np.quantile((a-b)[samples].mean(axis=1), [alpha, 1.-alpha]).tolist()
    return dict(candidate=candidate, baseline=baseline, seed_clusters=len(a), confidence=confidence,
                candidate_loss=float(a.mean()), baseline_loss=float(b.mean()),
                difference=float((a-b).mean()), difference_interval=ci,
                relative_reduction_percent=float(100*(1-a.mean()/b.mean())),
                improvement_screen_passed=ci[1] < 0.)


def analyze(data):
    if data["failures"]:
        return dict(verdict="FAILED_TRIALS_NO_SUPERIORITY_CLAIM", failures=data["failures"])
    rows = data["rows"]
    info = {c["name"]: c for c in cases()}
    expected = {(s, c, t, m) for s in range(data["seed_offset"], data["seed_offset"]+data["seeds"])
                for c in info for t in ("nominal_scale", "drift") for m in METHODS}
    keys = [(r["seed"], r["case"], r["stratum"], r["method"]) for r in rows]
    if data["stage"] != "test" or data["seeds"] < 2 or len(keys) != len(set(keys)) or set(keys) != expected:
        raise ValueError("missing/duplicate ADC timing trials or wrong stage")
    shared = {}
    for r in rows:
        if r["energized"] != (info[r["case"]]["flux"] > 0) or r["adc_conversions"] != 7:
            raise ValueError("energized mask or ADC budget mismatch")
        phase = r["flux_phase_error_rad"]
        if (r["energized"] and (phase is None or not np.isfinite(phase))) or (not r["energized"] and phase is not None):
            raise ValueError("undefined flux phase must not be scored")
        if not np.isfinite(r["speed_error_rad_s"]) or not 0 < r["phase_variance"] <= 1.+1e-10:
            raise ValueError("invalid error/variance")
        loss = (r["speed_error_rad_s"]/2.)**2+((phase/.1)**2 if phase is not None else 0.)
        if not np.isfinite(r["normalized_loss"]) or not np.isclose(loss, r["normalized_loss"]):
            raise ValueError("invalid loss")
        ledger = (r["waveform_sha256"], *(r[k] for k in COSTS))
        if not all(np.isfinite(r[k]) for k in COSTS):
            raise ValueError("nonfinite physical cost")
        key = (r["seed"], r["case"], r["stratum"])
        if shared.setdefault(key, ledger) != ledger:
            raise ValueError("different voltage waveform or physical cost between ADC arms")
    primary = [paired(rows, candidate) for candidate in ("greedy", "calibration_greedy")]
    return dict(primary=primary, aggregate=[dict(method=m, **summarize([r for r in rows if r["method"] == m])) for m in METHODS],
                by_stratum=[dict(stratum=t, method=m, **summarize([r for r in rows if r["stratum"] == t and r["method"] == m]))
                            for t in ("nominal_scale", "drift") for m in METHODS],
                by_case=[dict(case=c, method=m, **summarize([r for r in rows if r["case"] == c and r["method"] == m]))
                         for c in info for m in METHODS],
                hybrid_vs_greedy_exploratory=paired(rows, "calibration_greedy", "greedy", .95),
                failures=[], waveform_and_cost_equality=True, decisions=len(rows), paired_trials=len(shared),
                seed_clusters=data["seeds"],
                verdict="SINGLE_WINDOW_TIMING_GAIN" if any(p["improvement_screen_passed"] for p in primary)
                        else "NO_CONFIRMED_TIMING_GAIN", closed_loop_claim=False, novelty_claim=False)


def report(result, out, data):
    lines = ["# No-extra-switching ADC timing confirmation", "", result["verdict"], "",
             f"{result['paired_trials']} paired scenarios; {result['decisions']} decisions; {result['seed_clusters']} seed clusters; zero failures.",
             f"Training-selected compensated fixed rule: {data['selected_fixed']}.",
             "All arms: identical SVM waveform/current/torque/copper cost; seven two-axis sampling events, including initial sample (14 scalar current values).", "",
             "| Primary candidate | Fixed loss | Candidate loss | Reduction % | Difference CI97.5 |",
             "|---|---:|---:|---:|---|"]
    for p in result["primary"]:
        ci = p["difference_interval"]
        lines.append(f"| {p['candidate']} | {p['baseline_loss']:.7f} | {p['candidate_loss']:.7f} | "
                     f"{p['relative_reduction_percent']:.3f} | [{ci[0]:.7f},{ci[1]:.7f}] |")
    lines += ["", "| Method | Flux phase RMSE rad | Speed RMSE rad/s | Phase coverage95 | Normalized loss |",
              "|---|---:|---:|---:|---:|"]
    for r in result["aggregate"]:
        lines.append(f"| {r['method']} | {r['flux_phase_rmse_rad']:.6f} | {r['speed_rmse_rad_s']:.6f} | "
                     f"{r['phase_coverage95']:.4f} | {r['normalized_loss']:.7f} |")
    lines += ["", "Hybrid vs greedy is secondary, not a separate prespecified primary screen:",
              json.dumps(result["hybrid_vs_greedy_exploratory"], indent=2), "",
              "The fixed-naive arm has exactly the chosen fixed timestamps but omits aperture/colored-noise/settling/jitter compensation. It is an ablation, not the fair primary baseline.",
              "Calibration weight=0.15 is frozen; this does not prove that physical/sensor-calibration combinations are novel.",
              "Targets concern initial rotor-flux phase and speed from a synthetic prior, not absolute mechanical angle or causal closed-loop EKF/FOC.",
              "Assumed sensor transfer/noise settings are not measured IPM/ADC characteristics. No deadtime, quantization, MCU runtime or drive efficiency has been validated.",
              "Physical costs are exactly equal by construction for one unchanged waveform; subsequent closed-loop control can change costs and is not tested here.",
              "The raw field adc_conversions counts two-axis sample events, not scalar converter transactions. Simultaneous channel acquisition is assumed; real ADC scheduling is not validated.",
              "Offline design is cached per synthetic case. Do not infer per-PWM embedded deadline readiness.", "",
              "## Provenance", "", json.dumps(result["provenance"], indent=2)]
    (out/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


def plot(result, out):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import font_manager
    import matplotlib.pyplot as plt
    try:
        font_manager.findfont("Times New Roman", fallback_to_default=False)
        matplotlib.rcParams["font.family"] = "Times New Roman"
    except ValueError:
        matplotlib.rcParams["font.family"] = "DejaVu Serif"
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    labels = ("Fixed compensated", "State timing", "State + calibration", "Fixed naive")
    for ax, key, title in zip(axes, ("flux_phase_rmse_rad", "speed_rmse_rad_s"),
                              ("Rotor-flux phase RMSE (rad)", "Initial speed RMSE (rad/s)")):
        for j, method in enumerate(METHODS):
            values = [next(r[key] for r in result["by_stratum"] if r["stratum"] == t and r["method"] == method)
                      for t in ("nominal_scale", "drift")]
            ax.bar(np.arange(2)+(j-1.5)*.2, values, width=.18, label=labels[j],
                   color=(".7", ".3", ".05", "1.")[j], edgecolor="black", hatch="//" if j == 3 else None)
        ax.set_xticks([0, 1], ["Nominal-scale", "Drift"], fontsize=11)
        ax.set_title(title, fontsize=12)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=10)
    handles, legend_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc="upper center", bbox_to_anchor=(.5, .89), ncol=4, frameon=False, fontsize=10)
    fig.suptitle("ADC timing: same SVM, same seven-pair sampling budget", fontsize=14)
    fig.text(.5, .025, "100 common seed clusters; aperture/settling/colored noise/jitter; synthetic priors, not closed-loop control.", ha="center", fontsize=10)
    fig.tight_layout(rect=(0, .06, 1, .81))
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
    print(json.dumps({k: result.get(k) for k in ("verdict", "primary", "aggregate", "hybrid_vs_greedy_exploratory", "provenance")}, indent=2))


if __name__ == "__main__":
    main()
