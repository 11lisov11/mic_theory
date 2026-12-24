"""One frozen candidate, strong matched references and fresh validation seeds."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import time

from control.current_basis import OCTOBER_ALPHA_BETA_MARKER_A
from tools import study_predictive_current_commissioning as pilot


CELLS = (("none", 0, True), ("ramp_100ms", 0, True), ("none", 10, True),
         ("none", 40, True), ("none", 80, True), ("ramp_100ms", 80, True), ("ramp_100ms", 80, False))
METHODS = tuple(f"{p}_f{f}_q00001_{'on' if a else 'off'}" for p, f, a in CELLS)
CANDIDATE = "ramp_100ms_f80_q00001_on"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.jobs < 1 or (args.out/"results.json").exists():
        parser.error("positive workers, no overwriting evidence")
    args.out.mkdir(parents=True, exist_ok=True)
    benchmark = pilot.frozen.benchmark
    nominal = benchmark.nominal_motor(json.loads(benchmark.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    hashes = pilot.source_hashes()
    for relative in ("tools/study_predictive_current_validation.py", "tools/analyze_predictive_current_validation.py",
                     "docs/predictive_current_validation_protocol.md"):
        path = benchmark.ROOT/relative
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    bundle_hash = hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest()
    seeds = list(range(107202, 107210))
    jobs = [dict(nominal=nominal, seed=s, case=c, profile=p, frequency=f, projection=a, duration=2.5)
            for c in benchmark.CASES for s in seeds for p, f, a in CELLS]
    rows, traces = [], []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for row, trace in pool.map(pilot.execute, jobs):
            rows.append(row)
            traces.append(dict(seed=row["seed"], scenario=row["scenario"], method=row["method"], trace=trace))
            if len(rows) % 28 == 0:
                print(f"{len(rows)}/{len(jobs)}; failures {sum(r['failure'] is not None for r in rows)}", flush=True)
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items()):
        raise RuntimeError("frozen sources changed")
    if hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise RuntimeError("bundle changed")
    result = dict(rows=rows, traces=traces, methods=list(METHODS), cases=list(benchmark.CASES),
        seeds=seeds, runtime_s=time.perf_counter()-started, source_sha256=hashes, bundle_sha256=bundle_hash,
        stage="prospective eight-seed predicted-current validation", frozen_candidate=CANDIDATE,
        settings=dict(dt_s=benchmark.DT, duration_s=2.5, torque_limit_nm=.6,
            current_reference_limit_a=1.25, prediction_limit_a=1.25, actual_current_envelope_a=OCTOBER_ALPHA_BETA_MARKER_A),
        hardware_claim=False, novelty_claim=False, confirmation_holdout_opened=False,
        contract="one global candidate frozen before fresh seeds; strong equally-excited references; no case oracle")
    (args.out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(trials=len(rows), runtime_s=result["runtime_s"])))


if __name__ == "__main__":
    main()
