"""Aggregate the independent local runs. Reject partial data and unlabelled changes."""
from pathlib import Path
import csv
import sys
import shutil
from mic_series_study import write, run

NAMES = ("old","old_reduced","original","fine","select","collapsed","m200","m201","m202","m203")


def collect(source, out):
    all_rows, checkpoints = [], []
    for name in NAMES:
        folder = source/name
        with (folder/"summary.csv").open() as f:
            row, = csv.DictReader(f)
        if int(row["completed_steps"])!=12000 or abs(float(row["residual_a"]))>1e-5:
            raise ValueError(name)
        with (folder/"updates.csv").open() as f:
            updates = list(csv.DictReader(f))
        bad = [r for r in updates if float(r["effective_ohm"])<=0]
        all_rows.append(dict(run=name, **row, nonpositive_n=len(bad),
            first_nonpositive_ms=bad[0]["t_ms"] if bad else None))
        if name in ("old","old_reduced","original","collapsed"):
            with (folder/"checkpoints.csv").open() as f:
                checkpoints.extend(dict(run=name,**r) for r in csv.DictReader(f))
        if name.startswith("m"):
            if int(row["seed"])!=140000+int(name[1:]):
                raise ValueError("wrong stream")
            shutil.copyfile(folder/"stream.csv",out/("stream_"+row["seed"]+".csv"))
    write(out/"observers.csv",all_rows)
    write(out/"trajectories.csv",checkpoints)
    shutil.copyfile(source/"common.csv",out/"common.csv")
    run(out,out)


if __name__=="__main__":
    collect(Path(sys.argv[1]),Path(sys.argv[2]))
