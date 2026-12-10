"""Equal-probe-budget closed-loop pilot on the frozen current-only stress loop."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

from tools import study_parameter_adaptive_speed as benchmark
from control.control_relevant_probe_selector import ControlRelevantProbeFOC, ProbeConfig, WORDS


METHODS = ("no_probe", *WORDS, "adaptive")


def execute(job):
    job = dict(job)
    arm = job.pop("arm")
    if arm not in METHODS:
        raise ValueError("unknown probe arm")
    original = benchmark.ParameterAdaptiveInductionEKF
    context = {}
    def observer_factory(nominal, covariance, **kwargs):
        observer = original(nominal, covariance, **kwargs)
        context["observer"] = observer
        return observer
    def controller_factory(motor, config):
        controller = ControlRelevantProbeFOC(motor, replace(config, torque_limit=.6),
            observer=context["observer"], mode="none" if arm == "no_probe" else arm)
        context["controller"] = controller
        return controller
    with patch.object(benchmark, "ParameterAdaptiveInductionEKF", observer_factory), \
         patch.object(benchmark, "CurrentOnlySpeedFOC", controller_factory):
        row, trace = benchmark.run_trial(**job, method="joint_coupled")
    row["base_method"], row["method"] = row["method"], arm
    row["torque_limit_nm"] = .6
    row.update(context["controller"].probe_diagnostics())
    return row, trace


def source_hashes():
    hashes = benchmark.source_hashes()
    for relative in ("control/control_relevant_probe_selector.py", "tools/study_control_relevant_probe.py",
                     "docs/control_relevant_probe_protocol.md", "control/control_relevant_parameter_information.py",
                     "control/parameter_adaptive_induction_ekf.py", "control/timestamped_current_observer.py",
                     "tools/study_parameter_adaptive_speed.py", "tools/study_current_observer_stress.py"):
        path = benchmark.ROOT/relative
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--seed-offset", type=int, default=100200)
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--methods", choices=METHODS, nargs="+", default=list(METHODS))
    parser.add_argument("--cases", choices=benchmark.CASES, nargs="+", default=list(benchmark.CASES))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.seeds < 1 or args.jobs < 1 or args.seed_offset < 100200 or args.seed_offset+args.seeds > 100210:
        parser.error("positive counts; reserved training seeds100200--100209 only")
    if len(set(args.methods)) != len(args.methods) or len(set(args.cases)) != len(args.cases):
        parser.error("duplicate cases/arms")
    if (args.out/"results.json").exists():
        parser.error("do not overwrite evidence")
    args.out.mkdir(parents=True, exist_ok=True)
    nominal = benchmark.nominal_motor(json.loads(benchmark.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    hashes = source_hashes()
    bundle_hash = hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest()
    jobs = [dict(nominal=nominal, seed=args.seed_offset+i, case=c, arm=m, duration=2.5, save_trace=i == 0)
            for c in args.cases for i in range(args.seeds) for m in args.methods]
    rows, traces = [], []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for row, trace in pool.map(execute, jobs):
            rows.append(row)
            if trace:
                traces.append(dict(scenario=row["scenario"], method=row["method"], trace=trace))
            if len(rows) % 12 == 0:
                print(f"{len(rows)}/{len(jobs)}; failures {sum(r['failure'] is not None for r in rows)}", flush=True)
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items()):
        raise RuntimeError("frozen source changed during run")
    if hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise RuntimeError("input bundle changed during run")
    result = dict(rows=rows, traces=traces, seeds=list(range(args.seed_offset, args.seed_offset+args.seeds)),
        methods=args.methods, cases=args.cases, runtime_s=time.perf_counter()-started,
        source_sha256=hashes, bundle_sha256=bundle_hash, stage="exploratory probe pilot/training",
        settings=dict(dt_s=benchmark.DT, duration_s=2.5, torque_limit_nm=.6, probe=asdict(ProbeConfig())),
        hardware_claim=False, novelty_claim=False, angle_claim=False, confirmation_holdout_opened=False,
        contract="common exogenous seeds, current/command voltage only; equal commanded probe norms, report realized energy")
    (args.out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(trials=len(rows), runtime_s=result["runtime_s"],
                         failures=sum(r["failure"] is not None for r in rows))))


if __name__ == "__main__":
    main()
