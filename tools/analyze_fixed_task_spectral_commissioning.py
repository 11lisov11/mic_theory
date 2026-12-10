"""Strict fresh-seed pilot audit; local task risk is not a control certificate."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from control.conditional_spectral_commissioning import choose_candidate
from control.fixed_task_spectral_commissioning import choose_fixed_task
from tools.analyze_conditional_spectral_commissioning import CASES, METRICS, EXPECTED_SETTINGS
from tools.analyze_control_relevant_probe import complete
from tools.analyze_leakage_commissioning import derive

MODES = ("fixed80", "adaptive_information", "adaptive_command", "adaptive_common_command")
STAGE = "exploratory common-task spectral commissioning"


def check_decision(decision, mode, dt):
    if not np.isclose(decision["time_s"], decision["start_step"]*dt, rtol=0., atol=1e-10):
        raise ValueError("causal timestamp changed")
    candidates = decision["candidates"]
    if mode == "fixed80":
        if decision["selected_frequency_hz"] != 80 or candidates:
            raise ValueError("strong fixed80 arm changed")
        return
    if [p["frequency_hz"] for p in candidates] != [10, 40, 80]:
        raise ValueError("all three forecasts must remain recorded")
    for p in candidates:
        if p["failure"] is not None:
            continue
        fisher, mapping = np.asarray(p["conditional_fisher"]), np.asarray(p["command_map"])
        if (fisher.shape != (4, 4) or mapping.shape != (2, 4)
                or not np.all(np.isfinite(fisher)) or not np.all(np.isfinite(mapping))
                or not np.allclose(fisher, fisher.T)
                or np.linalg.eigvalsh(fisher).min() < -1e-8*max(1., np.trace(fisher))):
            raise ValueError("finite PSD four-target forecast required")
        posterior = np.linalg.solve(np.eye(4)+fisher, np.eye(4))
        if (not np.isclose(p["information_score"], np.trace(posterior), rtol=1e-8, atol=1e-10)
                or not np.isclose(p["command_risk_v2"], np.trace(mapping@posterior@mapping.T), rtol=1e-8, atol=1e-10)):
            raise ValueError("recorded own-task score corrupted")
    if mode == "adaptive_common_command":
        if decision.get("task_frequency_hz") != 80:
            raise ValueError("common task reference changed")
        if decision.get("planning_failure") is not None:
            if decision["selected_frequency_hz"] is not None:
                raise ValueError("failed planner cannot select a command")
            try:
                choose_fixed_task(candidates)
            except ValueError:
                return
            raise ValueError("planner failure unsupported by saved forecasts")
        selected, checked = choose_fixed_task(candidates)
        for saved, expected in zip(candidates, checked):
            if expected["fixed_task_risk_v2"] is None:
                if saved.get("fixed_task_risk_v2") is not None:
                    raise ValueError("failed forecast has risk")
            elif not np.isclose(saved.get("fixed_task_risk_v2", np.nan), expected["fixed_task_risk_v2"], rtol=1e-8, atol=1e-10):
                raise ValueError("common G80 task score corrupted")
    else:
        selected = choose_candidate(candidates, mode)
    if decision["selected_frequency_hz"] != selected:
        raise ValueError("choice differs from frozen causal score")


def analyze(result, nominal):
    seeds, cases, raw = (result[k] for k in ("seeds", "cases", "rows"))
    if (result["stage"] != STAGE or result["methods"] != list(MODES) or seeds != [108202, 108203]
            or cases != list(CASES) or result["settings"] != dict(EXPECTED_SETTINGS, task_frequency_hz=80)
            or result["confirmation_holdout_opened"] or result["hardware_claim"] or result["novelty_claim"]):
        raise ValueError("registered fresh-seed factorial changed")
    keys = {(r["seed"], r["scenario"], r["method"]) for r in raw}
    if len(keys) != len(raw) or keys != {(s, c, m) for s in seeds for c in cases for m in MODES}:
        raise ValueError("complete unique common-seed grid required")
    rows = derive(result, nominal)
    lookup = {(r["seed"], r["scenario"], r["method"]): r for r in rows}
    dt = result["settings"]["dt_s"]
    for s in seeds:
        for c in cases:
            reference = lookup[(s, c, "fixed80")]
            for m in MODES:
                r = lookup[(s, c, m)]
                if any(r[k] != reference[k] for k in ("actual_initial_parameters", "load_start_s", "load_level_nm", "duration_s")):
                    raise ValueError("physical pairing changed")
                expected = dict(spectral_mode=m, profile="none", projection_enabled=True,
                    probe_voltage_energy_v2s=0., current_reference_limit_a=1.25, prediction_limit_a=1.25,
                    actual_current_envelope_a=1.35, torque_limit_nm=.6, rs_process_density=1e-5,
                    duration_s=2.5, base_method="joint_coupled")
                if any(r[k] != v for k, v in expected.items()):
                    raise ValueError("reference constraints changed")
                if (r["actual_current_envelope_violated"] != (r["peak_current_a"] > 1.35)
                        or bool(r["actual_envelope_breach_steps"]) != r["actual_current_envelope_violated"]
                        or r["prediction_residual_steps"] != r["completed_steps"]
                        or (r["filter_infeasible_events"] and r["failure"] is None)):
                    raise ValueError("physical failures/residual coverage hidden")
                decisions = r["spectral_decisions"]
                if complete(r, dt) and ([d["start_step"] for d in decisions] != list(range(3000, 13000, 1000))
                        or not np.isclose(r["flux_reference_norm_budget_wb2s"], .000153125, rtol=1e-9, atol=1e-12)
                        or abs(r["flux_reference_deviation_integral_wbs"]) > 1e-10
                        or r["max_flux_reference_deviation_wb"] > .0175+1e-12):
                    raise ValueError("complete equal-budget zero-mean block contract changed")
                for d in decisions:
                    check_decision(d, m, dt)
                if r["forecast_failures"] != sum(p["failure"] is not None for d in decisions for p in d["candidates"]):
                    raise ValueError("forecast failures hidden")
                if m == "adaptive_common_command":
                    failures = sum(d["planning_failure"] is not None for d in decisions)
                    if r["planning_failures"] != failures or (failures and r["failure"] is None):
                        raise ValueError("planner stop hidden")
    aggregates, comparisons = [], []
    for c in cases:
        for m in MODES:
            group = [lookup[(s, c, m)] for s in seeds]
            valid = all(complete(r, dt) for r in group)
            aggregate = dict(scenario=c, method=m, complete=valid, failures=sum(r["failure"] is not None for r in group),
                envelope_breaches=sum(r["actual_current_envelope_violated"] for r in group),
                forecast_failures=sum(r["forecast_failures"] for r in group))
            for f in (10, 40, 80):
                aggregate[f"choices_{f}"] = sum(d["selected_frequency_hz"] == f for r in group for d in r["spectral_decisions"])
            for k in METRICS:
                aggregate[k] = float(np.mean([r[k] for r in group])) if valid and all(r[k] is not None and np.isfinite(r[k]) for r in group) else None
            aggregates.append(aggregate)
        for candidate in MODES[1:]:
            references = ("fixed80",) if candidate != "adaptive_common_command" else MODES[:3]
            for reference in references:
                a, b = ([lookup[(s, c, m)] for s in seeds] for m in (candidate, reference))
                valid = all(complete(r, dt) for r in a+b)
                metrics = {}
                for k in METRICS:
                    av, bv = [r[k] for r in a], [r[k] for r in b]
                    finite = valid and all(v is not None and np.isfinite(v) for v in av+bv)
                    am, bm = (float(np.mean(v)) for v in (av, bv)) if finite else (None, None)
                    metrics[k] = dict(candidate_mean=am, reference_mean=bm, ratio=am/bm if bm else None,
                        difference=am-bm, paired_seed_differences=[x-y for x, y in zip(av, bv)]) if finite else None
                costs = valid and all(metrics[k] is not None and metrics[k]["ratio"] is not None and metrics[k]["ratio"] <= bound
                    for k, bound in (("late_speed_mae_trace_rad_s", 1.05), ("peak_current_a", 1.05),
                        ("copper_energy_j", 1.01), ("steady_torque_std_nm", 1.1), ("actual_flux_peak_wb", 1.05)))
                costs = bool(costs and all(not r["actual_current_envelope_violated"] and not r["current_limit_violated"]
                    and r["filter_infeasible_events"] == 0 and r["probe_clipped_steps"] == 0 for r in a))
                comparisons.append(dict(case=c, candidate=candidate, reference=reference, valid=valid,
                    metrics=metrics, costs_pass=costs, point_control_screen_pass=bool(costs and
                        metrics["tracking_mae_rad_s"] is not None and metrics["tracking_mae_rad_s"]["ratio"] <= .8)))
    screens = {}
    for candidate in MODES[1:]:
        selected = [r for r in comparisons if r["candidate"] == candidate and r["reference"] == "fixed80"]
        nominal = next(r for r in selected if r["case"] == "nominal")
        degraded = [r for r in selected if r["case"] in ("parameter_drift", "composite")]
        screens[candidate] = bool(nominal["metrics"]["tracking_mae_rad_s"] is not None
            and nominal["metrics"]["tracking_mae_rad_s"]["ratio"] <= 1.1
            and all(r["point_control_screen_pass"] for r in degraded))
    return dict(comparisons=comparisons, aggregates=aggregates, practical_screens=screens,
        seed_clusters=len(seeds), statistically_confirmed=False, holdout_opened=False,
        verdict="FRESH TWO-SEED ABLATION ONLY; NO FINAL CONFIRMATION OR NOVELTY")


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
    analysis = analyze(result, nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8"))))
    analysis["provenance"] = dict(raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source_match=True,
        bundle_match=True, analyzer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.directory/"analysis.json").write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding="utf-8")
    with (args.directory/"aggregate.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(analysis["aggregates"][0]))
        writer.writeheader()
        writer.writerows(analysis["aggregates"])
    print(json.dumps(dict(screens=analysis["practical_screens"], provenance=analysis["provenance"])))


if __name__ == "__main__":
    main()
