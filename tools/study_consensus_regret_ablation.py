"""Independent consensus-gate ablation against pure minimax regret."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import study_consensus_regret_pwm as study
from tools.analyze_control_feedback_oracle import analyze_paired


ARMS = ("regret_only", "consensus_regret")
SCENARIOS = ("load_step", "rs_error", "noise_x3")
SOURCE_PATHS = (*study.SOURCE_PATHS,
                "tools/study_consensus_regret_ablation.py",
                "tools/analyze_control_feedback_oracle.py")


def _hashes() -> dict[str, str]:
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in SOURCE_PATHS}


def _trial(*, seed: int, scenario: str, arm: str, steps: int) -> dict:
    original = study.select_vector

    def select(method: str, models: list, measured_i: tuple[float, float],
               target_i: tuple[float, float], previous: int,
               inverter: object) -> tuple[int, bool]:
        if method != "regret_only":
            return original(method, models, measured_i, target_i,
                            previous, inverter)
        costs, feasible = study._candidate_costs(
            models, measured_i, target_i, previous, inverter)
        if not feasible:
            return 0, True
        best_per_model = np.min(costs[:, feasible], axis=1)
        return min(feasible, key=lambda vector: (
            max(costs[:, vector] - best_per_model),
            float(np.mean(costs[:, vector])), vector)), False

    with patch.object(study, "select_vector", select):
        return study.run_trial(seed=seed, method=arm,
                               scenario=scenario, steps=steps)


def run_study(*, seed_offset: int = 40200, seeds: int = 3,
              steps: int = 800, repeats: int = 10000) -> tuple[dict, list[dict]]:
    if seeds < 2:
        raise ValueError("at least two seed groups required")
    hashes = _hashes()
    rows = [_trial(seed=seed, scenario=scenario, arm=arm, steps=steps)
            for seed in range(seed_offset, seed_offset + seeds)
            for scenario in SCENARIOS for arm in ARMS]
    for seed in range(seed_offset, seed_offset + seeds):
        for scenario in SCENARIOS:
            arms = [row for row in rows if row["seed"] == seed
                    and row["scenario"] == scenario]
            if len(arms) != 2 or any(arms[0][field] != arms[1][field]
                for field in ("actual_rs_ohm", "actual_rr_ohm",
                              "actual_lm_h", "actual_j_kg_m2")):
                raise AssertionError("unpaired motor draw")
    analyses = {}
    for metric in ("mean_current_tracking_error_a", "switch_events"):
        mapped = [{
            "seed": row["seed"], "scenario": row["scenario"],
            "controller": "consensus_ablation",
            "measurement_policy": row["method"],
            "mean_abs_speed_error": row[metric],
        } for row in rows]
        analyses[metric] = analyze_paired(
            mapped, policies=ARMS, bootstrap_repeats=repeats)
    summary = {
        "status": "synthetic_current_loop_only", "seed_range": [seed_offset, seed_offset + seeds - 1],
        "steps": steps, "arms": list(ARMS), "scenarios": list(SCENARIOS),
        "analysis": analyses, "source_sha256": hashes,
        "total_overcurrent_steps": sum(row["overcurrent_count"] for row in rows),
        "true_state_or_angle_delivered_to_policy": False,
        "hardware_claim": False,
    }
    if _hashes() != hashes:
        raise AssertionError("source changed during study")
    return summary, rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed-offset", type=int, default=40200)
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--steps", type=int, default=800)
    parser.add_argument("--out", type=Path, default=ROOT /
                        "experiments/consensus_regret_pwm/ablation_pilot")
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
        "status", "seed_range", "steps", "total_overcurrent_steps")}, indent=2))


if __name__ == "__main__":
    main()
