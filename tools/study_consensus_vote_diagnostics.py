"""Instrument whether ensemble voting changes current-only PWM decisions."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import study_consensus_regret_pwm as study


SCENARIOS = ("load_step", "rs_error", "noise_x3")
SOURCE_PATHS = (*study.SOURCE_PATHS, "tools/study_consensus_vote_diagnostics.py")


def _hashes() -> dict[str, str]:
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in SOURCE_PATHS}


def run_trial(*, seed: int, scenario: str, steps: int) -> dict:
    counts = {
        "decisions": 0, "all_models_same_vote": 0,
        "two_thirds_vote": 0, "no_two_thirds_vote": 0,
        "candidate_differs_regret": 0, "candidate_differs_minimax": 0,
        "no_feasible": 0,
    }
    original = study.select_vector

    def observe(method: str, models: list, measured_i: tuple[float, float],
                target_i: tuple[float, float], previous: int,
                inverter: object) -> tuple[int, bool]:
        action, fallback = original(method, models, measured_i, target_i,
                                    previous, inverter)
        counts["decisions"] += 1
        costs, feasible = study._candidate_costs(
            models, measured_i, target_i, previous, inverter)
        if not feasible:
            counts["no_feasible"] += 1
            return action, fallback
        votes = [min(feasible, key=lambda vector: (costs[index, vector], vector))
                 for index in range(len(models))]
        winner_count = max(votes.count(vector) for vector in set(votes))
        counts["all_models_same_vote"] += int(winner_count == len(models))
        has_two_thirds = winner_count >= math.ceil(2.0 * len(models) / 3.0)
        counts["two_thirds_vote"] += int(has_two_thirds)
        counts["no_two_thirds_vote"] += int(not has_two_thirds)
        best = np.min(costs[:, feasible], axis=1)
        regret = min(feasible, key=lambda vector: (
            max(costs[:, vector] - best),
            float(np.mean(costs[:, vector])), vector))
        minimax = min(feasible, key=lambda vector: (max(costs[:, vector]), vector))
        counts["candidate_differs_regret"] += int(action != regret)
        counts["candidate_differs_minimax"] += int(action != minimax)
        return action, fallback

    with patch.object(study, "select_vector", observe):
        result = study.run_trial(seed=seed, method="consensus_regret",
                                 scenario=scenario, steps=steps)
    if counts["decisions"] != steps or (counts["two_thirds_vote"]
            + counts["no_two_thirds_vote"] + counts["no_feasible"] != steps):
        raise AssertionError("decision instrumentation missed steps")
    return {**result, **counts}


def run_study(*, seed_offset: int = 40400, seeds: int = 20,
              steps: int = 2000) -> tuple[dict, list[dict]]:
    if seeds < 1 or steps < 2:
        raise ValueError("nonempty study required")
    hashes = _hashes()
    rows = [run_trial(seed=seed, scenario=scenario, steps=steps)
            for seed in range(seed_offset, seed_offset + seeds)
            for scenario in SCENARIOS]
    summary = {
        "status": "synthetic_host_only", "seed_range": [seed_offset, seed_offset + seeds - 1],
        "steps": steps, "scenarios": list(SCENARIOS),
        "source_sha256": hashes, "hardware_claim": False,
        "scenarios_summary": [{
            "scenario": scenario,
            "decisions": sum(row["decisions"] for row in rows if row["scenario"] == scenario),
            **{name: sum(row[name] for row in rows if row["scenario"] == scenario)
               for name in ("all_models_same_vote", "two_thirds_vote",
                            "no_two_thirds_vote", "candidate_differs_regret",
                            "candidate_differs_minimax", "no_feasible")},
        } for scenario in SCENARIOS],
    }
    if _hashes() != hashes:
        raise AssertionError("source changed during diagnostic study")
    return summary, rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed-offset", type=int, default=40400)
    parser.add_argument("--seeds", type=int, default=20)
    parser.add_argument("--steps", type=int, default=2000)
    parser.add_argument("--out", type=Path, default=ROOT /
                        "experiments/consensus_regret_pwm/vote_diagnostics")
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
    print(json.dumps(summary["scenarios_summary"], indent=2))


if __name__ == "__main__":
    main()
