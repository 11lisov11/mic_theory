"""Two noisy synthetic phases, wrapped angles in degrees. Fixed budgets, no hardware."""
import csv
import sys
from pathlib import Path
from statistics import NormalDist
import numpy as np


def wrap(x):
    return (x+180.)%360.-180.


def run(path):
    n = 20000
    gen = np.random.default_rng(24122027)
    theta = gen.uniform(-180.,180.,n)
    ratio = 27/28
    step = 360/28
    sigma = 5.
    rows = []
    # Distribution of coherent, unwrapped sample means for two independent channels.
    for k in (1,4,16,64,256):
        e28,e27 = gen.normal(size=(2,n))*sigma/np.sqrt(k)
        for bias, actual in ((1.,1.),(3.,3.),(1.,6.)):
            y = wrap(28*theta+e28+actual)/28
            y27 = wrap(27*theta+e27-actual)
            # The true residual is a wrapped linear combination of the two errors.
            radius=(1+ratio)*bias+NormalDist().inv_cdf(.975)*sigma*np.hypot(1,ratio)/np.sqrt(k)
            angles=y[:,None]+step*np.arange(28)
            distance=abs(wrap(y27[:,None]-27*angles))
            idx=distance.argmin(axis=1)
            wrong=abs(wrap(angles[np.arange(n),idx]-theta))>=step/2
            ok=np.sum(distance<=radius,axis=1)==1
            rows.append(dict(n=n, pairs=k, bound_deg=bias, actual_deg=actual,
                radius_deg=radius, disjoint=int(2*radius<step),
                force_errors=int(wrong.sum()), accepted=int(ok.sum()),
                accepted_wrong=int((wrong & ok).sum())))
    with path.open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__=="__main__":
    run(Path(sys.argv[1]))
