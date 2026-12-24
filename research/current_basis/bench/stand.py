"""Numerical laboratory. No ports, firmware, I/O pins or real-time drive commands."""
import math as m, cmath, itertools, csv,json,random,statistics,sys
from pathlib import Path
from functools import lru_cache
OUT=Path(__file__).resolve().parent/'results'; OUT.mkdir(exist_ok=True)
pi=m.pi; j=1j; w3=cmath.exp(2j*pi/3)
# Tentative conversion of the archived star equivalent to referred winding units.
RS=3*7.651343575931933; RR=3*26.05156137532153
LM=3*.9315849231397408; LS=LR=LM+.15; DET=LS*LR-LM**2
P=1; INERTIA=.00015; B=.00043501805769500526; L0=.04
S=list(itertools.product((0,1),repeat=3))
def abc(z,c=0.):return (z.real+c,-.5*z.real+.8660254037844386*z.imag+c,-.5*z.real-.8660254037844386*z.imag+c)
def clarke(a,b,c):return complex((2*a-b-c)/3,(b-c)/m.sqrt(3))
@lru_cache(None)
def dif(a,b):return tuple(x-y for x,y in zip(a,b))
choices={}
for a,b in itertools.product(S,repeat=2):
    d=dif(a,b)
    if sum(d)==0: choices.setdefault(d,[]).append(a+b)
@lru_cache(None)
def count(x,y):return sum(i!=k for i,k in zip(x,y))
@lru_cache(None)
def pairs(u):return tuple(k for k in range(3) if u[k]==u[k+3]==0)
def select(d,last,mode,need,stress):
    candidates=choices[d]
    if mode=='low': return min(candidates,key=sum)
    cost=lambda c:sum(h*(2*v-1) for h,v in zip(stress,c))
    if mode=='min':return min(candidates,key=lambda c:(count(c,last),sum(c)))
    if mode=='balance':return min(candidates,key=lambda c:(count(c,last),cost(c)))
    if mode=='window':return min(candidates,key=lambda c:(-sum(need[k] for k in pairs(c)),count(c,last),cost(c)))
    raise ValueError(mode)
def magnetic(x,nonlin):
    s,r,i0,om,th=x
    # W = 3/4 * (...+k|r|^4+ Re(C*(s-r)^2)) + 3/2 L0 i0^2
    D=s-r
    if nonlin:
        c1=.006/L0*cmath.exp(-1j*th)
        c28=.002/L0*cmath.exp(-28j*th)
        C=c1+c28; dW=.75*((c1+28*c28)*D**2).imag
        k=.045
    else: C=0j;dW=k=0
    di=(C*D).conjugate()
    st=(LR*s-LM*r)/DET+di
    rt=(LS*r-LM*s)/DET-di+2*k*abs(r)**2*r
    te=1.5*P*(rt.conjugate()*r).imag-dW
    return st,rt,te
def energy(x,nonlin):
    s,r,i,om,th=x
    base=(LR*abs(s)**2+LS*abs(r)**2-2*LM*(s.conjugate()*r).real)/DET
    if nonlin:
        c=(.006*cmath.exp(-1j*th)+.002*cmath.exp(-28j*th))/L0
        base+=.045*abs(r)**4+(c*(s-r)**2).real
    return .75*base+1.5*L0*i*i+.5*INERTIA*om*om
def rhs(x,v,v0,R,load,nl):
    s,r,i0,om,th=x
    i,ir,t=magnetic(x,nl)
    ps=1.5*R*(abs(i)**2+2*i0**2)
    pin=1.5*(v*i.conjugate()).real+3*v0*i0
    return (v-R*i,-RR*ir+1j*P*om*r,(v0-R*i0)/L0,(t-B*om-load)/INERTIA,om), (pin,ps,1.5*RR*abs(ir)**2,B*om**2,load*om)
def integ(x,v,v0,h,R,load,nl):
    f,_=rhs(x,v,v0,R,load,nl)
    mid=tuple(a+.5*h*b for a,b in zip(x,f))
    k,p=rhs(mid,v,v0,R,load,nl)
    return tuple(a+h*b for a,b in zip(x,k)),p
def winding_rms(copper_j, temp, duration_s):
    """RMS pooled over all windings and the full interval, including zero sequence."""
    if duration_s<=0:
        return None
    return m.sqrt(copper_j/(3*RS*(1+.0039*(temp-20))*duration_s))


def simulate(mode='window',bus='floating',skew=0,temp=20,nonlin=True,load=.015,seed=19,sub=1,theta=.2,rpm=0,single=False,duration=.16,frequency=5.,lost=-1,**_):
    # Voltage levels are synthetic; electrical integration interval is separate from control tick.
    tick=50e-6; N=round(duration/tick); dc=60.
    steps=round(.01/tick); rng=random.Random(seed)
    x=(0j,0j,0.,rpm*pi/30,theta); start=energy(x,nonlin)
    R=RS*(1+.0039*(temp-20))
    accum=0j; prev=(0,)*6; total=[0.]*5; sw=0; pmax=0; iz=0; flux=0j
    trace=[]; hits=[]; usable=0; stress=[0]*6; peakstress=0
    active=[(d,clarke(*d)*dc) for d in (S if single else choices)]
    for n in range(N):
        if n==lost:break
        t=n*tick
        if n%steps==0: vals=[[],[],[]]
        accum+=(18 if frequency==5. else 4.0)*cmath.exp(2j*pi*frequency*t)
        d,vec=min(active,key=lambda q:abs(accum-q[1]))
        accum-=vec
        # A and B denote abstract binary pole levels only.
        cmd=d+(0,0,0) if single else select(d,prev,mode,[len(a)<12 for a in vals],stress)
        stress=[h+2*v-1 for h,v in zip(stress,cmd)];peakstress=max(peakstress,max(map(abs,stress)))
        sw+=count(cmd,prev)
        tl=load*m.tanh(x[3]/.3) if t>=duration/2 else 0.
        if skew and not single:
            # Positive skew means B changes later. Negative means A changes later.
            lag=abs(skew)*1e-6
            if not 0 < lag < tick:
                raise ValueError("relative delay must fit one tick")
            intermediate=dif(cmd[:3],prev[3:]) if skew>0 else dif(prev[:3],cmd[3:])
            parts=((lag,intermediate),(tick-lag,d))
        else:parts=((tick,d),)
        for width,lev in parts:
            assert 0 < width<=tick
            v=clarke(*lev)*dc
            v0=0. if single or bus=='floating' else dc*sum(lev)/3
            h=width/sub
            for _ in range(sub):
                x,p=integ(x,v,v0,h,R,tl,nonlin)
                for k in range(5):total[k]+=h*p[k]
        prev=cmd
        st,rt,te=magnetic(x,nonlin)
        ph=abc(st,x[2]);pmax=max(pmax,*map(abs,ph));iz+=x[2]**2
        # All virtual ADC noises drawn even when not sampled. Low-side window at end
        # of tick, assumed settled. B current is referred to the same orientation as A.
        bias=.016 if t>=duration/2 else 0.
        ya=[.002*round((val+rng.gauss(0,.005)+(bias if k==0 else 0))/.002) for k,val in enumerate(ph)]
        yb=[.002*round((val+rng.gauss(0,.005))/.002) for val in ph]
        usable_now=() if single else pairs(cmd)
        if not single and 0 in usable_now:usable+=1
        for k in usable_now:
            if len(vals[k])<12: vals[k].append(ya[k]-yb[k])
        if (n+1)%steps==0 and not single:
            ok=all(len(q)>=12 for q in vals)
            avg=statistics.fmean(vals[0]) if ok else None
            hits.append((ok,avg,bias))
        if n%8==7:trace.append([round((n+1)*tick*1000,3),x[3]*30/pi,te,*ph,x[2],total[1],sw])
    end=energy(x,nonlin)
    residue=total[0]-sum(total[1:])-(end-start)
    good=[a for a in hits if a[0]]
    return dict(mode=mode if not single else "single",frequency=frequency,imbalance=peakstress,bus=bus,skew=skew,temp=temp,load=load,nonlin=int(nonlin),sw=sw,
        duration=duration,windows=len(hits),valid=len(good),samples_a=usable,
        rmse_mA=1000*m.sqrt(statistics.fmean((e-b)**2 for _,e,b in good)) if good else None,
        false=sum(abs(e)>.008 and b==0 for _,e,b in good),miss=sum(abs(e)<=.008 and b!=0 for _,e,b in good),
        winding_rms_pooled_a=winding_rms(total[1],temp,tick*(lost if 0<=lost<N else N)),
        peak=pmax,rms0=m.sqrt(iz/max(1,lost if 0<=lost<N else N)),rpm=x[3]*30/pi,
        pin_J=total[0],cu_J=total[1],rotor_J=total[2],drag_J=total[3],work_J=total[4],
        store_J=end-start,balance_J=residue,stop='dropout' if lost>=0 and lost<N else 'complete',
        trace=trace,records=hits)
def save(file,ds):
    ds=[{k:v for k,v in x.items() if k not in ('trace','records')} for x in ds]
    with (OUT/file).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=ds[0]);w.writeheader();w.writerows(ds)
if __name__=='__main__':
    runs=[simulate(mode,top,lag,temp,nl,load,frequency=freq) for mode,top,lag,temp,nl,load,freq in itertools.product(
        ('low','balance','window'),('floating','shared'),(0,2),(20,80),(False,True),(0.,.015),(5.,.5))]
    runs.extend(simulate(single=True,frequency=freq,load=L,temp=T,nonlin=nl) for freq,L,T,nl in itertools.product((5.,.5),(0.,.015),(20,80),(True,False)))
    save('sweep.csv',runs)
    for q in runs:
        del q['records']
        q['trace']=[[round(x,7) for x in line] for line in q['trace'][1::2]]
    (OUT/'sweep.json').write_text(json.dumps(runs,separators=(',',':')))
    checks=[simulate(mode=mode,skew=lag,bus='shared',sub=sub) for mode,lag in itertools.product(('balance','window'),(0,2)) for sub in (1,2,4)]
    save('step.csv',checks)
    print([(x['mode'],x['skew'],x['sw'],x['rms0'],x['valid'],x['rpm'],x['balance_J']) for x in checks[::3]])
