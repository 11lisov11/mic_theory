from control.current_only_induction_ekf import ObserverMotor
from tools import study_predictive_current_commissioning as study


def test_projection_trial_restores_scoped_hooks_and_reports_dense_residuals():
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    module = study.frozen.benchmark.load_plant_module()
    step = module.CurrentFluxInductionMotorRk4.step
    constructor = study.frozen.TwoTimescaleCommissioningFOC
    for enabled in (False, True):
        row, trace = study.execute(dict(nominal=motor, seed=107200, case="nominal",
            duration=.02, profile="none", frequency=0, projection=enabled))
        assert row["completed_steps"] == 200 and row["failure"] is None
        assert row["prediction_residual_steps"] == 200
        assert row["prediction_residual_rms_a"] >= 0
        assert row["prediction_limit_a"] == row["current_reference_limit_a"] == 1.25
        assert row["projection_enabled"] is enabled and len(trace) == 4
    assert module.CurrentFluxInductionMotorRk4.step is step
    assert study.frozen.TwoTimescaleCommissioningFOC is constructor
