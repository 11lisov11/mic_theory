"""Numerical, wiring and decision checks for the host-only speed trial."""
import math
import numpy as np
import pytest
from control import low_speed_drive as d
from control import real_edge_adc as adc
from control import speed_calibration as cal
from control.current_only_speed_foc import CurrentOnlySpeedFOC,SpeedFocConfig
from tools.mic_speed_trial import array,old,plant_period,segment
from tools.mic_speed_suite import metrics
from models.switched_induction_pilot import SwitchedInduction
import json


def motor():
    return old.nominal_motor(json.loads(old.DEFAULT_BUNDLE.read_text()))


@pytest.mark.parametrize("angle",np.arange(0,360,15))
def test_edges_aperture_and_voltage(angle):
    a=np.deg2rad(angle)
    u=25*np.array([np.cos(a),np.sin(a)])
    t,v=d.pwm(*u)
    duty=adc.duties(u,d.BUS)
    assert np.allclose(np.diff(np.r_[0,t])@v/d.DT,u,atol=1e-11)
    options=adc.adc_options(duty,0.,np.full(3,-21.2e-6),adaptive=True)
    assert any(o["pair"]==(0,1) and abs(o["time"]-d.TS)<1.e-12 for o in options)
    for l,r,w in zip(np.r_[0,t[:-1]],t,v):
        if r-l>1e-14:
            actual=adc.CLARKE@adc.gate(duty,.5*(l+r),d.DT)*d.BUS
            assert np.allclose(actual,w,atol=1e-11)


def test_independent_rhs_jacobian_and_power():
    obj=motor()
    m=array(obj)
    m[8]=1.53
    plant=SwitchedInduction(obj,phase_drop=m[8])
    rng=np.random.default_rng(309140)
    for _ in range(40):
        x=rng.normal(size=6)*[.7,.3,.25,.18,3.,.03]
        v=rng.uniform(-8.,8.,2)
        f=d.rhs(x,m,*v)
        ref=plant.derivative(np.r_[x,0.,0.],v,x[5],False,2e-6)
        np.testing.assert_allclose(f,ref[:6],rtol=1e-11,atol=1e-10)
        # Constant mechanical load state, no speed input from plant.
        step=1.e-6
        J=np.column_stack([(d.rhs(x+step*z,m,*v)-d.rhs(x-step*z,m,*v))/(2*step) for z in np.eye(6)])
        h=1e-9
        A=(d.transition(x,m,h)-d.transition(x,m,-h))/(2*h)
        np.testing.assert_allclose(A,J,rtol=4e-6,atol=2e-5)
        # Wmag=3/4*(leak*|i|²+|psi_r|²/Lr), plus kinetic energy.
        i=x[:2]
        psi=x[2:4]
        ir=(psi-m[4]*i)/m[3]
        input_power=1.5*np.dot(i,v-m[8]*np.array(d.shape(*i)))
        loss=1.5*(m[0]*i@i + m[1]*ir@ir)+m[6]*x[4]**2
        store=1.5*(obj.leakage*i@f[:2]+psi@f[2:4]/m[3])+m[5]*x[4]*f[4]
        assert abs(input_power-loss-x[4]*x[5]-store)<2.e-11


def test_replay_without_any_truth_and_loaded_object():
    # The filter gets only a voltage and two sampled-current components.
    m=array(motor())
    m[8]=1.4
    x=np.array([.7,0.,.32,0.,2.,.01])
    P=np.eye(6)*.001
    for k in range(300):
        cmd=np.array([6.,1.])
        y=np.array([.69,-.03]) if k%20 else np.full(2,np.nan)
        x,P=d.update(x,P,m,cmd,y,.0001)
        assert np.linalg.eigvalsh(P).min()>0.
    assert np.isfinite(x).all()


def test_projection_is_radial_when_active():
    obj=motor()
    ctl=CurrentOnlySpeedFOC(obj,SpeedFocConfig(flux_reference=.6,current_limit=.8,preflux_s=.2))
    x=np.array([.6,0.,.25,0.,-15.,0.])
    ctl.command(x,speed_reference=3.,vdc=325.,time_s=.3,dt=d.DT)
    rawd=.6/obj.lm
    rawq=2*obj.inertia*20*18/(1.5*obj.pole_pairs*obj.lm/obj.lr*.25)
    np.testing.assert_allclose(ctl.last_reference,np.array([rawd,rawq])*.8/math.hypot(rawd,rawq))
    assert ctl.last_reference[1]>0


def test_invalid_profiles_and_fail_closed():
    with pytest.raises(ValueError):
        d.regulate(np.zeros(6),array(motor()),3.,np.zeros(3),100.)
    with pytest.raises(ValueError):
        cal.identify(array(motor()),np.ones((2000,2)))
    with pytest.raises(ValueError):
        d.pwm(100.,0.)
    with pytest.raises(ValueError,match='feedback lost'):
        m=array(motor())
        segment(np.zeros(8),m[:8].copy(),np.zeros(4),m,np.zeros(6),
                np.zeros((25,23)),np.zeros((25,2)),np.zeros(25),np.ones(25,dtype=bool),
                np.zeros(26),np.zeros(25),0,25,False,1.,100.)


def test_metrics_uses_the_rotor_not_the_estimate():
    a=np.zeros((12000,23))
    a[:,18]=a[:,13]=3.
    a[:,8]=-1.
    a[:,21]=.01
    assert metrics(a)['opposite']==6000
    assert metrics(a)['result']=='fail'
    a[:,8]=3.
    assert metrics(a)['result']=='pass'
    a[:,21]=0.
    assert metrics(a)['result']=='fail'



def test_series_jacobian_and_observer_state():
    m=array(motor())
    m[8]=1.45
    x=np.array([.69,.02,.32,.01,2.,.01])
    h=1e-9
    J=(d.transition(x,m,h,True)-d.transition(x,m,-h,True))/(2*h)
    dm=np.zeros_like(m)
    dm[0]=1e-6
    ref=(d.rhs(x,m+dm,6.,1.)-d.rhs(x,m-dm,6.,1.))/(2e-6)
    np.testing.assert_allclose(J[:6,6],ref,rtol=1e-6,atol=1e-6)
    np.testing.assert_allclose(J[6],0.)
    R0=m[0]
    P=np.diag([.0001,.0001,1.e-6,1.e-6,.04,.0001,.08**2])
    for k in range(80):
        x,P=d.update(x,P,m,np.array([6.,1.]),np.array([.68,.01]),.0001)
        assert np.linalg.eigvalsh(P).min()>0.
    assert 0<m[0]!=R0


def test_frozen_and_estimated_resistance_are_separate():
    from tools.mic_speed_trial import trial
    for kw in [dict(delta_rs=-100.),dict(sigma_rs=-.01)]:
        with pytest.raises(ValueError):
            trial(reps=0,**kw)
