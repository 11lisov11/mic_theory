"""Paired split analysis of current-residual noise asymmetry."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


ARMS = ("isotropic", "anisotropic")
METHODS = ("raw_global", "c6_current", "continuous_current", "global_ellipse")


def analyze(result: dict, *, bootstrap_seed: int = 20261008,
            resamples: int = 20000) -> dict:
    if result["status"] != "host_only_asymmetric_current_noise":
        raise ValueError("unexpected study")
    indexed: dict[tuple[int, str, str], dict] = {}
    for row in result["rows"]:
        key = (row["split"], row["arm"], row["method"])
        if key in indexed:
            raise ValueError("duplicate row")
        indexed[key] = row
    expected = {(split, arm, method)
                for split in range(result["splits"])
                for arm in ARMS for method in METHODS}
    if set(indexed) != expected:
        raise ValueError("incomplete paired study")
    n = result["splits"]
    rng = np.random.default_rng(bootstrap_seed)
    boot = rng.integers(0, n, size=(resamples, n))
    by_arm = {}
    ratios = {}
    for arm in ARMS:
        methods = {}
        for method in METHODS:
            rows = [indexed[(split, arm, method)] for split in range(n)]
            methods[method] = {
                "mean_area_a2": float(np.mean([row["area"] for row in rows])),
                "covered": int(sum(row["covered"] for row in rows)),
                "trials": n * result["test"],
            }
        ellipse = np.array([indexed[(split, arm, "global_ellipse")]["area"]
                            for split in range(n)])
        c6 = np.array([indexed[(split, arm, "c6_current")]["area"]
                       for split in range(n)])
        ratio = c6 / ellipse
        ratios[arm] = ratio
        boot_mean = np.mean(ratio[boot], axis=1)
        by_arm[arm] = {
            "methods": methods,
            "c6_to_ellipse_area_ratio": float(np.mean(ratio)),
            "paired_bootstrap_95_ci": [
                float(x) for x in np.quantile(boot_mean, [0.025, 0.975])],
            "c6_smaller_split_count": int(np.sum(ratio < 1.0)),
        }
    interaction = ratios["anisotropic"] - ratios["isotropic"]
    boot_interaction = np.mean(interaction[boot], axis=1)
    return {"status": "synthetic_not_hardware_evidence",
            "seed": result["seed"], "splits": n,
            "bootstrap_seed": bootstrap_seed,
            "bootstrap_resamples": resamples,
            "resampling_unit": "paired whole split",
            "by_arm": by_arm,
            "anisotropic_minus_isotropic_c6_to_ellipse_ratio": {
                "mean": float(np.mean(interaction)),
                "paired_bootstrap_95_ci": [
                    float(x) for x in np.quantile(
                        boot_interaction, [0.025, 0.975])],
            },
            "source_sha256": result["source_sha256"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    output = analyze(json.loads(args.input.read_text(encoding="utf-8")))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(output, indent=2, allow_nan=False),
                        encoding="utf-8")
    print(json.dumps({"by_arm": {
        arm: {"ratio": row["c6_to_ellipse_area_ratio"],
              "ci": row["paired_bootstrap_95_ci"]}
        for arm, row in output["by_arm"].items()},
        "interaction": output[
            "anisotropic_minus_isotropic_c6_to_ellipse_ratio"]}, indent=2))


if __name__ == "__main__":
    main()
