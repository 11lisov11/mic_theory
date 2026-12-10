"""Frozen factorial diagnostic: extra leakage state and fixed d-axis probing."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

import numpy as np

from tools import study_parameter_adaptive_speed as benchmark
from control.control_relevant_probe_selector import ControlRelevantProbeFOC
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF


METHODS = ("joint9_none", "joint10_none", "joint9_d_axis", "joint10_d_axis")


class ForecastPointEstimate:
    """An estimated motor snapshot for the unchanged fixed-word predictor."""
    def __init__(self, observer):
        self.observer = observer

    @property
    def x(self):
        return np.r_[self.observer.x[:6], np.zeros(3)]

    @property
    def nominal(self):
        return self.observer.controller_motor()

    @property
    def r(self):
        return self.observer.r


def execute(job):
    job = dict(job)
    arm = job.pop("arm")
    if arm not in METHODS:
        raise ValueError("unknown leakage/probe arm")
    original = benchmark.ParameterAdaptiveInductionEKF
    context = {}
    def observer_factory(nominal, covariance, **kwargs):
        if arm.startswith("joint10"):
            kwargs["active"] = (*kwargs.get("active", (True, True, True)), True)
            observer = LeakageAdaptiveInductionEKF(nominal, covariance, **kwargs)
        else:
            observer = original(nominal, covariance, **kwargs)
        context["observer"] = observer
        return observer
    def controller_factory(motor, config):
        controller = ControlRelevantProbeFOC(motor, replace(config, torque_limit=.6),
            observer=ForecastPointEstimate(context["observer"]), mode="d_axis" if arm.endswith("d_axis") else "none")
        context["controller"] = controller
        return controller
    with patch.object(benchmark, "ParameterAdaptiveInductionEKF", observer_factory), \
         patch.object(benchmark, "CurrentOnlySpeedFOC", controller_factory):
        row, trace = benchmark.run_trial(**job, method="joint_coupled")
    row["base_method"], row["method"] = row["method"], arm
    row["torque_limit_nm"] = .6
    row.update(context["controller"].probe_diagnostics())
    row["estimated_motor"] = {key: float(getattr(context["observer"].controller_motor(), key))
                              for key in ("rs", "rr", "lm", "ls", "lr", "leakage")}
    return row, trace


def source_hashes():
    hashes = benchmark.source_hashes()
    for relative in ("tools/study_leakage_probe_ablation.py", "control/leakage_adaptive_induction_ekf.py",
        "docs/leakage_probe_ablation_protocol.md", "control/control_relevant_probe_selector.py",
        "control/control_relevant_parameter_information.py", "control/parameter_adaptive_induction_ekf.py",
        "control/timestamped_current_observer.py", "tools/study_parameter_adaptive_speed.py",
        "tools/study_current_observer_stress.py"):
        path = benchmark.ROOT/relative
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--seed-offset", type=int, default=101200)
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.seeds < 1 or args.jobs < 1 or args.seed_offset < 101200 or args.seed_offset+args.seeds > 101210:
        parser.error("positive counts and reserved training seeds101200--101209 only")
    if (args.out/"results.json").exists():
        parser.error("do not overwrite evidence")
    args.out.mkdir(parents=True, exist_ok=True)
    nominal = benchmark.nominal_motor(json.loads(benchmark.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    hashes = source_hashes()
    bundle_hash = hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest()
    jobs = [dict(nominal=nominal, seed=args.seed_offset+i, case=c, arm=m, duration=2.5, save_trace=i == 0)
            for c in benchmark.CASES for i in range(args.seeds) for m in METHODS]
    rows, traces = [], []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for row, trace in pool.map(execute, jobs):
            rows.append(row)
            if trace:
                traces.append(dict(scenario=row["scenario"], method=row["method"], trace=trace))
            if len(rows) % 8 == 0:
                print(f"{len(rows)}/{len(jobs)}; failures {sum(r['failure'] is not None for r in rows)}", flush=True)
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items()):
        raise RuntimeError("frozen source changed during run")
    if hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise RuntimeError("input bundle changed")
    result = dict(rows=rows, traces=traces, methods=list(METHODS), cases=list(benchmark.CASES),
        seeds=list(range(args.seed_offset, args.seed_offset+args.seeds)), runtime_s=time.perf_counter()-started,
        settings=dict(dt_s=benchmark.DT, duration_s=2.5, torque_limit_nm=.6),
        source_sha256=hashes, bundle_sha256=bundle_hash, stage="exploratory leakage/probe factorial",
        hardware_claim=False, novelty_claim=False, confirmation_holdout_opened=False,
        contract="same current/voltage-only direct adaptive loop; estimated leakage is not provided by plant")
    (args.out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(trials=len(rows), runtime_s=result["runtime_s"])))


if __name__ == "__main__":
    main()
