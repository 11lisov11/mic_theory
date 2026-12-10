"""Audit and analyze a frozen, balanced current-observer stress experiment."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.analyze_current_only_speed_loop import METRICS, compare
from tools.study_current_observer_stress import CASES, METHODS, DEFAULT_BUNDLE


PRIMARY = (("delay", "aligned_fixed", "naive_fixed"),
           ("impulses", "robust_aligned_fixed", "aligned_fixed"))


def ratio_interval(rows, candidate, baseline, metric, confidence=.975):
    lookup = {(r["seed"], r["method"]): r[metric] for r in rows}
    seeds = sorted({r["seed"] for r in rows})
    a = np.array([lookup[s, candidate] for s in seeds])
    b = np.array([lookup[s, baseline] for s in seeds])
    indices = np.random.default_rng(97311).integers(0, len(seeds), (10000, len(seeds)))
    samples = a[indices].mean(axis=1)/b[indices].mean(axis=1)
    alpha = (1.-confidence)/2.
    return np.quantile(samples, [alpha, 1.-alpha]).tolist()


def analyze(data):
    rows = data["rows"]
    seeds = sorted({r["seed"] for r in rows})
    if len(seeds) < 2:
        raise ValueError("at least two independent seed clusters required")
    keys = [(r["seed"], r["scenario"], r["method"]) for r in rows]
    expected = {(s, c, m) for s in seeds for c in CASES for m in METHODS}
    if len(keys) != len(set(keys)) or set(keys) != expected:
        raise ValueError("unbalanced or duplicate trial grid")
    failures = [r for r in rows if r["failure"] is not None]
    complete = all(r["completed_steps"] == round(r["duration_s"]/data["settings"]["dt_s"]) for r in rows)
    result = dict(trials=len(rows), seed_clusters=len(seeds), seeds=seeds,
        failures=len(failures), completed=complete, primary=[], exploratory=[], means=[])
    if failures or not complete:
        result["verdict"] = "INCOMPLETE_OR_FAILED_NO_SUPERIORITY_CLAIM"
        result["failed_trials"] = failures
        return result
    for row in rows:
        if any(row[m] is None or not np.isfinite(row[m]) or row[m] < 0 for m in METRICS):
            raise ValueError("invalid score; no silent filtering")
    for case in CASES:
        subset = [r for r in rows if r["scenario"] == case]
        for method in METHODS:
            arm = [r for r in subset if r["method"] == method]
            result["means"].append(dict(scenario=case, method=method,
                **{m: float(np.mean([r[m] for r in arm])) for m in METRICS},
                downweighted_fraction=float(np.mean([r["downweighted_samples"]/r["received_samples"] for r in arm])),
                prediction_multiplier=float(np.mean([1.+r["replay_steps"]/r["completed_steps"] for r in arm]))))
        for method in METHODS:
            if method != "aligned_fixed":
                result["exploratory"].append(compare(subset, method, "aligned_fixed"))
    for case, candidate, baseline in PRIMARY:
        subset = [r for r in rows if r["scenario"] == case]
        item = compare(subset, candidate, baseline)
        item["tracking_ratio_ci975"] = ratio_interval(subset, candidate, baseline, METRICS[0])
        item["tracking_screen_passed"] = item["tracking_ratio_ci975"][1] < 1.
        result["primary"].append(item)
    result["verdict"] = "SCENARIO_SPECIFIC_NOT_UNIVERSAL"
    result["statistics_scope"] = (
        f"{len(seeds)} seed clusters, not {len(rows)} independent observations; two prespecified tracking comparisons "
        "with 97.5% percentile intervals; other comparisons exploratory pointwise 95%; "
        "bootstrap intervals are approximate, no universal-control or novelty certificate")
    return result


def provenance(data, source):
    failures = [p for p, sha in data["source_sha256"].items()
                if not Path(p).exists() or hashlib.sha256(Path(p).read_bytes()).hexdigest() != sha]
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != data["bundle_sha256"]:
        failures.append(str(DEFAULT_BUNDLE))
    return dict(results_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                frozen_source_and_input_match=not failures, changed_paths=failures)


def write_report(result, out):
    lines = ["# Timestamped current-observer confirmation", "",
             f"Trials: {result['trials']}; independent seed clusters: {result['seed_clusters']}; failures: {result['failures']}.",
             f"Verdict: {result['verdict']}", ""]
    if result["primary"]:
        lines += ["## Prespecified Tracking Comparisons", "",
                  "| Scenario | Candidate / baseline | Change | Ratio CI97.5 | Tracking screen | Peak-current change |",
                  "|---|---|---:|---|---|---:|"]
        for p in result["primary"]:
            metric = p["metrics"][METRICS[0]]
            ci = p["tracking_ratio_ci975"]
            lines.append(f"| {p['scenarios'][0]} | {p['candidate']} / {p['baseline']} | {(metric['ratio']-1)*100:.2f}% | {ci[0]:.4f}, {ci[1]:.4f} | {p['tracking_screen_passed']} | {(p['metrics']['peak_current_a']['ratio']-1)*100:.2f}% |")
        lines += ["", "## All Arms", "",
                  "| Scenario | Method | Speed MAE rad/s | Estimation MAE rad/s | Mean trial peak A | Torque SD Nm | Current SD A | Downweighted % | Prediction multiplier |",
                  "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
        for r in result["means"]:
            lines.append(f"| {r['scenario']} | {r['method']} | {r[METRICS[0]]:.5f} | {r[METRICS[1]]:.5f} | {r[METRICS[2]]:.5f} | {r[METRICS[3]]:.6f} | {r[METRICS[4]]:.6f} | {100*r['downweighted_fraction']:.2f} | {r['prediction_multiplier']:.2f} |")
        lines += ["", result["statistics_scope"], "",
                  "Mean trial peak is not a current guarantee. Torque/current SD are not THD or switching losses.",
                  "Prediction multiplier counts extra EKF predictions, not MCU latency or exact FLOPs.",
                  "Slow-composite target is 3 rad/s; other cases target 150 rad/s. No aggregate hides this difference.",
                  "Scientific novelty and hardware readiness are not established."]
    lines += ["", "## Provenance", "", json.dumps(result["provenance"], indent=2), ""]
    (out/"results_report.md").write_text("\n".join(lines), encoding="utf-8")


def plot(result, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 10})
    shown = ("naive_fixed", "aligned_fixed", "robust_aligned_fixed", "persistent_aligned_fixed", "aligned_capped")
    labels = ("Unaligned", "Timestamped", "Robust", "Persistent", "Energy gate")
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.7))
    for ax, metric, title in zip(axes, METRICS[:3], ("Speed tracking MAE, rad/s", "Speed estimation MAE, rad/s", "Mean trial peak current, A")):
        x = np.arange(len(CASES))
        for j, (method, label) in enumerate(zip(shown, labels)):
            values = [next(r[metric] for r in result["means"] if r["scenario"] == c and r["method"] == method) for c in CASES]
            ax.bar(x+(j-2)*.15, values, width=.15, facecolor="white", edgecolor="black", hatch=("", "//", "xx", "..", "\\\\")[j], label=label)
        ax.set_xticks(x, ("Nominal", "Delay", "Impulses", "Drift", "Combined", "Slow\ncombined"), rotation=40, ha="right")
        ax.set_title(title, fontsize=11)
        ax.grid(axis="y", alpha=.22)
        ax.set_axisbelow(True)
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, loc="upper center", ncol=5, frameon=False)
    fig.text(.5, .02, f"{result['seed_clusters']} common seed clusters; means only (paired intervals in report). Slow case: 3 rad/s; others: 150 rad/s.", ha="center", fontsize=10)
    fig.tight_layout(rect=(0, .05, 1, .91))
    fig.savefig(out/"confirmation.png", dpi=180)
    fig.savefig(out/"confirmation.svg")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    source = args.directory/"results.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    result = analyze(data)
    result["provenance"] = provenance(data, source)
    (args.directory/"analysis.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    write_report(result, args.directory)
    if result["means"]:
        with (args.directory/"summary.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(result["means"][0]))
            writer.writeheader()
            writer.writerows(result["means"])
        plot(result, args.directory)
    print(json.dumps({key: result[key] for key in ("trials", "seed_clusters", "failures", "verdict", "provenance", "primary")}, indent=2))


if __name__ == "__main__":
    main()
