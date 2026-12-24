"""Offline discrete-event model of paired scheduling. No physical interface.
A common commit is assumed, not inferred from message delivery. No timing guarantee.
"""
import math,cmath
import stand as s
class Coordinator:
 def __init__(self):self.stop=False
 def accept(self,epoch,a,b,arrived):
  # The deadline is a test fixture, not an allowable hardware delay.
  if a is None or b is None or not 0<=arrived<=40 or a[0]!=epoch or b[0]!=epoch or a[1]!=b[1] or s.dif(a[2],b[2])!=a[1]:
   self.stop=True
  if self.stop:return None
  return a[2]+b[2]
class A:
 def __init__(self):
  self.residue=0j
  self.vec={k:60*s.clarke(*k) for k in s.choices}
 def plan(self,n):
  self.residue+=18*cmath.exp(2j*math.pi*5*n*50e-6)
  key=min(self.vec,key=lambda k:abs(self.residue-self.vec[k]))
  self.residue-=self.vec[key]
  return key
class B:
 def __init__(self):
  self.prev=(0,)*6;self.stress=[0]*6;self.samples=[0]*3
 def choose(self,n,d):
  if n%200==0:self.samples=[0]*3
  return s.select(d,self.prev,'window',[x<12 for x in self.samples],self.stress)[3:]
 def report(self,v):
  self.prev=v;self.stress=[x+2*y-1 for x,y in zip(self.stress,v)]
  for i in s.pairs(v):self.samples[i]+=1
def simulate(fault):
 a=A();b=B();c=Coordinator();changes=0;accepted=0
 for n in range(3200):
  d=a.plan(n); v=b.choose(n,d); u=tuple(x+y for x,y in zip(d,v))
  a_msg=(n,d,u);b_msg=(n,d,v);delay=20
  if n==530:
   if fault=='missing':b_msg=None
   if fault=='stale':b_msg=(n-1,d,v)
   if fault=='late':delay=41
   if fault=='mismatch':b_msg=(n,d,(1-v[0],*v[1:]))
  states=c.accept(n,a_msg,b_msg,delay)
  if states is None:continue
  changes+=s.count(b.prev,states);b.report(states);accepted+=1
 return [fault,accepted,changes,c.stop]
if __name__=='__main__':
 runs=[simulate(k) for k in ['none','missing','stale','late','mismatch']]
 assert runs[0][1:]==[3200,s.simulate()['sw'],False] and all(x[1]==530 and x[3] for x in runs[1:])
 print(runs)
 with (s.OUT/'nodes.csv').open('w',newline='') as f:
  w=s.csv.writer(f);w.writerow(['fault','accepted','leg_changes','blocked']);w.writerows(runs)
