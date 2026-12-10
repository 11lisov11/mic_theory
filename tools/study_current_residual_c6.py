"""Current-only block-conformal residual tubes for induction-drive FCS."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, replace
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

from control.cyclic_conformal_reachability import split_conformal_quantile
from models.induction_motor_alpha_beta import (
    AlphaBetaInductionMotorModel, AlphaBetaMotorState, randomized_motor_params,
)
from models.two_level_inverter import alpha_beta_voltage
from tools.study_consensus_regret_pwm import (
    correct_from_current, particle_models, select_vector,
)
from tools.run_safe_neural_horizon_pwm_study import _make_base_params


METHODS = ("raw_global", "sectorwise", "c6_current", "continuous_current", "c6_voltage")
ALPHA = 0.05
SOURCE_PATHS = (
    "tools/study_current_residual_c6.py", "tools/study_consensus_regret_pwm.py",
    "control/cyclic_conformal_reachability.py", "control/cyclic_robust_viability_pwm.py",
    "models/induction_motor_alpha_beta.py", "models/two_level_inverter.py",
    "tools/run_safe_neural_horizon_pwm_study.py", "config/env.py",
)


@dataclass(frozen=True)
class Sample:
    sector: int
    current_angle: float
    voltage_sector: int
    residual_a: float
    residual_b: float


def _hashes() -> dict[str, str]:
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in SOURCE_PATHS}


def _sector(angle: float) -> int:
    return int(math.floor(((angle + math.pi / 6.0) % (2.0 * math.pi))
                          / (math.pi / 3.0))) % 6


def _rotate(a: float, b: float, angle: float) -> tuple[float, float]:
    c, s = math.cos(angle), math.sin(angle)
    return c * a - s * b, s * a + c * b


def generate_trajectory(*, seed: int, steps: int, burn_in: int,
                        span_scale: float = 1.0) -> tuple[Sample, ...]:
    base, inv = _make_base_params()
    inverter = replace(inv, Vdc=80.0)
    rng = Random(seed)
    params = randomized_motor_params(
        base, rng, rs_span=0.4 * span_scale, rr_span=0.4 * span_scale,
        lm_span=0.15 * span_scale, j_span=0.4 * span_scale,
        b_span=0.4 * span_scale)
    motor = AlphaBetaInductionMotorModel(params, AlphaBetaMotorState())
    nominal = particle_models()[0]
    amplitude = rng.uniform(0.45, 0.90)
    frequency = rng.uniform(8.0, 20.0)
    phase0 = rng.uniform(-math.pi, math.pi)
    noise = np.random.default_rng(seed + 200_000).normal(
        0.0, 0.01, size=(steps + burn_in + 1, 2))
    previous = 0
    samples: list[Sample] = []
    for k in range(steps + burn_in):
        t = k * inverter.t_pwm_s
        target = (amplitude * min(1.0, t / 0.01)
                  * math.cos(2.0 * math.pi * frequency * t + phase0),
                  amplitude * min(1.0, t / 0.01)
                  * math.sin(2.0 * math.pi * frequency * t + phase0))
        actual_i = motor.currents()
        measured = (actual_i.i_s_alpha + float(noise[k, 0]),
                    actual_i.i_s_beta + float(noise[k, 1]))
        correct_from_current(nominal, measured)
        vector, _ = select_vector("nominal_fcs", [nominal], measured,
                                  target, previous, inverter)
        previous = vector
        predicted_voltage = alpha_beta_voltage(vector, inverter,
                                                i_alpha_beta=measured)
        predicted = nominal.step(*predicted_voltage, 0.0,
                                 inverter.t_pwm_s).currents
        actual_voltage = alpha_beta_voltage(
            vector, inverter,
            i_alpha_beta=(actual_i.i_s_alpha, actual_i.i_s_beta))
        actual_load = 0.25 if k >= (steps + burn_in) // 2 else 0.0
        actual_next = motor.step(*actual_voltage, actual_load,
                                 inverter.t_pwm_s).currents
        measured_next = (actual_next.i_s_alpha + float(noise[k + 1, 0]),
                         actual_next.i_s_beta + float(noise[k + 1, 1]))
        if k >= burn_in:
            current_angle = math.atan2(measured[1], measured[0])
            va, vb = alpha_beta_voltage(vector, inverter)
            samples.append(Sample(
                sector=_sector(current_angle), current_angle=current_angle,
                voltage_sector=_sector(math.atan2(vb, va)),
                residual_a=measured_next[0] - predicted.i_s_alpha,
                residual_b=measured_next[1] - predicted.i_s_beta))
    return tuple(samples)


def _transformed(method: str, sample: Sample) -> tuple[int, tuple[float, float]]:
    a, b = sample.residual_a, sample.residual_b
    if method == "raw_global":
        return 0, (a, b)
    if method == "sectorwise":
        return sample.sector, (a, b)
    if method == "continuous_current":
        return 0, _rotate(a, b, -sample.current_angle)
    sector = sample.sector if method == "c6_current" else sample.voltage_sector
    return 0, _rotate(a, b, -sector * math.pi / 3.0)


@dataclass(frozen=True)
class Tube:
    method: str
    alpha: float
    quantile: float
    rank: int
    scales: dict[int, tuple[float, float]]

    def score(self, trajectory: tuple[Sample, ...]) -> float:
        return max(max(abs(value) / scale for value, scale in zip(
            _transformed(self.method, sample)[1],
            self.scales[_transformed(self.method, sample)[0]]))
            for sample in trajectory)

    def covers(self, trajectory: tuple[Sample, ...]) -> bool:
        return self.score(trajectory) <= self.quantile + 1.0e-12

    def area(self, samples: tuple[Sample, ...]) -> float:
        return float(np.mean([
            4.0 * self.quantile**2 * math.prod(
                self.scales[_transformed(self.method, sample)[0]])
            for sample in samples]))


def fit_tube(training: list[tuple[Sample, ...]],
             calibration: list[tuple[Sample, ...]], *, method: str,
             alpha: float = ALPHA) -> Tube:
    if method not in METHODS or not training or not calibration:
        raise ValueError("invalid tube fit")
    keys = range(6) if method == "sectorwise" else (0,)
    grouped: dict[int, list[tuple[float, float]]] = {key: [] for key in keys}
    for trajectory in training:
        for sample in trajectory:
            key, values = _transformed(method, sample)
            grouped[key].append(values)
    if any(not rows for rows in grouped.values()):
        raise ValueError("training split lacks a sector")
    scales = {key: tuple(max(1.0e-6, float(np.quantile(
        np.abs(np.asarray(rows)[:, index]), 0.8))) for index in range(2))
              for key, rows in grouped.items()}
    provisional = Tube(method=method, alpha=alpha, quantile=1.0,
                       rank=0, scales=scales)
    q, rank = split_conformal_quantile(
        [provisional.score(trajectory) for trajectory in calibration], alpha)
    return replace(provisional, quantile=q, rank=rank)


def run_study(*, seed: int, splits: int, train: int, calibration: int,
              test: int, steps: int, burn_in: int = 20,
              ood: int = 0) -> dict:
    if min(splits, train, calibration, test, steps) < 1:
        raise ValueError("nonempty splits required")
    hashes = _hashes()
    root_rng = Random(seed)
    rows = []
    for split in range(splits):
        seeds = [root_rng.randrange(2**63) for _ in range(train + calibration + test + ood)]
        datasets = [generate_trajectory(seed=s, steps=steps,
                                        burn_in=burn_in,
                                        span_scale=1.75 if i >= train + calibration + test else 1.0)
                    for i, s in enumerate(seeds)]
        training = datasets[:train]
        calibrated = datasets[train:train + calibration]
        held_out = datasets[train + calibration:train + calibration + test]
        shifted = datasets[train + calibration + test:]
        for method in METHODS:
            tube = fit_tube(training, calibrated, method=method)
            rows.append({
                "split": split, "method": method,
                "coverage": sum(tube.covers(t) for t in held_out) / test,
                "covered": sum(tube.covers(t) for t in held_out),
                "area": float(np.mean([tube.area(t) for t in held_out])),
                "ood_coverage": (sum(tube.covers(t) for t in shifted) / ood
                                 if ood else None),
                "tube": asdict(tube),
                "split_seed_digest": hashlib.sha256(
                    json.dumps(seeds).encode()).hexdigest(),
            })
    summary = {
        "status": "synthetic_current_residual_only", "root_seed": seed,
        "splits": splits, "train": train, "calibration": calibration,
        "test": test, "ood": ood, "steps": steps,
        "burn_in": burn_in, "alpha": ALPHA,
        "methods": list(METHODS), "rows": rows,
        "source_sha256": hashes,
        "true_flux_speed_angle_used_by_policy": False,
        "hardware_claim": False,
    }
    if _hashes() != hashes:
        raise AssertionError("source changed during study")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20261004)
    parser.add_argument("--splits", type=int, default=3)
    parser.add_argument("--train", type=int, default=40)
    parser.add_argument("--calibration", type=int, default=80)
    parser.add_argument("--test", type=int, default=120)
    parser.add_argument("--ood", type=int, default=30)
    parser.add_argument("--steps", type=int, default=30)
    parser.add_argument("--out", type=Path, default=ROOT /
                        "experiments/current_residual_c6/pilot.json")
    args = parser.parse_args()
    result = run_study(seed=args.seed, splits=args.splits, train=args.train,
                       calibration=args.calibration, test=args.test,
                       ood=args.ood, steps=args.steps)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps({"status": result["status"], "splits": result["splits"],
                      "rows": len(result["rows"])}, indent=2))


if __name__ == "__main__":
    main()
