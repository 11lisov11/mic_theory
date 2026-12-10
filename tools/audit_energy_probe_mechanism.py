"""Counterfactual pulse-pair convergence and optimistic saliency SNR audit."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from scipy.integrate import solve_ivp
from models.energy_saturated_induction import dynamics, magnetic_quantities
from control.energy_probe_design import candidates
from tools.study_energy_probe import cases, make_case, source_hashes, DEFAULT_BUNDLE


def recovered_hessian(anchor, motor, duration):
    """Opposite pulses from identical state, not a realizable repeated-state test."""
    plan = candidates()[0]
    voltages = plan["voltages"][[1, 3]].T
    columns = []
    for u in voltages.T:
        outputs = []
        for sign in (1., -1.):
            solved = solve_ivp(lambda _, x: dynamics(x, sign*u, motor), (0., duration), anchor,
                               method="DOP853", rtol=1e-11, atol=1e-13)
            if not solved.success:
                raise FloatingPointError("pulse integration failed")
            outputs.append(magnetic_quantities(solved.y[:4, -1], motor)[1][:2])
        columns.append((outputs[0]-outputs[1])/(2*duration))
    return np.column_stack(columns)@np.linalg.inv(voltages)


def audit():
    rows = []
    for case in cases():
        if case["direction"] != 0. or case["noise"] != "iso":
            continue
        motor, anchor, _ = make_case(case)
        expected = magnetic_quantities(anchor[:4], motor)[2][:2, :2]
        eigen = np.linalg.eigvalsh(expected)
        gap = float(eigen[1]-eigen[0])
        for duration in (1e-7, 1e-6, 5e-6, 25e-6, 50e-6):
            recovered = recovered_hessian(anchor, motor, duration)
            # Optimistic paired response: gap * |u| * tau, sensor SD=10 mA.
            signal = gap*16.*duration
            paired_sd = np.sqrt(2.)*.01
            rows.append(dict(kappa=case["kappa"], flux=case["flux"], duration_s=duration,
                differential_anisotropy=float(eigen[1]/eigen[0]-1.),
                relative_matrix_error=float(np.linalg.norm(recovered-expected)/np.linalg.norm(expected)),
                anisotropic_pair_signal_a=signal, paired_noise_sd_a=float(paired_sd),
                single_pair_snr=float(signal/paired_sd),
                independent_pairs_for_snr3=float((3*paired_sd/signal)**2) if signal > 1e-12 else None))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sources = source_hashes()
    sources[str(Path(__file__).resolve())] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    rows = audit()
    args.out.mkdir(parents=True, exist_ok=True)
    result = dict(rows=rows, source_sha256=sources,
                  bundle_sha256=hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest(),
                  contract="counterfactual identical-state pulse pairs; optimistic IID-noise sizing, not measured motor saliency")
    (args.out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps([r for r in rows if r["kappa"] == .4 and r["flux"] == .3], indent=2))


if __name__ == "__main__":
    main()
