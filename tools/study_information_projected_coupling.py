"""Frozen exploratory causal-information coupling pilot on an unchanged loop."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

from tools import study_parameter_adaptive_speed as benchmark
from tools.study_torque_capped_adaptation import configured_trial
from control.information_projected_parameter_coupling import (
    InformationCouplingConfig, InformationHistoryReplay, InformationProjectedInductionEKF,
)

METHODS = dict(direct="joint_coupled", joint_only="joint_estimator",
               diagonal="joint_confidence", projected_bias="joint_coupled",
               projected_known="joint_coupled")


def execute(job):
    job = dict(job)
    method = job.pop("arm")
    if method not in METHODS:
        raise ValueError("unknown coupling arm")
    job["method"] = METHODS[method]
    job["torque_limit"] = .6
    diagnostics = {}
    if method.startswith("projected_"):
        config = InformationCouplingConfig(unknown_biases=method == "projected_bias")
        def observer_factory(nominal, covariance, **kwargs):
            observer = InformationProjectedInductionEKF(nominal, covariance,
                coupling_config=config, **kwargs)
            diagnostics["observer"] = observer
            return observer
        with patch.object(benchmark, "ParameterAdaptiveInductionEKF", observer_factory), \
             patch.object(benchmark, "TimestampedCurrentObserver", InformationHistoryReplay):
            row, trace = configured_trial(job)
        row.update(diagnostics["observer"].information_diagnostics())
        row["coupling_config"] = asdict(config)
    else:
        row, trace = configured_trial(job)
    row["method"] = method
    return row, trace


def source_hashes():
    hashes = benchmark.source_hashes()
    for relative in ("tools/study_information_projected_coupling.py",
                     "control/information_projected_parameter_coupling.py",
                     "control/control_relevant_parameter_information.py",
                     "control/parameter_adaptive_induction_ekf.py",
                     "control/timestamped_current_observer.py",
                     "tools/study_parameter_adaptive_speed.py",
                     "tools/study_torque_capped_adaptation.py",
                     "tools/study_current_observer_stress.py",
                     "docs/information_projected_coupling_protocol.md"):
        path = benchmark.ROOT/relative
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--seed-offset", type=int, default=98200)
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--duration", type=float, default=2.5)
    parser.add_argument("--cases", nargs="+", choices=benchmark.CASES, default=list(benchmark.CASES))
    parser.add_argument("--methods", nargs="+", choices=list(METHODS), default=list(METHODS))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.seeds < 1 or args.jobs < 1 or args.duration < .81:
        parser.error("positive counts and duration at least.81s required")
    if args.seed_offset < 98200 or args.seed_offset+args.seeds > 98210:
        parser.error("only reserved pilot/training98200--98209; holdout is locked")
    if len(set(args.methods)) != len(args.methods) or len(set(args.cases)) != len(args.cases):
        parser.error("duplicate arms/cases")
    if (args.out/"results.json").exists():
        parser.error("do not overwrite evidence")
    args.out.mkdir(parents=True, exist_ok=True)
    nominal = benchmark.nominal_motor(json.loads(benchmark.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    hashes = source_hashes()
    bundle_hash = hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest()
    jobs = [dict(nominal=nominal, seed=args.seed_offset+i, case=case, arm=arm,
                 duration=args.duration, save_trace=i == 0)
            for case in args.cases for i in range(args.seeds) for arm in args.methods]
    rows, traces = [], []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for row, trace in pool.map(execute, jobs):
            rows.append(row)
            if trace:
                traces.append(dict(scenario=row["scenario"], method=row["method"], trace=trace))
            if len(rows) % 10 == 0:
                print(f"{len(rows)}/{len(jobs)}; failures {sum(r['failure'] is not None for r in rows)}", flush=True)
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items()):
        raise RuntimeError("source changed during experiment")
    if hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise RuntimeError("plant bundle changed during experiment")
    result = dict(rows=rows, traces=traces, runtime_s=time.perf_counter()-started,
        source_sha256=hashes, bundle_sha256=bundle_hash,
        seeds=list(range(args.seed_offset, args.seed_offset+args.seeds)), cases=args.cases,
        methods=args.methods, stage="exploratory pilot/training", hardware_claim=False,
        novelty_claim=False, settings=dict(dt_s=benchmark.DT, duration_s=args.duration,
            torque_limit_nm=.6, current_limit_a=2.8, coupling=asdict(InformationCouplingConfig())),
        contract="common seeded exogenous plant; no truth in policy; no confirmation holdout opened")
    (args.out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(trials=len(rows), failures=sum(r["failure"] is not None for r in rows),
                         runtime_s=result["runtime_s"])))


if __name__ == "__main__":
    main()
