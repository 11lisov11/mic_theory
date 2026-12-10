"""Host-only prequential innovation-gated FCS current-control experiment."""

from __future__ import annotations

import argparse
from collections import deque
from dataclasses import dataclass, replace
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
from models.two_level_inverter import alpha_beta_voltage, switch_events
from tools.run_safe_neural_horizon_pwm_study import _make_base_params
from tools.study_consensus_regret_pwm import (
    CURRENT_LIMIT_A, SWITCH_PENALTY_A2, correct_from_current, particle_models,
)
from tools.study_current_residual_c6 import generate_trajectory


METHODS = ("nominal_fcs", "nominal_matched_switch", "fixed_ar1", "gated_ar1")
SCENARIOS = ("load_step", "rs_error", "noise_x3")
SOURCE_PATHS = (
    "tools/study_innovation_gated_fcs.py", "tools/study_current_residual_c6.py",
    "tools/study_consensus_regret_pwm.py", "tools/run_safe_neural_horizon_pwm_study.py",
    "models/induction_motor_alpha_beta.py", "models/two_level_inverter.py",
    "config/env.py",
)


def source_hashes() -> dict[str, str]:
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in SOURCE_PATHS}


def fit_ar1(*, seed: int, trajectories: int, steps: int) -> float:
    if trajectories < 1 or steps < 2:
        raise ValueError("nonempty AR1 training required")
    numerator = denominator = 0.0
    for index in range(trajectories):
        data = generate_trajectory(seed=seed + index, steps=steps, burn_in=20)
        prior = np.array([(item.residual_a, item.residual_b)
                          for item in data[:-1]])
        next_ = np.array([(item.residual_a, item.residual_b)
                          for item in data[1:]])
        numerator += float(np.sum(prior * next_))
        denominator += float(np.sum(prior * prior))
    return float(np.clip(numerator / max(denominator, 1.0e-12), -0.95, 0.95))


@dataclass
class InnovationGate:
    rho: float
    history_size: int = 32

    def __post_init__(self) -> None:
        self.previous_residual = np.zeros(2)
        self.benefits: deque[float] = deque(maxlen=self.history_size)
        self.last_raw_prediction: np.ndarray | None = None
        self.last_corrected_prediction: np.ndarray | None = None

    def observe(self, measured: tuple[float, float]) -> None:
        if self.last_raw_prediction is None:
            return
        current = np.asarray(measured)
        raw_error = current - self.last_raw_prediction
        corrected_error = current - self.last_corrected_prediction
        self.benefits.append(float(raw_error @ raw_error -
                                   corrected_error @ corrected_error))
        self.previous_residual = raw_error

    def correction(self, method: str) -> np.ndarray:
        if method in ("nominal_fcs", "nominal_matched_switch"):
            return np.zeros(2)
        if method == "gated_ar1" and (len(self.benefits) < self.history_size or
                                      sum(self.benefits) <= 0.0):
            return np.zeros(2)
        return self.rho * self.previous_residual

    def remember(self, raw_prediction: np.ndarray) -> None:
        self.last_raw_prediction = raw_prediction
        self.last_corrected_prediction = raw_prediction + self.rho * self.previous_residual


def select_with_correction(model: AlphaBetaInductionMotorModel,
                           measured: tuple[float, float],
                           target: tuple[float, float], previous: int,
                           inverter, correction: np.ndarray,
                           switch_penalty: float = SWITCH_PENALTY_A2
                           ) -> tuple[int, np.ndarray]:
    target_array = np.asarray(target)
    candidates = []
    for vector in range(8):
        voltage = alpha_beta_voltage(vector, inverter, i_alpha_beta=measured)
        next_i = model.next_state(*voltage, 0.0, inverter.t_pwm_s).currents
        raw = np.array([next_i.i_s_alpha, next_i.i_s_beta])
        adjusted = raw + correction
        if float(adjusted @ adjusted) > CURRENT_LIMIT_A**2:
            continue
        cost = float(np.sum((adjusted - target_array)**2))
        cost += switch_penalty * switch_events(previous, vector)
        candidates.append((cost, vector, raw))
    if not candidates:
        voltage = alpha_beta_voltage(0, inverter, i_alpha_beta=measured)
        next_i = model.next_state(*voltage, 0.0, inverter.t_pwm_s).currents
        return 0, np.array([next_i.i_s_alpha, next_i.i_s_beta])
    _, chosen, raw = min(candidates, key=lambda item: (item[0], item[1]))
    return chosen, raw


def run_trial(*, seed: int, method: str, scenario: str, rho: float,
              steps: int = 2000,
              matched_penalty: float = SWITCH_PENALTY_A2) -> dict:
    if method not in METHODS or scenario not in SCENARIOS or steps < 2:
        raise ValueError("invalid trial")
    base, original_inverter = _make_base_params()
    inverter = replace(original_inverter, Vdc=80.0)
    rng = Random(seed)
    params = randomized_motor_params(base, rng, rs_span=0.4, rr_span=0.4,
                                     lm_span=0.15, j_span=0.4, b_span=0.4)
    if scenario == "rs_error":
        params = replace(params, Rs=params.Rs * 1.5)
    plant = AlphaBetaInductionMotorModel(params, AlphaBetaMotorState())
    nominal = particle_models()[0]
    noise_std = 0.03 if scenario == "noise_x3" else 0.01
    noise = np.random.default_rng(seed + 100_000).normal(
        0.0, noise_std, size=(steps + 1, 2))
    memory = InnovationGate(rho)
    previous = 0
    tracking: list[float] = []
    prediction: list[float] = []
    overcurrent = switch_total = gate_steps = 0
    for k in range(steps):
        time = k * inverter.t_pwm_s
        amplitude = 0.7 * min(1.0, time / 0.01)
        phase = 2.0 * math.pi * 10.0 * time
        target = (amplitude * math.cos(phase), amplitude * math.sin(phase))
        true_current = plant.currents()
        measured = (true_current.i_s_alpha + float(noise[k, 0]),
                    true_current.i_s_beta + float(noise[k, 1]))
        memory.observe(measured)
        correct_from_current(nominal, measured)
        correction = memory.correction(method)
        gate_steps += int(bool(np.any(correction)))
        penalty = (matched_penalty if method == "nominal_matched_switch"
                   else SWITCH_PENALTY_A2)
        vector, raw_prediction = select_with_correction(
            nominal, measured, target, previous, inverter, correction,
            switch_penalty=penalty)
        memory.remember(raw_prediction)
        switch_total += switch_events(previous, vector)
        previous = vector
        nominal_voltage = alpha_beta_voltage(vector, inverter,
                                              i_alpha_beta=measured)
        nominal.step(*nominal_voltage, 0.0, inverter.t_pwm_s)
        actual_voltage = alpha_beta_voltage(
            vector, inverter,
            i_alpha_beta=(true_current.i_s_alpha, true_current.i_s_beta))
        load = 0.35 if k >= steps // 2 else 0.0
        next_i = plant.step(*actual_voltage, load,
                            inverter.t_pwm_s).currents
        actual = np.array([next_i.i_s_alpha, next_i.i_s_beta])
        measured_next = actual + noise[k + 1]
        tracking.append(float(np.linalg.norm(actual - np.asarray(target))))
        prediction.append(float(np.sum((measured_next - raw_prediction - correction)**2)))
        overcurrent += int(float(actual @ actual) > CURRENT_LIMIT_A**2)
    return {"seed": seed, "method": method, "scenario": scenario,
            "tracking_mae_a": float(np.mean(tracking)),
            "prediction_mse_a2": float(np.mean(prediction)),
            "switch_events": switch_total, "overcurrent_steps": overcurrent,
            "gate_steps": gate_steps, "steps": steps,
            "switch_penalty": penalty}


def fit_matched_penalty(*, seed: int, seeds: int, rho: float,
                        steps: int = 1000) -> float:
    if seeds < 1:
        raise ValueError("nonempty penalty training required")
    scenarios = ("load_step", "noise_x3", "rs_error")
    target = np.mean([
        run_trial(seed=seed + index, method="gated_ar1", scenario=scenario,
                  rho=rho, steps=steps)["switch_events"]
        for scenario in scenarios for index in range(seeds)])
    grid = (0.0025, 0.0030, 0.0035, 0.0040, 0.0045, 0.0050, 0.0060)
    candidates = []
    for penalty in grid:
        count = np.mean([
            run_trial(seed=seed + index, method="nominal_matched_switch",
                      scenario=scenario, rho=rho, steps=steps,
                      matched_penalty=penalty)["switch_events"]
            for scenario in scenarios for index in range(seeds)])
        candidates.append((abs(float(count) - float(target)), penalty))
    return min(candidates)[1]


def run_study(*, train_seed: int, test_seed: int, train_trajectories: int,
              seeds: int, steps: int, penalty_train_seed: int,
              penalty_train_seeds: int) -> dict:
    if min(train_trajectories, seeds, steps) < 1:
        raise ValueError("invalid study size")
    train_range = set(range(train_seed, train_seed + train_trajectories))
    penalty_range = set(range(penalty_train_seed,
                            penalty_train_seed + penalty_train_seeds))
    test_range = set(range(test_seed, test_seed + seeds))
    if train_range & test_range or penalty_range & test_range:
        raise ValueError("training and test seeds overlap")
    hashes = source_hashes()
    rho = fit_ar1(seed=train_seed, trajectories=train_trajectories, steps=300)
    matched_penalty = fit_matched_penalty(
        seed=penalty_train_seed, seeds=penalty_train_seeds, rho=rho)
    rows = [run_trial(seed=test_seed + index, method=method,
                      scenario=scenario, rho=rho, steps=steps,
                      matched_penalty=matched_penalty)
            for scenario in SCENARIOS for index in range(seeds)
            for method in METHODS]
    if source_hashes() != hashes:
        raise AssertionError("source changed during study")
    return {"status": "synthetic_current_only_inner_loop", "ar1_rho": rho,
            "matched_switch_penalty": matched_penalty,
            "penalty_train_seed": penalty_train_seed,
            "penalty_train_seeds": penalty_train_seeds,
            "train_seed": train_seed, "train_trajectories": train_trajectories,
            "test_seed": test_seed, "seeds": seeds, "steps": steps,
            "methods": list(METHODS), "scenarios": list(SCENARIOS),
            "rows": rows, "source_sha256": hashes,
            "true_angle_flux_speed_used_by_policy": False,
            "hardware_claim": False}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-seed", type=int, default=50000)
    parser.add_argument("--test-seed", type=int, default=60000)
    parser.add_argument("--train-trajectories", type=int, default=100)
    parser.add_argument("--penalty-train-seed", type=int, default=51000)
    parser.add_argument("--penalty-train-seeds", type=int, default=10)
    parser.add_argument("--seeds", type=int, default=20)
    parser.add_argument("--steps", type=int, default=2000)
    parser.add_argument("--out", type=Path, default=ROOT /
                        "experiments/innovation_gated_fcs/holdout.json")
    args = parser.parse_args()
    result = run_study(train_seed=args.train_seed, test_seed=args.test_seed,
                       train_trajectories=args.train_trajectories,
                       seeds=args.seeds, steps=args.steps,
                       penalty_train_seed=args.penalty_train_seed,
                       penalty_train_seeds=args.penalty_train_seeds)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps({"rho": result["ar1_rho"],
                      "matched_penalty": result["matched_switch_penalty"],
                      "trials": len(result["rows"])},
                     indent=2))


if __name__ == "__main__":
    main()
