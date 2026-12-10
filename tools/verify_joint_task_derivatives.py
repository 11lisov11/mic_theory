"""Future known-input task tangents versus independent RK4 finite differences."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import time

import numpy as np

from control.joint_current_task_information import joint_task_history, speed_flux_task
from control.leakage_adaptive_induction_ekf import motor_from_logs
from tools.audit_joint_task_information import STD, CASES, STARTS, RAW_SHA, index_histories


def independent_states(x, commands, nominal, bias):
    from tools.study_current_only_speed_loop import load_plant_module
    module = load_plant_module()
    motor = motor_from_logs(nominal, x[6:])
    params = module.CurrentFluxMotorParams(motor.rs, motor.rr, motor.ls, motor.lr, motor.lm,
        motor.inertia, motor.friction, motor.pole_pairs, current_limit_a=1000.)
    plant = module.CurrentFluxInductionMotorRk4(params, module.CurrentFluxMotorState(*x[:5]))
    states = []
    for u in commands:
        y = plant.step(*(u+bias), x[5], .0001).state
        states.append([y.i_s_alpha_a, y.i_s_beta_a, y.psi_r_alpha_wb, y.psi_r_beta_wb, y.omega_m_rad_s])
    return np.asarray(states)


def check_anchor(job):
    meta, anchor, prefix, nominal = job
    record = dict(meta, failure=None, directions=[], state_match=False)
    try:
        x, prefix = np.asarray(anchor, dtype=float), np.asarray(prefix, dtype=float)
        if x.shape != (10,) or prefix.shape != (400, 2):
            raise ValueError("registered estimated anchor and400step prefix required")
        commands = np.concatenate((prefix, np.tile(prefix[-1], (200, 1))))
        history = joint_task_history(x, commands, .0001, nominal)
        analytic = speed_flux_task({k: v[400:] for k, v in history.items()})*STD
        central = independent_states(x, commands, nominal, np.zeros(2))
        record["state_match"] = bool(np.allclose(central, history["states"][:, :5], atol=1e-8, rtol=1e-9))
        record["max_state_absolute_difference"] = float(np.max(np.abs(central-history["states"][:, :5])))
        for j in range(14):
            values = []
            for sign in (-1, 1):
                state, bias = x.copy(), np.zeros(2)
                if j < 10:
                    state[j] += sign*1e-5*STD[j]
                elif j < 12:
                    bias[j-10] += sign*1e-5*STD[j]
                # Current offset is measurement-only: no fictitious force.
                future = independent_states(state, commands, nominal, bias)[400:]
                values.append(np.column_stack((future[:, 4], np.linalg.norm(future[:, 2:4], axis=1)/.02)))
            numeric = (values[1]-values[0])/(2e-5)
            error = float(np.max(np.abs(numeric-analytic[:, :, j])))
            tolerance = 5e-5*(1.+float(np.max(np.abs(analytic[:, :, j]))))
            record["directions"].append(dict(coordinate=j, max_normalized_derivative_error=error,
                tolerance=tolerance, error_tolerance_ratio=error/tolerance, passed=bool(error <= tolerance)))
    except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
        record["failure"] = str(error)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.jobs < 1 or args.out.exists():
        parser.error("positive workers; never overwrite evidence")
    source = args.source/"results.json"
    if hashlib.sha256(source.read_bytes()).hexdigest() != RAW_SHA:
        raise RuntimeError("registered training raw evidence changed")
    raw = json.loads(source.read_text(encoding="utf-8"))
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in raw["source_sha256"].items()):
        raise RuntimeError("frozen sources changed")
    from tools.study_parameter_adaptive_speed import DEFAULT_BUNDLE, nominal_motor
    from tools.study_current_only_speed_loop import load_plant_module
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != raw["bundle_sha256"]:
        raise RuntimeError("bundle changed")
    nominal = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    root = Path(__file__).resolve().parents[1]
    paths = [root/p for p in ("tools/verify_joint_task_derivatives.py", "control/joint_current_task_information.py",
        "control/leakage_adaptive_induction_ekf.py", "control/current_only_induction_ekf.py",
        "tools/audit_joint_task_information.py", "docs/joint_task_derivative_check_protocol.md")]
    paths.append(Path(load_plant_module().__file__))
    hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    lookup = {(r["seed"], r["scenario"], r["method"]): r for r in raw["rows"]}
    jobs = []
    for s in (108200, 108201):
        for c in CASES:
            histories = index_histories(lookup[(s, c, "fixed80")]["estimated_information_histories"])
            for t in STARTS:
                h = histories[round(t/.0001)]
                jobs.append((dict(seed=s, scenario=c, start_s=t), h["estimated_anchor"], h["commands"], nominal))
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        records = list(pool.map(check_anchor, jobs))
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items()):
        raise RuntimeError("derivative-check sources changed")
    directions = [d for r in records for d in r["directions"]]
    summary = dict(anchors=len(records), directions=len(directions),
        failed_anchors=sum(r["failure"] is not None or not r["state_match"] for r in records),
        failed_directions=sum(not d["passed"] for d in directions),
        max_normalized_derivative_error=max((d["max_normalized_derivative_error"] for d in directions), default=None),
        max_error_tolerance_ratio=max((d["error_tolerance_ratio"] for d in directions), default=None),
        complete=len(records) == 40 and len(directions) == 560)
    result = dict(rows=records, summary=summary, runtime_s=time.perf_counter()-started,
        raw_sha256=RAW_SHA, source_sha256=hashes, bundle_sha256=raw["bundle_sha256"],
        final_holdout_opened=False, new_seed_clusters=0, control_gain_claim=False, hardware_claim=False,
        contract="estimated-anchor known-input speed/flux derivatives; independent implementation; no current-only feedback calibration")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(summary=summary, runtime_s=result["runtime_s"])))


if __name__ == "__main__":
    main()
