from control.current_only_induction_ekf import ObserverMotor
from tools import study_torque_capped_adaptation as sweep


def test_scoped_factory_changes_only_common_torque_envelope(monkeypatch):
    original = sweep.benchmark.CurrentOnlySpeedFOC
    def fake(**job):
        from control.current_only_speed_foc import SpeedFocConfig
        controller = sweep.benchmark.CurrentOnlySpeedFOC(job["nominal"], SpeedFocConfig())
        assert controller.config.torque_limit == .6
        assert controller.config.current_limit == 2.8
        return dict(method=job["method"]), []
    monkeypatch.setattr(sweep.benchmark, "run_trial", fake)
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    row, _ = sweep.configured_trial(dict(nominal=motor, method="joint_estimator", torque_limit=.6))
    assert row["method"] == "joint_estimator_t060"
    assert sweep.benchmark.CurrentOnlySpeedFOC is original
