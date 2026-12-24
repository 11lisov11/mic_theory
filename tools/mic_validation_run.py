"""Rebuild host-only evidence in an empty directory. No overwrites."""
from pathlib import Path
import argparse
import os
import subprocess
import sys
import csv

ROOT=Path(__file__).resolve().parents[1]


def tool(name,*args):
    subprocess.run([sys.executable,str(ROOT/"tools"/f"mic_{name}.py"),*map(str,args)],
                   check=True,env={**os.environ,"OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1"})


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out",type=Path)
    ap.add_argument("--october",type=Path,help="cc8cb456 worktree, enables the full 10 simulations")
    args=ap.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    if args.october:
        raw=out/"raw"
        raw.mkdir()
        old=args.october.resolve()
        tool("historical_check",old,raw/"old")
        tool("historical_check",old,raw/"old_reduced","--reduced")
        tool("common_tape",old,raw)
        with (raw/"old"/"updates.csv").open() as f,(raw/"all_updates.csv").open() as g:
            reference=csv.DictReader(f)
            for b in csv.DictReader(g):
                a=next(reference)
                if any(a[k]!=b[k] for k in a):
                    raise ValueError("common prefix changed")
        for case,options in (("original",[]),("fine",["--step",12.5]),
                             ("select",["--arm","adaptive_selected"]),("collapsed",["--reduced"])):
            tool("observer_audit",raw/case,*options)
        for seed in range(140200,140204):
            tool("observer_audit",raw/f"m{seed-140000}","--seed",seed,"--scenario",
                 "inverter_resistive" if seed==140200 else "inverter_phase")
        tool("collect",raw,out)
        tool("preflux",out,"estimated")
        tool("preflux",out,"fixed")
        tool("preflux",out,"fixed","--full")
    else:
        tool("series_study",ROOT/"research"/"mic_validation",out)
    tool("dual_study",out)
    for name,file in (("angle_bound","angle"),("impedance","impedance"),("equal_work","energy"),
                      ("flux_baselines","baselines"),("energy_summary","energy_totals")):
        tool(name,out/(file+".csv"))


if __name__=="__main__":
    main()
