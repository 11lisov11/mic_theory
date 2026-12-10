"""Seed-block simultaneous intervals for the current-only PWM candidate."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np


BASELINES = ("nominal_fcs", "minimax_fcs")
CANDIDATE = "consensus_regret"
METRICS = ("mean_current_tracking_error_a", "switch_events")


def analyze(rows: list[dict], *, repeats: int = 10000) -> dict:
    if repeats < 100 or not rows:
        raise ValueError("nonempty input and at least 100 resamples required")
    seeds = sorted({int(row["seed"]) for row in rows})
    scenarios = sorted({row["scenario"] for row in rows})
    if len(seeds) < 2:
        raise ValueError("at least two seed groups required")
    lookup: dict[tuple, dict[str, dict]] = {}
    for row in rows:
        key = (int(row["seed"]), row["scenario"])
        arm = row["method"]
        if arm not in (*BASELINES, CANDIDATE) or arm in lookup.setdefault(key, {}):
            raise ValueError("invalid or duplicate method")
        lookup[key][arm] = row
    cells = [(scenario, baseline) for scenario in scenarios for baseline in BASELINES]
    rng = np.random.default_rng(20261004)
    draw = rng.integers(0, len(seeds), size=(repeats, len(seeds)))
    outputs = {}
    for metric in METRICS:
        effects = np.empty((len(seeds), len(cells)))
        for i, seed in enumerate(seeds):
            for j, (scenario, baseline) in enumerate(cells):
                arms = lookup.get((seed, scenario), {})
                if set(arms) != {*BASELINES, CANDIDATE}:
                    raise ValueError("incomplete paired seed/scenario")
                effects[i, j] = (float(arms[CANDIDATE][metric])
                                 - float(arms[baseline][metric]))
        if not np.all(np.isfinite(effects)):
            raise ValueError("nonfinite outcome")
        estimate = np.mean(effects, axis=0)
        se = np.std(effects, axis=0, ddof=1) / np.sqrt(len(seeds))
        resampled = np.mean(effects[draw], axis=1)
        active = se > 0.0
        critical = float(np.quantile(np.max(
            np.abs((resampled[:, active] - estimate[active]) / se[active]), axis=1),
            0.95)) if np.any(active) else 0.0
        outputs[metric] = {
            "critical_max_t": critical,
            "cells": [{
                "scenario": scenario, "baseline": baseline,
                "mean_candidate_minus_baseline": float(estimate[j]),
                "simultaneous95_low": float(estimate[j] - critical * se[j]),
                "simultaneous95_high": float(estimate[j] + critical * se[j]),
            } for j, (scenario, baseline) in enumerate(cells)],
        }
    return {
        "method": "approximate seed-block max-absolute-t simultaneous 95% intervals",
        "seed_range": [seeds[0], seeds[-1]], "seed_count": len(seeds),
        "comparison_count": len(cells), "bootstrap_repeats": repeats,
        "negative_effect_is_better_for_candidate": True,
        "metrics": outputs,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with args.trials.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    result = analyze(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps({key: result[key] for key in (
        "seed_range", "seed_count", "comparison_count")}, indent=2))


if __name__ == "__main__":
    main()
