"""Single controlled change during preflux only. No truth fed into control."""
import math
import json
import sys
from pathlib import Path
from unittest.mock import patch
from mic_observer_audit import sim, write_csv


def run(folder, fixed, full=False):
    m=sim.nominal_motor(json.loads(sim.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    actual, errors=sim.prepare(m,140200,"inverter_phase")
    plant=sim.SwitchedInduction(actual,**errors)
    rows=[]

    class Preflux(sim.CurrentOnlySpeedFOC):
        def command(self,estimate,**kw):
            state=estimate.copy()
            if fixed and kw["time_s"] < .2:
                # Hold reference axis at alpha and suppress model rotation in preflux.
                state[2:4]=[math.hypot(*state[2:4]),0.]
                state[4]=0.
                state[1]=0.
            u=super().command(state,**kw)
            ia,ib,fa,fb,w=plant.x[:5]
            torque=1.5*actual.pole_pairs*actual.lm/actual.lr*(fa*ib-fb*ia)
            rows.append(dict(ms=kw["time_s"]*1000, omega=w, estimated=estimate[4],
                torque_nm=torque, flux_wb=math.hypot(fa,fb), flux_angle=math.atan2(fb,fa),
                estimated_angle=math.atan2(estimate[3],estimate[2]), v_beta=u[1], iq=self.last_reference[1]))
            return u

    with patch.object(sim,"SwitchedInduction",return_value=plant),patch.object(sim,"CurrentOnlySpeedFOC",Preflux):
        r,_=sim.run_trial(m,140200,"inverter_phase","low_speed","adaptive_motor",
                          duration=1.2 if full else .2,series_mode="effective")
    assert r["failure"] is None and r["completed_steps"]==len(rows) and not any(z["iq"] for z in rows[:2000])
    tag="fixed" if fixed else "estimated"
    if full:
        tag += "_full"
        write_csv(folder/f"metrics_{tag}.csv",[dict(
            n=len(rows),last_speed=plant.x[4],reverse_after_600=sum(
            z["omega"]<0 for z in rows[6000:]),mae=r["tracking_mae_rad_s"],
            peak=r["peak_alpha_beta_a"],class_label=r["classification"],
            violations=r["dq_command_excess_steps"],tape=r["tape_sha256"])])
    write_csv(folder/f"preflux_{tag}.csv",sorted({v["ms"]:v for v in rows[::20]+[min(rows,key=lambda v:v["omega"]),rows[-1]]}.values(),key=lambda v:v["ms"]))
    print(tag, min(z["omega"] for z in rows), plant.x[4],max(abs(z["v_beta"]) for z in rows),
          sum(z["omega"]<0 for z in rows),r["peak_alpha_beta_a"])


if __name__=="__main__":
    run(Path(sys.argv[1]), sys.argv[2]=="fixed","--full" in sys.argv)
