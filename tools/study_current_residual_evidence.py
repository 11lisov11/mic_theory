"""Frozen window-cause classifier benchmark on independent nonlinear RK4 currents."""

import argparse
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import sys
import time

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from control.current_residual_evidence import LABELS, WindowResidualEvidence
from control.current_residual_sensitivity import predicted_current_sensitivity
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE, DT, nominal_motor, load_plant_module, physical_covariance, source_hashes


METHODS = ("iid_bayes", "ar1_bayes", "ar1_bic_glrt", "ar1_bayes_guard", "always_reject", "always_nominal")
SCALES = [.05, .05, .02, .02, 5., .05, 1.]


def seed_data(seed, n=128):
    rng = np.random.default_rng(seed+510000)
    return dict(nuisance=rng.normal(size=5)*[.005, .005, .001, .001, .2],
                delta_load=float(rng.normal(0., .05)), delta_rs=float(rng.normal(0., 1.)),
                innovations=rng.multivariate_normal(np.zeros(2), physical_covariance("anisotropic_noise"), n),
                impulse=rng.normal(0., .5, 2), impulse_fraction=float(rng.random()))


def currents(motor, estimated, commands, cause, mismatch, common, rho):
    module = load_plant_module()
    delta_rs = common["delta_rs"] if cause in ("rs", "joint") else 0.
    delta_load = common["delta_load"] if cause in ("load", "joint") else 0.
    actual = replace(motor, rs=motor.rs+delta_rs)
    if mismatch:
        lm = actual.lm*.95
        actual = replace(actual, rr=actual.rr*1.08, lm=lm,
                         ls=lm+(actual.ls-actual.lm), lr=lm+(actual.lr-actual.lm))
    anchor = estimated[:5]+common["nuisance"]
    plant = module.CurrentFluxInductionMotorRk4(module.CurrentFluxMotorParams(
        actual.rs, actual.rr, actual.ls, actual.lr, actual.lm, actual.inertia,
        actual.friction, actual.pole_pairs, current_limit_a=20.), module.CurrentFluxMotorState(*anchor))
    measured = []
    for voltage in commands:
        output = plant.step(*voltage, estimated[5]+delta_load, DT)
        measured.append([output.state.i_s_alpha_a, output.state.i_s_beta_a])
    noise = common["innovations"][:len(commands)].copy()
    for i in range(1, len(noise)):
        noise[i] = rho*noise[i-1]+np.sqrt(1.-rho**2)*noise[i]
    value = np.array(measured)+noise
    if cause == "impulse":
        index = min(len(value)-1, int(common["impulse_fraction"]*len(value)))
        value[index] += common["impulse"]
    return value


def run(seeds, offset, out):
    motor = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    hashes = source_hashes()
    for name in ("control/current_residual_sensitivity.py", "control/current_residual_evidence.py", "tools/study_current_residual_evidence.py"):
        path = ROOT/name
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    bundle_hash = hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest()
    rows, failures = [], []
    start = time.perf_counter()
    for speed in (3., 150.):
        estimated = np.array([.4, .2, .14, .05, speed, .03])
        for n in (16, 128):
            commands = np.tile([30., 10.], (n, 1))
            predicted, sensitivity = predicted_current_sensitivity(estimated, commands, DT, motor)
            iid = WindowResidualEvidence(predicted, sensitivity, physical_covariance("anisotropic_noise"), SCALES)
            ar1 = WindowResidualEvidence(predicted, sensitivity, physical_covariance("anisotropic_noise"), SCALES, rho=.6)
            for rho in (0., .6):
                for mismatch in (False, True):
                    scenario = f"w{speed:g}_n{n}_rho{rho:g}_mismatch{int(mismatch)}"
                    for seed in range(offset, offset+seeds):
                        common = seed_data(seed)
                        for cause in LABELS:
                            try:
                                measured = currents(motor, estimated, commands, cause, mismatch, common, rho)
                                evaluations = {
                                    "iid_bayes": iid.evaluate(measured),
                                    "ar1_bayes": ar1.evaluate(measured),
                                    "ar1_bic_glrt": ar1.evaluate(measured, mode="bic_glrt"),
                                    "ar1_bayes_guard": ar1.evaluate(measured, information_guard=True),
                                    "always_reject": dict(action="reject", posterior=None),
                                    "always_nominal": dict(action="nominal", posterior=None),
                                }
                                for method, result in evaluations.items():
                                    action = result["action"]
                                    risk = .4 if action == "reject" else float(action != cause)
                                    rows.append(dict(seed=seed, scenario=scenario, cause=cause, method=method,
                                        action=action, risk=risk, **{key: value for key, value in result.items() if key != "action"}))
                            except (FloatingPointError, OverflowError, ValueError, np.linalg.LinAlgError) as error:
                                failures.append(dict(seed=seed, scenario=scenario, cause=cause, error=str(error)))
                    print(f"{scenario}: {len(rows)//len(METHODS)} windows, failures {len(failures)}", flush=True)
    if any(hashlib.sha256(Path(path).read_bytes()).hexdigest() != sha for path, sha in hashes.items()):
        raise AssertionError("study source changed")
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise AssertionError("motor prior changed")
    result = dict(rows=rows, failures=failures, seeds=seeds, seed_offset=offset,
        hardware_claim=False, closed_loop_claim=False, motor_identified=False,
        runtime_s=time.perf_counter()-start, source_sha256=hashes, bundle_sha256=bundle_hash,
        settings=dict(dt_s=DT, speeds=[3., 150.], horizons=[16, 128], assumed_ar1=.6,
                      true_ar1=[0., .6], rr_mismatch_factor=1.08, lm_mismatch_factor=.95,
                      reject_cost=.4, parameter_scales=SCALES, prior_labels="uniform",
                      initial_nuisance_sd=[.005, .005, .001, .001, .2], impulse_std_a=.5,
                      base_voltage=[30., 10.]),
        contract="only measured past-window currents, nominal predictions/sensitivities, declared priors; truth limited to generator/scorer")
    out.mkdir(parents=True, exist_ok=True)
    (out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(windows=len(rows)//len(METHODS), decisions=len(rows), failures=len(failures), runtime_s=result["runtime_s"])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--seed-offset", type=int, default=79200)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.seeds < 1:
        parser.error("positive seed count required")
    run(args.seeds, args.seed_offset, args.out)


if __name__ == "__main__":
    main()
