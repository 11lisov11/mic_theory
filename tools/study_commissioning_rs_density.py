"""Equal tuning-grid access for unprobed and burst joint10 adaptive observers."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

from tools import study_leakage_commissioning as commissioning


DENSITIES = dict(q00001=1e-5, q001=1e-3, q01=1e-2, q1=1e-1)
PROFILES = ("none", "ramp_100ms")
METHODS = tuple(f"{p}_{q}" for p in PROFILES for q in DENSITIES)


def execute(job):
    job = dict(job)
    density_name = job.pop("density_name")
    profile = job["profile"]
    if density_name not in DENSITIES or profile not in PROFILES:
        raise ValueError("unknown density/profile grid cell")
    original = commissioning.LeakageAdaptiveInductionEKF
    def factory(nominal, covariance, **kwargs):
        observer = original(nominal, covariance, **kwargs)
        observer.q_spectral[6] = DENSITIES[density_name]
        return observer
    with patch.object(commissioning, "LeakageAdaptiveInductionEKF", factory):
        row, trace = commissioning.execute(job)
    row["profile"] = row["method"]
    row["rs_process_density"] = DENSITIES[density_name]
    row["method"] += "_"+density_name
    return row, trace


def source_hashes():
    hashes = commissioning.source_hashes()
    for relative in ("tools/study_commissioning_rs_density.py", "docs/commissioning_rs_density_protocol.md"):
        path = commissioning.benchmark.ROOT/relative
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--seed-offset", type=int, default=103200)
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.seeds < 1 or args.jobs < 1 or args.seed_offset < 103200 or args.seed_offset+args.seeds > 103210:
        parser.error("positive counts, registered training seeds103200--103209 only")
    if (args.out/"results.json").exists():
        parser.error("do not overwrite evidence")
    args.out.mkdir(parents=True, exist_ok=True)
    benchmark = commissioning.benchmark
    nominal = benchmark.nominal_motor(json.loads(benchmark.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    hashes = source_hashes()
    bundle_hash = hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest()
    jobs = [dict(nominal=nominal, seed=args.seed_offset+i, case=c, profile=p, density_name=q, duration=2.5)
            for c in benchmark.CASES for i in range(args.seeds) for p in PROFILES for q in DENSITIES]
    rows, traces = [], []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for row, trace in pool.map(execute, jobs):
            rows.append(row)
            traces.append(dict(seed=row["seed"], scenario=row["scenario"], method=row["method"], trace=trace))
            if len(rows) % 16 == 0:
                print(f"{len(rows)}/{len(jobs)}; failures {sum(r['failure'] is not None for r in rows)}", flush=True)
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items()):
        raise RuntimeError("frozen source changed during run")
    if hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise RuntimeError("bundle changed")
    result = dict(rows=rows, traces=traces, methods=list(METHODS), cases=list(benchmark.CASES),
        seeds=list(range(args.seed_offset, args.seed_offset+args.seeds)), runtime_s=time.perf_counter()-started,
        source_sha256=hashes, bundle_sha256=bundle_hash, stage="exploratory commissioning/Rs-density factorial",
        settings=dict(dt_s=benchmark.DT, duration_s=2.5, torque_limit_nm=.6, rs_densities=DENSITIES),
        hardware_claim=False, novelty_claim=False, confirmation_holdout_opened=False,
        contract="same RsQ grid on strong unprobed/burst references; no actual drift input, no posterior freeze")
    (args.out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(trials=len(rows), runtime_s=result["runtime_s"])))


if __name__ == "__main__":
    main()
