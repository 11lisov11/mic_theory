"""Independent consistency checks. Pure Python. All current/angle data are synthetic."""
import stand as s,random,cmath,math,json
from statistics import fmean
r={}
state=(.1+.01j,.08-.02j,.03,7.,.2)
for nl in (False,True):
 f,w=s.rhs(state,14-2j,4.,s.RS,.02,nl)
 def e(h):return s.energy(tuple(v+h*dv for v,dv in zip(state,f)),nl)
 err=abs((e(1e-7)-e(-1e-7))/2e-7-w[0]+sum(w[1:]))
 assert err<1e-6
 r['dE_residual_W_'+str(nl)]=err
 def run(t):return s.simulate(nonlin=nl,theta=t,duration=.04)['trace']
 a,b=run(.1),run(.9)
 d=max(abs(q[3]-w[3]) for q,w in zip(a,b))
 assert (d>1e-8)==nl
 r['shift_theta_max_delta_iU_A_'+str(nl)]=d
for freq in (.5,5.):
 runs=[s.simulate(mode=m,bus='shared',frequency=freq) for m in ('low','balance','window')]
 assert all([q[:8] for q in x['trace']]==[q[:8] for q in runs[0]['trace']] for x in runs)
assert s.simulate(skew=2,bus='floating')['rms0']==0
assert s.simulate(skew=2,bus='shared')['rms0']>0
assert s.simulate(lost=65)['stop']=='dropout' and len(s.simulate(lost=65)['trace'])==8
assert abs(s.simulate(sub=4)['balance_J'])<abs(s.simulate(sub=1)['balance_J'])/10
# Synthetic DC regression. Separation requires a second, independent terminal measurement.
rng=random.Random(1411)
for temp in (20,80):
 R=s.RS*(1+.0039*(temp-20)); inv=.83; drop=.15
 I=[a*.05 for a in range(-10,11) if a]*20
 V=[(R+inv)*x+math.copysign(drop,x)+rng.gauss(0,.02) for x in I]
 U=[R*x+rng.gauss(0,.02) for x in I]
 def cross(a,b):return sum(x*y for x,y in zip(a,b))
 z=[math.copysign(1,x) for x in I];det=cross(I,I)*len(I)-cross(z,I)**2
 total=(cross(I,V)*len(I)-cross(z,V)*cross(z,I))/det
 winding=cross(I,U)/cross(I,I)
 assert abs(total-R-inv)<.05 and abs(winding-R)<.05
 r[str(temp)+'C']={'R_winding_true':R,'sum_fit':total,'winding_from_terminal_fit':winding,'converter_fit':total-winding,'converter_true':inv}
print(r)
(s.OUT/'verification.json').write_text(json.dumps(r,indent=2))
