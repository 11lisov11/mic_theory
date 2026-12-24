"""Post hoc falsification. Only the plant stator resistance changes after calibration."""
import csv
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.mic_speed_suite import trial, metrics


def run(path):
    with path.open("x", newline="") as f:
        keys = ["seed", "delta_rs_ohm", "result", "mae", "tail_mean", "min_signed",
                "opposite", "shaft_work_j", "max_dq", "precheck_max", "response_sha256", "reason"]
        writer = csv.DictWriter(f,fieldnames=keys,lineterminator="\n",extrasaction="ignore")
        writer.writeheader()
        for seed in (140200,479310,479311):
            for delta in (0.,-.01,.01,-.04,.04,-.08,.08):
                row = dict(seed=seed,delta_rs_ohm=delta)
                try:
                    a,_,r,_,_=trial(seed=seed,precise=True,long_cycle=True,reps=50,delta_rs=delta)
                    row.update(metrics(a),precheck_max=max(r))
                except (ValueError,ArithmeticError) as ex:
                    row.update(result="reject",reason=str(ex))
                writer.writerow(row)
                f.flush()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
