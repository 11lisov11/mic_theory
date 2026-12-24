import json
from pathlib import Path
import math

import numpy as np
import pytest

from control.current_basis import sine_references, pooled_rms, report_current
from control.current_only_speed_foc import CurrentOnlySpeedFOC, SpeedFocConfig, ObserverMotor
from control.real_edge_adc import PHASE, CLARKE
from tools.current_basis_audit import derive
from tools.study_real_adc_faults import DEFAULT_BUNDLE
from tools.analyze_real_adc_faults import analyze, report

ROOT = Path(__file__).resolve().parents[1]


def test_balanced_delta_catalogue_and_clarke():
    ref = sine_references(1.24)
    assert ref['delta_winding_rms_a'] == pytest.approx(1.24/math.sqrt(3))
    assert ref['delta_winding_sine_peak_a'] == pytest.approx(1.01245576035)
    t = np.arange(2048)*2*np.pi/2048
    ab = ref['line_sine_peak_a']*np.array([np.cos(t),np.sin(t)])
    abc = PHASE @ ab
    np.testing.assert_allclose(CLARKE @ abc, ab, atol=1e-13)
    np.testing.assert_allclose(np.sqrt(np.mean(abc**2, axis=1)), 1.24)
    np.testing.assert_allclose(np.linalg.norm(ab,axis=0),ref['line_sine_peak_a'])
    assert ref['line_sine_peak_a'] == pytest.approx(1.75362481734)


def test_pulse_and_zero_sequence_do_not_use_peak_over_root_two():
    ab = np.zeros((2,1000))
    ab[0, :10] = 2.
    abc = PHASE @ ab
    m = report_current(2., 1.5*7*np.mean(np.sum(ab**2,axis=0)),7.,1.,complete=True)
    assert m['line_rms_pooled_a'] == pytest.approx(np.sqrt(np.mean(abc**2)))
    assert m['line_rms_pooled_a'] != pytest.approx(2/math.sqrt(2))
    assert m['legacy_october_peak_above_marker'] and m['hardware_overcurrent'] is None
    abc += .25
    energy = 7*np.mean(np.sum(abc**2, axis=0))
    assert pooled_rms(energy,7.,1.) == pytest.approx(np.sqrt(np.mean(abc**2)))
    assert report_current(2.,0.,7.,0.,complete=False)['line_rms_pooled_a'] is None


@pytest.mark.parametrize("p", [(-1.,1.,1.),(1.,0.,1.),(1.,1.,0.),(1.,float('nan'),1.)])
def test_invalid_inputs(p):
    with pytest.raises(ValueError):
        pooled_rms(*p)


@pytest.mark.parametrize("speed", [-8.,0.,8.])
def test_small_lm_command_budget(speed):
    motor = ObserverMotor(7.,26.,.29,.29,.239556,.00015,.000435,1)
    foc = CurrentOnlySpeedFOC(motor,SpeedFocConfig(current_limit=1.25))
    for time in (0., .05, .3):
        foc.command(np.array([0.,0.,.2,0.,0.,0.]),speed_reference=speed,vdc=325.,time_s=time,dt=.0001)
        assert math.hypot(*foc.last_reference) <= 1.25+1.e-12
    assert foc.last_scale < 1.
    assert foc.speed_integral == 0.


def test_archive_and_revised_report():
    source=ROOT/'experiments/real_adc_faults/pilot_20261014/rows.jsonl'
    rows=[json.loads(s) for s in source.read_text().splitlines()]
    bundle=json.loads(DEFAULT_BUNDLE.read_text())
    out=derive(rows,bundle)
    assert len(out)==192
    assert sum(x['legacy_october_peak_above_marker'] for x in out)==59
    assert max(x['line_rms_pooled_a'] for x in out)==pytest.approx(.785207530536)
    assert max(x['peak_alpha_beta_a'] for x in out)==pytest.approx(2.42503493842)
    with pytest.raises(ValueError):
        derive(rows[:-1],bundle)
    with pytest.raises(ValueError):
        derive(rows[:-1]+[rows[0]],bundle)
    data={'rows':rows}
    metrics=analyze(data)
    assert all(r['command_budget_ok'] is None for r in metrics['paired'])
    assert 'Архивная отметка' in report(data, metrics)
    for row in rows:
        row.pop('criterion_violated')
        row['dq_command_excess_steps']=0
        row['line_rms_pooled_a']=.5
    metrics=analyze(data)
    assert all(r['command_budget_ok'] for r in metrics['paired'])
    assert '0.500' in report(data,metrics)
