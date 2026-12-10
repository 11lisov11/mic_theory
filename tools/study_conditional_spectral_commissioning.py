"""Strong fixed spectra versus causal four-target spectral planning."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

from tools import study_predictive_current_commissioning as frozen
from control.conditional_spectral_commissioning import ConditionalSpectralCommissioningFOC, MODES


def execute(job):
    job = dict(job)
    mode = job.pop("mode")
    if mode not in MODES:
        raise ValueError("registered spectral mode required")
    job.update(profile="none", frequency=80, projection=True)
    context = {}
    def factory(motor, config, **kwargs):
        controller = ConditionalSpectralCommissioningFOC(motor, config, spectral_mode=mode, **kwargs)
        context["controller"] = controller
        return controller
    with patch.object(frozen, "CurrentConstrainedCommissioningFOC", factory):
        row, trace = frozen.execute(job)
    row["method"] = mode
    row["frequency_hz"] = int(mode[5:]) if mode.startswith("fixed") else None
    row.update(context["controller"].spectral_diagnostics())
    return row, trace


def source_hashes():
    hashes = frozen.source_hashes()
    for relative in ("control/conditional_spectral_commissioning.py", "control/four_parameter_current_information.py",
                     "tools/study_conditional_spectral_commissioning.py", "tools/analyze_conditional_spectral_commissioning.py",
                     "docs/conditional_spectral_commissioning_protocol.md"):
        path = frozen.frozen.benchmark.ROOT/relative
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--seed-offset", type=int, default=108200)
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.jobs < 1 or args.seeds < 1 or not 108200 <= args.seed_offset < args.seed_offset+args.seeds <= 108210:
        parser.error("positive counts, registered training range108200--108209 only")
    if (args.out/"results.json").exists():
        parser.error("do not overwrite raw evidence")
    args.out.mkdir(parents=True, exist_ok=True)
    benchmark = frozen.frozen.benchmark
    nominal = benchmark.nominal_motor(json.loads(benchmark.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    hashes = source_hashes()
    bundle_hash = hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest()
    seeds = list(range(args.seed_offset, args.seed_offset+args.seeds))
    jobs = [dict(nominal=nominal, seed=s, case=c, mode=m, duration=2.5)
            for c in benchmark.CASES for s in seeds for m in MODES]
    rows, traces = [], []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for row, trace in pool.map(execute, jobs):
            rows.append(row)
            traces.append(dict(seed=row["seed"], scenario=row["scenario"], method=row["method"], trace=trace))
            if len(rows) % 6 == 0:
                print(f"{len(rows)}/{len(jobs)}; failures {sum(r['failure'] is not None for r in rows)}", flush=True)
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items()):
        raise RuntimeError("frozen sources changed")
    if hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise RuntimeError("bundle changed")
    result = dict(rows=rows, traces=traces, methods=list(MODES), cases=list(benchmark.CASES), seeds=seeds,
        runtime_s=time.perf_counter()-started, source_sha256=hashes, bundle_sha256=bundle_hash,
        stage="exploratory conditional spectral commissioning", confirmation_holdout_opened=False,
        hardware_claim=False, novelty_claim=False,
        settings=dict(dt_s=.0001, duration_s=2.5, torque_limit_nm=.6, rs_process_density=1e-5,
            current_reference_limit_a=1.25, prediction_limit_a=1.25, actual_current_envelope_a=1.35,
            block_steps=1000, interval_steps=[3000, 13000], flux_relative_amplitude=.05,
            candidate_frequencies_hz=[10, 40, 80], parameter_scales=[.2]*4),
        contract="estimated plans only; complete equal-budget blocks; strongest fixed80 reference; no fastburst/case oracle/future truth")
    (args.out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(trials=len(rows), runtime_s=result["runtime_s"])))


if __name__ == "__main__":
    main()
