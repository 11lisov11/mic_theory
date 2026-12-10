"""Separately registered higher-band frequencies on the unchanged frozen loop."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

from tools import study_two_timescale_commissioning as frozen


FREQUENCIES = (0, 10, 20, 40, 80)
DENSITIES = dict(q00001=1e-5)
METHODS = tuple(f"{p}_f{f}_q00001" for p in frozen.FAST for f in FREQUENCIES)


def execute(job):
    job = dict(job)
    if job["frequency"] not in FREQUENCIES:
        raise ValueError("unknown registered follow-up frequency")
    job["density_name"] = "q00001"
    with patch.object(frozen, "FREQUENCIES", FREQUENCIES):
        return frozen.execute(job)


def source_hashes():
    hashes = frozen.source_hashes()
    for relative in ("tools/study_flux_corner_commissioning.py", "docs/flux_corner_commissioning_protocol.md",
                     "tools/analyze_two_timescale_commissioning.py", "tools/analyze_leakage_commissioning.py",
                     "tools/analyze_control_relevant_probe.py"):
        path = frozen.benchmark.ROOT/relative
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--seed-offset", type=int, default=105200)
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.seeds < 1 or args.jobs < 1 or args.seed_offset < 105200 or args.seed_offset+args.seeds > 105210:
        parser.error("positive counts, registered training seeds105200--105209 only")
    if (args.out/"results.json").exists():
        parser.error("do not overwrite evidence")
    args.out.mkdir(parents=True, exist_ok=True)
    benchmark = frozen.benchmark
    nominal = benchmark.nominal_motor(json.loads(benchmark.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    hashes = source_hashes()
    bundle_hash = hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest()
    jobs = [dict(nominal=nominal, seed=args.seed_offset+i, case=c, profile=p, frequency=f, duration=2.5)
            for c in benchmark.CASES for i in range(args.seeds) for p in frozen.FAST for f in FREQUENCIES]
    rows, traces = [], []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for row, trace in pool.map(execute, jobs):
            rows.append(row)
            traces.append(dict(seed=row["seed"], scenario=row["scenario"], method=row["method"], trace=trace))
            if len(rows) % 20 == 0:
                print(f"{len(rows)}/{len(jobs)}; failures {sum(r['failure'] is not None for r in rows)}", flush=True)
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items()):
        raise RuntimeError("frozen sources changed")
    if hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise RuntimeError("bundle changed")
    result = dict(rows=rows, traces=traces, methods=list(METHODS), cases=list(benchmark.CASES),
        seeds=list(range(args.seed_offset, args.seed_offset+args.seeds)), runtime_s=time.perf_counter()-started,
        source_sha256=hashes, bundle_sha256=bundle_hash, stage="exploratory flux-corner commissioning",
        settings=dict(dt_s=benchmark.DT, duration_s=2.5, torque_limit_nm=.6, frequencies_hz=list(FREQUENCIES),
                      rs_densities=DENSITIES, flux_relative_amplitude=.05, slow_interval_s=[.3, 1.3]),
        hardware_claim=False, novelty_claim=False, confirmation_holdout_opened=False,
        contract="separately frozen higher-band follow-up, same amplitudes/screen/physical budgets; historical source unchanged")
    (args.out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(trials=len(rows), runtime_s=result["runtime_s"])))


if __name__ == "__main__":
    main()
