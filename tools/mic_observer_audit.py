"""Offline paired EKF audit. One simulation per process, no hardware access."""
import argparse
import csv
import json
import math
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import study_real_adc_faults as sim
import numpy as np
from models.switched_induction_kernels import physical_rk4


def write_csv(path, rows):
    with path.open("x", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


class Meter(sim.SwitchedInduction):
    """Independent Simpson quadrature over each physical integration call."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.squares = np.zeros(3)
        self.peak_abc = np.zeros(3)
        self.work = self.elapsed = 0.
        self.stream = []
        self.tick = 0
        self.integral = np.zeros(3)
        self.lo = np.full(3, np.inf)
        self.hi = np.full(3, -np.inf)

    def step(self, voltage, load, dt, *, aperture_active=False, aperture=2e-6):
        x = self.x.copy()
        mid = physical_rk4(x, voltage, self.motor_array, self.error_array,
                          load, dt/2, aperture_active, aperture)[0]
        super().step(voltage, load, dt, aperture_active=aperture_active, aperture=aperture)
        currents = np.array([x[:2], mid[:2], self.x[:2]]) @ sim.PHASE.T
        self.squares += (dt/6) * (np.array([1., 4., 1.]) @ (currents**2))
        self.peak_abc = np.maximum(self.peak_abc, np.abs(currents).max(axis=0))
        self.work += load * dt/6 * (x[4] + 4*mid[4] + self.x[4])
        self.elapsed += dt
        if self.tick % 50 == 49:
            self.integral += dt/6 * (np.array([1., 4., 1.]) @ currents)
            self.lo = np.minimum(self.lo, currents.min(axis=0))
            self.hi = np.maximum(self.hi, currents.max(axis=0))
        period = sim.CONFIG.period
        if abs(self.elapsed - (self.tick+1)*period) < 1e-11:
            self.tick += 1
            if self.tick % 50 == 0:
                self.stream.append(dict(t=self.tick*period, ia=self.integral[0]/period,
                    ib=self.integral[1]/period, lo_a=self.lo[0], hi_a=self.hi[0],
                    lo_b=self.lo[1], hi_b=self.hi[1]))
                self.integral.fill(0)
                self.lo.fill(np.inf)
                self.hi.fill(-np.inf)


class AuditBank(sim.CurrentFaultBank):
    """Log only. A matched-variance variant estimates one total series resistance."""
    def __init__(self, nominal, reduced):
        super().__init__(nominal, series_mode="effective" if reduced else "october")
        self.log = []
        self.clock = 0.

    def predict(self, voltage, dt, **kw):
        super().predict(voltage, dt, **kw)
        self.clock += dt

    def correct_aperture(self, measured, covariance, *, score=False):
        x, p = self.x[7].copy(), self.p[7]
        innovation = measured - x[13:]
        gain = np.linalg.solve(p[13:, 13:] + covariance, p[13:, :]).T
        super().correct_aperture(measured, covariance, score=score)
        z, cov = self.x[7], self.p[7]
        self.log.append(dict(
            tick=math.ceil(self.clock/sim.CONFIG.period - 1e-6),
            t_ms=self.clock*1000, prior_rad_s=x[4], post_rad_s=z[4],
            motor_rad_s=self.x[1, 4], delta_rad_s=z[4]-x[4],
            innovation_a=innovation[0], innovation_b=innovation[1],
            gain_a=gain[4, 0], gain_b=gain[4, 1], nis=self.nis[7],
            load_nm=z[5], log_rs=z[6], log_drop=z[12],
            effective_ohm=self.nominal.rs*(math.exp(z[6])+math.expm1(z[12])),
            log_rr=z[7], log_lm=z[8], log_scale=z[9],
            var_speed=cov[4, 4], var_rs_log=cov[6, 6], var_drop_log=cov[12, 12],
            cov_rs_drop_log=cov[6, 12], weight=self.weights[7]))


def experiment(out, seed, arm, reduced, step, scenario):
    out.mkdir(parents=True, exist_ok=False)
    nominal = sim.nominal_motor(json.loads(sim.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    actual, errors = sim.prepare(nominal, seed, scenario)
    meter = Meter(actual, **errors)
    bank = AuditBank(nominal, reduced)
    with patch.object(sim, "SwitchedInduction", return_value=meter), \
         patch.object(sim, "CurrentFaultBank", return_value=bank):
        row, trace = sim.run_trial(nominal, seed, scenario, "low_speed", arm,
                                   max_step=step*1e-6, trace=True)
    if row["failure"] or row["completed_steps"] != 12000 or abs(meter.elapsed-1.2) > 1e-10:
        raise RuntimeError(str(row))
    rms = np.sqrt(meter.squares/meter.elapsed)
    pooled = np.linalg.norm(rms)/math.sqrt(3)
    compact = dict(seed=seed, arm=arm, scenario=scenario, reduced=int(reduced), step_us=step,
                   rms_a=rms[0], rms_b=rms[1], rms_c=rms[2], pooled_a=pooled,
                   residual_a=pooled-row["line_rms_pooled_a"], work_j=meter.work,
                   max_line_sample_a=max(meter.peak_abc),
                   max_post_rad_s=max(abs(v["post_rad_s"]) for v in bank.log),
                   min_effective_ohm=min(v["effective_ohm"] for v in bank.log),
                   max_weight_after_350=max(v["weight"] for v in bank.log if v["t_ms"]>350),
                   observer7_mae=row["observer_mae_rad_s"][7],
                   observer1_mae=row["observer_mae_rad_s"][1],
                   switches=row["controller_switches"], chosen7=sum(v["active_model"]==
                   "mixed_resistive" for v in trace))
    for k in ("tracking_mae_rad_s", "stator_copper_j", "dq_command_excess_steps",
              "classification", "completed_steps", "tape_sha256"):
        compact[k] = row[k]
    write_csv(out/"summary.csv", [compact])
    write_csv(out/"updates.csv", bank.log)
    if len(meter.stream) != 240:
        raise ArithmeticError("PWM time grid lost")
    write_csv(out/"stream.csv", meter.stream)
    write_csv(out/"checkpoints.csv", [dict(ms=round(t["time_s"]*1000), true_speed=t["true_speed"],
              motor=t["model_speeds"][1], mixed_resistive=t["model_speeds"][7],
              weight=t["weights"][7], active=t["active_model"]) for t in trace])
    print(compact, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    ap.add_argument("--seed", type=int, default=140200)
    ap.add_argument("--arm", choices=sim.ARMS, default="adaptive_motor")
    ap.add_argument("--reduced", action="store_true")
    ap.add_argument("--step", type=float, choices=(25., 12.5), default=25.)
    ap.add_argument("--scenario", choices=sim.CASES, default="inverter_phase")
    experiment(**vars(ap.parse_args()))
