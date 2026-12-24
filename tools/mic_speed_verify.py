"""Replay PWM in independent stator/rotor flux coordinates. No observation feedback."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from numba import njit
from tools import mic_speed_trial as sim
from control import low_speed_drive as drive
from control import real_edge_adc as adc


@njit(cache=True)
def electrical(y,m):
    det=m[2]*m[3]-m[4]*m[4]
    return ((m[3]*y[0]-m[4]*y[2])/det,(m[3]*y[1]-m[4]*y[3])/det,
            (m[2]*y[2]-m[4]*y[0])/det,(m[2]*y[3]-m[4]*y[1])/det)


@njit(cache=True)
def field(y,v,m,load):
    a,b,c,d=electrical(y,m)
    # Invert Clarke, apply voltage drop by phase, subtract common mode.
    x=m[8]*np.tanh(a/.05)
    z=m[8]*np.tanh((-a-np.sqrt(3.)*b)/.1)
    w=m[8]*np.tanh((-a+np.sqrt(3.)*b)/.1)
    u=v[0]-(x-(x+z+w)/3)
    t=v[1]-(w-z)/np.sqrt(3.)
    moment=1.5*m[7]*(y[0]*b-y[1]*a)
    return np.array([u-m[0]*a,t-m[0]*b,-m[1]*c-m[7]*y[4]*y[3],
                     -m[1]*d+m[7]*y[4]*y[2],(moment-load-m[6]*y[4])/m[5],
                     1.5*(a*u+b*t),1.5*(m[0]*(a*a+b*b)+m[1]*(c*c+d*d)),
                     load*y[4],m[6]*y[4]**2])


@njit(cache=True)
def advance(y,v,m,load,dt):
    n=max(1,int(np.ceil(dt/4.e-6)))
    h=dt/n
    for _ in range(n):
        k=field(y,v,m,load)
        l=field(y+h*k/2,v,m,load)
        a=field(y+h*l/2,v,m,load)
        b=field(y+h*a,v,m,load)
        y=y+(h/6)*(k+2*l+2*a+b)
    return y


def verify(track=False):
    seed=140200
    delta,sigma=(-.08,.08) if track else (0.,0.)
    log,model,_,_,_=sim.trial(seed=seed,long_cycle=True,reps=50,precise=True,
                               delta_rs=delta,sigma_rs=sigma)
    nominal=sim.old.nominal_motor(json.loads(sim.old.DEFAULT_BUNDLE.read_text()))
    obj,drop=sim.old.prepare(nominal,seed,'inverter_phase')
    m=sim.array(obj)
    m[0]+=delta
    m[8]=drop['phase_drop']
    diff=[]
    y=np.zeros(9)
    for i,row in enumerate(log):
        cmd=row[:2]
        duties=adc.duties(cmd,sim.BUS)
        times=sorted(set([0.,sim.DT]+[e for e,_ in adc.edges(duties,sim.DT)]))
        for a,b in zip(times,times[1:]):
            u=sim.BUS*(adc.CLARKE@adc.gate(duties,(a+b)/2,sim.DT))
            y=advance(y,u,m,row[19],b-a)
        ia,ib,ic,id_=electrical(y,m)
        diff.append([ia-row[4],ib-row[5],y[4]-row[8]])
    stored=.75*(ia*y[0]+ib*y[1]+ic*y[2]+id_*y[3])+.5*m[5]*y[4]**2
    residual=y[5]-sum(y[6:])-stored
    # Rebuild every command using only the recorded inputs and fitted parameters.
    x,_=drive.replay(model,log[:sim.START,:2])
    P=np.diag(np.array([1.e-4,1.e-4,1.e-6,1.e-6,.04,.0001]))
    if track:
        P=np.diag(np.r_[P.diagonal(),sigma**2])
    ints=np.zeros(3)
    mismatch=0.
    for i,row in enumerate(log[sim.START:],sim.START):
        cmd,_,_=drive.regulate(x,model,log[i-1,18],ints,100.)
        mismatch=max(mismatch,max(abs(cmd-row[:2])))
        x,P=drive.update(x,P,model,cmd,row[2:4],row[22])
    di,dj,dw=np.max(np.abs(diff),axis=0)
    result=dict(seed=seed,steps=len(log),max_abs_alpha_A=di,max_abs_beta_A=dj,
                max_abs_speed_rad_s=dw,energy_residual_J=residual,terminal_energy_J=y[5],
                copper_J=y[6],shaft_J=y[7],friction_J=y[8],stored_J=stored,
                controller_replay_max_abs_V=mismatch)
    if track:
        result.update(delta_ohm=delta,prior_sd_ohm=sigma,estimated_end_ohm=model[0])
    print(json.dumps(result,indent=2))
    if max(di,dj)>1.e-4 or dw>.001 or abs(residual)>1.e-6 or mismatch>1.e-8:
        raise ArithmeticError("independent replay failed")


if __name__=='__main__':
    verify('--track' in sys.argv)

