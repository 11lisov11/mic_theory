"""Paired host audit of simulator-state feedback dependence across controllers."""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from random import Random
import sys
from unittest.mock import patch

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import run_safe_neural_horizon_pwm_study as study


POLICIES = ("simulator_state", "no_state_correction")
SCENARIOS = ("load_step", "rs_error")
SOURCE_PATHS = (
    "tools/study_control_feedback_oracle.py",
    "tools/run_safe_neural_horizon_pwm_study.py",
    "config/env.py",
    "models/induction_motor_alpha_beta.py",
    "models/two_level_inverter.py",
    "safety/ai_pwm_gateway.py",
    "control/protected_ai_pwm_h1_baseline.py",
    "control/fcs_mpc_baseline.py",
    "control/foc_svm_key_baseline.py",
    "control/dtc_baseline.py",
    "control/dtc_svm_baseline.py",
    "control/deadbeat_current_baseline.py",
    "control/sensorless_adaptive_foc_baseline.py",
    "control/safe_neural_horizon_pwm.py",
)


def _source_hashes() -> dict[str, str]:
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in SOURCE_PATHS}


def _run_trial(*, label: str, horizon: int, feedback_period: int,
               scenario: str, seed: int, steps: int, policy: str,
               base_motor: object, inverter: object) -> dict:
    if policy not in POLICIES:
        raise ValueError(policy)
    original_factory = study._controller
    state_requested_calls = 0
    state_delivered_calls = 0

    def instrumented_factory(**kwargs: object) -> object:
        controller = original_factory(**kwargs)
        original_step = controller.step

        def guarded_step(*args: object, **step_kwargs: object) -> object:
            nonlocal state_requested_calls, state_delivered_calls
            if step_kwargs.get("measured_state") is not None:
                state_requested_calls += 1
            if policy == "no_state_correction":
                step_kwargs["measured_state"] = None
            if step_kwargs.get("measured_state") is not None:
                state_delivered_calls += 1
            return original_step(*args, **step_kwargs)

        controller.step = guarded_step
        return controller

    with patch.object(study, "_controller", instrumented_factory):
        result = study.run_trial(
            label=label, base_motor=base_motor, inverter=inverter,
            rng=Random(seed), steps=steps, horizon=horizon,
            feedback_period=feedback_period, scenario=scenario)
    if (policy == "no_state_correction" and state_delivered_calls != 0
            or policy == "simulator_state" and state_delivered_calls != state_requested_calls):
        raise AssertionError("measurement payload policy was not enforced")
    return {**result, "state_requested_calls": state_requested_calls,
            "state_delivered_calls": state_delivered_calls}


def _bootstrap(values: list[float]) -> dict:
    array = np.asarray(values, dtype=float)
    rng = np.random.default_rng(20261003)
    samples = np.mean(rng.choice(array, size=(2000, len(array)), replace=True), axis=1)
    return {"mean_no_state_minus_oracle": float(np.mean(array)),
            "bootstrap95_low": float(np.quantile(samples, 0.025)),
            "bootstrap95_high": float(np.quantile(samples, 0.975)),
            "seed_count": len(values)}


def run_study(*, seed_offset: int = 37000, seeds: int = 3, steps: int = 400,
              scenarios: tuple[str, ...] = SCENARIOS,
              controller_specs: tuple[tuple[str, int, int], ...] | None = None) -> tuple[dict, list[dict]]:
    if seeds < 1 or steps < 1 or not scenarios:
        raise ValueError("nonempty experiment required")
    source_hashes = _source_hashes()
    specs = controller_specs or tuple(study.BASE_CONTROLLER_SPECS)
    base_motor, inverter = study._make_base_params()
    rows: list[dict] = []
    paired: dict[tuple, dict[str, dict]] = {}
    for seed in range(seed_offset, seed_offset + seeds):
        for scenario in scenarios:
            for label, horizon, feedback_period in specs:
                for policy in POLICIES:
                    result = _run_trial(
                        label=label, horizon=horizon, feedback_period=feedback_period,
                        scenario=scenario, seed=seed, steps=steps, policy=policy,
                        base_motor=base_motor, inverter=inverter)
                    row = {
                        "seed": seed, "scenario": scenario, "controller": label,
                        "measurement_policy": policy, "steps": steps,
                        "state_requested_calls": result["state_requested_calls"],
                        "state_delivered_calls": result["state_delivered_calls"],
                        "feedback_request_fraction": result["feedback_usage_ratio"],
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
            arms["simulator_state"][field] != arms["no_state_correction"][field]
            for field in parameter_fields
        ):
            raise AssertionError("feedback policies must share the same motor draw")
    cells = []
    for scenario in scenarios:
        for label, _, _ in specs:
            arms = [paired[(seed, scenario, label)]
                    for seed in range(seed_offset, seed_offset + seeds)]
            differences = [arm["no_state_correction"]["mean_abs_speed_error"]
                           - arm["simulator_state"]["mean_abs_speed_error"]
                           for arm in arms]
            cells.append({
                "scenario": scenario, "controller": label,
                "paired_speed_error_effect": _bootstrap(differences),
                "mean_oracle_error": float(np.mean([
                    arm["simulator_state"]["mean_abs_speed_error"] for arm in arms])),
                "mean_no_state_error": float(np.mean([
                    arm["no_state_correction"]["mean_abs_speed_error"] for arm in arms])),
                "mean_oracle_state_deliveries": float(np.mean([
                    arm["simulator_state"]["state_delivered_calls"] for arm in arms])),
                "mean_no_state_suppressed_requests": float(np.mean([
                    arm["no_state_correction"]["state_requested_calls"] for arm in arms])),
            })
    summary = {
        "status": "synthetic_host_only", "seed_range": [seed_offset, seed_offset + seeds - 1],
        "steps_per_trial": steps, "simulated_duration_s": steps * inverter.t_pwm_s,
        "dynamic_duration_gate_pass": steps * inverter.t_pwm_s >= 0.2,
        "trial_pairs": len(paired), "controllers": [label for label, _, _ in specs],
        "scenarios": list(scenarios), "policies": list(POLICIES),
        "no_state_policy_still_has_current_magnitude": True,
        "no_state_policy_is_not_validated_sensorless_control": True,
        "base_motor_parameters": asdict(base_motor),
        "inverter_parameters": asdict(inverter),
        "source_sha256": source_hashes,
        "safety_violations": sum(int(row["safety_violations"]) for row in rows),
        "cells": cells, "hardware_claim": False,
    }
    if _source_hashes() != source_hashes:
        raise AssertionError("source changed during paired study")
    return summary, rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed-offset", type=int, default=37000)
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--steps", type=int, default=400)
    parser.add_argument("--out", type=Path, default=ROOT /
                        "experiments/control_methods/feedback_oracle_pilot")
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
        "status", "seed_range", "steps_per_trial", "simulated_duration_s",
        "dynamic_duration_gate_pass", "trial_pairs", "safety_violations")}, indent=2))


if __name__ == "__main__":
    main()
