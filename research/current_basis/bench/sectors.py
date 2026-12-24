"""Ideal reference phase modulo pitch. Gaussian auxiliary response. No motor data."""
from stand import OUT
import numpy as np,csv
from scipy.stats import norm
n=30000
rng=np.random.default_rng(14286)
theta=rng.uniform(-np.pi,np.pi,n)
base=np.angle(np.exp(28j*theta))/28
grid=base[:,None]+np.arange(28)*np.pi/14
noise=rng.normal(size=(n,4))
pitch=2*np.pi/28
rows=[]
for sigma in (5.,10.):
 for shift in (0.,3.,9.):
  data=np.angle(np.exp(27j*theta))[:,None]+np.deg2rad(shift+sigma*noise)
  # phase unwrapping relative to first observation (wraps >pi are negligible here)
  data=data[:,0:1]+np.angle(np.exp(1j*(data-data[:,0:1])))
  answer=[];valid=[]
  for k in (1,2,4):
   dist=np.abs(np.angle(np.exp(1j*(data[:,:k].mean(1)[:,None]-27*grid))))
   answer.append(grid[np.arange(n),np.argmin(dist,axis=1)])
   # union bound 5% for the three looks and bounded calibration error <=3 degrees
   radius=np.deg2rad(3+norm.ppf(1-.05/6)*sigma/np.sqrt(k))
   valid.append((dist<=radius).sum(1)==1)
  for name,looks,gate in [('always1',[0],0),('always4',[2],0),('gate4',[2],1),('early',[0,1,2],1)]:
   used=np.zeros(n);pred=np.zeros(n);accept=np.zeros(n,dtype=bool)
   for q in looks:
    active=~accept;used[active]=2**q
    take=active & (valid[q] if gate else True)
    pred[take]=answer[q][take];accept|=take
   bad=np.abs(np.angle(np.exp(1j*(pred-theta))))>=pitch/2
   count=int(accept.sum());errors=int((accept & bad).sum())
   rows.append([name,sigma,shift,n,count,errors,count/n,errors/max(1,count) if count else None,used.mean()])
with (OUT/'sectors.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow('mode sigma_deg drift_deg n accepted wrong coverage risk_given_accept avg_samples'.split());w.writerows(rows)
