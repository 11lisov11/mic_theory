"""Reproduce the offline channel experiment from the committed current streams."""
import csv
import random
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from control.series_diagnosis import Sample, pairs, choose, interval, decide


def samples(rows):
    out = []
    for row in rows:
        signs = tuple(1 if float(row["lo_"+s]) > .02 else
                      -1 if float(row["hi_"+s]) < -.02 else 0 for s in "ab")
        if 0 not in signs:
            out.append(Sample(float(row["t"]), float(row["ia"])-float(row["ib"]), signs))
    return out


def write(path, rows):
    with path.open("x", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def run(folder, out):
    rng = random.Random(24122026)
    results, cases = {}, []
    for seed in range(140200, 140204):
        with (folder/f"stream_{seed}.csv").open() as f:
            stream = list(csv.DictReader(f))
        if len(stream) != 240 or any(abs(float(r["t"])-(i+1)*.005)>1e-10
                                     for i, r in enumerate(stream)):
            raise ValueError("expected 240 ordered periods")
        for w in range(10):
            obs = samples(stream[24*w:24*(w+1)])
            candidates = pairs(obs, .02, 1.2)
            choices = {m: choose(candidates, m) for m in ("time", "span", "radius", "all")}
            for method, pick in choices.items():
                radius = min((p.radius for p in pick), default=math.inf)
                cases.append(dict(seed=seed, window=w, method=method, n_valid=len(obs),
                                  used=len({k for p in pick for k in (p.i,p.j)}),
                                  radius_ohm=radius if math.isfinite(radius) else None))
            for repeat in range(32):
                # Same nuisance and errors across hypotheses and methods.
                offset = {cell: (rng.uniform(-.8,.8), rng.uniform(-1.2,1.2))
                          for cell in ((1,1), (1,-1), (-1,1), (-1,-1))}
                noise = [offset[a.cell][0]+offset[a.cell][1]*a.time+rng.uniform(-.02,.02)
                         for a in obs]
                for change in (.2, .6, 1.2):
                    for truth, mismatch in (("motor", False), ("inverter", False), ("motor", True)):
                        slope = change if truth == "inverter" or mismatch else 0.
                        y = [e+slope*a.current for e,a in zip(noise, obs)]
                        for method, pick in choices.items():
                            key = change, int(mismatch), method
                            row = results.setdefault(key,dict(delta_ohm=change,
                                hidden_proportional_error=int(mismatch), method=method,
                                n=0,correct=0,wrong=0,uncertain=0,inconsistent=0,guaranteed=0))
                            label = decide(interval(pick, y), change)
                            row["n"] += 1
                            if label in ("motor", "inverter"):
                                row["correct" if label == truth else "wrong"] += 1
                            else:
                                row[label] += 1
                            row["guaranteed"] += int(not mismatch and any(
                                change>2*p.radius+1e-12 for p in pick))
    write(out/"pairs.csv", cases)
    write(out/"classifications.csv", list(results.values()))


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
