"""Exact local-matrix counterexample, NOT an induction-drive gain experiment."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def counterexample():
    mapping = np.array([[1., 0., 0., 0.], [0., 1., 0., 0.]])
    unmeasured_task = np.array([0., 0., 1., 0.])
    fisher_a = np.diag([99., 99., 0., 0.])
    fisher_b = np.eye(4)*9.
    a = np.linalg.solve(np.eye(4)+fisher_a, np.eye(4))
    b = np.linalg.solve(np.eye(4)+fisher_b, np.eye(4))
    risk_a, risk_b = (float(np.trace(mapping@p@mapping.T)) for p in (a, b))
    other_a, other_b = (float(unmeasured_task@p@unmeasured_task) for p in (a, b))
    return dict(command_map=mapping.tolist(), other_task_map=unmeasured_task.tolist(),
        fisher_a=fisher_a.tolist(), fisher_b=fisher_b.tolist(), posterior_a=a.tolist(), posterior_b=b.tolist(),
        command_risk_a=risk_a, command_risk_b=risk_b, command_risk_ratio=risk_a/risk_b,
        other_task_variance_a=other_a, other_task_variance_b=other_b, other_task_ratio=other_a/other_b,
        same_task_for_all_candidates=True, psd_fisher=True,
        contract="synthetic normalized local linear tasks; no motor dynamics, tracking, shaft-angle or novelty claim")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("never overwrite evidence")
    value = counterexample()
    value["source_sha256"] = {str(Path(__file__).resolve()): hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(command_risk_ratio=value["command_risk_ratio"], other_task_ratio=value["other_task_ratio"])))


if __name__ == "__main__":
    main()
