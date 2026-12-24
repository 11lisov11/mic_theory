"""Periodic standstill identification from PWM commands and current only."""
import numpy as np
import math
from numba import njit
from scipy.optimize import least_squares
from control.low_speed_drive import DT,TS,BUS

PERIOD=2000
DISCARD=8


@njit(cache=True)
def level(j):
    a=j%1000
    v=11. if a<650 else (4. if a<850 else -3.)
    return v if j<1000 else -v


@njit(cache=True)
def slope(i,flux,u,m):
    k=m[4]/m[3]
    df=m[1]/m[3]*(m[4]*i-flux)
    drop=m[8]*(2/3)*(math.tanh(i/.05)+math.tanh(i/.1))
    return (u-m[0]*i-drop-k*df)/(m[2]-k*m[4]),df


@njit(cache=True)
def step(i,f,v,m,h):
    a,b=slope(i,f,v,m)
    c,d=slope(i+a*h/2,f+b*h/2,v,m)
    g,j=slope(i+c*h/2,f+d*h/2,v,m)
    s,t=slope(i+g*h,f+j*h,v,m)
    return i+h*(a+2*c+2*g+s)/6,f+h*(b+2*d+2*j+t)/6


@njit(cache=True)
def predict(m):
    out=np.empty(PERIOD)
    i,f=0.,0.
    for loop in range(DISCARD+1):
        for j in range(PERIOD):
            v=level(j)
            width=abs(v)*.75*DT/BUS
            quiet=.25*DT-.5*width
            pulse=math.copysign(2*BUS/3,v)
            i,f=step(i,f,0.,m,TS)
            out[j]=i
            i,f=step(i,f,0.,m,quiet-TS)
            i,f=step(i,f,pulse,m,width)
            i,f=step(i,f,0.,m,quiet)
            i,f=step(i,f,0.,m,quiet)
            i,f=step(i,f,pulse,m,width)
            i,f=step(i,f,0.,m,quiet)
    return out


def identify(nom,avg):
    if avg.shape!=(PERIOD,2) or not np.isfinite(avg).all() or np.mean(avg[:,1]**2)>.01**2:
        raise ValueError("asymmetric stationary response")
    def unpack(p):
        m=nom.copy()
        m[0]*=p[0]
        m[1]*=p[1]
        m[2:5]+=nom[4]*(p[2]-1)
        m[8]=p[3]
        return m
    def residual(p):
        return predict(unpack(p))-avg[:,0]
    fit=least_squares(residual,[1.,1.,1.,.9],bounds=([.65,.65,.7,0.],[1.6,1.6,1.3,2.5]),ftol=1e-8)
    if not fit.success or np.mean(fit.fun**2)>.005**2:
        raise ValueError("calibration not reliable")
    return unpack(fit.x)

