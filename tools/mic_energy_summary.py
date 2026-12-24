"""Compare exactly the same motoring points. A row represents one steady second."""
from mic_equal_work import grid, MOTOR
from mic_series_study import write
from pathlib import Path
import sys


def summarize():
    for cap in (None, MOTOR["psi_sat"]):
        groups={}
        for r in grid(cap):
            key=tuple(r[k] for k in ("omega_rad_s","torque_nm","delta_ohm","motor_share"))
            groups.setdefault(key,{})[r["policy"]]=r
        for group in ("common","continuous"):
            policies=["robust","ideal","naive"]
            if group=="common":
                policies=["fixed","three"]+policies
            paired=[g for g in groups.values() if all(g[p]["feasible"] for p in policies)]
            for p in policies:
                rows=[g[p] for g in paired]
                yield dict(group=group, cap_wb=cap, policy=p, n=len(rows),
                           work_j=sum(r["work_j"] for r in rows),
                           loss_j=sum(r["losses_j"] for r in rows),
                           budget_excess=sum(r["stator_over"] for r in rows),
                           max_flux_wb=max(r["psi_wb"] for r in rows),
                           max_voltage_v=max(r["volts"] for r in rows))


if __name__=="__main__":
    write(Path(sys.argv[1]),list(summarize()))
