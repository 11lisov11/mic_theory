"""Frozen single-window saturated-motor probing, not an embedded controller."""

import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from scipy.integrate import solve_ivp

from control.energy_probe_design import (
    LATENT_SCALES, candidates, equilibrium_anchor, flux_from_current_rotor, design, select_design, estimate_latents,
)
from models.energy_saturated_induction import EnergyMotor, magnetic_quantities, dynamics, energy_and_currents
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE, nominal_motor, physical_covariance


ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATHS = ("models/energy_saturated_induction.py", "control/energy_probe_design.py",
                "control/current_residual_evidence.py", "control/current_only_induction_ekf.py",
                "models/two_level_inverter.py", "models/transformations.py", "tools/study_energy_probe.py",
                "tools/study_current_only_speed_loop.py", "docs/energy_probe_protocol.md")


def source_hashes():
    return {str(ROOT/p): hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCE_PATHS}


def cases():
    return [dict(name=f"k{k:g}_f{f:g}_a{index}_noise{noise}", kappa=k, flux=f,
                 direction=angle, noise=noise)
            for k in (0., .4) for f in (0., .15, .3)
            for index, angle in enumerate((0., np.pi/4, np.pi/2)) for noise in ("iso", "anis")]


def make_case(case):
    linear = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    motor = EnergyMotor(linear, case["kappa"])
    anchor = equilibrium_anchor(case["flux"], case["direction"], motor)
    covariance = np.eye(2)*.01**2 if case["noise"] == "iso" else physical_covariance("anisotropic_noise")
    return motor, anchor, covariance


def actual_initial(motor, anchor, latent, stratum):
    """Truth-only generator; no actual state is passed to design or estimator."""
    scale = 1. if stratum == "nominal_scale" else 2.
    m = motor.linear
    rr = m.rr*np.exp(scale*LATENT_SCALES[7]*latent[7]/m.rr)
    rs = m.rs*np.exp(scale*LATENT_SCALES[6]*latent[6]/m.rs)
    lm = m.lm*np.exp(.1*latent[9]) if stratum == "drift" else m.lm
    actual = EnergyMotor(replace(m, rs=rs, rr=rr, lm=lm, ls=lm+(m.ls-m.lm), lr=lm+(m.lr-m.lm)),
                         motor.saturation*np.exp(scale*.1*latent[8]/max(motor.saturation, .1)))
    angle = LATENT_SCALES[0]*latent[0]
    rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    magnitude = np.linalg.norm(anchor[2:4])
    radial_scale = np.exp(LATENT_SCALES[4]*latent[4]/magnitude) if magnitude > 1e-12 else 1.
    pr = rotation@anchor[2:4]*radial_scale
    _, current, _, _ = magnetic_quantities(anchor[:4], motor)
    is_ = current[:2]+LATENT_SCALES[2:4]*latent[2:4]
    ps = flux_from_current_rotor(is_, pr, actual)
    state = np.r_[ps, pr, anchor[4]+LATENT_SCALES[1]*latent[1], anchor[5]+LATENT_SCALES[5]*latent[5]]
    return actual, state


def independent_history(initial, plan, motor):
    """DOP853 integration at piecewise-constant voltages; dense cost samples."""
    x = np.asarray(initial, dtype=float).copy()
    _, current = energy_and_currents(x[:4], motor)
    samples = [current[:2].copy()]
    times, dense_currents, dense_torque = [0.], [current.copy()], [1.5*motor.linear.pole_pairs*(x[0]*current[1]-x[1]*current[0])]
    elapsed = 0.
    for voltage, dwell in zip(plan["voltages"], plan["dwells"]):
        solved = solve_ivp(lambda _, state: dynamics(state, voltage, motor),
                           (0., float(dwell)), x, method="DOP853", rtol=1e-10, atol=1e-12,
                           t_eval=np.linspace(dwell/4., dwell, 4))
        if not solved.success or not np.all(np.isfinite(solved.y)):
            raise FloatingPointError("independent integration failed")
        for t, state in zip(solved.t, solved.y.T):
            _, currents = energy_and_currents(state[:4], motor)
            times.append(elapsed+t)
            dense_currents.append(currents)
            dense_torque.append(1.5*motor.linear.pole_pairs*(state[0]*currents[1]-state[1]*currents[0]))
        x = solved.y[:, -1]
        samples.append(dense_currents[-1][:2].copy())
        elapsed += dwell
    dense = np.array(dense_currents)
    copper = 1.5*(motor.linear.rs*np.sum(dense[:, :2]**2, axis=1)+motor.linear.rr*np.sum(dense[:, 2:]**2, axis=1))
    costs = dict(current_rms_a=float(np.sqrt(np.trapezoid(np.sum(dense[:, :2]**2, axis=1), times)/elapsed)),
                 sampled_peak_a=float(np.linalg.norm(dense[:, :2], axis=1).max()),
                 sampled_torque_sd_nm=float(np.std(dense_torque)), copper_energy_j=float(np.trapezoid(copper, times)),
                 torque_impulse_nms=float(np.trapezoid(dense_torque, times)), events=plan["events"])
    return np.array(samples), costs


def choose_fixed(rows):
    names = [p["name"] for p in candidates()]
    selected, scores = {}, {}
    for stratum in ("nominal_scale", "drift"):
        scores[stratum] = {}
        for name in names:
            values = [r["normalized_loss"] for r in rows if r["stratum"] == stratum and r["method"] == name and r["energized"]]
            if not values:
                raise ValueError("all fixed candidates need energized training scores")
            scores[stratum][name] = float(np.mean(values))
        if not all(np.isfinite(list(scores[stratum].values()))):
            raise ValueError("all fixed candidates need energized training scores")
        selected[stratum] = min(names, key=lambda name: scores[stratum][name])
    return selected, scores


def run(stage, out, selection=None):
    sources, bundle_hash = source_hashes(), hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest()
    training_sha, selected = None, None
    if stage == "test":
        if selection is None:
            raise ValueError("frozen training required")
        training_sha = hashlib.sha256(selection.read_bytes()).hexdigest()
        training = json.loads(selection.read_text(encoding="utf-8"))
        if (training["stage"] != "train" or training["failures"] or training["source_sha256"] != sources
                or training["bundle_sha256"] != bundle_hash or choose_fixed(training["rows"])[0] != training["selected_fixed"]):
            raise ValueError("training/source/input mismatch")
        selected = training["selected_fixed"]
    plans = candidates()
    passive = dict(name="passive", vectors=[0]*8, voltages=np.zeros((8, 2)), dwells=plans[0]["dwells"], events=0)
    lookup = {p["name"]: p for p in plans+[passive]}
    seeds, offset = (20, 88200) if stage == "train" else (100, 89200)
    rows, failures, diagnostics = [], [], []
    started = time.perf_counter()
    for case in cases():
        motor, anchor, covariance = make_case(case)
        designs = [design(anchor, motor, covariance, p) for p in plans]
        proposed = select_design(designs)
        designs_by_name = {d["name"]: d for d in designs}
        designs_by_name["passive"] = design(anchor, motor, covariance, passive)
        _, _, h, _ = magnetic_quantities(anchor[:4], motor)
        eig = np.linalg.eigvalsh(h[:2, :2])
        diagnostics.append(dict(case=case["name"], differential_anisotropy=float(eig[1]/eig[0]-1.),
                                adaptive_plan=proposed["name"], prior_target_risk=proposed["target_risk"],
                                phase_prior_variance=proposed["posterior"][0, 0].item()))
        for stratum in ("nominal_scale", "drift"):
            methods = {name: designs_by_name[name] for name in lookup} if stage == "train" else {
                "selected_fixed": designs_by_name[selected[stratum]], "passive": designs_by_name["passive"]}
            methods["adaptive"] = proposed
            for seed in range(offset, offset+seeds):
                rng = np.random.default_rng(seed+740000)
                latent = rng.normal(size=10)
                common_noise = rng.normal(size=(9, 2))@np.linalg.cholesky(covariance).T
                try:
                    actual, state = actual_initial(motor, anchor, latent, stratum)
                    generated = {}
                    for method, observer in methods.items():
                        name = observer["name"]
                        if name not in generated:
                            generated[name] = independent_history(state, lookup[name], actual)
                        noiseless, costs = generated[name]
                        measured = noiseless+common_noise
                        predicted_latent = estimate_latents(observer, measured)
                        phase_error = .1*(predicted_latent[0]-latent[0]) if case["flux"] > 0 else None
                        speed_error = 2.*(predicted_latent[1]-latent[1])
                        loss = (speed_error/2.)**2+((phase_error/.1)**2 if phase_error is not None else 0.)
                        rows.append(dict(seed=seed, case=case["name"], stratum=stratum, method=method, plan=name,
                            energized=case["flux"] > 0, normalized_loss=float(loss),
                            flux_phase_error_rad=float(phase_error) if phase_error is not None else None,
                            speed_error_rad_s=float(speed_error), predicted_risk=observer["target_risk"],
                            phase_variance=float(observer["posterior"][0, 0]), **costs))
                except (FloatingPointError, ValueError, OverflowError, np.linalg.LinAlgError) as error:
                    failures.append(dict(seed=seed, case=case["name"], stratum=stratum, error=str(error)))
        print(f"{case['name']}: {len(rows)} decisions; failures={len(failures)}", flush=True)
    if sources != source_hashes() or bundle_hash != hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest():
        raise AssertionError("source/input changed during run")
    if selection is not None and training_sha != hashlib.sha256(selection.read_bytes()).hexdigest():
        raise AssertionError("frozen training changed during run")
    fixed_scores = None
    if stage == "train" and not failures:
        selected, fixed_scores = choose_fixed(rows)
    data = dict(stage=stage, rows=rows, failures=failures, diagnostics=diagnostics, selected_fixed=selected,
                training_scores=fixed_scores, source_sha256=sources, bundle_sha256=bundle_hash,
                training_sha256=training_sha, seeds=seeds, seed_offset=offset,
                runtime_s=time.perf_counter()-started, hardware_claim=False, closed_loop_claim=False,
                contract="synthetic estimates and measured current only; no true speed/flux/angle enters design/update")
    out.mkdir(parents=True, exist_ok=True)
    (out/"results.json").write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(stage=stage, selected_fixed=selected, decisions=len(rows), failures=len(failures), runtime_s=data["runtime_s"])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("train", "test"), required=True)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.stage, args.out, args.selection)


if __name__ == "__main__":
    main()
