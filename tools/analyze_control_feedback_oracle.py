"""Seed-group simultaneous intervals for the feedback-oracle audit."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np


POLICIES = ("simulator_state", "no_state_correction")


def analyze_paired(rows: list[dict], *, policies: tuple[str, str],
                   bootstrap_repeats: int = 10000) -> dict:
    if bootstrap_repeats < 100 or not rows:
        raise ValueError("nonempty study and at least 100 bootstrap repeats required")
    if len(policies) != 2 or len(set(policies)) != 2:
        raise ValueError("two distinct policies required")
    seeds = sorted({int(row["seed"]) for row in rows})
    cells = sorted({(row["scenario"], row["controller"]) for row in rows})
    if len(seeds) < 2:
        raise ValueError("at least two seed groups required")
    lookup: dict[tuple, dict[str, dict]] = {}
    for row in rows:
        key = (int(row["seed"]), row["scenario"], row["controller"])
        policy = row["measurement_policy"]
        if policy not in policies or policy in lookup.setdefault(key, {}):
            raise ValueError("invalid or duplicated measurement policy")
        lookup[key][policy] = row
    effects = np.empty((len(seeds), len(cells)))
    for i, seed in enumerate(seeds):
        for j, (scenario, controller) in enumerate(cells):
            arms = lookup.get((seed, scenario, controller), {})
            if set(arms) != set(policies):
                raise ValueError("incomplete paired seed/cell")
            effects[i, j] = (float(arms[policies[1]]["mean_abs_speed_error"])
                             - float(arms[policies[0]]["mean_abs_speed_error"]))
    if not np.all(np.isfinite(effects)):
        raise ValueError("nonfinite speed-error effect")
    estimate = np.mean(effects, axis=0)
    standard_error = np.std(effects, axis=0, ddof=1) / np.sqrt(len(seeds))
    rng = np.random.default_rng(20261004)
    indices = rng.integers(0, len(seeds), size=(bootstrap_repeats, len(seeds)))
    resampled = np.mean(effects[indices], axis=1)
    active = standard_error > 0.0
    if np.any(active):
        max_statistic = np.max(
            np.abs((resampled[:, active] - estimate[active]) / standard_error[active]),
            axis=1)
        critical = float(np.quantile(max_statistic, 0.95))
    else:
        critical = 0.0
    output_cells = []
    for j, (scenario, controller) in enumerate(cells):
        half_width = critical * standard_error[j]
        output_cells.append({
            "scenario": scenario, "controller": controller,
            "mean_policy_b_minus_a_rad_s": float(estimate[j]),
            "simultaneous95_low": float(estimate[j] - half_width),
            "simultaneous95_high": float(estimate[j] + half_width),
            "nominal_bootstrap95_low": float(np.quantile(resampled[:, j], 0.025)),
            "nominal_bootstrap95_high": float(np.quantile(resampled[:, j], 0.975)),
        })
    return {
        "method": "seed-group bootstrap max-|t| simultaneous 95% intervals",
        "bootstrap_repeats": bootstrap_repeats,
        "policies": list(policies),
        "seed_range": [seeds[0], seeds[-1]], "seed_count": len(seeds),
        "cell_count": len(cells), "critical_max_t": critical,
        "positive_effect_means_policy_a_lower_speed_error": True,
        "cells": output_cells,
    }


def analyze(rows: list[dict], *, bootstrap_repeats: int = 10000) -> dict:
    result = analyze_paired(rows, policies=POLICIES,
                            bootstrap_repeats=bootstrap_repeats)
    result["positive_effect_means_oracle_lower_speed_error"] = result.pop(
        "positive_effect_means_policy_a_lower_speed_error")
    result.pop("policies")
    for cell in result["cells"]:
        cell["mean_no_state_minus_oracle_rad_s"] = cell.pop(
            "mean_policy_b_minus_a_rad_s")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with args.trials.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    payload = analyze(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps({key: payload[key] for key in (
        "method", "seed_count", "cell_count", "critical_max_t")}, indent=2))


if __name__ == "__main__":
    main()
