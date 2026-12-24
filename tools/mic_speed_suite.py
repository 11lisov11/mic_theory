"""Frozen +3 rad/s checks and falsification cases. No board I/O."""
import csv
import sys
from pathlib import Path
import hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.mic_speed_trial import trial,DT,START,drive

def second_cases():
    # Same count of recorded PWM periods, slower identification waveform.
    for seed in range(479310,479322):
        yield 'fresh',seed,{}
    for seed in [140200,361713,361716]:
        yield 'paired',seed,{}
    yield 'long',479330,dict(duration=6.,onset=1.31)
    yield 'reverse',479331,dict(speed=-3.,load=-.015)
    yield 'extra_load',479332,dict(load=.03,onset=.83)
    yield 'double_noise',479333,dict(miss=.05,noise_gain=2.)
    for k,case in enumerate(['nominal','motor_Rs','motor_Rr','motor_Lm','mixed','inverter_resistive','inverter_constant']):
        yield 'fault',479340+k,dict(case=case)


def cases():
    for seed in range(361710,361722):
        yield 'holdout',seed,{}
    for seed in range(140200,140204):
        yield 'legacy',seed,{}
    yield 'short',140200,dict(reps=0)
    yield 'refine',140200,dict(cal_precise=True)
    yield 'long',361740,dict(duration=6.,onset=1.31)
    yield 'negative',361741,dict(speed=-3.,load=-.015)
    yield 'half',361742,dict(speed=1.5)
    yield 'load',361743,dict(load=.03,onset=.83)
    yield 'noise',361744,dict(miss=.05,noise_gain=2.)
    for k,case in enumerate(['nominal','motor_Rs','motor_Rr','motor_Lm','mixed','inverter_resistive','inverter_constant']):
        yield 'fault',361750+k,dict(case=case)


def metrics(a):
    w=a[6000:,8]
    r=a[6000:,18]
    err=np.abs(w-r)
    sign=np.sign(r[-1])
    tail=np.mean(w[-2000:])
    limit=np.max(np.hypot(a[START:,16],a[START:,17]))
    if not np.isfinite(a[:,[4,5,6,7,8,15,18,19,20,21]]).all() or not np.isfinite(a[START:,9:18]).all():
        raise ValueError("nonfinite solution")
    work=a[:,21].sum()
    passed=(np.min(sign*w)>0 and err.mean()<=.30 and abs(tail-r[-1])<=.30
            and work>0 and limit<=drive.LIMIT+1e-10)
    return dict(result='pass' if passed else 'fail',mae=err.mean(),rmse=np.sqrt(np.mean(err**2)),
        final=w[-1],tail_mean=tail,min_signed=np.min(w*sign),max_signed=np.max(w*sign),
        opposite=int(np.sum(sign*w<=0)),outside_10pct=int(np.sum(err>.1*abs(r[-1]))),n=len(w),
        observer_mae=np.mean(abs(a[6000:,13]-w)),shaft_work_j=work,
        max_dq=limit,peak_ab=max(a[:,15]),max_flux=max(np.hypot(a[:,6],a[:,7])),
        loss_cu_j=a[:,20].sum(),missed=int(np.isnan(a[:,2]).sum()),
        response_sha256=hashlib.sha256(a[:,[0,1,2,3,8,13]].astype('<f8').tobytes()).hexdigest())


def run(out,second=False):
    out.mkdir(parents=True,exist_ok=False)
    rows=[]
    for tag,seed,kw in (second_cases() if second else cases()):
        if second:
            kw.update(long_cycle=True,reps=50)
        row=dict(group=tag,seed=seed,case=kw.get('case','inverter_phase'),target=kw.get('speed',3.),
                 load=kw.get('load',.015),onset=kw.get('onset',.75),seconds=kw.get('duration',1.2),
                 repetitions=kw.get('reps',200),noise_factor=kw.get('noise_gain',1.),miss=kw.get('miss',.01))
        try:
            a,m,r,pk,flux=trial(seed=seed,precise=True,**kw)
            row.update(metrics(a))
            row.update(Rsum=m[0],Rr=m[1],Lm=m[4],phase_V=m[8],precheck_alpha=r[0],
                       precheck_beta=r[1],cal_peak=pk,cal_flux=flux)
            if (seed==140200 or tag=='long' or seed in (361710,479310)):
                idx=sorted(set(range(0,len(a),20))|{len(a)-1,6000+int(np.argmin(a[6000:,8]))})
                np.savetxt(out/(tag+'.csv'),np.column_stack(((np.array(idx)+1)*DT,a[idx,18],a[idx,8],
                         a[idx,13],a[idx,19],a[idx,15],a[idx,0],a[idx,1])),delimiter=',',fmt='%.10g',
                         header='end_s,ref_rad_s,speed_rad_s,estimate_rad_s,load_nm,peak_ab_A,u_alpha_V,u_beta_V',
                         comments='')
        except (ValueError,ArithmeticError) as ex:
            row.update(result='reject',reason=str(ex))
        print(tag,seed,row['result'],row.get('mae'),row.get('min_signed'),row.get('reason',''),flush=True)
        rows.append(row)
        with (out/'results.csv').open('w',newline='') as f:
            keys=list(dict.fromkeys(k for r in rows for k in r))
            writer=csv.DictWriter(f,keys,lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)

if __name__=='__main__':
    run(Path(sys.argv[1]),'--second' in sys.argv)

