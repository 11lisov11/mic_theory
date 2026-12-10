"""Separate identification/cost screening from useful closed-loop control gain."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from control.leakage_adaptive_induction_ekf import motor_from_logs
from control.leakage_commissioning_burst import PROFILES
from tools.analyze_control_relevant_probe import complete


SHORT = ("preflux_100ms", "ramp_100ms", "late_100ms", "posterior_100ms")
METRICS = ("final_leakage_relative_error", "late_speed_mae_trace_rad_s", "tracking_mae_rad_s",
           "peak_current_a", "copper_energy_j", "steady_torque_std_nm", "steady_current_std_a",
           "probe_voltage_energy_v2s", "runtime_s")


def first_sustained_identification(times, errors, *, tolerance=.02, duration=.1):
    start = None
    for time, error in zip(times, errors):
        if error <= tolerance:
            start = time if start is None else start
            if time-start >= duration-1e-12:
                return float(start)
        else:
            start = None
    return None


def derive(result, nominal):
    keys = {(r["seed"], r["scenario"], r["method"]) for r in result["rows"]}
    trace_lookup = {(r["seed"], r["scenario"], r["method"]): r["trace"] for r in result["traces"]}
    if len(trace_lookup) != len(result["traces"]) or set(trace_lookup) != keys:
        raise ValueError("complete unique trace pairing required")
    derived = []
    dt = result["settings"]["dt_s"]
    for row in result["rows"]:
        enriched = dict(row)
        trace = trace_lookup[(row["seed"], row["scenario"], row["method"])]
        valid = complete(row, dt)
        if valid:
            expected = 1+(row["completed_steps"]-1)//50
            if len(trace) != expected or not np.allclose([r["time_s"] for r in trace],
                np.arange(expected)*50*dt+dt, rtol=0., atol=1e-10):
                raise ValueError("complete trace must retain the declared five-ms grid")
            late = [abs(r["speed_true"]-r["speed_reference"]) for r in trace if r["time_s"] >= 1.7]
            if not late or not np.all(np.isfinite(late)):
                raise ValueError("finite late speed samples required")
            # True motor quantities are consumed HERE for evaluation only.
            actual = row["actual_initial_parameters"]
            true_leakage = actual["ls"]-actual["lm"]**2/actual["lr"]
            errors = [abs(motor_from_logs(nominal, r["parameter_logs"]).leakage/true_leakage-1.) for r in trace]
            enriched.update(final_leakage_relative_error=abs(row["estimated_motor"]["leakage"]/true_leakage-1.),
                late_speed_mae_trace_rad_s=float(np.mean(late)),
                leakage_identification_s=first_sustained_identification([r["time_s"] for r in trace], errors))
        else:
            enriched.update(final_leakage_relative_error=None, late_speed_mae_trace_rad_s=None, leakage_identification_s=None)
        derived.append(enriched)
    return derived


def compare(lookup, seeds, case, candidate, reference, dt):
    a, b = ([lookup[(s, case, m)] for s in seeds] for m in (candidate, reference))
    valid = all(complete(r, dt) for r in a+b)
    metrics = {}
    for key in METRICS:
        av, bv = [r[key] for r in a], [r[key] for r in b]
        usable = valid and all(v is not None and np.isfinite(v) for v in av+bv)
        metrics[key] = (dict(candidate_mean=float(np.mean(av)), reference_mean=float(np.mean(bv)),
            ratio=float(np.mean(av)/max(float(np.mean(bv)), 1e-12)),
            paired_seed_ratios=(np.array(av)/np.maximum(bv, 1e-12)).tolist()) if usable else None)
    return dict(case=case, candidate=candidate, reference=reference, valid=valid, metrics=metrics)


def cost_pass(comparison, group, dt):
    keys_limits = (("late_speed_mae_trace_rad_s", 1.05), ("peak_current_a", 1.05),
                   ("copper_energy_j", 1.01), ("steady_torque_std_nm", 1.1))
    return (comparison["valid"] and all(comparison["metrics"][key] is not None and
            comparison["metrics"][key]["ratio"] <= limit for key, limit in keys_limits)
            and all(complete(r, dt) and not r["current_limit_violated"] and r["probe_clipped_steps"] == 0
                    and r["probe_voltage_energy_v2s"] <= 1.6+1e-8 for r in group))


def analyze(result, nominal):
    seeds, cases, methods, raw = (result[k] for k in ("seeds", "cases", "methods", "rows"))
    if (methods != list(PROFILES) or not seeds or not cases or len(set(seeds)) != len(seeds)
            or len(set(cases)) != len(cases) or result["stage"] != "exploratory leakage commissioning"
            or result["confirmation_holdout_opened"]):
        raise ValueError("frozen exploratory commissioning contract changed")
    keys = {(r["seed"], r["scenario"], r["method"]) for r in raw}
    if len(keys) != len(raw) or keys != {(s, c, m) for s in seeds for c in cases for m in methods}:
        raise ValueError("incomplete or duplicate common-seed grid")
    rows = derive(result, nominal)
    lookup = {(r["seed"], r["scenario"], r["method"]): r for r in rows}
    dt = result["settings"]["dt_s"]
    for s in seeds:
        for c in cases:
            ref = lookup[(s, c, "none")]
            for m in methods:
                row = lookup[(s, c, m)]
                for key in ("actual_initial_parameters", "load_start_s", "load_level_nm", "duration_s"):
                    if row[key] != ref[key]:
                        raise ValueError("physical exogenous pairing changed")
                if row["base_method"] != "joint_coupled" or row["torque_limit_nm"] != .6:
                    raise ValueError("strong direct adaptive reference changed")
                if m == "none" and row["probe_voltage_energy_v2s"] != 0.:
                    raise ValueError("unprobed reference received extra excitation")
    comparisons = [compare(lookup, seeds, c, m, "none", dt) for c in cases for m in methods if m != "none"]
    aggregates = []
    for c in cases:
        for m in methods:
            group = [lookup[(s, c, m)] for s in seeds]
            valid = all(complete(r, dt) for r in group)
            summary = dict(scenario=c, method=m, complete=valid, failures=sum(r["failure"] is not None for r in group),
                current_breaches=sum(r["current_limit_violated"] for r in group),
                recovery_censored=sum(r["recovery_s"] is None for r in group),
                identification_censored=sum(r["leakage_identification_s"] is None for r in group),
                clipped_steps=sum(r["probe_clipped_steps"] for r in group),
                identification_times_s=[r["leakage_identification_s"] for r in group],
                burst_starts_s=[r["burst_start_s"] for r in group])
            for key in METRICS:
                values = [r[key] for r in group]
                summary[key] = float(np.mean(values)) if valid and all(v is not None and np.isfinite(v) for v in values) else None
            aggregates.append(summary)
    primary = []
    best_fixed = {}
    for c in cases:
        eligible = []
        for m in SHORT:
            comparison = next(r for r in comparisons if r["case"] == c and r["candidate"] == m)
            group = [lookup[(s, c, m)] for s in seeds]
            costs = cost_pass(comparison, group, dt)
            error = comparison["metrics"]["final_leakage_relative_error"]
            id_pass = costs and error is not None and error["candidate_mean"] <= .02 and error["ratio"] <= .2
            control = costs and comparison["metrics"]["tracking_mae_rad_s"] is not None and comparison["metrics"]["tracking_mae_rad_s"]["ratio"] <= .8
            primary.append(dict(case=c, candidate=m, identification_cost_screen=bool(id_pass),
                control_screen=bool(control), costs_pass=bool(costs)))
            if m != "posterior_100ms" and costs and error is not None:
                eligible.append((error["candidate_mean"], m))
        best_fixed[c] = min(eligible)[1] if eligible else None
    scheduling = []
    for c, fixed in best_fixed.items():
        if fixed is None:
            scheduling.append(dict(case=c, reference=None, equal_budget_admissible=False))
            continue
        r = compare(lookup, seeds, c, "posterior_100ms", fixed, dt)
        energy = r["metrics"]["probe_voltage_energy_v2s"]
        positive = all(lookup[(s, c, fixed)]["probe_voltage_energy_v2s"] > 1e-12 for s in seeds)
        unclipped = all(lookup[(s, c, m)]["probe_clipped_steps"] == 0 for s in seeds for m in (fixed, "posterior_100ms"))
        r["equal_budget_admissible"] = bool(r["valid"] and positive and unclipped and energy is not None and
                                            all(abs(v-1) <= .01 for v in energy["paired_seed_ratios"]))
        scheduling.append(r)
    method_screens = []
    for m in SHORT:
        nominal_comparison = next((r for r in comparisons if r["case"] == "nominal" and r["candidate"] == m), None)
        nominal_pass = nominal_comparison is not None and nominal_comparison["metrics"]["late_speed_mae_trace_rad_s"] is not None and nominal_comparison["metrics"]["late_speed_mae_trace_rad_s"]["ratio"] <= 1.1
        healthy = all(complete(r, dt) and not r["current_limit_violated"] and r["probe_clipped_steps"] == 0 for r in rows if r["method"] == m)
        degraded = [next((r for r in primary if r["case"] == c and r["candidate"] == m), None) for c in ("parameter_drift", "composite")]
        id_pass = nominal_pass and healthy and all(r is not None and r["identification_cost_screen"] for r in degraded)
        control_pass = nominal_pass and healthy and all(r is not None and r["control_screen"] for r in degraded)
        method_screens.append(dict(method=m, identification_cost_pass=bool(id_pass), control_gain_pass=bool(control_pass)))
    return dict(aggregates=aggregates, comparisons=comparisons, per_case_screens=primary, method_screens=method_screens,
        best_fixed_selection=best_fixed, posterior_vs_best_fixed=scheduling,
        seed_clusters=len(seeds), statistically_confirmed=False, holdout_opened=False,
        verdict="IDENTIFICATION/COST CANDIDATE; TRAINING REQUIRED" if any(r["identification_cost_pass"] for r in method_screens)
            else "MIXED / NO PRESPECIFIED IDENTIFICATION-COST PASS",
        contract="identification and control hypotheses reported separately; late speed MAE sampled every5ms")


def plot(analysis, directory):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11})
    cases = list(dict.fromkeys(r["scenario"] for r in analysis["aggregates"]))
    labels = ["No probe", "Continuous", "Preflux 100ms", "Ramp 100ms", "Late 100ms", "Posterior 100ms"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.1))
    fig.subplots_adjust(left=.075, right=.985, bottom=.2, top=.73, wspace=.28)
    for ax, metric, title, scale in zip(axes, ("final_leakage_relative_error", "late_speed_mae_trace_rad_s"),
        ("Final leakage error (%)", "Late speed MAE, 5ms samples (rad/s)"), (100., 1.)):
        for j, m in enumerate(PROFILES):
            values = [next(r[metric] for r in analysis["aggregates"] if r["scenario"] == c and r["method"] == m) for c in cases]
            ax.bar(np.arange(len(cases))+(j-2.5)*.14, [np.nan if v is None else scale*v for v in values], width=.13,
                color=["white", ".85", ".7", ".5", ".3", ".1"][j], hatch=["//", "", "..", "xx", "", ""][j],
                edgecolor="black", label=labels[j])
        ax.set_xticks(range(len(cases)), [c.replace("_", "\n") for c in cases])
        ax.set_ylabel(title)
        ax.grid(axis="y", alpha=.2)
        ax.set_axisbelow(True)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(.5, .925), ncol=3, frameon=False)
    fig.suptitle("Finite leakage commissioning: identification versus control", y=.98)
    fig.savefig(directory/"pilot.png", dpi=180)
    fig.savefig(directory/"pilot.svg")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    path = args.directory/"results.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in result["source_sha256"].items()):
        raise RuntimeError("frozen sources changed")
    from tools.study_parameter_adaptive_speed import DEFAULT_BUNDLE, nominal_motor
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != result["bundle_sha256"]:
        raise RuntimeError("bundle changed")
    nominal = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    analysis = analyze(result, nominal)
    analysis["provenance"] = dict(raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source_match=True,
        bundle_match=True, analyzer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.directory/"analysis.json").write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding="utf-8")
    with (args.directory/"aggregate.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(analysis["aggregates"][0]))
        writer.writeheader()
        writer.writerows(analysis["aggregates"])
    lines = ["# Finite leakage commissioning pilot", "", analysis["verdict"], "",
        f"{len(result['rows'])} trajectories, {analysis['seed_clusters']} paired seeds; NOT confirmed.",
        "Identification/cost screening is distinct from a useful new control law.", "",
        "| Case | Profile | Final leakage error % | Late sampled MAE rad/s | Input norm budget V2s |",
        "|---|---|---:|---:|---:|"]
    for r in analysis["aggregates"]:
        error, late = r["final_leakage_relative_error"], r["late_speed_mae_trace_rad_s"]
        values = ["invalid" if error is None else f"{100*error:.3f}", "invalid" if late is None else f"{late:.4f}",
                  "invalid" if r["probe_voltage_energy_v2s"] is None else f"{r['probe_voltage_energy_v2s']:.3f}"]
        lines.append(f"| {r['scenario']} | {r['method']} | "+" | ".join(values)+" |")
    lines += ["", "Prespecified method screens:", "```json", json.dumps(analysis["method_screens"], indent=2), "```", "",
        "Full costs, dense MAE, censoring, sampled identification times and equal-budget fixed comparisons are in JSON/CSV.",
        "No parameter/covariance/Q was frozen. Posterior trigger is a heuristic, not calibrated identifiability.",
        "Input norm budget V2s is not electrical energyJ. All policies remain current/command-voltage only.",
        "Two-seed pilot, no holdout/novelty/absolute-angle/hardware claim."]
    (args.directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    plot(analysis, args.directory)
    print(json.dumps(dict(verdict=analysis["verdict"], method_screens=analysis["method_screens"], provenance=analysis["provenance"])))


if __name__ == "__main__":
    main()
