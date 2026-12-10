"""Fixed-task risk ablation with complete diagnostics before planner failure."""

import math

import numpy as np

from control.conditional_spectral_commissioning import (
    ConditionalSpectralCommissioningFOC, FREQUENCIES, forecast_candidate,
)
from control.current_constrained_commissioning import CurrentConstrainedCommissioningFOC, PredictionInfeasible


def fixed_task_candidates(candidates):
    """All frequency choices use the SAME80Hz endpoint voltage target map."""
    reference = next((r for r in candidates if r["frequency_hz"] == 80 and r["failure"] is None), None)
    if reference is None:
        raise PredictionInfeasible("strong80Hz task preview unavailable: simulated supervisor stop")
    mapping = np.asarray(reference["command_map"], dtype=float)
    if mapping.shape != (2, 4) or not np.all(np.isfinite(mapping)):
        raise ValueError("finite common four-target voltage map required")
    output = []
    for candidate in candidates:
        row = dict(candidate)
        if row["failure"] is None:
            fisher = np.asarray(row["conditional_fisher"], dtype=float)
            if (fisher.shape != (4, 4) or not np.all(np.isfinite(fisher)) or not np.allclose(fisher, fisher.T)
                    or np.linalg.eigvalsh(fisher).min() < -1e-8*max(1., np.trace(fisher))):
                raise ValueError("finite PSD four-target Fisher required")
            posterior = np.linalg.solve(np.eye(4)+fisher, np.eye(4))
            row["fixed_task_risk_v2"] = max(0., float(np.trace(mapping@posterior@mapping.T)))
        else:
            row["fixed_task_risk_v2"] = None
        output.append(row)
    return output


def choose_fixed_task(candidates):
    rows = fixed_task_candidates(candidates)
    valid = [r for r in rows if r["failure"] is None and math.isfinite(r["fixed_task_risk_v2"])]
    if not valid:
        raise PredictionInfeasible("no finite fixed-task risk: simulated supervisor stop")
    return min(valid, key=lambda r: (r["fixed_task_risk_v2"], -r["frequency_hz"]))["frequency_hz"], rows


class FixedTaskSpectralCommissioningFOC(ConditionalSpectralCommissioningFOC):
    def __init__(self, motor, config, **kwargs):
        super().__init__(motor, config, spectral_mode="adaptive_command", **kwargs)
        self.spectral_mode = "adaptive_common_command"

    def command(self, estimate, *, speed_reference, vdc, time_s, dt):
        if not math.isclose(dt, .0001, rel_tol=1e-12, abs_tol=1e-15) or not math.isfinite(time_s):
            raise ValueError("registered100us finite time required")
        step = round(time_s/dt)
        if ((self.last_step >= 0 and step != self.last_step+1) or step < 0 or abs(step*dt-time_s) > 1e-10):
            raise ValueError("consecutive grid-aligned live commands required")
        if 3000 <= step < 13000 and (step-3000) % 1000 == 0:
            obs, candidates = self.live_observer, []
            for frequency in FREQUENCIES:
                try:
                    row = forecast_candidate(self, obs.x.copy(), obs.r.copy(), obs.nominal, frequency,
                        speed_reference=speed_reference, vdc=vdc, time_s=time_s, dt=dt)
                except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
                    row = dict(frequency_hz=frequency, failure=str(error))
                candidates.append(row)
            # Retain even the ALL-failed decision BEFORE trying to select.
            decision = dict(start_step=step, time_s=time_s, selected_frequency_hz=None, candidates=candidates,
                task_frequency_hz=80, planning_failure=None)
            self.spectral_decisions.append(decision)
            try:
                selected, rows = choose_fixed_task(candidates)
            except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
                decision["planning_failure"] = str(error)
                raise PredictionInfeasible("fixed-task spectral planner: "+str(error)) from error
            decision["candidates"] = rows
            decision["selected_frequency_hz"] = selected
            self.flux_excitation.frequency_hz = selected
            self.flux_excitation.block_start_s = time_s
        return CurrentConstrainedCommissioningFOC.command(self, estimate, speed_reference=speed_reference,
            vdc=vdc, time_s=time_s, dt=dt)

    def spectral_diagnostics(self):
        output = super().spectral_diagnostics()
        output["planning_failures"] = sum(d["planning_failure"] is not None for d in self.spectral_decisions)
        return output
