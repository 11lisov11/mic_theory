"""Data-only four-target information on captured estimated LIVE voltage histories."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np

from control.four_parameter_current_information import predicted_parameter_history, conditional_parameter_information


def audit_trial(job):
    row, nominal = job
    output = []
    for history in row["estimated_information_histories"]:
        record = dict(seed=row["seed"], scenario=row["scenario"], method=row["method"], start_s=history["start_s"],
            window_steps=len(history["commands"]), accepted_samples=sum(history["accepted_post_step_mask"]), failure=None)
        if record["window_steps"] != 400 or len(history["accepted_post_step_mask"]) != 400:
            raise ValueError("registered forty-ms history shape changed")
        try:
            if record["accepted_samples"] < 12:
                raise ValueError("insufficient received samples")
            _, sensitivity = predicted_parameter_history(history["estimated_anchor"], history["commands"], history["dt_s"], nominal)
            mask = np.array(history["accepted_post_step_mask"], dtype=bool)
            info = conditional_parameter_information(sensitivity[mask], history["measurement_covariance"])
            record.update(weakest_information=float(info["eigenvalues"][0]),
                information_eigenvalues=info["eigenvalues"].tolist(), posterior_trace=info["posterior_trace"],
                nuisance_rank=info["nuisance_rank"], nuisance_removed_fraction=info["nuisance_removed_fraction"])
        except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
            record.update(failure=str(error), weakest_information=None, information_eigenvalues=None,
                          posterior_trace=None, nuisance_rank=None, nuisance_removed_fraction=None)
        output.append(record)
    return output


def aggregate(rows, result):
    summaries = []
    for c in result["cases"]:
        for m in result["methods"]:
            for start in (.25, .35, .8, 1.3, 1.7):
                group = [r for r in rows if r["scenario"] == c and r["method"] == m and np.isclose(r["start_s"], start)]
                if len(group) != len(result["seeds"]) or {r["seed"] for r in group} != set(result["seeds"]):
                    raise ValueError("incomplete common-seed information audit grid")
                healthy = not any(r["failure"] is not None for r in group)
                summaries.append(dict(scenario=c, method=m, start_s=start, failures=sum(r["failure"] is not None for r in group),
                    accepted_samples_mean=float(np.mean([r["accepted_samples"] for r in group])),
                    weakest_information=float(np.mean([r["weakest_information"] for r in group])) if healthy else None,
                    posterior_trace=float(np.mean([r["posterior_trace"] for r in group])) if healthy else None))
    return summaries


def main():
    from concurrent.futures import ProcessPoolExecutor
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--jobs", type=int, default=12)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("positive job count required")
    path = args.directory/"results.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in result["source_sha256"].items()):
        raise RuntimeError("frozen source hashes changed")
    from tools.study_parameter_adaptive_speed import DEFAULT_BUNDLE, nominal_motor
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != result["bundle_sha256"]:
        raise RuntimeError("bundle changed")
    nominal = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    rows = []
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for audit in pool.map(audit_trial, [(r, nominal) for r in result["rows"]]):
            rows.extend(audit)
    summaries = aggregate(rows, result)
    paths = [Path(__file__).resolve(), Path(__file__).resolve().parents[1]/"control/four_parameter_current_information.py"]
    analysis = dict(rows=rows, aggregates=summaries,
        raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), audit_source_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        statistically_confirmed=False, control_gain_claim=False,
        contract="four targets including leakage; data-only initial-state/voltage/current-bias projection; estimated causal anchors only, no truth")
    (args.directory/"four_target_information.json").write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding="utf-8")
    with (args.directory/"four_target_information.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)
    print(json.dumps(dict(histories=len(rows), failed_histories=sum(r["failure"] is not None for r in rows),
                         contract=analysis["contract"])))


if __name__ == "__main__":
    main()
