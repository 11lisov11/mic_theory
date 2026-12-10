"""Descriptive probe pilot analysis with explicit physical-cost admissibility."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from control.control_relevant_probe_selector import WORDS


METRICS = ("tracking_mae_rad_s", "peak_current_a", "copper_energy_j",
           "steady_torque_std_nm", "steady_current_std_a", "probe_voltage_energy_v2s", "runtime_s")


def complete(row, dt):
    return row["failure"] is None and row["completed_steps"] == round(row["duration_s"]/dt)


def comparison(lookup, seeds, case, candidate, reference, dt):
    a = [lookup[(s, case, candidate)] for s in seeds]
    b = [lookup[(s, case, reference)] for s in seeds]
    valid = all(complete(r, dt) for r in a+b)
    metrics = {}
    for metric in METRICS:
        av, bv = [r[metric] for r in a], [r[metric] for r in b]
        usable = valid and all(v is not None and np.isfinite(v) for v in av+bv)
        metrics[metric] = (dict(candidate_mean=float(np.mean(av)), reference_mean=float(np.mean(bv)),
            ratio=float(np.mean(av)/max(float(np.mean(bv)), 1e-12)),
            paired_seed_ratios=(np.array(av)/np.maximum(bv, 1e-12)).tolist()) if usable else None)
    return dict(case=case, candidate=candidate, reference=reference, valid=valid, metrics=metrics)


def analyze(result):
    seeds, cases, methods, rows = (result[k] for k in ("seeds", "cases", "methods", "rows"))
    if any(not values or len(values) != len(set(values)) for values in (seeds, cases, methods)):
        raise ValueError("nonempty unique axes required")
    if (set(methods) != {"no_probe", "adaptive", *WORDS} or
            result["stage"] != "exploratory probe pilot/training" or result["confirmation_holdout_opened"]):
        raise ValueError("full six-arm exploratory contract required")
    expected = {(s, c, m) for s in seeds for c in cases for m in methods}
    lookup = {(r["seed"], r["scenario"], r["method"]): r for r in rows}
    if len(lookup) != len(rows) or set(lookup) != expected:
        raise ValueError("incomplete/duplicate common-seed grid")
    dt = result["settings"]["dt_s"]
    for s in seeds:
        for c in cases:
            reference = lookup[(s, c, "no_probe")]
            for m in methods:
                row = lookup[(s, c, m)]
                for key in ("actual_initial_parameters", "load_start_s", "load_level_nm", "duration_s"):
                    if row[key] != reference[key]:
                        raise ValueError("exogenous physical pairing changed")
                if row["torque_limit_nm"] != .6 or row["base_method"] != "joint_coupled":
                    raise ValueError("strong adaptive baseline or common cap changed")
                if m == "no_probe" and (row["probe_voltage_energy_v2s"] != 0 or row["probe_forecast_steps"] != 0):
                    raise ValueError("no-probe reference received additional excitation")
    aggregates, comparisons, selected = [], [], {}
    for c in cases:
        for m in methods:
            group = [lookup[(s, c, m)] for s in seeds]
            valid = all(complete(r, dt) for r in group)
            row = dict(scenario=c, method=m, complete=valid,
                failures=sum(r["failure"] is not None for r in group),
                current_breaches=sum(r["current_limit_violated"] for r in group),
                recovery_censored=sum(r["recovery_s"] is None for r in group),
                clipped_steps=sum(r["probe_clipped_steps"] for r in group),
                forecast_steps=sum(r["probe_forecast_steps"] for r in group))
            for metric in METRICS:
                values = [r[metric] for r in group]
                row[metric] = float(np.mean(values)) if valid and all(v is not None and np.isfinite(v) for v in values) else None
            row["applied_word_steps"] = {word: sum(r["probe_applied_steps"][word] for r in group) for word in ("none", *WORDS)}
            aggregates.append(row)
            if m != "no_probe":
                comparisons.append(comparison(lookup, seeds, c, m, "no_probe", dt))
        eligible = []
        for m in WORDS:
            group = [lookup[(s, c, m)] for s in seeds]
            compare = next(r for r in comparisons if r["case"] == c and r["candidate"] == m)
            metrics = compare["metrics"]
            if (compare["valid"] and metrics["tracking_mae_rad_s"] is not None and
                    metrics["peak_current_a"] is not None and metrics["peak_current_a"]["ratio"] <= 1.05 and
                    not any(r["current_limit_violated"] for r in group)):
                eligible.append((metrics["tracking_mae_rad_s"]["candidate_mean"], m))
        selected[c] = min(eligible)[1] if eligible else None
    best_comparisons, cost_contracts = [], []
    for c, fixed in selected.items():
        if fixed is None:
            cost_contracts.append(dict(case=c, reference=None, equal_budget_admissible=False))
            continue
        comparison_row = comparison(lookup, seeds, c, "adaptive", fixed, dt)
        best_comparisons.append(comparison_row)
        energy_ratios = comparison_row["metrics"]["probe_voltage_energy_v2s"]
        positive_energy = all(lookup[(s, c, fixed)]["probe_voltage_energy_v2s"] > 1e-12 for s in seeds)
        unclipped = all(lookup[(s, c, m)]["probe_clipped_steps"] == 0 for s in seeds for m in ("adaptive", fixed))
        balanced = energy_ratios is not None and all(abs(ratio-1) <= .01 for ratio in energy_ratios["paired_seed_ratios"])
        cost_contracts.append(dict(case=c, reference=fixed, positive_reference_energy=positive_energy,
            unclipped=unclipped, paired_energy_ratios=None if energy_ratios is None else energy_ratios["paired_seed_ratios"],
            equal_budget_admissible=bool(comparison_row["valid"] and positive_energy and unclipped and balanced)))
    screen_cases = []
    for c in ("parameter_drift", "composite"):
        by_fixed = next((r for r in best_comparisons if r["case"] == c), None)
        by_none = next((r for r in comparisons if r["case"] == c and r["candidate"] == "adaptive"), None)
        budget = next((r for r in cost_contracts if r["case"] == c), None)
        usable = by_fixed is not None and by_none is not None and all(
            row["valid"] and all(row["metrics"][metric] is not None for metric in
                ("tracking_mae_rad_s", "peak_current_a", "copper_energy_j", "steady_torque_std_nm"))
            for row in (by_fixed, by_none))
        passed = usable and budget is not None and budget["equal_budget_admissible"]
        if usable:
            passed = passed and by_fixed["metrics"]["tracking_mae_rad_s"]["ratio"] <= .8
            for metric, limit in (("peak_current_a", 1.05), ("copper_energy_j", 1.01), ("steady_torque_std_nm", 1.1)):
                passed = passed and by_none["metrics"][metric]["ratio"] <= limit
        screen_cases.append(dict(case=c, practical_screen_pass=bool(passed)))
    nominal = next((r for r in comparisons if r["case"] == "nominal" and r["candidate"] == "adaptive"), None)
    nominal_pass = nominal is not None and nominal["metrics"]["tracking_mae_rad_s"] is not None and nominal["metrics"]["tracking_mae_rad_s"]["ratio"] <= 1.1
    healthy = all(complete(r, dt) and not r["current_limit_violated"] for r in rows if r["method"] == "adaptive")
    practical_pass = nominal_pass and healthy and all(r["practical_screen_pass"] for r in screen_cases)
    return dict(aggregates=aggregates, vs_no_probe=comparisons, best_fixed_selection=selected,
        vs_best_fixed=best_comparisons, cost_contracts=cost_contracts, screens=screen_cases,
        nominal_pass=bool(nominal_pass), adaptive_all_healthy=healthy, practical_screen_pass=bool(practical_pass),
        seed_clusters=len(seeds), statistically_confirmed=False, holdout_opened=False,
        verdict="TRAINING REQUIRED" if practical_pass else "NO PRACTICAL GAIN UNDER PRESPECIFIED SCREEN",
        inference="paired descriptive pilot; best fixed selected on training only; no novelty/shaft-angle/hardware claim")


def plot(analysis, directory):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11})
    cases = list(dict.fromkeys(r["scenario"] for r in analysis["aggregates"]))
    methods = list(dict.fromkeys(r["method"] for r in analysis["aggregates"]))
    labels = dict(no_probe="Direct adaptive / no probe", d_axis="Fixed d-axis", q_axis="Fixed q-axis",
                  paired="Fixed paired", cyclic="Fixed cyclic", adaptive="Information-selected")
    colors, hatches = ["white", ".85", ".7", ".5", ".3", ".1"], ["//", "", "..", "xx", "", ""]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.1))
    fig.subplots_adjust(left=.07, right=.985, bottom=.2, top=.73, wspace=.29)
    for ax, metric, title in zip(axes, ("tracking_mae_rad_s", "steady_torque_std_nm"), ("Speed MAE (rad/s)", "Steady torque SD (Nm)")):
        for j, m in enumerate(methods):
            values = [next(r[metric] for r in analysis["aggregates"] if r["scenario"] == c and r["method"] == m) for c in cases]
            ax.bar(np.arange(len(cases))+(j-2.5)*.14, [np.nan if v is None else v for v in values], width=.13,
                   color=colors[j], hatch=hatches[j], edgecolor="black", label=labels[m])
        ax.set_xticks(range(len(cases)), [c.replace("_", "\n") for c in cases])
        ax.set_ylabel(title)
        ax.grid(axis="y", alpha=.2)
        ax.set_axisbelow(True)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(.5, .925), ncol=3, frameon=False)
    fig.suptitle("Control-relevant probe selection: actual closed-loop pilot", y=.98)
    fig.savefig(directory/"pilot.png", dpi=180)
    fig.savefig(directory/"pilot.svg")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    path = args.directory/"results.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    analysis = analyze(result)
    if not all(Path(p).exists() and hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in result["source_sha256"].items()):
        raise RuntimeError("frozen experiment source hashes no longer match")
    from tools.study_parameter_adaptive_speed import DEFAULT_BUNDLE
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != result["bundle_sha256"]:
        raise RuntimeError("input bundle hash changed")
    analysis["provenance"] = dict(raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source_match=True,
        bundle_match=True, analyzer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.directory/"analysis.json").write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding="utf-8")
    with (args.directory/"aggregate.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(analysis["aggregates"][0]))
        writer.writeheader()
        writer.writerows(analysis["aggregates"])
    lines = ["# Control-relevant probe selection pilot", "", analysis["verdict"], "",
        f"{len(result['rows'])} trajectories, {analysis['seed_clusters']} paired seeds: exploratory, NOT confirmed.",
        "Direct joint parameter EKF/FOC and training-selected fixed probes are the strong references.", "",
        "| Case | Adaptive reference | Speed MAE change % | Peak change % | Copper change % | Torque SD change % |",
        "|---|---|---:|---:|---:|---:|"]
    for r in analysis["vs_no_probe"]+analysis["vs_best_fixed"]:
        if r["candidate"] != "adaptive":
            continue
        values = [r["metrics"][k] for k in ("tracking_mae_rad_s", "peak_current_a", "copper_energy_j", "steady_torque_std_nm")]
        changes = ["invalid" if v is None else f"{100*(v['ratio']-1):.2f}" for v in values]
        lines.append(f"| {r['case']} | {r['reference']} | "+" | ".join(changes)+" |")
    lines += ["", "Realized probe-budget admissibility (per-seed energy within1%, no clipping):", "```json",
        json.dumps(analysis["cost_contracts"], indent=2), "```", "",
        "All arms, failures/current breaches, recovery censoring, physical costs, word counts and runtimes are in JSON/CSV.",
        "Voltage norm-squared timeV2s is NOT electrical energyJ. Forecast constraints are not actual safety proof.",
        "Best fixed selection is on these training seeds; no held-out seeds opened and no significance assertion.",
        "Averaged-voltage study: NOT gate-level coded PWM, absolute shaft-angle proof or hardware readiness."]
    (args.directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    plot(analysis, args.directory)
    print(json.dumps(dict(verdict=analysis["verdict"], selected=analysis["best_fixed_selection"],
                         screens=analysis["screens"], provenance=analysis["provenance"])))


if __name__ == "__main__":
    main()
