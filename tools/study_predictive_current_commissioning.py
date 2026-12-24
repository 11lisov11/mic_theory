"""Paired voltage-projection ablation, preserving preceding frozen pilots."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

from control.current_basis import OCTOBER_ALPHA_BETA_MARKER_A
from tools import study_two_timescale_commissioning as frozen
from control.current_constrained_commissioning import CurrentConstrainedCommissioningFOC


FREQUENCIES = (0, 10, 40, 80)
DENSITIES = dict(q00001=1e-5)
REFERENCE_LIMIT, PREDICTION_LIMIT, ACTUAL_ENVELOPE = 1.25, 1.25, OCTOBER_ALPHA_BETA_MARKER_A
METHODS = tuple(f"{p}_f{f}_q00001_{a}" for p in frozen.FAST for f in FREQUENCIES for a in ("off", "on"))


def execute(job):
    job = dict(job)
    enabled = job.pop("projection")
    if type(enabled) is not bool or job["frequency"] not in FREQUENCIES:
        raise ValueError("registered frequency and Boolean projection arm required")
    job["density_name"] = "q00001"
    context = {}
    def factory(motor, config, **kwargs):
        controller = CurrentConstrainedCommissioningFOC(motor,
            replace(config, current_limit=REFERENCE_LIMIT), projection_enabled=enabled,
            prediction_limit=PREDICTION_LIMIT, **kwargs)
        context["controller"] = controller
        return controller
    module = frozen.benchmark.load_plant_module()
    original_step = module.CurrentFluxInductionMotorRk4.step
    residual_sum, residual_max, residual_count, breach_steps = 0., 0., 0, 0
    def evaluated_step(plant, *args, **kwargs):
        nonlocal residual_sum, residual_max, residual_count, breach_steps
        output = original_step(plant, *args, **kwargs)
        # This closure is evaluation-only. Nothing returns physical state to policy.
        predicted = context["controller"].predicted_next_current
        actual = (output.state.i_s_alpha_a, output.state.i_s_beta_a)
        residual_squared = sum((actual[j]-predicted[j])**2 for j in range(2))
        residual_sum += residual_squared
        residual_max = max(residual_max, residual_squared**.5)
        residual_count += 1
        breach_steps += int(output.current_abs_a > ACTUAL_ENVELOPE)
        return output
    with patch.object(frozen, "FREQUENCIES", FREQUENCIES), \
         patch.object(frozen, "DENSITIES", DENSITIES), \
         patch.object(frozen, "TwoTimescaleCommissioningFOC", factory), \
         patch.object(module.CurrentFluxInductionMotorRk4, "step", evaluated_step):
        row, trace = frozen.execute(job)
    row["method"] += "_on" if enabled else "_off"
    row.update(context["controller"].constraint_diagnostics())
    row.update(current_reference_limit_a=REFERENCE_LIMIT, actual_current_envelope_a=ACTUAL_ENVELOPE,
        actual_current_envelope_violated=row["peak_current_a"] > ACTUAL_ENVELOPE,
        actual_envelope_breach_steps=breach_steps, prediction_residual_steps=residual_count,
        prediction_residual_rms_a=(residual_sum/residual_count)**.5 if residual_count else None,
        prediction_residual_max_a=residual_max if residual_count else None)
    return row, trace


def source_hashes():
    hashes = frozen.source_hashes()
    for relative in ("control/current_constrained_commissioning.py",
                     "control/predictive_current_voltage_projection.py",
                     "tools/study_predictive_current_commissioning.py",
                     "tools/analyze_predictive_current_commissioning.py",
                     "tools/analyze_two_timescale_commissioning.py",
                     "tools/analyze_leakage_commissioning.py", "tools/analyze_control_relevant_probe.py",
                     "docs/predictive_current_commissioning_protocol.md"):
        path = frozen.benchmark.ROOT/relative
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--seed-offset", type=int, default=107200)
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.seeds < 1 or args.jobs < 1 or not 107200 <= args.seed_offset < args.seed_offset+args.seeds <= 107210:
        parser.error("positive counts, registered training range107200--107209 only")
    if (args.out/"results.json").exists():
        parser.error("do not overwrite evidence")
    args.out.mkdir(parents=True, exist_ok=True)
    benchmark = frozen.benchmark
    nominal = benchmark.nominal_motor(json.loads(benchmark.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    hashes = source_hashes()
    bundle_hash = hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest()
    jobs = [dict(nominal=nominal, seed=args.seed_offset+i, case=c, profile=p, frequency=f,
                 projection=a, duration=2.5) for c in benchmark.CASES for i in range(args.seeds)
            for p in frozen.FAST for f in FREQUENCIES for a in (False, True)]
    rows, traces = [], []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for row, trace in pool.map(execute, jobs):
            rows.append(row)
            traces.append(dict(seed=row["seed"], scenario=row["scenario"], method=row["method"], trace=trace))
            if len(rows) % 16 == 0:
                print(f"{len(rows)}/{len(jobs)}; failures {sum(r['failure'] is not None for r in rows)}", flush=True)
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items()):
        raise RuntimeError("frozen sources changed")
    if hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise RuntimeError("bundle changed")
    result = dict(rows=rows, traces=traces, methods=list(METHODS), cases=list(benchmark.CASES),
        seeds=list(range(args.seed_offset, args.seed_offset+args.seeds)), runtime_s=time.perf_counter()-started,
        source_sha256=hashes, bundle_sha256=bundle_hash, stage="exploratory predicted-current commissioning",
        settings=dict(dt_s=benchmark.DT, duration_s=2.5, torque_limit_nm=.6, frequencies_hz=list(FREQUENCIES),
            rs_densities=DENSITIES, flux_relative_amplitude=.05, slow_interval_s=[.3, 1.3],
            current_reference_limit_a=REFERENCE_LIMIT, prediction_limit_a=PREDICTION_LIMIT,
            actual_current_envelope_a=ACTUAL_ENVELOPE), hardware_claim=False, novelty_claim=False,
        confirmation_holdout_opened=False,
        contract="matched on/off/common reference and iq antiwindup; residual/peak physical truth evaluation-only; infeasibility terminates")
    (args.out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(trials=len(rows), runtime_s=result["runtime_s"])))


if __name__ == "__main__":
    main()
