"""Paired, trajectory-level analysis of the measured-current C6 experiment."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


COMPARATORS = ("raw_global", "continuous_current")


def analyze(result: dict, *, bootstrap_seed: int = 20261005,
            resamples: int = 20000) -> dict:
    if result.get("status") != "synthetic_current_residual_only":
        raise ValueError("unexpected experiment")
    by_split: dict[int, dict[str, dict]] = {}
    for row in result["rows"]:
        slot = by_split.setdefault(int(row["split"]), {})
        if row["method"] in slot:
            raise ValueError("duplicate split/method")
        slot[row["method"]] = row
    if len(by_split) != result["splits"]:
        raise ValueError("missing split")
    methods = set(result["methods"])
    if any(set(slot) != methods for slot in by_split.values()):
        raise ValueError("missing method")
    ordered = [by_split[index] for index in sorted(by_split)]
    rng = np.random.default_rng(bootstrap_seed)
    boot = rng.integers(0, len(ordered), size=(resamples, len(ordered)))
    table = {}
    for method in result["methods"]:
        rows = [slot[method] for slot in ordered]
        table[method] = {
            "mean_area_a2": float(np.mean([row["area"] for row in rows])),
            "covered": int(sum(row["covered"] for row in rows)),
            "trials": len(rows) * result["test"],
            "mean_ood_coverage": (float(np.mean([row["ood_coverage"]
                                                 for row in rows]))
                                  if result["ood"] else None),
        }
    comparisons = {}
    candidate = np.array([slot["c6_current"]["area"] for slot in ordered])
    for baseline in COMPARATORS:
        reference = np.array([slot[baseline]["area"] for slot in ordered])
        ratio = candidate / reference
        means = np.mean(ratio[boot], axis=1)
        comparisons[baseline] = {
            "mean_paired_area_ratio": float(np.mean(ratio)),
            "bootstrap_95_ci": [float(x) for x in np.quantile(means, [0.025, 0.975])],
            "c6_smaller_split_count": int(np.sum(ratio < 1.0)),
            "split_count": len(ordered),
        }
    return {
        "status": "holdout_analysis_not_hardware_evidence",
        "root_seed": result["root_seed"],
        "bootstrap_seed": bootstrap_seed,
        "bootstrap_resamples": resamples,
        "unit_of_resampling": "independent split",
        "methods": table,
        "predeclared_candidate_comparisons": comparisons,
        "source_sha256": result["source_sha256"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = analyze(json.loads(args.input.read_text(encoding="utf-8")))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(result["predeclared_candidate_comparisons"], indent=2))


if __name__ == "__main__":
    main()
