"""Fresh-seed common-task risk ablation; no retuning of frozen previews."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

from tools import study_conditional_spectral_commissioning as previous
from control.fixed_task_spectral_commissioning import FixedTaskSpectralCommissioningFOC
from tools.analyze_conditional_spectral_commissioning import EXPECTED_SETTINGS

MODES = ("fixed80", "adaptive_information", "adaptive_command", "adaptive_common_command")
STAGE = "exploratory common-task spectral commissioning"


def execute(job):
    mode = job["mode"]
    if mode not in MODES:
        raise ValueError("registered common-task arm required")
    if mode != "adaptive_common_command":
        return previous.execute(job)
    incoming = dict(job, mode="adaptive_command")
    def factory(motor, config, *, spectral_mode, **kwargs):
        if spectral_mode != "adaptive_command":
            raise ValueError("common-task wrapper cannot substitute another arm")
        return FixedTaskSpectralCommissioningFOC(motor, config, **kwargs)
    with patch.object(previous, "ConditionalSpectralCommissioningFOC", factory):
        row, trace = previous.execute(incoming)
    row["method"] = mode
    return row, trace


def source_hashes():
    hashes = previous.source_hashes()
    for relative in ("control/fixed_task_spectral_commissioning.py",
                     "tools/study_fixed_task_spectral_commissioning.py",
                     "tools/analyze_fixed_task_spectral_commissioning.py",
                     "docs/fixed_task_spectral_commissioning_protocol.md"):
        path = previous.frozen.frozen.benchmark.ROOT/relative
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.jobs < 1 or (args.out/"results.json").exists():
        parser.error("positive workers; never overwrite raw evidence")
    args.out.mkdir(parents=True, exist_ok=True)
    benchmark = previous.frozen.frozen.benchmark
    nominal = benchmark.nominal_motor(json.loads(benchmark.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    hashes = source_hashes()
    bundle_hash = hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest()
    seeds = [108202, 108203]
    jobs = [dict(nominal=nominal, seed=s, case=c, mode=m, duration=2.5)
            for c in benchmark.CASES for s in seeds for m in MODES]
    rows, traces = [], []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for row, trace in pool.map(execute, jobs):
            rows.append(row)
            traces.append(dict(seed=row["seed"], scenario=row["scenario"], method=row["method"], trace=trace))
            if len(rows) % 4 == 0:
                print(f"{len(rows)}/{len(jobs)}; failures {sum(r['failure'] is not None for r in rows)}", flush=True)
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items()):
        raise RuntimeError("frozen sources changed")
    if hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise RuntimeError("bundle changed")
    result = dict(rows=rows, traces=traces, methods=list(MODES), cases=list(benchmark.CASES), seeds=seeds,
        runtime_s=time.perf_counter()-started, source_sha256=hashes, bundle_sha256=bundle_hash,
        stage=STAGE, confirmation_holdout_opened=False, hardware_claim=False, novelty_claim=False,
        settings=dict(EXPECTED_SETTINGS, task_frequency_hz=80),
        contract="same G80 task for all forecasts; no true state or future measurement; equal whole-block reference budgets")
    (args.out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(trials=len(rows), runtime_s=result["runtime_s"])))


if __name__ == "__main__":
    main()
