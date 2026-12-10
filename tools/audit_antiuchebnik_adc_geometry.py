"""Read-only counterexample and steady PWM grid; no new motor seed or firmware."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from control.antiuchebnik_pilot import PHASE,GUARD,PERIOD,adc_options


def edges(voltage,vdc):
    p=PHASE@np.asarray(voltage)
    duty=.5+(p-.5*(p.max()+p.min()))/vdc
    return (1-duty)*PERIOD/2


def availability(e,t,old=False):
    # Periodic steady pattern: preceding low-side turn-on was at -e.
    # At t=0 the counter wraps; none of these gate states changes there.
    if old:
        valid=(t>=GUARD)&(e-t>=GUARD)
    else:
        valid=(t+e>=GUARD)&(e-t>=GUARD)
    return bool(np.count_nonzero(valid)>=2)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists():parser.error('fresh directory required')
    vdc=325.; t=10e-6
    e=edges([0.,0.],vdc)
    assert np.allclose(e,25e-6)
    assert availability(e,0.) and not availability(e,0.,old=True)
    previous_gate=(np.array([-1e-12])+e>0)&(np.array([-1e-12])<e)
    next_gate=(np.array([1e-12])+e>0)&(np.array([1e-12])<e)
    assert np.array_equal(previous_gate,next_gate) and np.all(next_gate)
    old=adc_options([0.,0.],vdc,timing=False)[0]
    age=t+e[:2]
    corrected_sigma=np.sqrt(.01**2+(.04*np.exp(-(age-8e-6)/5e-6))**2)
    example=dict(voltage_v=[0.,0.],previous_switch_us=(-e*1e6).tolist(),next_switch_us=(e*1e6).tolist(),
        boundary_is_gate_transition=False,sampling_at_zero_feasible=True,
        old_fixed_time_us=t*1e6,old_sigma_a=old['sigma'].tolist(),age_since_actual_switch_us=(age*1e6).tolist(),
        assumed_sigma_from_past_actual_switch_a=corrected_sigma.tolist(),
        sigma_correction_is_a_model_assumption_not_hardware_measurement=True)
    rows=[]
    for modulation in np.linspace(0.,.95,20):
        old_count=zero_count=both=0
        for angle in np.linspace(0.,2*np.pi,360,endpoint=False):
            u=modulation*vdc/np.sqrt(3)*np.array([np.cos(angle),np.sin(angle)])
            e=edges(u,vdc)
            old_valid=availability(e,t,old=True); zero_valid=availability(e,0.)
            old_count+=old_valid; zero_count+=zero_valid; both+=old_valid and zero_valid
            if int(round(angle*180/np.pi))%30==0:
                assert old_valid==bool(adc_options(u,vdc,timing=False))
        rows.append(dict(modulation=float(modulation),angle_count=360,
            old_fixed10_available_fraction=old_count/360,
            true_edge_boundary0_available_fraction=zero_count/360,
            boundary_recovers_old_missing_angles=zero_count-both))
    original=Path('control/antiuchebnik_pilot.py')
    report=dict(passed=True,audit_kind='deterministic steady ideal PWM geometry',
        tested_operating_points=7200,motor_trials=0,new_seed_opened=False,
        original_source_sha256=hashlib.sha256(original.read_bytes()).hexdigest(),
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        example=example,grid=rows,old_source_modified=False,hardware_operated=False,
        verdict='original ADC pilot has a fictitious period-boundary switch in its blanking/noise geometry; 35.74% is not a dissertation control-gain claim',
        limits='steady repeated duties only; dynamic duty history, actual gate ripple, cross-phase transients and ADC aperture remain to be modeled')
    args.out.mkdir(parents=True)
    (args.out/'audit.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    with (args.out/'grid.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(points=7200,example=example,high_modulation=rows[-1]),ensure_ascii=False))


if __name__=='__main__':main()
