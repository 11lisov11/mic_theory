"""Paired uncertainty analysis for the innovation-gated FCS host study."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


METRICS = ("tracking_mae_a", "prediction_mse_a2", "switch_events")
PRIMARY = ("tracking_mae_a", "switch_events")
BASELINE = "nominal_matched_switch"
CANDIDATE = "gated_ar1"


def analyze(result: dict, *, seed: int = 20261004,
            resamples: int = 20000) -> dict:
    if result["status"] != "synthetic_current_only_inner_loop":
        raise ValueError("unexpected result")
    grouped: dict[tuple[str, int], dict[str, dict]] = {}
    for row in result["rows"]:
        key = (row["scenario"], row["seed"])
        slot = grouped.setdefault(key, {})
        if row["method"] in slot:
            raise ValueError("duplicate row")
        slot[row["method"]] = row
    if any(set(slot) != set(result["methods"]) for slot in grouped.values()):
        raise ValueError("incomplete paired group")
    rng = np.random.default_rng(seed)
    summary = {}
    family_size = len(result["scenarios"]) * len(PRIMARY)
    for scenario in result["scenarios"]:
        seeds = sorted(key[1] for key in grouped if key[0] == scenario)
        if len(seeds) != result["seeds"]:
            raise ValueError("missing scenario seed")
        slots = [grouped[(scenario, trial_seed)] for trial_seed in seeds]
        bootstrap = rng.integers(0, len(slots),
                                 size=(resamples, len(slots)))
        means = {method: {metric: float(np.mean([slot[method][metric]
                                                for slot in slots]))
                          for metric in METRICS}
                 for method in result["methods"]}
        effects = {}
        for metric in PRIMARY:
            delta = np.array([slot[CANDIDATE][metric] - slot[BASELINE][metric]
                              for slot in slots])
            draws = np.mean(delta[bootstrap], axis=1)
            tail = 0.025 / family_size
            effects[metric] = {
                "paired_mean_candidate_minus_baseline": float(np.mean(delta)),
                "bonferroni_family_95_ci": [
                    float(x) for x in np.quantile(draws, [tail, 1.0 - tail])],
                "unit": "whole paired seed",
            }
        summary[scenario] = {"means": means, "primary_effects": effects}
    return {"status": "synthetic_not_hardware_evidence",
            "candidate": CANDIDATE, "baseline": BASELINE,
            "primary_metrics": list(PRIMARY),
            "family_size": family_size,
            "bootstrap_seed": seed, "bootstrap_resamples": resamples,
            "ar1_rho": result["ar1_rho"],
            "matched_switch_penalty": result["matched_switch_penalty"],
            "by_scenario": summary,
            "source_sha256": result["source_sha256"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    output = analyze(json.loads(args.input.read_text(encoding="utf-8")))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(output, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps({key: row["primary_effects"]
                      for key, row in output["by_scenario"].items()}, indent=2))


if __name__ == "__main__":
    main()
