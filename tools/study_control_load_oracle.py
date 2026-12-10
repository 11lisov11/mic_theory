"""Paired audit of exact-load-torque leakage after suppressing plant state."""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import run_safe_neural_horizon_pwm_study as study
from tools.analyze_control_feedback_oracle import analyze_paired
from tools.study_control_feedback_oracle import SOURCE_PATHS, _run_trial


POLICIES = ("load_known", "load_hidden")
SCENARIOS = ("load_step", "rs_error")
AUDIT_SOURCES = (*SOURCE_PATHS, "tools/analyze_control_feedback_oracle.py",
                 "tools/study_control_load_oracle.py")


def _hashes() -> dict[str, str]:
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in AUDIT_SOURCES}


def _arm(*, policy: str, label: str, horizon: int, feedback_period: int,
         scenario: str, seed: int, steps: int, base_motor: object,
         inverter: object) -> dict:
    if policy not in POLICIES:
        raise ValueError(policy)
    original_factory = study._controller
    requested_nonzero = 0
    delivered_nonzero = 0

    def mask_load_factory(**kwargs: object) -> object:
        controller = original_factory(**kwargs)
        original_step = controller.step

        def mask_load(*args: object, **step_kwargs: object) -> object:
            nonlocal requested_nonzero, delivered_nonzero
            if float(step_kwargs["load_torque_nm"]) != 0.0:
                requested_nonzero += 1
            if policy == "load_hidden":
                step_kwargs["load_torque_nm"] = 0.0
            if float(step_kwargs["load_torque_nm"]) != 0.0:
                delivered_nonzero += 1
            return original_step(*args, **step_kwargs)

        controller.step = mask_load
        return controller

    with patch.object(study, "_controller", mask_load_factory):
        # The inner audit guard removes all full-state payloads in both arms.
        result = _run_trial(
            label=label, horizon=horizon, feedback_period=feedback_period,
            scenario=scenario, seed=seed, steps=steps,
            policy="no_state_correction", base_motor=base_motor,
            inverter=inverter)
    if result["state_delivered_calls"] != 0 or (policy == "load_hidden"
            and delivered_nonzero != 0) or (policy == "load_known"
            and delivered_nonzero != requested_nonzero):
        raise AssertionError("measurement masking failed")
    return {**result, "load_requested_nonzero_calls": requested_nonzero,
            "load_delivered_nonzero_calls": delivered_nonzero}


def run_study(*, seed_offset: int = 39000, seeds: int = 3, steps: int = 400,
              scenarios: tuple[str, ...] = SCENARIOS,
              controller_specs: tuple[tuple[str, int, int], ...] | None = None,
              bootstrap_repeats: int = 10000) -> tuple[dict, list[dict]]:
    if seeds < 2 or steps < 1 or not scenarios:
        raise ValueError("at least two seeds and a nonempty study required")
    source_hashes = _hashes()
    specs = controller_specs or tuple(study.BASE_CONTROLLER_SPECS)
    base_motor, inverter = study._make_base_params()
    rows: list[dict] = []
    paired: dict[tuple, dict[str, dict]] = {}
    for seed in range(seed_offset, seed_offset + seeds):
        for scenario in scenarios:
            for label, horizon, feedback_period in specs:
                for policy in POLICIES:
                    result = _arm(
                        policy=policy, label=label, horizon=horizon,
                        feedback_period=feedback_period, scenario=scenario,
                        seed=seed, steps=steps, base_motor=base_motor,
                        inverter=inverter)
                    row = {
                        "seed": seed, "scenario": scenario, "controller": label,
                        "measurement_policy": policy, "steps": steps,
                        "state_requested_calls": result["state_requested_calls"],
                        "state_delivered_calls": result["state_delivered_calls"],
                        "load_requested_nonzero_calls": result["load_requested_nonzero_calls"],
                        "load_delivered_nonzero_calls": result["load_delivered_nonzero_calls"],
                        "mean_abs_speed_error": result["mean_abs_speed_error"],
                        "p95_abs_speed_error": result["p95_abs_speed_error"],
                        "mean_current_abs": result["mean_current_abs"],
                        "max_current_abs": result["max_current_abs"],
                        "torque_ripple_proxy": result["torque_ripple_proxy"],
                        "switch_events": result["switch_events"],
                        "fallback_count": result["fallback_count"],
                        "safety_violations": result["safety_violations"],
                        "randomized_rs_ohm": result["randomized_rs_ohm"],
                        "randomized_rr_ohm": result["randomized_rr_ohm"],
                        "randomized_lm_h": result["randomized_lm_h"],
                        "randomized_j_kg_m2": result["randomized_j_kg_m2"],
                    }
                    rows.append(row)
                    paired.setdefault((seed, scenario, label), {})[policy] = row
    parameter_fields = ("randomized_rs_ohm", "randomized_rr_ohm",
                        "randomized_lm_h", "randomized_j_kg_m2")
    for arms in paired.values():
        if set(arms) != set(POLICIES) or any(
            arms[POLICIES[0]][field] != arms[POLICIES[1]][field]
            for field in parameter_fields
        ):
            raise AssertionError("arms did not share one motor draw")
    analysis = analyze_paired(rows, policies=POLICIES,
                              bootstrap_repeats=bootstrap_repeats)
    summary = {
        "status": "synthetic_host_only", "seed_range": [seed_offset, seed_offset + seeds - 1],
        "steps_per_trial": steps, "simulated_duration_s": steps * inverter.t_pwm_s,
        "trial_pairs": len(paired), "controllers": [label for label, _, _ in specs],
        "scenarios": list(scenarios), "policies": list(POLICIES),
        "both_arms_suppress_full_plant_state": True,
        "both_arms_still_have_exact_current_magnitude_and_vdc": True,
        "hidden_arm_passes_zero_load_estimate_not_a_load_observer": True,
        "base_motor_parameters": asdict(base_motor),
        "inverter_parameters": asdict(inverter),
        "source_sha256": source_hashes,
        "safety_violations": sum(int(row["safety_violations"]) for row in rows),
        "analysis": analysis, "hardware_claim": False,
    }
    if _hashes() != source_hashes:
        raise AssertionError("source changed during paired study")
    return summary, rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed-offset", type=int, default=39000)
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--steps", type=int, default=400)
    parser.add_argument("--out", type=Path, default=ROOT /
                        "experiments/control_methods/load_oracle_pilot")
    args = parser.parse_args()
    summary, rows = run_study(seed_offset=args.seed_offset, seeds=args.seeds,
                              steps=args.steps)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False),
                                           encoding="utf-8")
    with (args.out / "trials.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({key: summary[key] for key in (
        "status", "seed_range", "steps_per_trial", "trial_pairs", "safety_violations")},
        indent=2))


if __name__ == "__main__":
    main()
