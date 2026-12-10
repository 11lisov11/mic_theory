"""Host-only test of current-residual symmetry under anisotropic ADC noise."""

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
from tools.run_safe_neural_horizon_pwm_study import _make_base_params
from tools.study_consensus_regret_pwm import (
    correct_from_current, particle_models, select_vector,
)
from tools.study_current_residual_c6 import Sample, _sector, fit_tube


METHODS = ("raw_global", "c6_current", "continuous_current", "global_ellipse")
NOISE_ARMS = {
    "isotropic": (0.01, 0.01, 0.0),
    "anisotropic": (0.01, 0.03, 0.4),
}
SOURCE_PATHS = (
    "tools/study_asymmetric_current_noise.py",
    "tools/study_current_residual_c6.py",
    "tools/study_consensus_regret_pwm.py",
    "tools/run_safe_neural_horizon_pwm_study.py",
    "control/cyclic_conformal_reachability.py",
    "models/induction_motor_alpha_beta.py",
    "models/two_level_inverter.py", "config/env.py",
)


def source_hashes() -> dict[str, str]:
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in SOURCE_PATHS}


def generate_trajectory(*, seed: int, steps: int, burn_in: int,
                        sensor_sigma_a: float, sensor_sigma_b: float,
                        sensor_correlation: float) -> tuple[Sample, ...]:
    if steps < 1 or burn_in < 0 or min(sensor_sigma_a, sensor_sigma_b) < 0:
        raise ValueError("invalid trajectory configuration")
    if not -1.0 < sensor_correlation < 1.0:
        raise ValueError("invalid noise correlation")
    base, original_inverter = _make_base_params()
    inverter = replace(original_inverter, Vdc=80.0)
    rng = Random(seed)
    params = randomized_motor_params(
        base, rng, rs_span=0.4, rr_span=0.4,
        lm_span=0.15, j_span=0.4, b_span=0.4)
    motor = AlphaBetaInductionMotorModel(params, AlphaBetaMotorState())
    nominal = particle_models()[0]
    amplitude = rng.uniform(0.45, 0.90)
    frequency = rng.uniform(8.0, 20.0)
    phase0 = rng.uniform(-math.pi, math.pi)
    covariance = np.array([
        [sensor_sigma_a**2,
         sensor_correlation * sensor_sigma_a * sensor_sigma_b],
        [sensor_correlation * sensor_sigma_a * sensor_sigma_b,
         sensor_sigma_b**2],
    ])
    noise = np.random.default_rng(seed + 200_000).multivariate_normal(
        np.zeros(2), covariance, size=steps + burn_in + 1)
    previous = 0
    samples = []
    for k in range(steps + burn_in):
        t = k * inverter.t_pwm_s
        amplitude_k = amplitude * min(1.0, t / 0.01)
        phase = 2.0 * math.pi * frequency * t + phase0
        target = (amplitude_k * math.cos(phase),
                  amplitude_k * math.sin(phase))
        actual_i = motor.currents()
        measured = (actual_i.i_s_alpha + float(noise[k, 0]),
                    actual_i.i_s_beta + float(noise[k, 1]))
        correct_from_current(nominal, measured)
        vector, _ = select_vector("nominal_fcs", [nominal], measured,
                                  target, previous, inverter)
        previous = vector
        predicted_voltage = alpha_beta_voltage(
            vector, inverter, i_alpha_beta=measured)
        predicted = nominal.step(*predicted_voltage, 0.0,
                                 inverter.t_pwm_s).currents
        actual_voltage = alpha_beta_voltage(
            vector, inverter,
            i_alpha_beta=(actual_i.i_s_alpha, actual_i.i_s_beta))
        load = 0.25 if k >= (steps + burn_in) // 2 else 0.0
        next_i = motor.step(*actual_voltage, load,
                            inverter.t_pwm_s).currents
        if k >= burn_in:
            va, vb = alpha_beta_voltage(vector, inverter)
            samples.append(Sample(
                sector=_sector(math.atan2(measured[1], measured[0])),
                current_angle=math.atan2(measured[1], measured[0]),
                voltage_sector=_sector(math.atan2(vb, va)),
                residual_a=next_i.i_s_alpha + float(noise[k + 1, 0])
                - predicted.i_s_alpha,
                residual_b=next_i.i_s_beta + float(noise[k + 1, 1])
                - predicted.i_s_beta,
            ))
    return tuple(samples)


@dataclass(frozen=True)
class Ellipse:
    centre: tuple[float, float]
    covariance: tuple[tuple[float, float], tuple[float, float]]
    quantile: float
    rank: int

    def score(self, trajectory: tuple[Sample, ...]) -> float:
        inv = np.linalg.inv(np.asarray(self.covariance))
        centre = np.asarray(self.centre)
        residuals = np.array([(s.residual_a, s.residual_b)
                              for s in trajectory]) - centre
        return float(np.sqrt(np.max(np.einsum(
            "ni,ij,nj->n", residuals, inv, residuals))))

    def covers(self, trajectory: tuple[Sample, ...]) -> bool:
        return self.score(trajectory) <= self.quantile + 1.0e-12

    def area(self, _trajectory: tuple[Sample, ...]) -> float:
        return float(math.pi * self.quantile**2 *
                     math.sqrt(np.linalg.det(np.asarray(self.covariance))))


def fit_ellipse(training: list[tuple[Sample, ...]],
                calibration: list[tuple[Sample, ...]],
                alpha: float = 0.05) -> Ellipse:
    if not training or not calibration:
        raise ValueError("empty fit")
    residuals = np.array([(s.residual_a, s.residual_b)
                          for trajectory in training for s in trajectory])
    centre = np.mean(residuals, axis=0)
    covariance = np.cov(residuals, rowvar=False) + 1.0e-8 * np.eye(2)
    provisional = Ellipse(tuple(map(float, centre)),
                          tuple(tuple(map(float, row)) for row in covariance),
                          1.0, 0)
    quantile, rank = split_conformal_quantile(
        [provisional.score(t) for t in calibration], alpha)
    return replace(provisional, quantile=quantile, rank=rank)


def run_study(*, seed: int, splits: int, train: int, calibration: int,
              test: int, steps: int, burn_in: int = 20) -> dict:
    if min(splits, train, calibration, test, steps) < 1:
        raise ValueError("nonempty splits required")
    hashes = source_hashes()
    root_rng = Random(seed)
    rows = []
    for split in range(splits):
        seeds = [root_rng.randrange(2**63)
                 for _ in range(train + calibration + test)]
        for arm, (sigma_a, sigma_b, correlation) in NOISE_ARMS.items():
            trajectories = [generate_trajectory(
                seed=trial_seed, steps=steps, burn_in=burn_in,
                sensor_sigma_a=sigma_a, sensor_sigma_b=sigma_b,
                sensor_correlation=correlation) for trial_seed in seeds]
            training = trajectories[:train]
            calibrated = trajectories[train:train + calibration]
            held_out = trajectories[train + calibration:]
            for method in METHODS:
                tube = (fit_ellipse(training, calibrated) if method == "global_ellipse"
                        else fit_tube(training, calibrated, method=method))
                rows.append({
                    "split": split, "arm": arm, "method": method,
                    "covered": sum(tube.covers(t) for t in held_out),
                    "area": float(np.mean([tube.area(t) for t in held_out])),
                    "tube": asdict(tube),
                    "split_seed_digest": hashlib.sha256(
                        json.dumps(seeds).encode()).hexdigest(),
                })
    if source_hashes() != hashes:
        raise AssertionError("source changed during experiment")
    return {"status": "host_only_asymmetric_current_noise",
            "seed": seed, "splits": splits, "train": train,
            "calibration": calibration, "test": test, "steps": steps,
            "burn_in": burn_in, "noise_arms": NOISE_ARMS,
            "methods": METHODS, "rows": rows,
            "source_sha256": hashes,
            "true_angle_flux_speed_used_by_policy": False,
            "hardware_claim": False}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20261007)
    parser.add_argument("--splits", type=int, default=10)
    parser.add_argument("--train", type=int, default=100)
    parser.add_argument("--calibration", type=int, default=200)
    parser.add_argument("--test", type=int, default=300)
    parser.add_argument("--steps", type=int, default=40)
    parser.add_argument("--out", type=Path, default=ROOT /
                        "experiments/asymmetric_current_noise/holdout.json")
    args = parser.parse_args()
    result = run_study(seed=args.seed, splits=args.splits, train=args.train,
                       calibration=args.calibration, test=args.test,
                       steps=args.steps)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False),
                        encoding="utf-8")
    print(json.dumps({"splits": result["splits"],
                      "rows": len(result["rows"])}, indent=2))


if __name__ == "__main__":
    main()
