import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.current_only_speed_foc import SpeedFocConfig
from tools import study_current_budget_flux as study


def test_every_cell_receives_same_reference_limit_and_actual_overshoot_is_reported(monkeypatch):
    original = study.frozen.TwoTimescaleCommissioningFOC
    captured = []
    def fake_constructor(motor, config, **kwargs):
        captured.append(config)
        return object()
    monkeypatch.setattr(study.frozen, "TwoTimescaleCommissioningFOC", fake_constructor)
    def fake(job):
        study.frozen.TwoTimescaleCommissioningFOC(job["nominal"], SpeedFocConfig())
        return dict(peak_current_a=1.36), []
    monkeypatch.setattr(study.frozen, "execute", fake)
    m = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    for f in (0, 40):
        row, _ = study.execute(dict(nominal=m, frequency=f))
        assert row["actual_current_envelope_violated"]
    assert all(c.current_limit == 1.25 and c.torque_limit == 1.1 for c in captured)
    assert study.frozen.TwoTimescaleCommissioningFOC is fake_constructor
    with pytest.raises(ValueError):
        study.execute(dict(frequency=160))
