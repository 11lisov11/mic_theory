"""Compare archived and replayed October 140200 checkpoints. No device access."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import sys

CASE = (140200, "inverter_phase", "low_speed", "adaptive_motor")
FILENAME = "_".join(map(str, CASE)) + ".json"


def run(checkout):
    """Call from a clean process. checkout must contain the original controller."""
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["OMP_NUM_THREADS"] = "1"
    sys.path.insert(0, str(checkout.resolve()))
    from tools import study_real_adc_faults as study
    if Path(study.__file__).resolve().parents[1] != checkout.resolve():
        raise RuntimeError("wrong simulation import path")
    nominal = study.nominal_motor(json.loads(study.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    row, trace = study.run_trial(nominal, *CASE, trace=True)
    return dict(row=row, trace=trace)


def deltas(archive, replay):
    row, trace = replay["row"], replay["trace"]
    key = tuple(row[k] for k in ("seed", "scenario", "profile", "arm"))
    if key != CASE or row["failure"] is not None or row["completed_steps"] != 12000:
        raise ValueError("different trial or incomplete replay")
    if len(archive) != 120 or len(trace) != len(archive):
        raise ValueError("expected exactly 120 checkpoints")
    out = []
    for i, (a, b) in enumerate(zip(archive, trace), 1):
        if any(abs(x["time_s"] - i/100) > 1e-12 or not math.isfinite(x["time_s"])
               for x in (a, b)) or a["reference"] != b["reference"]:
            raise ValueError("inconsistent times or commands")
        if any(len(x[k]) != 8 for x in (a, b) for k in ("model_speeds", "weights")):
            raise ValueError("unexpected observer count")
        item = dict(time_ms=10*i, completed_steps=100*i,
                    abs_speed_rad_s=abs(a["true_speed"]-b["true_speed"]),
                    abs_current_a=abs(a["current"]-b["current"]),
                    decision_changed=int(a["decision"]!=b["decision"]),
                    active_model_changed=int(a["active_model"]!=b["active_model"]))
        for k in ("model_speeds", "weights"):
            delta = [abs(x-y) for x,y in zip(a[k],b[k])]
            if not all(map(math.isfinite,delta)):
                raise ValueError("nonfinite observer")
            item["max_abs_"+k] = max(delta)
        # Stable index in the October manifest. An extreme estimate can be
        # common to both runs and therefore invisible in a delta-only report.
        for label, point in (("archive", a), ("replay", b)):
            item[label+"_speed_rad_s"] = point["true_speed"]
            item[label+"_mixed_resistive_rad_s"] = point["model_speeds"][7]
            item[label+"_mixed_resistive_weight"] = point["weights"][7]
        if not all(map(math.isfinite,item.values())):
            raise ValueError("nonfinite values")
        out.append(item)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive",type=Path,help="directory containing October checkpoint files")
    opt = ap.add_mutually_exclusive_group(required=True)
    opt.add_argument("--checkout",type=Path,help="trusted original mic_theory cc8cb456 checkout")
    opt.add_argument("--replay",type=Path,help="previous local JSON containing row and trace")
    ap.add_argument("--out",type=Path,required=True,help="new CSV outside the archive")
    args = ap.parse_args()
    original = json.loads((args.archive/FILENAME).read_text(encoding="utf-8"))
    replay = run(args.checkout) if args.checkout else json.loads(args.replay.read_text(encoding="utf-8"))
    rows = deltas(original,replay)
    with args.out.open("x",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(replay["row"]["tape_sha256"])
    for key in ("abs_speed_rad_s", "abs_current_a", "decision_changed","active_model_changed"):
        print(key, "max", max(r[key] for r in rows),
              "nonzero checkpoints",sum(r[key]>0 for r in rows))


if __name__=="__main__":
    main()
