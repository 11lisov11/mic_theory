"""Paired seed-cluster risk and calibration analysis; no closed-loop claims."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from control.current_residual_evidence import LABELS
from tools.study_current_residual_evidence import METHODS
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE


def scenarios():
    return [f"w{speed:g}_n{n}_rho{rho:g}_mismatch{m}" for speed in (3., 150.)
            for n in (16, 128) for rho in (0., .6) for m in (0, 1)]


def summary(rows):
    accepted = [r for r in rows if r["action"] != "reject"]
    posterior_rows = [r for r in rows if r["posterior"] is not None]
    result = dict(windows=len(rows), risk=float(np.mean([r["risk"] for r in rows])),
        accepted_fraction=len(accepted)/len(rows),
        accepted_error_fraction=float(np.mean([r["action"] != r["cause"] for r in accepted])) if accepted else None,
        guarded_fraction=float(np.mean([r.get("information_guarded", False) for r in rows])))
    if posterior_rows:
        p = np.array([r["posterior"] for r in posterior_rows])
        labels = np.array([LABELS.index(r["cause"]) for r in posterior_rows])
        correct = p.argmax(axis=1) == labels
        confidence = p.max(axis=1)
        result["brier"] = float(np.mean(np.sum((p-np.eye(5)[labels])**2, axis=1)))
        result["logloss_clipped_1e300"] = float(-np.log(np.maximum(p[np.arange(len(p)), labels], 1e-300)).mean())
        result["confident_wrong_fraction"] = float(np.mean((confidence >= .95) & ~correct))
        ece = 0.
        for i in range(10):
            mask = (confidence >= i/10.) & (confidence < (i+1)/10. if i < 9 else confidence <= 1.)
            if mask.any():
                ece += float(mask.mean()*abs(correct[mask].mean()-confidence[mask].mean()))
        result["ece10"] = ece
        result["scores_bayesian"] = all(r.get("posterior_is_bayesian", False) for r in posterior_rows)
    return result


def paired(rows, candidate, baseline, confidence=.975):
    seeds = sorted({r["seed"] for r in rows})
    a = np.array([np.mean([r["risk"] for r in rows if r["seed"] == seed and r["method"] == candidate]) for seed in seeds])
    b = np.array([np.mean([r["risk"] for r in rows if r["seed"] == seed and r["method"] == baseline]) for seed in seeds])
    samples = np.random.default_rng(97312).integers(0, len(seeds), (10000, len(seeds)))
    delta = (a-b)[samples].mean(axis=1)
    alpha = (1.-confidence)/2.
    ci = np.quantile(delta, [alpha, 1.-alpha]).tolist()
    return dict(candidate=candidate, baseline=baseline, seed_clusters=len(seeds),
        candidate_risk=float(a.mean()), baseline_risk=float(b.mean()),
        risk_difference=float((a-b).mean()), difference_interval=ci, confidence=confidence,
        improvement_screen_passed=ci[1] < 0.)


def analyze(data):
    rows, failures = data["rows"], data["failures"]
    result = dict(failures=failures, primary=[], aggregate=[], by_scenario=[], by_cause=[], exploratory=[])
    if failures:
        result["verdict"] = "FAILED_WINDOWS_NO_SUPERIORITY_CLAIM"
        return result
    seeds = list(range(data["seed_offset"], data["seed_offset"]+data["seeds"]))
    if len(seeds) < 2:
        raise ValueError("at least two seed clusters required")
    keys = [(r["seed"], r["scenario"], r["cause"], r["method"]) for r in rows]
    expected = {(seed, case, cause, method) for seed in seeds for case in scenarios() for cause in LABELS for method in METHODS}
    if len(keys) != len(set(keys)) or set(keys) != expected:
        raise ValueError("missing or duplicate decisions")
    for r in rows:
        expected_risk = .4 if r["action"] == "reject" else float(r["action"] != r["cause"])
        if r["action"] not in (*LABELS, "reject") or r["risk"] != expected_risk:
            raise ValueError("invalid decision risk")
        if r["posterior"] is not None:
            p = np.asarray(r["posterior"], dtype=float)
            if p.shape != (5,) or not np.all(np.isfinite(p)) or np.any(p < 0) or not np.isclose(p.sum(), 1.):
                raise ValueError("invalid posterior")
    for method in METHODS:
        subset = [r for r in rows if r["method"] == method]
        result["aggregate"].append(dict(method=method, **summary(subset)))
        for case in scenarios():
            result["by_scenario"].append(dict(method=method, scenario=case, **summary([r for r in subset if r["scenario"] == case])))
        for cause in LABELS:
            result["by_cause"].append(dict(method=method, cause=cause, **summary([r for r in subset if r["cause"] == cause])))
    primary_rows = [r for r in rows if "_n128_rho0.6_mismatch0" in r["scenario"]]
    result["primary"] = [paired(primary_rows, "ar1_bayes", "ar1_bic_glrt"),
                         paired(rows, "ar1_bayes_guard", "ar1_bayes")]
    result["primary"][0]["scope"] = "matched motor, correlated noise, 12.8 ms, two anchor speeds"
    result["primary"][1]["scope"] = "full balanced grid"
    for method, baseline in (("ar1_bayes", "iid_bayes"), ("iid_bayes", "always_reject"), ("ar1_bayes", "always_reject")):
        result["exploratory"].append(paired(rows, method, baseline, .95))
    local_reference = paired(primary_rows, "ar1_bayes", "iid_bayes", .95)
    local_reference["scope"] = "exploratory matched motor, correlated noise, 12.8 ms"
    result["exploratory"].append(local_reference)
    result.update(verdict="DIAGNOSTIC_ONLY_NOT_CLOSED_LOOP", windows=len(rows)//len(METHODS),
                  decisions=len(rows), seed_clusters=len(seeds),
                  statistics_scope="two prespecified risk screens CI97.5; other comparisons exploratory; cluster bootstrap approximate")
    return result


def write_report(result, directory):
    lines = ["# Residual-cause classifier: confirmation", "", result["verdict"], ""]
    if result["primary"]:
        lines += [f"{result['windows']} windows, {result['decisions']} decisions, {result['seed_clusters']} independent seed clusters. No failed windows.",
                  "", "## Primary Risk Checks", "",
                  "| Scope | Candidate / baseline | Risks | Difference CI97.5 | Pass |", "|---|---|---|---|---|"]
        for r in result["primary"]:
            ci = r["difference_interval"]
            lines.append(f"| {r['scope']} | {r['candidate']} / {r['baseline']} | {r['candidate_risk']:.4f} / {r['baseline_risk']:.4f} | {ci[0]:.4f}, {ci[1]:.4f} | {r['improvement_screen_passed']} |")
        lines += ["", "## Full Grid", "", "| Method | Risk | Accepted % | Accepted error % | Brier | Confident wrong % | Guarded % |", "|---|---:|---:|---:|---:|---:|---:|"]
        for r in result["aggregate"]:
            error = "undefined" if r["accepted_error_fraction"] is None else f"{100*r['accepted_error_fraction']:.2f}"
            brier = "not applicable" if "brier" not in r else f"{r['brier']:.4f}"
            wrong = "not applicable" if "confident_wrong_fraction" not in r else f"{100*r['confident_wrong_fraction']:.2f}"
            lines.append(f"| {r['method']} | {r['risk']:.4f} | {100*r['accepted_fraction']:.2f} | {error} | {brier} | {wrong} | {100*r['guarded_fraction']:.2f} |")
        lines += ["", "## Exploratory Risk Differences", "",
                  "| Scope | Candidate / baseline | Risks | Difference CI95 |", "|---|---|---|---|"]
        for r in result["exploratory"]:
            ci = r["difference_interval"]
            lines.append(f"| {r.get('scope', 'Full grid')} | {r['candidate']} / {r['baseline']} | {r['candidate_risk']:.4f} / {r['baseline_risk']:.4f} | {ci[0]:.4f}, {ci[1]:.4f} |")
        lines += ["", "## Every Scenario", "", "| Scenario | Method | Risk | Accepted % | Accepted error % |", "|---|---|---:|---:|---:|"]
        for r in result["by_scenario"]:
            error = "undefined" if r["accepted_error_fraction"] is None else f"{100*r['accepted_error_fraction']:.2f}"
            lines.append(f"| {r['scenario']} | {r['method']} | {r['risk']:.4f} | {100*r['accepted_fraction']:.2f} | {error} |")
        lines += ["", result["statistics_scope"], "",
                  "Wrong decisions cost 1, rejection 0.4; this is not physical damage or efficiency. Always rejecting is a strong fixed safety reference, not successful classification.",
                  "Matched priors do not establish calibration under nonlinear model mismatch. BIC posterior-like scores are not Bayesian probabilities.",
                  "Known constant voltage windows and synthetic anchor estimates are used, not a running closed-loop drive. No novelty, speed-tracking or hardware claim follows."]
    lines += ["", "## Provenance", "", json.dumps(result["provenance"], indent=2)]
    (directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


def plot(result, directory):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    shown = METHODS[:4]
    cases = scenarios()
    fig, axes = plt.subplots(1, 2, figsize=(13, 9.2))
    labels = [c.replace("w", "speed ", 1).replace("_n16_", "; 1.6 ms; ").replace("_n128_", "; 12.8 ms; ").replace("rho", "rho=").replace("_mismatch", "; bias=") for c in cases]
    for ax, metric, title in zip(axes, ("risk", "accepted_fraction"), ("Diagnostic risk (reject reference: 0.4)", "Accepted fraction")):
        matrix = np.array([[next(r[metric] for r in result["by_scenario"] if r["scenario"] == c and r["method"] == m) for m in shown] for c in cases])
        ax.imshow(matrix, cmap="Greys", vmin=0., vmax=1., aspect="auto")
        ax.set_xticks(range(4), ("IID Bayes", "AR1 Bayes", "AR1 BIC", "AR1 guard"), rotation=25, ha="right", fontsize=10)
        ax.set_yticks(range(len(cases)), labels if ax is axes[0] else [""]*len(cases), fontsize=9)
        ax.set_title(title, fontsize=11)
        for i in range(len(cases)):
            for j in range(4):
                ax.text(j, i, f"{matrix[i,j]:.2f}", ha="center", va="center", color="white" if matrix[i,j] > .6 else "black", fontsize=9)
    fig.text(.5, .015, f"{result['seed_clusters']} shared seed clusters; synthetic historical windows, not closed-loop performance.", ha="center", fontsize=10)
    fig.tight_layout(rect=(0, .04, 1, 1))
    fig.savefig(directory/"confirmation.png", dpi=160)
    fig.savefig(directory/"confirmation.svg")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    source = args.directory/"results.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    result = analyze(data)
    changed = [p for p, sha in data["source_sha256"].items() if hashlib.sha256(Path(p).read_bytes()).hexdigest() != sha]
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != data["bundle_sha256"]:
        changed.append(str(DEFAULT_BUNDLE))
    result["provenance"] = dict(results_sha256=hashlib.sha256(source.read_bytes()).hexdigest(), source_input_match=not changed, changed_paths=changed)
    (args.directory/"analysis.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    write_report(result, args.directory)
    if result["by_scenario"]:
        columns = sorted(set().union(*(r.keys() for r in result["by_scenario"])))
        with (args.directory/"summary.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns)
            writer.writeheader()
            writer.writerows(result["by_scenario"])
        plot(result, args.directory)
    print(json.dumps({key: result.get(key) for key in ("windows", "decisions", "seed_clusters", "primary", "aggregate", "provenance")}, indent=2))


if __name__ == "__main__":
    main()
