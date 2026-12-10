"""Causal plan audit and common-seed control screen against strong fixed80Hz."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from control.conditional_spectral_commissioning import MODES, choose_candidate
from tools.analyze_control_relevant_probe import complete
from tools.analyze_leakage_commissioning import derive


CASES = ("nominal", "parameter_drift", "composite", "slow_composite")
METRICS = ("tracking_mae_rad_s", "late_speed_mae_trace_rad_s", "peak_current_a", "copper_energy_j",
           "steady_torque_std_nm", "actual_flux_peak_wb", "prediction_residual_rms_a", "runtime_s", "preview_runtime_s")
EXPECTED_SETTINGS = dict(dt_s=.0001, duration_s=2.5, torque_limit_nm=.6, rs_process_density=1e-5,
    current_reference_limit_a=1.25, prediction_limit_a=1.25, actual_current_envelope_a=1.35,
    block_steps=1000, interval_steps=[3000, 13000], flux_relative_amplitude=.05,
    candidate_frequencies_hz=[10, 40, 80], parameter_scales=[.2]*4)


def analyze(result, nominal):
    seeds, cases, raw = (result[k] for k in ("seeds", "cases", "rows"))
    if (result["stage"] != "exploratory conditional spectral commissioning" or result["methods"] != list(MODES)
            or result["confirmation_holdout_opened"] or result["settings"] != EXPECTED_SETTINGS
            or not seeds or cases != list(CASES) or len(set(seeds)) != len(seeds)
            or not all(108200 <= s < 108210 for s in seeds)):
        raise ValueError("registered spectral factorial changed")
    keys = {(r["seed"], r["scenario"], r["method"]) for r in raw}
    if len(keys) != len(raw) or keys != {(s, c, m) for s in seeds for c in cases for m in MODES}:
        raise ValueError("complete unique common-seed factorial required")
    rows = derive(result, nominal)
    lookup = {(r["seed"], r["scenario"], r["method"]): r for r in rows}
    dt = result["settings"]["dt_s"]
    for s in seeds:
        for c in cases:
            reference = lookup[(s, c, "fixed80")]
            for m in MODES:
                r = lookup[(s, c, m)]
                for k in ("actual_initial_parameters", "load_start_s", "load_level_nm", "duration_s"):
                    if r[k] != reference[k]:
                        raise ValueError("physical common-seed pairing changed")
                if (r["spectral_mode"] != m or r["profile"] != "none" or not r["projection_enabled"]
                        or r["probe_voltage_energy_v2s"] != 0. or r["current_reference_limit_a"] != 1.25
                        or r["prediction_limit_a"] != 1.25 or r["actual_current_envelope_a"] != 1.35
                        or r["torque_limit_nm"] != .6 or r["rs_process_density"] != 1e-5
                        or r["duration_s"] != 2.5
                        or r["base_method"] != "joint_coupled"
                        or r["actual_current_envelope_violated"] != (r["peak_current_a"] > 1.35)
                        or bool(r["actual_envelope_breach_steps"]) != r["actual_current_envelope_violated"]
                        or r["prediction_residual_steps"] != r["completed_steps"]
                        or (r["filter_infeasible_events"] and r["failure"] is None)):
                    raise ValueError("common constraints/reference/observer metadata changed")
                decisions = r["spectral_decisions"]
                if complete(r, dt):
                    if ([d["start_step"] for d in decisions] != list(range(3000, 13000, 1000))
                            or not np.isclose(r["flux_reference_norm_budget_wb2s"], 0. if m == "fixed0" else .000153125,
                                rtol=1e-9, atol=1e-12) or abs(r["flux_reference_deviation_integral_wbs"]) > 1e-10
                            or r["max_flux_reference_deviation_wb"] > .0175+1e-12):
                        raise ValueError("complete zero-mean/RMS block contract changed")
                for d in decisions:
                    if not np.isclose(d["time_s"], d["start_step"]*dt, rtol=0., atol=1e-10):
                        raise ValueError("causal boundary timestamp changed")
                    if m.startswith("fixed"):
                        if d["selected_frequency_hz"] != int(m[5:]) or d["candidates"]:
                            raise ValueError("fixed spectral reference changed")
                    else:
                        if [p["frequency_hz"] for p in d["candidates"]] != [10, 40, 80]:
                            raise ValueError("complete candidate forecast set required")
                        for p in d["candidates"]:
                            if p["failure"] is not None:
                                continue
                            fisher, mapping = np.asarray(p["conditional_fisher"]), np.asarray(p["command_map"])
                            if (fisher.shape != (4, 4) or mapping.shape != (2, 4)
                                    or not np.all(np.isfinite(fisher)) or not np.all(np.isfinite(mapping))
                                    or not np.allclose(fisher, fisher.T) or np.linalg.eigvalsh(fisher).min() < -1e-8*max(1., np.trace(fisher))):
                                raise ValueError("finite PSD four-target Fisher and command map required")
                            posterior = np.linalg.solve(np.eye(4)+fisher, np.eye(4))
                            if (not np.isclose(p["information_score"], np.trace(posterior), rtol=1e-8, atol=1e-10)
                                    or not np.isclose(p["command_risk_v2"], np.trace(mapping@posterior@mapping.T), rtol=1e-8, atol=1e-10)):
                                raise ValueError("recorded score does not match conditional information/command map")
                        if d["selected_frequency_hz"] != choose_candidate(d["candidates"], m):
                            raise ValueError("choice differs from registered causal risk score")
                if r["forecast_failures"] != sum(p["failure"] is not None for d in decisions for p in d["candidates"]):
                    raise ValueError("forecast failures hidden")
    comparisons, aggregates = [], []
    for c in cases:
        for m in MODES:
            group = [lookup[(s, c, m)] for s in seeds]
            valid = all(complete(r, dt) for r in group)
            aggregate = dict(scenario=c, method=m, complete=valid,
                failures=sum(r["failure"] is not None for r in group),
                forecast_failures=sum(r["forecast_failures"] for r in group),
                envelope_breaches=sum(r["actual_current_envelope_violated"] for r in group),
                choices_10=sum(d["selected_frequency_hz"] == 10 for r in group for d in r["spectral_decisions"]),
                choices_40=sum(d["selected_frequency_hz"] == 40 for r in group for d in r["spectral_decisions"]),
                choices_80=sum(d["selected_frequency_hz"] == 80 for r in group for d in r["spectral_decisions"]))
            for k in METRICS:
                aggregate[k] = float(np.mean([r[k] for r in group])) if valid and all(r[k] is not None and np.isfinite(r[k]) for r in group) else None
            aggregates.append(aggregate)
        for candidate in ("adaptive_information", "adaptive_command"):
            for reference in ("fixed0", "fixed10", "fixed40", "fixed80", "adaptive_information"):
                if candidate == reference:
                    continue
                a, b = ([lookup[(s, c, m)] for s in seeds] for m in (candidate, reference))
                valid = all(complete(r, dt) for r in a+b)
                metrics = {}
                for k in METRICS:
                    av, bv = [r[k] for r in a], [r[k] for r in b]
                    finite = valid and all(v is not None and np.isfinite(v) for v in av+bv)
                    am, bm = (float(np.mean(v)) for v in (av, bv)) if finite else (None, None)
                    metrics[k] = (dict(candidate_mean=am, reference_mean=bm, ratio=am/bm if bm else None,
                        difference=am-bm, paired_seed_differences=[x-y for x, y in zip(av, bv)]) if finite else None)
                costs = valid and all(metrics[k] is not None and metrics[k]["ratio"] is not None and metrics[k]["ratio"] <= bound
                    for k, bound in (("late_speed_mae_trace_rad_s", 1.05), ("peak_current_a", 1.05),
                        ("copper_energy_j", 1.01), ("steady_torque_std_nm", 1.1), ("actual_flux_peak_wb", 1.05)))
                costs = bool(costs and all(not r["actual_current_envelope_violated"] and not r["current_limit_violated"]
                    and r["filter_infeasible_events"] == 0 and r["probe_clipped_steps"] == 0 for r in a))
                comparisons.append(dict(case=c, candidate=candidate, reference=reference, valid=valid,
                    metrics=metrics, costs_pass=costs, point_control_screen_pass=bool(costs and
                        metrics["tracking_mae_rad_s"] is not None and metrics["tracking_mae_rad_s"]["ratio"] <= .8)))
    screens = {}
    for candidate in ("adaptive_information", "adaptive_command"):
        selected = [r for r in comparisons if r["candidate"] == candidate and r["reference"] == "fixed80"]
        degraded = [r for r in selected if r["case"] in ("parameter_drift", "composite")]
        nom = next((r for r in selected if r["case"] == "nominal"), None)
        nom_ok = nom is not None and nom["metrics"]["tracking_mae_rad_s"] is not None and nom["metrics"]["tracking_mae_rad_s"]["ratio"] <= 1.1
        screens[candidate] = bool(nom_ok and len(degraded) == 2 and all(r["point_control_screen_pass"] for r in degraded))
    return dict(comparisons=comparisons, aggregates=aggregates, practical_screens=screens,
        seed_clusters=len(seeds), statistically_confirmed=False, holdout_opened=False,
        verdict="TWO-SEED TRAINING PILOT: NO NOVELTY OR FINAL CONFIRMATION",
        contract="strong fixed80 references, causal estimated local risk only; complete reference budgets, all failed/rejected cells retained")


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
    a = analyze(result, nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8"))))
    a["provenance"] = dict(raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source_match=True,
        bundle_match=True, analyzer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.directory/"analysis.json").write_text(json.dumps(a, indent=2, allow_nan=False), encoding="utf-8")
    with (args.directory/"aggregate.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(a["aggregates"][0]))
        writer.writeheader()
        writer.writerows(a["aggregates"])
    lines = ["# Conditional spectral commissioning pilot", "", a["verdict"],
        f"Practical screens versus fixed80:{a['practical_screens']}.", "",
        "| Case | Adaptive method | Dense MAE change vs80,% | Peak change,% | Torque SD change,% | Costs pass |",
        "|---|---|---:|---:|---:|---|"]
    for r in a["comparisons"]:
        if r["reference"] != "fixed80":
            continue
        values = [r["metrics"][k] for k in ("tracking_mae_rad_s", "peak_current_a", "steady_torque_std_nm")]
        text = ["invalid" if v is None or v["ratio"] is None else f"{100*(v['ratio']-1):.2f}" for v in values]
        lines.append(f"| {r['case']} | {r['candidate']} | "+" | ".join(text)+f" | {r['costs_pass']} |")
    lines += ["", "All fixed spectra and information-only ablation retained. No case oracle/true shaft angle/future physical state.",
        "Reference budgets are equal, not total electrical losses. Command-risk/Fisher proxies are not a tracking or calibration theorem."]
    (args.directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(json.dumps(dict(screens=a["practical_screens"], provenance=a["provenance"])))


if __name__ == "__main__":
    main()
