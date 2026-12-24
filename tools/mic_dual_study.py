"""Open-winding numerical study. The coordinator is an independent logic test."""
from pathlib import Path
import itertools
import sys
import csv
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"research/current_basis/bench"))
import stand
import nodes


def run(folder):
    runs = []
    for bus, skew, mode in itertools.product(("shared","floating"), (-5,-2,0,2,5),
                                              ("balance","window","min")):
        r = stand.simulate(bus=bus, skew=skew, mode=mode, sub=2, seed=19)
        del r["records"], r["trace"]
        runs.append(r)
    with (folder/"dual.csv").open("x", newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(runs[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(runs)
    with (folder/"epochs.csv").open("x", newline="") as f:
        w=csv.writer(f, lineterminator="\n")
        w.writerow(["fault","accepted","leg_changes","blocked"])
        for fault in ("none","missing","stale","late","mismatch"):
            r = nodes.simulate(fault)
            if (r[1], r[3]) != ((3200,False) if fault=="none" else (530,True)):
                raise AssertionError(r)
            w.writerow(r)


if __name__=="__main__":
    run(Path(sys.argv[1]))
