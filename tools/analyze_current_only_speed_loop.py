"""Paired, seed-clustered analysis of frozen current-only speed-loop trials."""

import argparse
import json
from pathlib import Path

import numpy as np


METRICS = ("tracking_mae_rad_s", "estimation_mae_rad_s", "peak_current_a",
           "steady_torque_std_nm", "steady_current_std_a")


def compare(rows, candidate, baseline, *, bootstrap=10000):
    lookup = {}
    for row in rows:
        key = (row["seed"], row["scenario"], row["method"])
        if key in lookup:
            raise ValueError("duplicate trial")
        if row["failure"] is not None:
            raise ValueError("failed trials cannot be silently excluded")
        lookup[key] = row
    seeds = sorted({row["seed"] for row in rows})
    scenarios = sorted({row["scenario"] for row in rows})
    result = {"candidate": candidate, "baseline": baseline,
              "seed_clusters": len(seeds), "scenarios": scenarios, "metrics": {}}
    samples = np.random.default_rng(97311).integers(0, len(seeds), (bootstrap, len(seeds)))
    for metric in METRICS:
        a, b = [], []
        for seed in seeds:
            ar, br = [], []
            for scenario in scenarios:
                ca = lookup[(seed, scenario, candidate)][metric]
                cb = lookup[(seed, scenario, baseline)][metric]
                if ca is None or cb is None or not np.isfinite(ca + cb):
                    raise ValueError("missing/nonfinite metric")
                ar.append(ca)
                br.append(cb)
            a.append(np.mean(ar))
            b.append(np.mean(br))
        a, b = np.asarray(a), np.asarray(b)
        ratios = np.mean(a[samples], axis=1) / np.mean(b[samples], axis=1)
        differences = np.mean((a-b)[samples], axis=1)
        result["metrics"][metric] = {
            "candidate_mean": float(a.mean()), "baseline_mean": float(b.mean()),
            "ratio": float(a.mean()/b.mean()),
            "ratio_ci95": np.quantile(ratios, [.025, .975]).tolist(),
            "ratio_ci99": np.quantile(ratios, [.005, .995]).tolist(),
            "difference_ci95": np.quantile(differences, [.025, .975]).tolist(),
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--candidate", default="coherence_load_gate")
    parser.add_argument("--baseline", default="fixed_load_q_001")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    data = json.loads(args.results.read_text(encoding="utf-8"))
    result = compare(data["rows"], args.candidate, args.baseline)
    result["scope"] = "pointwise exploratory CI; seed clusters; not a familywise superiority certificate"
    output = json.dumps(result, indent=2, allow_nan=False)
    print(output)
    if args.out:
        args.out.write_text(output, encoding="utf-8")


if __name__ == "__main__":
    main()
