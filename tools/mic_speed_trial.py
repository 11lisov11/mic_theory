"""Host-only trial using switched plant with independent current acquisition."""
import sys, math, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from numba import njit
import numpy as np
from tools import study_real_adc_faults as old
from models.switched_induction_kernels import physical_rk4,physical_advance
from control import low_speed_drive as drive
from control.low_speed_drive import DT,TS,START,BUS,ROOT3


@njit(cache=True)
def plant_period(x,m,e,cmd,load,jitter,noise,missing,last,precise,noise_gain):
    t,u=drive.pwm(cmd[0],cmd[1])
    # The selected two low shunts see a zero vector during the whole aperture.
    sigma2=.01**2+(.04*math.exp(-(TS+last-1.2e-6-8.e-6)/5e-6))**2
    sigma=math.sqrt(sigma2)*noise_gain
    x[6:8]=0.
    peak=0.
    copper=0.
    work=0.
    start=0.
    for j in range(-2,7):
        end=TS+jitter+(2*j+3)*1.e-6 if j<0 else t[j]
        v=u[max(0,j)]
        active=j==-1
        if end-start>1.e-15:
            n=max(1,math.ceil((end-start)/25e-6))
            h=(end-start)/n
            for part in range(n):
                w0=x[4]
                if precise:
                    x,pk,cu=physical_advance(x,v,m,e,load,h,active,2e-6)
                else:
                    x,pk,cu=physical_rk4(x,v,m,e,load,h,active,2e-6)
                peak=max(peak,pk)
                copper+=cu
                work+=.5*(w0+x[4])*load*h
        start=end
    if not np.all(np.isfinite(x)) or peak>20.:
        raise ValueError("physical stop")
    a=.002*np.rint((x[6]+sigma*noise[0])/.002)
    b=.002*np.rint((-.5*x[6]+ROOT3*.5*x[7]+sigma*noise[1])/.002)
    y=np.array([a,(a+2*b)/ROOT3])
    if missing:
        y[:]=np.nan
    return x,y,sigma*sigma+.002**2/12,peak,t[0],copper,work


@njit(cache=True)
def segment(x,m,e,nom,est,record,noise,jitter,missing,target,loads,begin,end,precise,noise_gain,bandwidth,sigma_rs=0.):
    P=np.diag(np.array([1.e-4,1.e-4,1.e-6,1.e-6,.04,.0001]))
    if sigma_rs>0.:
        extra=np.zeros((7,7))
        extra[:6,:6]=P
        extra[6,6]=sigma_rs*sigma_rs
        P=extra
    ints=np.zeros(3)
    last=DT if begin==0 else drive.pwm(record[begin-1,0],record[begin-1,1])[0][0]
    gap=0
    for i in range(begin,end):
        gap=gap+1 if missing[i] else 0
        if gap>20:
            raise ValueError('current feedback lost')
        if i<START:
            cmd=np.array([drive.probe(i),0.])
            d,q=0.,0.
        else:
            cmd,d,q=drive.regulate(est,nom,target[i],ints,bandwidth)
        x,y,var,peak,last,cu,work=plant_period(x,m,e,cmd,loads[i],jitter[i],noise[i],missing[i],last,precise,noise_gain)
        if i>=START:
            est,P=drive.update(est,P,nom,cmd,y,var)
        record[i,0:2]=cmd
        record[i,2:4]=y
        record[i,4:9]=x[:5]
        record[i,9:15]=est
        record[i,15:23]=np.array([peak,d,q,target[i+1],loads[i],cu,work,var])
    return x


def array(m):
    return np.array([m.rs,m.rr,m.ls,m.lr,m.lm,m.inertia,m.friction,m.pole_pairs,0.,0.,0.])


from control.speed_calibration import level,PERIOD,DISCARD,identify


@njit(cache=True)
def station(m,e,noise,mask,jitter,precise,long_cycle):
    period=8000 if long_cycle else PERIOD
    discard=2 if long_cycle else DISCARD
    counts=np.zeros(period)
    total=np.zeros((period,2))
    x=np.zeros(8)
    last=DT
    pk=0.
    flux=0.
    for i in range(len(noise)):
        j=i%period
        x,y,_,peak,last,cu,work=plant_period(x,m,e,np.array([level(j,long_cycle),0.]),0.,jitter[i],noise[i],mask[i],last,precise,1.)
        pk=max(pk,peak)
        flux=max(flux,math.hypot(x[2],x[3]))
        if not mask[i] and i>=discard*period:
            counts[j]+=1
            total[j]+=y
    if min(counts)<1:
        raise ValueError("calibration gap")
    return total/counts.reshape((period,1)),pk,flux


def station_test(nom,m,e,seed,reps,precise=False,long_cycle=False):
    count=(2+reps)*8000 if long_cycle else (DISCARD+reps)*PERIOD
    rng=np.random.default_rng(7200000+seed)
    avg,pk,flux=station(m,e,rng.normal(size=(count,2)),rng.random(count)<.01,
                         rng.uniform(-.2e-6,.2e-6,count),precise,long_cycle)
    return identify(nom,avg,long_cycle),pk,flux


def trial(seed=140200,case='inverter_phase',speed=3.,load=.015,duration=1.2,onset=.75,precise=False,noise_gain=1.,bandwidth=100.,miss=.01,reps=200,cal_precise=False,long_cycle=False,delta_rs=0.,sigma_rs=0.,station_fn=station_test):
    if not (0<=sigma_rs<=1) or duration<=.6 or not (0<=miss<1 and 0<=reps<=1000 and onset>=.2 and
                               0<bandwidth<=300 and noise_gain>0):
        raise ValueError("invalid test conditions")
    n=round(duration/DT)
    times=np.arange(n+1)*DT
    target=speed*np.clip((times-.2)/.4,0,1)
    loads=(times[:-1]>=onset)*load
    nm=old.nominal_motor(json.loads(old.DEFAULT_BUNDLE.read_text()))
    obj,errors=old.prepare(nm,seed,case)
    model=array(obj)[:8].copy()
    err=np.array([*errors['constant'],errors['phase_drop'],errors['resistive_drop']])
    noise=np.random.default_rng(seed+920000).normal(size=(n,6,3))
    steps=[1.2,5.,10.,15.,20.,25.]
    for j in range(1,6):
        rho=math.exp(-(steps[j]-steps[j-1])/12)
        noise[:,j]=rho*noise[:,j-1]+math.sqrt(1-rho*rho)*noise[:,j]
    jitter=np.random.default_rng(seed+930000).uniform(-.2e-6,.2e-6,size=n)
    missing=np.random.default_rng(seed+940000).random(n)<miss
    trace=np.zeros((n,23))
    data=(trace,noise[:,4,:2].copy(),jitter,missing,target,loads)
    nom=array(nm)
    # The calibration experiment and subsequent start are separate simulations.
    pk=flux=0.
    if reps:
        fitted,pk,flux=station_fn(nom,model,err,seed,reps,cal_precise,long_cycle)
    # Optional independent stress test. Perturb the hidden winding after identification.
    if not math.isfinite(delta_rs) or model[0]+delta_rs <= 0:
        raise ValueError("invalid post-calibration stator resistance")
    model[0]+=delta_rs
    x=segment(np.zeros(8),model,err,nom,np.zeros(6),*data,0,START,precise,noise_gain,bandwidth)
    if reps:
        est,pred=drive.replay(fitted,trace[:START,:2])
        resid=np.sqrt(np.nanmean((trace[:START,2:4]-pred)**2,axis=0))
        if not np.isfinite(resid).all() or max(resid)>.03:
            raise ValueError("preflux validation failed")
    else:
        fitted,est,resid=drive.commission(nom,trace[:START,:2],trace[:START,2:4])
    segment(x,model,err,fitted.copy(),est,*data,START,n,precise,noise_gain,bandwidth,sigma_rs)
    trace[:START,9:15]=np.nan
    trace[:START,16:18]=np.nan
    return trace,fitted,resid,pk,flux
