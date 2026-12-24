"""Isolated new exploratory closed-loop ADC and saturation/flux pilots."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace, asdict
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from control.current_basis import OCTOBER_ALPHA_BETA_MARKER_A
import numpy as np

from control.antiuchebnik_pilot import (PHASE,TIMES,PERIOD,GUARD,SCALES,select_adc_voltage,
    reference_current,final_voltage_antiwindup,EnergyCurrentEKF,FluxSchedule,steady_id_for_flux)
from control.current_only_speed_foc import CurrentOnlySpeedFOC,SpeedFocConfig
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF
from control.predictive_current_voltage_projection import project_voltage,current_voltage_map
from models.energy_saturated_induction import EnergyMotor,dynamics,energy_and_currents
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE,nominal_motor,load_plant_module,speed_reference
from tools.study_current_observer_stress import prepare
from tools.study_voltage_bias_full_loop import converter_drop

SEEDS=tuple(range(130200,130206))
ADC_ARMS=('adaptive_foc','voltage_only','timing_only','joint')
ADC_CASES=('nominal','voltage_limited','drift_limited')
FLUX_ARMS=('constant_flux','fixed_slow','fixed_fast','adaptive_slew')
FLUX_CASES=('linear','saturated','saturation_mismatch')
DT=1e-4


def rk4(x,u,motor,dt,load):
    x=x.copy(); x[5]=load
    k1=dynamics(x,u,motor); k2=dynamics(x+.5*dt*k1,u,motor)
    k3=dynamics(x+.5*dt*k2,u,motor); k4=dynamics(x+dt*k3,u,motor)
    return x+dt*(k1+2*k2+2*k3+k4)/6


def run_adc(nominal,seed,case,arm,*,duration=2.5,dt=DT):
    started=time.perf_counter(); steps=round(duration/dt)
    actual,start,load,_,_,_,_=prepare(seed,'parameter_drift' if case=='drift_limited' else 'nominal',steps,nominal)
    vdc=325. if case=='nominal' else 110.
    module=load_plant_module()
    params=module.CurrentFluxMotorParams(actual.rs,actual.rr,actual.ls,actual.lr,actual.lm,actual.inertia,actual.friction,actual.pole_pairs,current_limit_a=20.)
    plant=module.CurrentFluxInductionMotorRk4(params)
    observer=LeakageAdaptiveInductionEKF(nominal,np.eye(2)*.0001)
    controller=CurrentOnlySpeedFOC(nominal,SpeedFocConfig(speed_bandwidth=80.,load_feedforward=True,torque_limit=.6,current_limit=1.25))
    z=np.random.default_rng(seed+910000).normal(size=(steps,len(TIMES),3))
    rho=math.exp(-2.5e-6/12e-6)
    for j in range(1,len(TIMES)):
        z[:,j]=rho*z[:,j-1]+math.sqrt(1-rho*rho)*z[:,j]
    tracking=[]; torque_values=[]; trace=[]
    complete=breaches=missing=limited=0; peak=copper=measurement_squared=0.; failure=None
    try:
        for k in range(steps):
            t=k*dt; old_integral=controller.speed_integral
            controller.motor=observer.controller_motor()
            state=observer.x[:6].copy(); ref=speed_reference(t,'startup_load')
            requested=np.array(controller.command(state,speed_reference=ref,vdc=vdc,time_s=t,dt=dt))
            projected=project_voltage(requested,state,controller.motor,dt=dt,vdc=vdc,predicted_current_limit=1.25)
            if not projected.feasible:
                raise ValueError('common voltage/current projection infeasible')
            offset,gain=current_voltage_map(state,controller.motor,dt)
            target=reference_current(controller,state,ref,t,old_integral)
            command,option=select_adc_voltage(projected.command,target,offset,gain,observer.p[:2,:2],vdc,arm)
            limited+=int(np.linalg.norm(command-requested)>1e-7)
            final_voltage_antiwindup(controller,state,command,requested,dt,old_integral)
            if case=='drift_limited':
                plant.params=replace(params,rs_ohm=actual.rs*(1+.3*min(1.,max(0.,(t-.8)/1.2))))
            for segment in ([option['time'],dt-option['time']] if option else [dt]):
                true_current=np.array([plant.state.i_s_alpha_a,plant.state.i_s_beta_a])
                physical_voltage=command-converter_drop(true_current)
                reconstructed_voltage=command-converter_drop(observer.x[:2])
                output=plant.step(*physical_voltage,load if t>=start else 0.,segment)
                observer.predict(tuple(reconstructed_voltage),segment)
                peak=max(peak,output.current_abs_a)
                copper+=1.5*plant.params.rs_ohm*output.current_abs_a**2*segment
                if option and segment==option['time']:
                    true=np.array([output.state.i_s_alpha_a,output.state.i_s_beta_a])
                    pair=option['pair']
                    y=PHASE[list(pair)]@true+option['sigma']*z[k,option['time_index'],list(pair)]
                    measured=option['inverse']@(.002*np.round(y/.002))
                    observer.r=option['covariance']+(.002**2/12)*(option['inverse']@option['inverse'].T)
                    observer.correct(tuple(measured))
                    measurement_squared+=float(np.sum((measured-true)**2))
            missing+=int(option is None); complete+=1; breaches+=int(output.current_abs_a>OCTOBER_ALPHA_BETA_MARKER_A)
            if t>=.8: tracking.append(abs(output.state.omega_m_rad_s-speed_reference(t+dt,'startup_load')))
            if t>=1.7: torque_values.append(output.torque_nm)
            if k%100==0: trace.append(dict(time_s=t+dt,speed_true=output.state.omega_m_rad_s,speed_estimated=float(observer.x[4]),speed_reference=speed_reference(t+dt,'startup_load'),current_a=output.current_abs_a,adc_time_us=None if option is None else option['time']*1e6))
    except (ValueError,FloatingPointError,OverflowError,np.linalg.LinAlgError) as e:
        failure=str(e)
    row=dict(study='adc',seed=seed,scenario=case,mode=arm,duration_s=duration,completed_steps=complete,failure=failure,
        tracking_mae_rad_s=float(np.mean(tracking)) if tracking else None,peak_current_a=peak,copper_energy_j=copper,
        criterion_breach_steps=breaches,criterion_violated=peak>OCTOBER_ALPHA_BETA_MARKER_A,steady_torque_std_nm=float(np.std(torque_values)) if torque_values else None,
        missed_adc_fraction=missing/max(1,complete),measured_current_rmse_a=math.sqrt(measurement_squared/max(1,complete-missing)),voltage_limited_steps=limited,
        runtime_s=time.perf_counter()-started,dc_bus_v=vdc)
    return row,trace


def run_flux(nominal,seed,case,arm,*,duration=3.,dt=DT,plant_substeps=2):
    started=time.perf_counter(); steps=round(duration/dt)
    actual,_,_,noise,_,_,_=prepare(seed,'nominal',steps,nominal)
    k_actual,k_assumed={'linear':(0.,0.),'saturated':(.2,.2),'saturation_mismatch':(.35,.15)}[case]
    physical=EnergyMotor(actual,k_actual); assumed=EnergyMotor(nominal,k_assumed)
    observer=EnergyCurrentEKF(assumed,np.array([[.0001,.00012],[.00012,.0009]]))
    controller=CurrentOnlySpeedFOC(nominal,SpeedFocConfig(speed_bandwidth=80.,load_feedforward=True,torque_limit=.6,current_limit=1.25))
    scheduler=FluxSchedule(arm); x=np.zeros(6)
    rng=np.random.default_rng(seed+920000); load_scale=rng.uniform(.9,1.1)
    tracking=[]; torque_values=[]; trace=[]
    peak=copper=rotor_copper=0.; complete=breaches=0; failure=None
    try:
        for k in range(steps):
            t=k*dt; estimate=observer.foc_estimate()
            ref=speed_reference(t,'startup_load')
            flux=scheduler.update(estimate,observer.p,nominal,ref,controller.speed_integral,dt) if t>=.25 else .35
            controller.config=replace(controller.config,flux_reference=flux)
            id_steady=steady_id_for_flux(flux,assumed)
            lm=flux/id_steady
            controller.motor=replace(nominal,lm=lm,ls=lm+nominal.ls-nominal.lm,lr=lm+nominal.lr-nominal.lm)
            command=np.array(controller.command(estimate,speed_reference=ref,vdc=325.,time_s=t,dt=dt))
            load=load_scale*(.04 if t<1.2 else (.32 if t<2. else .06)) if t>=.8 else 0.
            # Physical object has two half steps; EKF differentiates one full RK4 step.
            for _ in range(plant_substeps): x=rk4(x,command,physical,dt/plant_substeps,load)
            observer.predict(command,dt)
            _,current=energy_and_currents(x[:4],physical)
            observer.correct(tuple(.002*np.round((current[:2]+noise[k])/.002)))
            norm=float(np.linalg.norm(current[:2])); peak=max(peak,norm); breaches+=int(norm>OCTOBER_ALPHA_BETA_MARKER_A)
            copper+=1.5*actual.rs*norm*norm*dt; rotor_copper+=1.5*actual.rr*float(current[2:]@current[2:])*dt
            torque=1.5*actual.pole_pairs*(x[0]*current[1]-x[1]*current[0])
            complete+=1
            if t>=.8: tracking.append(abs(x[4]-speed_reference(t+dt,'startup_load')))
            if t>=2.4: torque_values.append(torque)
            if k%100==0: trace.append(dict(time_s=t+dt,speed_true=float(x[4]),speed_estimated=float(observer.x[4]),speed_reference=speed_reference(t+dt,'startup_load'),current_a=norm,flux_reference_wb=flux,rotor_flux_true_wb=float(np.linalg.norm(x[2:4]))))
            if norm>20. or not np.all(np.isfinite(x)):
                raise FloatingPointError('physical integration outside 20 A diagnostic envelope')
    except (ValueError,FloatingPointError,OverflowError,np.linalg.LinAlgError) as e:
        failure=str(e)
    row=dict(study='flux',seed=seed,scenario=case,mode=arm,duration_s=duration,completed_steps=complete,failure=failure,
        tracking_mae_rad_s=float(np.mean(tracking)) if tracking else None,peak_current_a=peak,copper_energy_j=copper,
        rotor_copper_energy_j=rotor_copper,total_copper_energy_j=copper+rotor_copper,criterion_breach_steps=breaches,
        criterion_violated=peak>OCTOBER_ALPHA_BETA_MARKER_A,steady_torque_std_nm=float(np.std(torque_values)) if torque_values else None,runtime_s=time.perf_counter()-started,
        actual_saturation=k_actual,assumed_saturation=k_assumed)
    return row,trace


def execute(job):
    return (run_adc if job.pop('study')=='adc' else run_flux)(**job)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study',choices=['adc','flux'],required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--jobs',type=int,default=8)
    args=parser.parse_args()
    if args.out.exists(): parser.error('fresh output directory required')
    prerequisite=ROOT/'experiments/antiuchebnik/prerequisites_20261013.json'
    if not prerequisite.exists() or not json.loads(prerequisite.read_text())['passed']:
        parser.error('successful saved physics/numerical prerequisite required')
    nominal=nominal_motor(json.loads(DEFAULT_BUNDLE.read_text()))
    cases,arms=(ADC_CASES,ADC_ARMS) if args.study=='adc' else (FLUX_CASES,FLUX_ARMS)
    paths=[ROOT/p for p in ('tools/study_antiuchebnik_adc_flux.py','control/antiuchebnik_pilot.py',
        'control/current_only_induction_ekf.py','control/current_only_speed_foc.py','control/leakage_adaptive_induction_ekf.py',
        'control/parameter_adaptive_induction_ekf.py','control/predictive_current_voltage_projection.py',
        'models/energy_saturated_induction.py','tools/study_current_observer_stress.py','tools/study_current_only_speed_loop.py',
        'tools/study_voltage_bias_full_loop.py',
        'docs/antiuchebnik_simulation_protocol_20261013.md','docs/antiuchebnik_adc_flux_protocol_20261013.md',
        'tests/test_antiuchebnik_pilot.py','tools/antiuchebnik_prerequisites.py')]
    paths+=[DEFAULT_BUNDLE,load_plant_module().__file__,prerequisite]
    digest=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    hashes={str(p):digest(p) for p in paths}
    args.out.mkdir(parents=True)
    manifest=dict(study=args.study,seeds=SEEDS,cases=cases,arms=arms,source_sha256=hashes,dt_s=DT,
        duration_s=2.5 if args.study=='adc' else 3.,exploratory=True,holdout_opened=False,hardware_operated=False,
        nominal_prior=asdict(nominal),expected_trials=72,pwm_period_s=PERIOD,adc_times_s=TIMES.tolist(),adc_guard_s=GUARD,
        voltage_scales=SCALES,adc_joint_uncertainty_weight=1.,voltage_copper_core_model=False)
    (args.out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    rows=[]; traces=[]; started=time.perf_counter()
    jobs=[dict(study=args.study,nominal=nominal,seed=s,case=c,arm=a) for s in SEEDS for c in cases for a in arms]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        futures=[pool.submit(execute,j) for j in jobs]
        for future in as_completed(futures):
            row,trace=future.result(); rows.append(row)
            traces.append(dict(seed=row['seed'],scenario=row['scenario'],mode=row['mode'],trace=trace))
            with (args.out/'rows.jsonl').open('a',encoding='utf-8') as stream: stream.write(json.dumps(row,allow_nan=False)+'\n')
            if len(rows)%6==0: print(f'{args.study}: {len(rows)}/{len(jobs)}; failures={sum(r["failure"] is not None for r in rows)}',flush=True)
    assert all(digest(p)==h for p,h in hashes.items()),'frozen source changed'
    result=dict(manifest,rows=rows,traces=traces,runtime_s=time.perf_counter()-started)
    (args.out/'results.json').write_text(json.dumps(result,allow_nan=False),encoding='utf-8')
    print(f'Finished {args.study} {len(rows)} trials in {result["runtime_s"]:.1f}s',flush=True)


if __name__=='__main__': main()
