"""In-sample oracle search on a fixed flux grid, including the original setting."""
import itertools
import math
import sys
from pathlib import Path
import numpy as np
from mic_equal_work import grid, MOTOR, COST, RS, RR, K, LM, PP, I2, LEAK, LR
from mic_series_study import write


def optimize(cap):
    rows = [r for r in grid(cap) if r["policy"]=="fixed" and r["feasible"]]
    levels = sorted(set([.35, cap]+[i/100 for i in range(10,56) if i/100<=cap]))
    z = (np.array(levels)[:,None]/LM)**2
    q = np.array([r["torque_nm"] for r in rows])/(1.5*PP*K*LM)
    total = RS+np.array([r["delta_ohm"] for r in rows])
    we = PP*np.array([r["omega_rad_s"] for r in rows])+RR/LR*q/z
    volt = np.hypot(total*np.sqrt(z)-we*LEAK*q/np.sqrt(z),
                    total*q/np.sqrt(z)+we*(LEAK+K*LM)*np.sqrt(z))
    losses = 1.5*(total*z+(total+RR*K*K)*q*q/z)
    losses[(z+q*q/z>np.minimum(I2,COST/(1.5*total))) |
           (volt>.95*325/math.sqrt(3))] = math.inf
    robust = sum(r["losses_j"] for r in grid(cap) if r["policy"]=="robust" and
                 any(all(r[k]==t[k] for k in ("omega_rad_s","torque_nm","delta_ohm",
                         "motor_share")) for t in rows))
    for n in (1,3):
        combos=np.array(list(itertools.combinations(range(len(levels)),n)))
        score=losses[combos].min(axis=1).sum(axis=1)
        idx=int(score.argmin())
        assert math.isfinite(score[idx]) and score[idx]>=robust-1e-8
        yield dict(cap_wb=cap, n_levels=n, n_points=len(rows), n_sets=len(combos),
                   levels_wb=" ".join(str(levels[i]) for i in combos[idx]),
                   loss_j=score[idx], continuous_loss_j=robust,
                   relative_gap_pct=100*(1-robust/score[idx]))


if __name__=="__main__":
    write(Path(sys.argv[1]),list(optimize(.55))+list(optimize(MOTOR["psi_sat"])))
