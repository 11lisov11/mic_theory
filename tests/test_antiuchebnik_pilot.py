from dataclasses import replace
import numpy as np

from control.antiuchebnik_pilot import PHASE,adc_options,GUARD,PERIOD,EnergyCurrentEKF,steady_id_for_flux
from control.current_only_induction_ekf import ObserverMotor, rk4_transition
from models.energy_saturated_induction import EnergyMotor, energy_and_currents, magnetic_quantities, dynamics
from tools.study_antiuchebnik_adc_flux import rk4

MOTOR=ObserverMotor(8.,20.,.485,.484,.482,.00008,.00012,1)


def test_phase_reconstruction_and_windows():
    true=np.array([.7,-.2])
    options=adc_options([40.,15.],110.,timing=True)
    assert options
    for option in options:
        np.testing.assert_allclose(option['inverse']@(PHASE[list(option['pair'])]@true),true,atol=1e-14)
        assert np.linalg.eigvalsh(option['covariance']).min()>0
        phases=PHASE@np.array([40.,15.])
        d=.5+(phases-.5*(phases.max()+phases.min()))/110.
        edges=(1-d)*PERIOD/2
        assert option['time']>=GUARD
        assert min(edges[list(option['pair'])]-option['time'])>=GUARD


def test_constitutive_inverse_and_power_balance():
    for saturation in (0.,.2,.35):
        motor=EnergyMotor(MOTOR,saturation)
        for flux in (.08,.2,.35):
            i=steady_id_for_flux(flux,motor)
            # ir=0 implies psi_s=psi_r+Lls*i at equilibrium.
            ps=flux+(MOTOR.ls-MOTOR.lm)*i
            _,current=energy_and_currents(np.array([ps,0.,flux,0.]),motor)
            np.testing.assert_allclose(current,[i,0.,0.,0.],rtol=1e-10,atol=1e-10)
        x=np.array([.2,.1,.19,.09,40.,.2]); u=np.array([35.,25.])
        _,currents,_,_=magnetic_quantities(x[:4],motor)
        dx=dynamics(x,u,motor)
        energy_rate=1.5*currents@dx[:4]+MOTOR.inertia*x[4]*dx[4]
        expected=1.5*u@currents[:2]-1.5*MOTOR.rs*(currents[:2]@currents[:2])-1.5*MOTOR.rr*(currents[2:]@currents[2:])-MOTOR.friction*x[4]**2-x[5]*x[4]
        np.testing.assert_allclose(energy_rate,expected,rtol=1e-12,atol=1e-10)


def test_energy_observer_linear_limit_matches_existing_current_plant():
    motor=EnergyMotor(MOTOR,0.)
    x=np.array([.2,-.1,.15,.04,30.,.2])
    flux=np.r_[MOTOR.leakage*x[:2]+(MOTOR.lm/MOTOR.lr)*x[2:4],x[2:4],x[4:]]
    dt=1e-5; voltage=np.array([20.,10.])
    physical=rk4(flux,voltage,motor,dt,x[5])
    estimate,_=rk4_transition(x,voltage,dt,MOTOR)
    physical_current=energy_and_currents(physical[:4],motor)[1][:2]
    np.testing.assert_allclose(np.r_[physical_current,physical[2:]],estimate,rtol=1e-9,atol=1e-10)
    observer=EnergyCurrentEKF(EnergyMotor(MOTOR,.2),np.eye(2)*.0001)
    for _ in range(30):
        observer.predict((2.,1.),1e-4); observer.correct((.03,-.02))
    assert np.linalg.eigvalsh(observer.p).min()>-1e-10
