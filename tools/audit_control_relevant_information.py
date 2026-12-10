"""Deterministic local identifiability audit, not a drive-control Monte Carlo."""

import argparse
import csv
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from control.control_relevant_parameter_information import (
    predicted_parameter_history, conditional_parameter_information,
    controller_parameter_map, command_uncertainty,
)
from control.current_only_speed_foc import CurrentOnlySpeedFOC, SpeedFocConfig
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE, nominal_motor, physical_covariance, ROOT


def experiment(nominal, speed, horizon, plan):
    dt, flux, load = 1e-4, .35, .3
    kr, ar = nominal.lm/nominal.lr, nominal.rr/nominal.lr
    current = np.array([flux/nominal.lm, load/(1.5*nominal.pole_pairs*kr*flux)])
    sync = nominal.pole_pairs*speed+ar*nominal.lm*current[1]/flux
    flux_derivative = np.array([0., sync*flux])
    current_derivative = sync*np.array([-current[1], current[0]])
    base_voltage = nominal.rs*current+kr*flux_derivative+nominal.leakage*current_derivative
    x = np.r_[current, flux, 0., speed, load, np.zeros(3)]
    count = round(horizon/dt)
    t = np.arange(count)*dt
    c, s = np.cos(sync*t), np.sin(sync*t)
    commands = np.column_stack((c*base_voltage[0]-s*base_voltage[1], s*base_voltage[0]+c*base_voltage[1]))
    patterns = dict(ordinary=np.zeros((4, 2)),
        axis=np.array([[16., 0.], [-16., 0.], [16., 0.], [-16., 0.]]),
        paired_axes=np.array([[16., 0.], [-16., 0.], [0., 16.], [0., -16.]]),
        cyclic_axes=np.array([[16., 0.], [0., 16.], [-16., 0.], [0., -16.]]))
    added = np.tile(patterns[plan], (count//4, 1))
    assert added.shape == commands.shape
    assert np.allclose(added.sum(axis=0), 0.)
    applied = commands+added
    predicted, sensitivity = predicted_parameter_history(x, applied, dt, nominal)
    controller = CurrentOnlySpeedFOC(nominal, SpeedFocConfig(speed_bandwidth=80., torque_limit=.6, load_feedforward=True))
    g = controller_parameter_map(controller, x, nominal, speed_reference=speed,
                                 vdc=325., time_s=1., dt=dt)
    info_known = conditional_parameter_information(sensitivity, physical_covariance("anisotropic_noise"),
        sensor_offsets=False, voltage_bias=False)
    info_unknown = conditional_parameter_information(sensitivity, physical_covariance("anisotropic_noise"))
    return dict(speed_rad_s=speed, horizon_s=horizon, plan=plan,
        no_bias_eigenvalues=info_known["eigenvalues"].tolist(), bias_eigenvalues=info_unknown["eigenvalues"].tolist(),
        no_bias_command_variance_v2=command_uncertainty(info_known, g)["conditional_command_variance_v2"],
        bias_command_variance_v2=command_uncertainty(info_unknown, g)["conditional_command_variance_v2"],
        prior_command_variance_v2=float(np.sum(g*g)),
        nuisance_removed_fraction=info_unknown["nuisance_removed_fraction"],
        nuisance_rank=info_unknown["nuisance_rank"], probe_voltage_energy_v2s=float(np.sum(added**2)*dt),
        probe_sum_v=added.sum(axis=0).tolist(), predicted_peak_current_a=float(np.linalg.norm(predicted, axis=1).max()),
        parameter_posterior_diagonal=np.diag(info_unknown["target_posterior"]).tolist())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if (args.out/"results.json").exists():
        parser.error("do not overwrite evidence")
    nominal = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    paths = [Path(__file__).resolve(), ROOT/"control/control_relevant_parameter_information.py",
        ROOT/"control/parameter_adaptive_induction_ekf.py", ROOT/"control/current_only_induction_ekf.py",
        ROOT/"control/current_only_speed_foc.py", ROOT/"tools/study_current_only_speed_loop.py",
        ROOT/"docs/control_relevant_information_protocol.md", DEFAULT_BUNDLE]
    hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    rows = [experiment(nominal, speed, horizon, plan) for speed in (0., 3., 150.)
        for horizon in (.002, .01, .04) for plan in ("ordinary", "axis", "paired_axes", "cyclic_axes")]
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    args.out.mkdir(parents=True, exist_ok=True)
    raw = dict(rows=rows, nominal=asdict(nominal), source_sha256=hashes,
        hardware_claim=False, novelty_claim=False, control_gain_claim=False,
        contract="synthetic estimated anchor only, independent Gaussian current noise; local linear data-only nuisance projection")
    (args.out/"results.json").write_text(json.dumps(raw, indent=2, allow_nan=False), encoding="utf-8")
    with (args.out/"results.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    lines = ["# Control-relevant conditional information: deterministic screen", "",
        "36 synthetic-anchor local cases; NOT independent control trials or a new-law result.", "",
        "| Speed rad/s | Horizon ms | Plan | Weakest information eigenvalue (unknown biases) | Residual command variance V2 | Predicted peak A | Probe V2s |",
        "|---:|---:|---|---:|---:|---:|---:|"]
    for row in rows:
        lines.append(f"| {row['speed_rad_s']:.0f} | {1000*row['horizon_s']:.0f} | {row['plan']} | "
            f"{row['bias_eigenvalues'][0]:.5g} | {row['bias_command_variance_v2']:.5g} | "
            f"{row['predicted_peak_current_a']:.4f} | {row['probe_voltage_energy_v2s']:.3f} |")
    lines += ["", "All probes have zero mean; equal nonzero probe-energy budgets within a horizon.",
        "Added averaged voltage is not a legal gate-level PWM/switching proof or a torque-equivalent action.",
        "Unknown current offsets/constant voltage errors and all six initial states are nuisance directions.",
        "Information is projected without nuisance priors; unit log-parameter prior is used only afterwards.",
        "Controller variance is a local voltage-command proxy, not speed RMSE or credible-coverage proof.",
        "No true angle, speed or plant state enters this diagnostic; anchors are synthetic assumed estimates."]
    (args.out/"report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(json.dumps(dict(cases=len(rows), control_gain_claim=False)))


if __name__ == "__main__":
    main()
