"""Fit two standstill impedance families to complex measurements in ohms."""
import csv
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import lsq_linear


def fit(freq_hz, z, bound):
    z = np.asarray(z, complex)
    freq = np.asarray(freq_hz, float)
    if (z.shape != freq.shape or freq.ndim != 1 or len(np.unique(freq)) < 4
            or not np.isfinite(freq).all() or not np.isfinite(z).all()
            or np.any(freq <= 0) or not np.isfinite(bound) or bound <= 0):
        raise ValueError("need at least four distinct positive frequencies, impedance and error")
    s = 2j*np.pi*freq
    y = np.r_[z.real,z.imag]

    def estimate(tau):
        columns = [np.ones_like(s), s]
        if tau:
            columns.append(s/(1+s*tau))
        h = np.column_stack(columns)
        a = np.vstack([h.real,h.imag])
        x = lsq_linear(a,y,bounds=(0.,np.inf)).x
        return np.max(abs(h@x-z)), x, tau

    err_rl, rl, _ = estimate(0)
    err, x, tau = min((estimate(t/1000) for t in range(1,201)), key=lambda t:t[0])
    # Discrete model screen, not an impossibility theorem when both fits fail.
    label = ("ambiguous_RL" if err_rl <= bound else
             "relaxation" if err <= bound else "no_fit")
    return dict(label=label, error_rl_ohm=err_rl, error_relax_ohm=err,
                rs_total_ohm=rl[0] if label=="ambiguous_RL" else x[0] if label=="relaxation" else None,
                l_series_h=rl[1] if label=="ambiguous_RL" else x[1] if label=="relaxation" else None,
                l_coupled_h=x[2] if label=="relaxation" else None,
                tau_s=tau if label=="relaxation" else None)


def demo(path):
    f=np.array([1.,3.,7.,13.,21.,37.])
    s=2j*np.pi*f
    base=6.+s*.025
    branch=s*.32/(1+s*.04)
    rng=np.random.default_rng(24122026)
    e=.004*np.exp(2j*np.pi*rng.random(len(f)))
    data=[]
    for name,z in (("ideal_RL",base), ("locked_IM",base+branch),
                   ("equivalent_damped_rotor",base+branch),
                   ("weak_branch",base+.0001*branch),
                   ("out_of_family",base+branch+np.array([0,0,0,0,0,1]))):
        data.append(dict(case=name, **fit(f,z+e,.02)))
    with path.open("x",newline="") as output:
        w=csv.DictWriter(output,fieldnames=list(data[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(data)


if __name__=="__main__":
    demo(Path(sys.argv[1]))
