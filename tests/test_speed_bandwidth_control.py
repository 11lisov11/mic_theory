from tools import study_speed_bandwidth_control as study


def test_bandwidth_arm_changes_only_declared_controller_configuration(monkeypatch):
    seen = {}
    def trial(**kwargs):
        seen.update(kwargs)
        return {"method": kwargs["method"]}, []
    monkeypatch.setattr(study, "run_trial", trial)
    motor = object()
    row, trace = study.execute((motor, "fixed_load_q_001", 80., 76200, "low_speed", False))
    assert seen["nominal"] is motor
    assert seen["config"].load_feedforward is True
    assert seen["config"].speed_bandwidth == 80.
    assert seen["duration_s"] == 2.5 and seen["parameter_span"] == .05
    assert row["variant"] == "fixed_load_q_001_bw80"
    assert trace == []
