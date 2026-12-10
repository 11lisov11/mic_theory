"""Common-budget fast/slow/Q factorial with causal four-target information logs."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
import hashlib
import json
import math
from pathlib import Path
import time
from unittest.mock import patch

from tools import study_parameter_adaptive_speed as benchmark
from tools.study_leakage_probe_ablation import ForecastPointEstimate
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF
from control.two_timescale_commissioning import TwoTimescaleCommissioningFOC, EstimatedInformationRecorder, FluxExcitation


FREQUENCIES = (0, 2, 5, 10)
DENSITIES = dict(q00001=1e-5, q1=1e-1)
FAST = ("none", "ramp_100ms")
METHODS = tuple(f"{p}_f{f}_{q}" for p in FAST for f in FREQUENCIES for q in DENSITIES)


def execute(job):
    job = dict(job)
    profile, frequency, density_name = (job.pop(k) for k in ("profile", "frequency", "density_name"))
    if profile not in FAST or frequency not in FREQUENCIES or density_name not in DENSITIES:
        raise ValueError("unknown fast/slow/density grid cell")
    context = {}
    def observer_factory(nominal, covariance, **kwargs):
        kwargs["active"] = (*kwargs.get("active", (True, True, True)), True)
        observer = LeakageAdaptiveInductionEKF(nominal, covariance, **kwargs)
        observer.q_spectral[6] = DENSITIES[density_name]
        context["observer"] = observer
        return observer
    def replay_factory(observer, **kwargs):
        replay = EstimatedInformationRecorder(observer, **kwargs)
        context["recorder"] = replay
        return replay
    def controller_factory(motor, config):
        obs = context["observer"]
        controller = TwoTimescaleCommissioningFOC(motor, replace(config, torque_limit=.6),
            observer=obs, forecast_observer=ForecastPointEstimate(obs), profile=profile,
            flux_excitation=FluxExcitation(frequency_hz=frequency))
        context["controller"] = controller
        return controller
    module = benchmark.load_plant_module()
    original_step = module.CurrentFluxInductionMotorRk4.step
    flux_peak = 0.
    def measured_step(plant, *args, **kwargs):
        nonlocal flux_peak
        output = original_step(plant, *args, **kwargs)
        # Physical flux is read in this evaluation-only closure. No policy
        # receives this closure, the plant or these measurements.
        flux_peak = max(flux_peak, math.hypot(output.state.psi_r_alpha_wb, output.state.psi_r_beta_wb))
        return output
    with patch.object(benchmark, "ParameterAdaptiveInductionEKF", observer_factory), \
         patch.object(benchmark, "CurrentOnlySpeedFOC", controller_factory), \
         patch.object(benchmark, "TimestampedCurrentObserver", replay_factory), \
         patch.object(module.CurrentFluxInductionMotorRk4, "step", measured_step):
        row, trace = benchmark.run_trial(**job, method="joint_coupled", save_trace=True)
    row["base_method"], row["method"] = row["method"], f"{profile}_f{frequency}_{density_name}"
    row.update(profile=profile, frequency_hz=frequency, rs_process_density=DENSITIES[density_name],
        torque_limit_nm=.6, actual_flux_peak_wb=flux_peak, estimated_information_histories=context["recorder"].histories,
        flux_excitation=asdict(context["controller"].flux_excitation))
    row.update(context["controller"].two_timescale_diagnostics())
    row["estimated_motor"] = {key: float(getattr(context["observer"].controller_motor(), key))
                              for key in ("rs", "rr", "lm", "ls", "lr", "leakage")}
    return row, trace


def source_hashes():
    from tools.study_leakage_commissioning import source_hashes as commissioning_hashes
    hashes = commissioning_hashes()
    for relative in ("control/two_timescale_commissioning.py", "tools/study_two_timescale_commissioning.py",
                     "docs/two_timescale_commissioning_protocol.md"):
        path = benchmark.ROOT/relative
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--seed-offset", type=int, default=104200)
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.seeds < 1 or args.jobs < 1 or args.seed_offset < 104200 or args.seed_offset+args.seeds > 104210:
        parser.error("positive counts and registered training seeds104200--104209 only")
    if (args.out/"results.json").exists():
        parser.error("do not overwrite evidence")
    args.out.mkdir(parents=True, exist_ok=True)
    nominal = benchmark.nominal_motor(json.loads(benchmark.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    hashes = source_hashes()
    bundle_hash = hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest()
    jobs = [dict(nominal=nominal, seed=args.seed_offset+i, case=c, profile=p, frequency=f,
                 density_name=q, duration=2.5)
            for c in benchmark.CASES for i in range(args.seeds) for p in FAST for f in FREQUENCIES for q in DENSITIES]
    rows, traces = [], []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for row, trace in pool.map(execute, jobs):
            rows.append(row)
            traces.append(dict(seed=row["seed"], scenario=row["scenario"], method=row["method"], trace=trace))
            if len(rows) % 32 == 0:
                print(f"{len(rows)}/{len(jobs)}; failures {sum(r['failure'] is not None for r in rows)}", flush=True)
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items()):
        raise RuntimeError("source changed during experiment")
    if hashlib.sha256(benchmark.DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise RuntimeError("bundle changed")
    result = dict(rows=rows, traces=traces, methods=list(METHODS), cases=list(benchmark.CASES),
        seeds=list(range(args.seed_offset, args.seed_offset+args.seeds)), runtime_s=time.perf_counter()-started,
        source_sha256=hashes, bundle_sha256=bundle_hash, stage="exploratory two-timescale commissioning",
        settings=dict(dt_s=benchmark.DT, duration_s=2.5, torque_limit_nm=.6, frequencies_hz=list(FREQUENCIES),
                      rs_densities=DENSITIES, flux_relative_amplitude=.05, slow_interval_s=[.3, 1.3]),
        hardware_claim=False, novelty_claim=False, confirmation_holdout_opened=False,
        contract="same fast/slow/Q grid and exogenous seeds; physical flux is evaluation only; live estimated histories, no replay duplication")
    (args.out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(trials=len(rows), runtime_s=result["runtime_s"])))


if __name__ == "__main__":
    main()
