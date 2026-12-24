"""Paired validation of a seventh state for constant post-calibration resistance error."""
import csv
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.mic_speed_suite import trial,metrics
from tools.mic_speed_trial import station_test


class Calibration:
    """Reuse only the identical pre-start calibration within one paired group."""
    def __init__(self):
        self.key=None

    def __call__(self,nom,m,e,*args):
        key=(nom.tobytes(),m.tobytes(),e.tobytes(),*args)
        if self.key is None:
            self.fit=station_test(nom,m,e,*args)
            self.key=key
        if self.key!=key:
            raise ValueError("mismatched calibration request")
        return self.fit


def cases():
    for seed in (140200,479310,479311):
        yield "repeat",seed,[0.,-.01,.01,-.04,.04,-.08,.08],[.08]
    for j in range(12):
        delta=(-1 if j%2==0 else 1)*(.02+.02*(j//2))
        yield "holdout",584010+j,[0.,round(delta,3)],[0.,.08]


def run(path):
    with path.open("x", newline="") as f:
        keys=["group","seed","delta_rs_ohm","sigma_rs","result","mae","observer_mae",
              "tail_mean","min_signed","max_signed","opposite","outside_10pct","shaft_work_j",
              "max_dq","peak_ab","response_sha256","reason"]
        writer=csv.DictWriter(f,fieldnames=keys,lineterminator="\n",extrasaction="ignore")
        writer.writeheader()
        for tag,seed,deltas,sigmas in cases():
            station=Calibration()
            for delta in deltas:
                for sigma in sigmas:
                    row=dict(group=tag,seed=seed,delta_rs_ohm=delta,sigma_rs=sigma)
                    try:
                        a,*_=trial(seed=seed,long_cycle=True,reps=50,precise=True,
                                   delta_rs=delta,sigma_rs=sigma,station_fn=station)
                        row.update(metrics(a))
                    except (ValueError,ArithmeticError) as ex:
                        row.update(result="reject",reason=str(ex))
                    writer.writerow(row)
                    f.flush()


if __name__=="__main__":
    run(Path(sys.argv[1]))
