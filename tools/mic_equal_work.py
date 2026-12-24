"""Steady rotor-flux orientation. Synthetic stator cost budget, no trip settings."""
import csv
import json
import math
import sys
from pathlib import Path
from itertools import product

ROOT = Path(__file__).resolve().parents[1]
MOTOR = json.loads((ROOT/"config/air56b2_fidelity_bundle.json").read_text(
    encoding="utf-8"))["fidelity"]["f2_samples"][128]["transformed_motor"]
RS, RR, LM, B, PP = (MOTOR[k] for k in ("Rs","Rr","Lm","B","p"))
LR = LM+MOTOR["Lr_sigma"]
K = LM/LR
LEAK = LM+MOTOR["Ls_sigma"]-K*LM
I2 = 1.25**2
COST = 1.5*RS*I2


def point(omega, torque, delta, motor_share, policy, cap=None):
    if not (0 <= motor_share <= 1 and delta >= 0 and torque > B*omega >= 0):
        raise ValueError("invalid motoring point")
    total, rs = RS+delta, RS+delta*motor_share
    q = torque/(1.5*PP*K*LM)
    # Worst allowable winding resistance given the assumed information.
    upper = dict(fixed=total, three=total, robust=total, ideal=rs, naive=RS)[policy]
    limit = min(I2, COST/(1.5*upper))
    row = dict(omega_rad_s=omega, torque_nm=torque, delta_ohm=delta,
               motor_share=motor_share, policy=policy, feasible=False,
               work_j=None, psi_wb=None, current_a=None, volts=None, stator_j=None,
               inverter_j=None, rotor_j=None, losses_j=None, stator_over=None)
    if 2*q > limit:
        return row
    hi = .5*(limit+math.sqrt(max(0.,limit**2-4*q*q)))
    lo = q*q/hi
    if cap is not None:
        hi = min(hi, (cap/LM)**2)
        if hi < lo:
            return row

    def loss(z):
        return 1.5*(total*z+(total+RR*K*K)*q*q/z)

    z = min(hi,max(lo,q*math.sqrt(1+RR*K*K/total)))
    if policy in ("fixed","three"):
        fluxes = (.35,) if policy=="fixed" else (.20,.35,.50) if cap is None else (.20,.35,cap)
        options = [(psi/LM)**2 for psi in fluxes if lo <= (psi/LM)**2 <= hi]
        if not options:
            return row
        z = min(options,key=loss)
    d, iq = math.sqrt(z), q/math.sqrt(z)
    slip = RR/LR*iq/d
    we = PP*omega+slip
    vd = total*d-we*LEAK*iq
    vq = total*iq+we*(LEAK+K*LM)*d
    v = math.hypot(vd,vq)
    if v > .95*325/math.sqrt(3):
        raise ValueError("voltage bound active, analytic solution not applicable")
    curr = d*d+iq*iq
    stator = 1.5*rs*curr
    inverter = 1.5*(total-rs)*curr
    rotor = 1.5*RR*K*K*iq*iq
    if abs(1.5*(vd*d+vq*iq)-torque*omega-loss(z)) > 1e-9:
        raise ArithmeticError("energy balance failed")
    row.update(feasible=True, work_j=(torque-B*omega)*omega, psi_wb=LM*d,
               current_a=math.sqrt(curr), volts=v, stator_j=stator, inverter_j=inverter,
               rotor_j=rotor, losses_j=loss(z), stator_over=int(stator>COST+1e-10))
    return row


def grid(cap=None):
    for args in product((3.,150.), (.12,.24,.36,.42,.46,.48),
                        (.2,.6,1.2), (0.,1.), ("fixed","three","robust","ideal","naive")):
        yield point(*args, cap=cap)


if __name__=="__main__":
    rows = list(grid())
    with Path(sys.argv[1]).open("x",newline="") as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
