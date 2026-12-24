"""Independent overlap test in the original offset variables. No drive simulation."""
from pathlib import Path
import sys, csv, math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scipy.optimize import linprog
import numpy as np
from tools.mic_series_study import samples
from control.series_diagnosis import pairs, choose


def overlap(obs,delta,eps=.02,rate=1.2):
    # b0 and b1 under the two hypotheses must admit one common measured voltage.
    n=len(obs)
    if not n:
        return True
    A=[]; b=[]
    I=np.eye(2*n)
    for j,t in enumerate(obs):
        v=I[j]-I[n+j]
        A.extend([v,-v])
        b.extend([delta*t.current+2*eps,-delta*t.current+2*eps])
        for i,s in enumerate(obs[:j]):
            if s.cell!=t.cell:
                continue
            for block in (0,n):
                w=I[block+j]-I[block+i]
                A.extend([w,-w])
                b.extend([rate*(t.time-s.time)]*2)
    ans=linprog(np.zeros(2*n),A_ub=A,b_ub=b,bounds=(None,None),method="highs")
    if ans.status not in (0,2):
        raise ArithmeticError(ans.message)
    return ans.status==0


def run(folder,dest):
    with dest.open("x",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(["seed","window","n","delta_ohm","case","indistinguishable_lp","indistinguishable_pair"])
        for seed in range(140200,140204):
            with (folder/f"stream_{seed}.csv").open() as src:
                history=list(csv.DictReader(src))
            for k in range(10):
                obs=samples(history[k*24:(k+1)*24])
                p=choose(pairs(obs,.02,1.2),"radius")
                bound=2*p[0].radius if p else math.inf
                trials=[(.2,"grid"),(.6,"grid"),(1.2,"grid")]
                if math.isfinite(bound):
                    trials.extend([(bound,"equality"),(bound*1.001,"above")])
                for delta,tag in trials:
                    lp=overlap(obs,delta)
                    pair=delta<=bound
                    writer.writerow([seed,k,len(obs),delta,tag,int(lp),int(pair)])
                    if lp!=pair:
                        raise AssertionError((seed,k,delta,lp,pair))


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
