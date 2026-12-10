"""Host-only current-feedback FCS and consensus-regret candidate comparison."""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, replace
import hashlib
import json
import math
from pathlib import Path
from random import Random
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.induction_motor_alpha_beta import (
    AlphaBetaInductionMotorModel, AlphaBetaMotorState, randomized_motor_params,
)
from models.two_level_inverter import (
    TwoLevelInverterParams, alpha_beta_voltage, switch_events,
)
from tools.run_safe_neural_horizon_pwm_study import _make_base_params


METHODS = ("nominal_fcs", "minimax_fcs", "consensus_regret")
SOURCE_PATHS = (
    "tools/study_consensus_regret_pwm.py", "tools/run_safe_neural_horizon_pwm_study.py",
    "models/induction_motor_alpha_beta.py", "models/two_level_inverter.py", "config/env.py",
)
CURRENT_LIMIT_A = 2.5
CURRENT_REFERENCE_A = 0.7
CURRENT_REFERENCE_HZ = 10.0
SENSOR_NOISE_STD_A = 0.01
SWITCH_PENALTY_A2 = 0.0025


def source_hashes() -> dict[str, str]:
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in SOURCE_PATHS}


def particle_models() -> list[AlphaBetaInductionMotorModel]:
    base, _ = _make_base_params()
    scales = (
        (1.0, 1.0, 1.0),
        (0.7, 1.3, 0.85),
        (1.3, 0.7, 1.15),
        (0.8, 0.8, 1.15),
        (1.2, 1.2, 0.85),
    )
    return [AlphaBetaInductionMotorModel(replace(
        base, Rs=base.Rs * rs, Rr=base.Rr * rr, Lm=base.Lm * lm),
        AlphaBetaMotorState()) for rs, rr, lm in scales]


def correct_from_current(model: AlphaBetaInductionMotorModel,
                         measured_i: tuple[float, float]) -> None:
    """Correct only stator flux; rotor flux and speed remain hidden estimates."""
    state = model.state
    p = model.params
    lr = p.Llr + p.Lm
    det = (p.Lls + p.Lm) * lr - p.Lm * p.Lm
    model.state = replace(
        state,
        psi_s_alpha=(det * measured_i[0] + p.Lm * state.psi_r_alpha) / lr,
        psi_s_beta=(det * measured_i[1] + p.Lm * state.psi_r_beta) / lr,
    )


def _candidate_costs(models: list[AlphaBetaInductionMotorModel],
                     measured_i: tuple[float, float],
                     target_i: tuple[float, float], previous: int,
                     inverter: TwoLevelInverterParams) -> tuple[np.ndarray, list[int]]:
    costs = np.full((len(models), 8), np.inf)
    feasible: list[int] = []
    for vector in range(8):
        voltage = alpha_beta_voltage(vector, inverter, i_alpha_beta=measured_i)
        predictions = [model.next_state(*voltage, 0.0, inverter.t_pwm_s).currents
                       for model in models]
        if any(math.hypot(pred.i_s_alpha, pred.i_s_beta) > CURRENT_LIMIT_A
               for pred in predictions):
            continue
        feasible.append(vector)
        switching = SWITCH_PENALTY_A2 * switch_events(previous, vector)
        for index, pred in enumerate(predictions):
            costs[index, vector] = (
                (pred.i_s_alpha - target_i[0]) ** 2
                + (pred.i_s_beta - target_i[1]) ** 2 + switching)
    return costs, feasible


def select_vector(method: str, models: list[AlphaBetaInductionMotorModel],
                  measured_i: tuple[float, float], target_i: tuple[float, float],
                  previous: int, inverter: TwoLevelInverterParams) -> tuple[int, bool]:
    if method not in METHODS:
        raise ValueError(method)
    costs, feasible = _candidate_costs(models, measured_i, target_i,
                                       previous, inverter)
    if not feasible:
        return 0, True
    if method == "nominal_fcs":
        return min(feasible, key=lambda vector: (costs[0, vector], vector)), False
    if method == "minimax_fcs":
        return min(feasible, key=lambda vector: (max(costs[:, vector]), vector)), False

    best_per_model = np.min(costs[:, feasible], axis=1)
    votes = [min(feasible, key=lambda vector: (costs[index, vector], vector))
             for index in range(len(models))]
    counts = {vector: votes.count(vector) for vector in feasible}
    majority = [vector for vector in feasible
                if counts[vector] >= math.ceil(2.0 * len(models) / 3.0)]
    if majority:
        return min(majority, key=lambda vector: (max(costs[:, vector]), vector)), False
    return min(feasible, key=lambda vector: (
        max(costs[:, vector] - best_per_model),
        float(np.mean(costs[:, vector])), vector)), False


def run_trial(*, seed: int, method: str, scenario: str,
              steps: int = 800) -> dict:
    if steps < 2 or scenario not in ("load_step", "rs_error", "noise_x3"):
        raise ValueError("invalid trial")
    base, original_inverter = _make_base_params()
    inverter = replace(original_inverter, Vdc=80.0)
    actual_params = randomized_motor_params(
        base, Random(seed), rs_span=0.4, rr_span=0.4,
        lm_span=0.15, j_span=0.4, b_span=0.4)
    if scenario == "rs_error":
        actual_params = replace(actual_params, Rs=actual_params.Rs * 1.5)
    motor = AlphaBetaInductionMotorModel(actual_params, AlphaBetaMotorState())
    models = particle_models()
    noise_rng = np.random.default_rng(seed + 100_000)
    noise = noise_rng.normal(0.0, SENSOR_NOISE_STD_A *
                             (3.0 if scenario == "noise_x3" else 1.0),
                             size=(steps, 2))
    previous = 0
    errors: list[float] = []
    currents: list[float] = []
    switching_total = 0
    no_feasible_count = 0
    overcurrent_count = 0
    for k in range(steps):
        t = k * inverter.t_pwm_s
        amplitude = CURRENT_REFERENCE_A * min(1.0, t / 0.01)
        phase = 2.0 * math.pi * CURRENT_REFERENCE_HZ * t
        target = (amplitude * math.cos(phase), amplitude * math.sin(phase))
        actual_current = motor.currents()
        measured = (actual_current.i_s_alpha + float(noise[k, 0]),
                    actual_current.i_s_beta + float(noise[k, 1]))
        for model in models:
            correct_from_current(model, measured)
        vector, no_feasible = select_vector(method, models, measured,
                                            target, previous, inverter)
        no_feasible_count += int(no_feasible)
        switching_total += switch_events(previous, vector)
        previous = vector
        model_voltage = alpha_beta_voltage(vector, inverter, i_alpha_beta=measured)
        for model in models:
            model.step(*model_voltage, 0.0, inverter.t_pwm_s)
        load = 0.35 if k >= steps // 2 else 0.0
        actual_voltage = alpha_beta_voltage(
            vector, inverter,
            i_alpha_beta=(actual_current.i_s_alpha, actual_current.i_s_beta))
        step = motor.step(*actual_voltage, load, inverter.t_pwm_s)
        actual_i = step.currents
        i_abs = actual_i.stator_abs
        currents.append(i_abs)
        overcurrent_count += int(i_abs > CURRENT_LIMIT_A)
        errors.append(math.hypot(actual_i.i_s_alpha - target[0],
                                 actual_i.i_s_beta - target[1]))
    return {
        "seed": seed, "scenario": scenario, "method": method,
        "steps": steps, "mean_current_tracking_error_a": float(np.mean(errors)),
        "p95_current_tracking_error_a": float(np.quantile(errors, 0.95)),
        "peak_current_a": max(currents), "switch_events": switching_total,
        "no_feasible_count": no_feasible_count,
        "overcurrent_count": overcurrent_count,
        "actual_rs_ohm": actual_params.Rs, "actual_rr_ohm": actual_params.Rr,
        "actual_lm_h": actual_params.Lm, "actual_j_kg_m2": actual_params.J,
        "true_angle_used_by_policy": False,
    }


def run_study(*, seed_offset: int, seeds: int, steps: int,
              scenarios: tuple[str, ...] = ("load_step", "rs_error", "noise_x3")) -> tuple[dict, list[dict]]:
    if seeds < 1 or not scenarios:
        raise ValueError("nonempty study required")
    hashes = source_hashes()
    rows = [run_trial(seed=seed, method=method, scenario=scenario,
                      steps=steps)
            for seed in range(seed_offset, seed_offset + seeds)
            for scenario in scenarios for method in METHODS]
    grouped: dict[tuple[int, str], list[dict]] = {}
    for row in rows:
        grouped.setdefault((row["seed"], row["scenario"]), []).append(row)
    for arms in grouped.values():
        if {r["method"] for r in arms} != set(METHODS):
            raise AssertionError("missing paired method")
        for field in ("actual_rs_ohm", "actual_rr_ohm", "actual_lm_h", "actual_j_kg_m2"):
            if len({r[field] for r in arms}) != 1:
                raise AssertionError("unpaired plant parameters")
    summary = {
        "status": "synthetic_current_loop_only", "seed_range": [seed_offset, seed_offset + seeds - 1],
        "steps": steps, "methods": list(METHODS), "scenarios": list(scenarios),
        "current_limit_a": CURRENT_LIMIT_A, "current_reference_a": CURRENT_REFERENCE_A,
        "current_reference_hz": CURRENT_REFERENCE_HZ,
        "sensor_noise_std_a": SENSOR_NOISE_STD_A,
        "switch_penalty_a2": SWITCH_PENALTY_A2,
        "source_sha256": hashes,
        "total_overcurrent_steps": sum(r["overcurrent_count"] for r in rows),
        "total_no_feasible_steps": sum(r["no_feasible_count"] for r in rows),
        "true_state_or_angle_delivered_to_policy": False,
        "hardware_claim": False,
    }
    if source_hashes() != hashes:
        raise AssertionError("source changed during study")
    return summary, rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed-offset", type=int, default=40000)
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--steps", type=int, default=800)
    parser.add_argument("--out", type=Path, default=ROOT /
                        "experiments/consensus_regret_pwm/pilot")
    args = parser.parse_args()
    summary, rows = run_study(seed_offset=args.seed_offset,
                              seeds=args.seeds, steps=args.steps)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False),
                                           encoding="utf-8")
    with (args.out / "trials.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({key: summary[key] for key in (
        "status", "seed_range", "steps", "total_overcurrent_steps",
        "total_no_feasible_steps")}, indent=2))


if __name__ == "__main__":
    main()
