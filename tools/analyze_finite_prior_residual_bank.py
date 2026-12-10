"""Frozen paired risk, rejection and model-bias analysis for finite-prior bank."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.study_finite_prior_residual_bank import LABELS, METHODS, FIXED, scenarios, choose_fixed
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE


def paired(rows, candidate, baseline, confidence=.975):
    clusters = {}
    for row in rows:
        if row["method"] in (candidate, baseline):
            clusters.setdefault(row["seed"], {}).setdefault(row["method"], []).append(row["risk"])
    a = np.array([np.mean(clusters[s][candidate]) for s in sorted(clusters)])
    b = np.array([np.mean(clusters[s][baseline]) for s in sorted(clusters)])
    samples = np.random.default_rng(97313).integers(0, len(a), (10000, len(a)))
    alpha = (1.-confidence)/2.
    ci = np.quantile((a-b)[samples].mean(axis=1), [alpha, 1.-alpha]).tolist()
    return dict(candidate=candidate, baseline=baseline, seed_clusters=len(a),
        candidate_risk=float(a.mean()), baseline_risk=float(b.mean()),
        risk_difference=float((a-b).mean()), difference_interval=ci, confidence=confidence,
        improvement_screen_passed=ci[1] < 0.)


def summary(rows):
    accepted = [r for r in rows if r["action"] != "reject"]
    result = dict(windows=len(rows), risk=float(np.mean([r["risk"] for r in rows])),
        accepted_fraction=len(accepted)/len(rows),
        accepted_error_fraction=float(np.mean([r["action"] != r["cause"] for r in accepted])) if accepted else None)
    bias = [r for r in rows if r["cause"] == "model_bias"]
    if bias:
        result["false_physical_label_on_bias"] = float(np.mean([r["action"] in ("load", "rs", "joint") for r in bias]))
        result["bias_detection_fraction"] = float(np.mean([r["action"] == "model_bias" for r in bias]))
    scored = [r for r in rows if r["posterior"] is not None]
    if scored:
        p = np.array([r["posterior"] for r in scored])
        y = np.array([LABELS.index(r["cause"]) for r in scored])
        result["brier"] = float(np.mean(np.sum((p-np.eye(6)[y])**2, axis=1)))
        result["confident_wrong_fraction"] = float(np.mean((p.max(axis=1) >= .95) & (p.argmax(axis=1) != y)))
    return result


def analyze(data):
    result = dict(failures=data["failures"], primary=[], aggregate=[], by_scenario=[], by_cause=[], exploratory=[])
    if data["failures"]:
        result["verdict"] = "FAILED_WINDOWS_NO_SUPERIORITY_CLAIM"
        return result
    rows = data["rows"]
    seeds = range(data["seed_offset"], data["seed_offset"]+data["seeds"])
    if data["seeds"] < 2 or data["selected_fixed"] not in FIXED:
        raise ValueError("at least two clusters and a valid selected fixed arm required")
    keys = [(r["seed"], r["scenario"], r["cause"], r["method"]) for r in rows]
    expected = {(s, c, label, m) for s in seeds for c in scenarios() for label in LABELS for m in METHODS}
    if len(keys) != len(set(keys)) or set(keys) != expected:
        raise ValueError("missing or duplicate trials")
    for r in rows:
        risk = .4 if r["action"] == "reject" else float(r["action"] != r["cause"])
        if r["action"] not in (*LABELS, "reject") or r["risk"] != risk:
            raise ValueError("invalid risk")
        if r["posterior"] is not None:
            p = np.array(r["posterior"])
            if p.shape != (6,) or not np.all(np.isfinite(p)) or np.any(p < 0) or not np.isclose(p.sum(), 1.):
                raise ValueError("invalid posterior")
    for method in METHODS:
        subset = [r for r in rows if r["method"] == method]
        result["aggregate"].append(dict(method=method, **summary(subset)))
        for case in scenarios():
            result["by_scenario"].append(dict(method=method, scenario=case, **summary([r for r in subset if r["scenario"] == case])))
        for cause in LABELS:
            result["by_cause"].append(dict(method=method, cause=cause, **summary([r for r in subset if r["cause"] == cause])))
    result["primary"] = [paired(rows, "noise_bank", data["selected_fixed"]),
        paired([r for r in rows if r["cause"] == "model_bias"], "noise_bank", "bank_no_bias")]
    result["primary"][0]["scope"] = "full balanced grid; training-selected fixed model"
    result["primary"][1]["scope"] = "model-bias windows only"
    for baseline in (*FIXED, "projected_iid", "always_reject"):
        result["exploratory"].append(paired(rows, "noise_bank", baseline, .95))
    result.update(windows=len(rows)//len(METHODS), decisions=len(rows), seed_clusters=data["seeds"],
        selected_fixed=data["selected_fixed"], verdict="DIAGNOSTIC_ONLY_NOT_CLOSED_LOOP",
        statistics_scope="seed-cluster bootstrap; primary CI97.5 for two screens; others exploratory CI95; no all-regime/novelty guarantee")
    return result


def write_report(result, out):
    lines = ["# Finite-prior noise/class bank", "", result["verdict"], ""]
    if result["primary"]:
        lines += [f"{result['windows']} windows; {result['decisions']} decisions; {result['seed_clusters']} independent seed clusters; no failures.",
                  f"Training-selected reference: {result['selected_fixed']}.", "", "## Prespecified Comparisons", "",
                  "| Scope | Candidate / baseline | Risks | Difference CI97.5 | Screen |", "|---|---|---|---|---|"]
        for r in result["primary"]:
            ci = r["difference_interval"]
            lines.append(f"| {r['scope']} | {r['candidate']} / {r['baseline']} | {r['candidate_risk']:.5f} / {r['baseline_risk']:.5f} | {ci[0]:.5f}, {ci[1]:.5f} | {r['improvement_screen_passed']} |")
        lines += ["", "## All Methods", "", "| Method | Risk | Accepted % | Accepted error % | False load/Rs/joint on bias % | Bias detected % | Confident wrong % |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        for r in result["aggregate"]:
            error = "undefined" if r["accepted_error_fraction"] is None else f"{100*r['accepted_error_fraction']:.2f}"
            wrong = "not applicable" if "confident_wrong_fraction" not in r else f"{100*r['confident_wrong_fraction']:.2f}"
            lines.append(f"| {r['method']} | {r['risk']:.5f} | {100*r['accepted_fraction']:.2f} | {error} | {100*r['false_physical_label_on_bias']:.2f} | {100*r['bias_detection_fraction']:.2f} | {wrong} |")
        lines += ["", "## Every Scenario", "", "| Scenario | Method | Risk | Accepted % | Accepted error % |", "|---|---|---:|---:|---:|"]
        for r in result["by_scenario"]:
            error = "undefined" if r["accepted_error_fraction"] is None else f"{100*r['accepted_error_fraction']:.2f}"
            lines.append(f"| {r['scenario']} | {r['method']} | {r['risk']:.5f} | {100*r['accepted_fraction']:.2f} | {error} |")
        lines += ["", result["statistics_scope"], "",
                  "No direct comparison with historical five-class risks: labels, priors and test distributions differ.",
                  "The model-bias hypothesis only represents Rr/Lm changes, not arbitrary unseen faults. Priors match generator scales; anchors are synthetic.",
                  "Diagnostic risk is not efficiency, tracking accuracy or hardware acceptance. Bias diagnosis is not authorization to adapt."]
    lines += ["", "## Provenance", "", json.dumps(result["provenance"], indent=2)]
    (out/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


def plot(result, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    shown = (result["selected_fixed"], "noise_bank", "bank_no_bias", "projected_iid")
    cases = scenarios()
    fig, axes = plt.subplots(1, 2, figsize=(13, 11))
    labels = [c.replace("w", "speed ", 1).replace("_n16_", "; 1.6 ms; ").replace("_n128_", "; 12.8 ms; ").replace("rho", "r=").replace("_scale", "; SD=") for c in cases]
    for ax, metric, title in zip(axes, ("risk", "accepted_fraction"), ("Risk (reject reference: 0.4)", "Accepted fraction")):
        a = np.array([[next(r[metric] for r in result["by_scenario"] if r["scenario"] == c and r["method"] == m) for m in shown] for c in cases])
        ax.imshow(a, cmap="Greys", vmin=0, vmax=1, aspect="auto")
        ax.set_title(title, fontsize=11)
        ax.set_xticks(range(4), ("Selected fixed", "Noise bank", "No bias class", "Projected IID"), rotation=25, ha="right", fontsize=9)
        ax.set_yticks(range(len(cases)), labels if ax is axes[0] else [""]*len(cases), fontsize=8)
        for i in range(len(cases)):
            for j in range(4):
                ax.text(j, i, f"{a[i,j]:.2f}", ha="center", va="center", color="white" if a[i,j] > .6 else "black", fontsize=9)
    fig.text(.5, .012, f"{result['seed_clusters']} common seed clusters; six diagnostic causes; not closed-loop performance.", ha="center", fontsize=10)
    fig.tight_layout(rect=(0, .035, 1, 1))
    fig.savefig(out/"confirmation.png", dpi=160)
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
    if (data["stage"] != "test" or training["stage"] != "train" or training["failures"]
            or hashlib.sha256(args.selection.read_bytes()).hexdigest() != data["training_sha256"]
            or training["selected_fixed"] != choose_fixed(training["rows"])[0]
            or training["selected_fixed"] != data["selected_fixed"]
            or training["source_sha256"] != data["source_sha256"]):
        raise ValueError("invalid training selection/provenance")
    result = analyze(data)
    changed = [p for p, sha in data["source_sha256"].items() if hashlib.sha256(Path(p).read_bytes()).hexdigest() != sha]
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != data["bundle_sha256"]:
        changed.append(str(DEFAULT_BUNDLE))
    result["provenance"] = dict(results_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                               source_input_match=not changed, changed_paths=changed, training_match=True)
    (args.directory/"analysis.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    write_report(result, args.directory)
    if result["by_scenario"]:
        for key in ("aggregate", "by_scenario", "by_cause"):
            fields = sorted(set().union(*(r.keys() for r in result[key])))
            with (args.directory/f"{key}.csv").open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                writer.writerows(result[key])
        plot(result, args.directory)
    print(json.dumps({key: result.get(key) for key in ("windows", "seed_clusters", "selected_fixed", "primary", "aggregate", "provenance")}, indent=2))


if __name__ == "__main__":
    main()
