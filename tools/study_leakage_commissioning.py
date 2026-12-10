"""Finite-burst commissioning versus strong continuous/unprobed joint10 control."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

from tools import study_parameter_adaptive_speed as benchmark
from tools.study_leakage_probe_ablation import ForecastPointEstimate
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF
from control.leakage_commissioning_burst import LeakageCommissioningFOC, CommissioningSchedule, PROFILES


def execute(job):
    job = dict(job)
    profile = job.pop("profile")
    if profile not in PROFILES:
        raise ValueError("unknown commissioning profile")
    context = {}
    def observer_factory(nominal, covariance, **kwargs):
        kwargs["active"] = (*kwargs.get("active", (True, True, True)), True)
        observer = LeakageAdaptiveInductionEKF(nominal, covariance, **kwargs)
        context["observer"] = observer
        return observer
    def controller_factory(motor, config):
        obs = context["observer"]
        controller = LeakageCommissioningFOC(motor, replace(config, torque_limit=.6),
            observer=obs, forecast_observer=ForecastPointEstimate(obs), profile=profile)
        context["controller"] = controller
        return controller
    with patch.object(benchmark, "ParameterAdaptiveInductionEKF", observer_factory), \
         patch.object(benchmark, "CurrentOnlySpeedFOC", controller_factory):
        row, trace = benchmark.run_trial(**job, method="joint_coupled", save_trace=True)
    row["base_method"], row["method"] = row["method"], profile
    row["torque_limit_nm"] = .6
    row.update(context["controller"].commissioning_diagnostics())
    row["estimated_motor"] = {key: float(getattr(context["observer"].controller_motor(), key))
                              for key in ("rs", "rr", "lm", "ls", "lr", "leakage")}
    return row, trace


def source_hashes():
    hashes = benchmark.source_hashes()
    for relative in ("control/leakage_commissioning_burst.py", "tools/study_leakage_commissioning.py",
        "docs/leakage_commissioning_protocol.md", "control/leakage_adaptive_induction_ekf.py",
        "tools/study_leakage_probe_ablation.py", "control/control_relevant_probe_selector.py",
        "control/control_relevant_parameter_information.py", "control/parameter_adaptive_induction_ekf.py",
        "control/timestamped_current_observer.py", "tools/study_parameter_adaptive_speed.py",
        "tools/study_current_observer_stress.py"):
        path = benchmark.ROOT/relative
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--seed-offset", type=int, default=102200)
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.seeds < 1 or args.jobs < 1 or args.seed_offset < 102200 or args.seed_offset+args.seeds > 102210:
        parser.error("positive counts; registered pilot/training seeds102200--102209 only")
    if (args.out/"results.json").exists():
        parser.error("do not overwrite evidence")
    args.out.mkdir(parents=True, exist_ok=True)
    nominal = benchmark.nominal_motor(json.loads(benchmark.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    hashes = source_hashes()
    bundle_hash = hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest()
    jobs = [dict(nominal=nominal, seed=args.seed_offset+i, case=c, profile=p, duration=2.5)
            for c in benchmark.CASES for i in range(args.seeds) for p in PROFILES]
    rows, traces = [], []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for row, trace in pool.map(execute, jobs):
            rows.append(row)
            traces.append(dict(seed=row["seed"], scenario=row["scenario"], method=row["method"], trace=trace))
            if len(rows) % 12 == 0:
                print(f"{len(rows)}/{len(jobs)}; failures {sum(r['failure'] is not None for r in rows)}", flush=True)
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items()):
        raise RuntimeError("source changed during experiment")
    if hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise RuntimeError("input bundle changed")
    result = dict(rows=rows, traces=traces, methods=list(PROFILES), cases=list(benchmark.CASES),
        seeds=list(range(args.seed_offset, args.seed_offset+args.seeds)), runtime_s=time.perf_counter()-started,
        source_sha256=hashes, bundle_sha256=bundle_hash, stage="exploratory leakage commissioning",
        settings=dict(dt_s=benchmark.DT, duration_s=2.5, torque_limit_nm=.6, schedule=asdict(CommissioningSchedule())),
        hardware_claim=False, novelty_claim=False, confirmation_holdout_opened=False,
        contract="same strong joint10 adaptive model; no parameter/covariance freeze; current/voltage-only finite bursts")
    (args.out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(trials=len(rows), runtime_s=result["runtime_s"])))


if __name__ == "__main__":
    main()
