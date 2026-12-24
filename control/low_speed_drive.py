"""Low-speed, commissioned, two-current feedback. Offline simulation only.

Inputs to the controller are the command history and ADC measurements. No
simulator, plant state, disturbance labels, random seeds or load profile.
"""
import math
import numpy as np
from numba import njit

DT = 1e-4
TS = 20e-6
START = 2000
ROOT3 = math.sqrt(3.)
BUS = 325.
U_MAX = 25.0
LIMIT = 1.25


@njit(cache=True)
def pwm(a, b):
    """Symmetric PWM. Return ordered edge times and alpha-beta gate voltages."""
    p = np.array([a, -.5*a+.5*ROOT3*b, -.5*a-.5*ROOT3*b])
    d = .5 + (p - .5*(max(p)+min(p)))/BUS
    rise = (1.-d)*(.5*DT)
    if min(rise) < TS+1.2e-6:
        raise ValueError("ADC aperture not covered")
    j0,j1,j2=0,1,2
    if rise[j0]>rise[j1]:
        j0,j1=j1,j0
    if rise[j1]>rise[j2]:
        j1,j2=j2,j1
    if rise[j0]>rise[j1]:
        j0,j1=j1,j0
    t=np.array([rise[j0],rise[j1],rise[j2],DT-rise[j2],DT-rise[j1],DT-rise[j0],DT])
    va=np.array([2*BUS/3,-BUS/3,-BUS/3])
    vb=np.array([0.,BUS/ROOT3,-BUS/ROOT3])
    u=np.zeros((7,2))
    u[1,0]=u[5,0]=va[j0]
    u[1,1]=u[5,1]=vb[j0]
    u[2,0]=u[4,0]=-va[j2]
    u[2,1]=u[4,1]=-vb[j2]
    return t,u


@njit(cache=True)
def shape(a,b):
    fa=math.tanh(a/.05)
    fb=math.tanh((-a+ROOT3*b)/.1)
    fc=math.tanh((-a-ROOT3*b)/.1)
    return (2*fa-fb-fc)/3,(fb-fc)/ROOT3


@njit(cache=True)
def rhs(x,m,a,b):
    ia,ib,pa,pb,w,load=x
    k=m[4]/m[3]
    ar=m[1]/m[3]
    leak=m[2]-k*m[4]
    ea=ar*(m[4]*ia-pa)-m[7]*w*pb
    eb=ar*(m[4]*ib-pb)+m[7]*w*pa
    ha,hb=shape(ia,ib)
    out=np.empty(6)
    out[0]=(a-m[0]*ia-k*ea-m[8]*ha+m[9])/leak
    out[1]=(b-m[0]*ib-k*eb-m[8]*hb+m[10])/leak
    out[2],out[3]=ea,eb
    out[4]=(1.5*m[7]*k*(pa*ib-pb*ia)-m[6]*w-load)/m[5]
    out[5]=0.
    return out


@njit(cache=True)
def rk(x,m,a,b,h):
    k1=rhs(x,m,a,b)
    k2=rhs(x+k1*(h/2),m,a,b)
    k3=rhs(x+k2*(h/2),m,a,b)
    k4=rhs(x+k3*h,m,a,b)
    return x+(k1+2*k2+2*k3+k4)*(h/6)


@njit(cache=True)
def transition(x,m,h,adapt=False):
    """Frozen Jacobian for covariance only. State follows individual edges."""
    ia,ib,pa,pb,w,load=x
    k=m[4]/m[3]
    ar=m[1]/m[3]
    leak=m[2]-k*m[4]
    n=7 if adapt else 6
    f=np.zeros((n,n))
    if adapt:
        f[0,6],f[1,6]=-ia/leak,-ib/leak
    f[2,0]=f[3,1]=ar*m[4]
    f[2,2]=f[3,3]=-ar
    f[2,3],f[3,2]=-m[7]*w,m[7]*w
    f[2,4],f[3,4]=-m[7]*pb,m[7]*pa
    for i in range(2):
        for j in range(5):
            f[i,j]=-k*f[i+2,j]/leak
        f[i,i]-=m[0]/leak
    ga=1-math.tanh(ia/.05)**2
    gb=1-math.tanh((-ia+ROOT3*ib)/.1)**2
    gc=1-math.tanh((-ia-ROOT3*ib)/.1)**2
    c=m[8]/(.05*leak)
    f[0,0]-=c*(4*ga+gb+gc)/6
    f[1,1]-=c*(gb+gc)/2
    f[1,0]=f[0,1]=c*(gb-gc)/(2*ROOT3)
    z=1.5*m[7]*k/m[5]
    f[4,0],f[4,1],f[4,2],f[4,3]=-z*pb,z*pa,z*ib,-z*ia
    f[4,4],f[4,5]=-m[6]/m[5],-1/m[5]
    a=f*(.5*h)
    unit=np.eye(n)
    step=unit+a+(a@a)@(.5*unit+a/6)
    return step@step


@njit(cache=True)
def probe(i):
    # Identification during the existing 200 ms preflux. No motion requested.
    if i<100:
        return 0.
    if i<1100:
        return (3.,-4.,6.,-2.,4.,-5.,3.,-3.,5.,-4.)[(i-100)//100]
    return 6.5


@njit(cache=True)
def replay(m,commands):
    x=np.zeros(6)
    prediction=np.empty((len(commands),2))
    for i in range(len(commands)):
        t,u=pwm(commands[i,0],commands[i,1])
        x=rk(x,m,0.,0.,TS)
        prediction[i,0]=x[0]
        prediction[i,1]=x[1]
        last=TS
        for j in range(7):
            if t[j]>last:
                x=rk(x,m,u[j,0],u[j,1],t[j]-last)
            last=t[j]
    return x,prediction


def commission(nom,commands,measured):
    """Ablation with the short preflux record only. Fit the series R, phase drop, Rr and Lm using stationary preflux data."""
    from scipy.optimize import least_squares
    valid=np.isfinite(measured).all(axis=1)
    if len(commands)!=START or valid.sum()<.9*START:
        raise ValueError("insufficient commissioning data")
    def unpack(p):
        m=nom.copy()
        m[0]*=p[0]
        m[1]*=p[1]
        m[2:5]+=nom[4]*(p[2]-1)
        m[8]=p[3]
        return m
    def loss(p):
        _,pred=replay(unpack(p),commands)
        return (pred[valid,0]-measured[valid,0])/.01
    result=least_squares(loss,[1.,1.,1.,.8],bounds=([.65,.65,.7,0.],[1.6,1.6,1.3,2.5]),
                         ftol=1e-7,max_nfev=25)
    m=unpack(result.x)
    x,pred=replay(m,commands)
    rms=np.sqrt(np.mean((pred[valid]-measured[valid])**2,axis=0))
    if not result.success or not np.isfinite(rms).all() or max(rms)>.03:
        raise ValueError("preflux residual incompatible with stationary model")
    return m,x,rms


@njit(cache=True)
def update(x,P,m,cmd,y,noise2):
    """Advance one period. With 7x7 covariance, m[0] holds the mutable estimated Rsum."""
    n=P.shape[0]
    t,u=pwm(cmd[0],cmd[1])
    x=rk(x,m,0.,0.,TS)
    if np.isfinite(y[0]) and np.isfinite(y[1]):
        # Readings are simultaneous A,B. Transform their covariance to alpha,beta.
        R=np.array([[noise2,noise2/ROOT3],[noise2/ROOT3,5*noise2/3]])
        S=P[:2,:2].copy()+R
        det=S[0,0]*S[1,1]-S[0,1]**2
        if det<=0.:
            raise ValueError("nonpositive innovation covariance")
        K=P[:,:2].copy()@np.array([[S[1,1],-S[0,1]],[-S[0,1],S[0,0]]])/det
        correction=K@(y-x[:2])
        x=x+correction[:6]
        if n==7:
            m[0]+=correction[6]
            if not math.isfinite(m[0]) or m[0]<=0:
                raise ValueError("nonpositive estimated series resistance")
        I=np.eye(n)
        I[:,:2]-=K
        P=I@P@I.T+K@R@K.T
    F=transition(x,m,DT,n==7)
    P=F@P@F.T
    P[:6,:6]+=np.diag(np.array([.001,.001,1.e-8,1.e-8,.5,.0004]))*DT
    last=TS
    for j in range(7):
        if t[j]>last:
            x=rk(x,m,u[j,0],u[j,1],t[j]-last)
        last=t[j]
    return x,(P+P.T)*.5


@njit(cache=True)
def regulate(x,m,ref,integrals,bandwidth):
    ia,ib,pa,pb,w,load=x
    flux=math.hypot(pa,pb)
    if not math.isfinite(ref) or abs(ref)>8.0:
        raise ValueError('outside low-speed test profile')
    if flux<.08 or not np.all(np.isfinite(x)) or abs(w)>60:
        raise ValueError("invalid low-speed estimate")
    c,s=pa/flux,pb/flux
    d,q=c*ia+s*ib,c*ib-s*ia
    k=m[4]/m[3]
    leak=m[2]-m[4]*k
    speed_bw=bandwidth
    current_bw=900.
    err=ref-w
    mt=2*m[5]*speed_bw*err+integrals[0]+m[6]*ref
    idr=.35/m[4]
    iqr=mt/(1.5*m[7]*k*flux)
    scale=min(1.,LIMIT/math.hypot(idr,iqr))
    idr*=scale
    iqr*=scale
    if scale>=1 or err*mt<0:
        integrals[0]+=m[5]*speed_bw**2*err*DT
    sync=m[7]*w+(m[1]/m[3])*m[4]*iqr/flux
    ed,eq=idr-d,iqr-q
    # Compensate the steady emf at the requested slip, not positive feedback
    # of the measured q-current via the full resistive term.
    vd=m[0]*idr-sync*leak*iqr+leak*current_bw*ed+integrals[1]
    vq=m[0]*iqr+sync*(k*flux+leak*idr)+leak*current_bw*eq+integrals[2]
    ha,hb=shape(ia,ib)
    a=c*vd-s*vq+m[8]*ha-m[9]
    b=s*vd+c*vq+m[8]*hb-m[10]
    fac=min(1.,U_MAX/max(math.hypot(a,b),1e-12))
    integrals[1]+=DT*current_bw*(m[0]*ed+(fac-1.)*(c*a+s*b))
    integrals[2]+=DT*current_bw*(m[0]*eq+(fac-1.)*(c*b-s*a))
    return np.array([a*fac,b*fac]),idr,iqr

