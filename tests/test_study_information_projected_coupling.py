import numpy as np

from control.current_only_induction_ekf import ObserverMotor
from control.current_only_speed_foc import SpeedFocConfig
from tools import study_information_projected_coupling as study


def test_process_local_factories_are_restored_and_never_receive_truth(monkeypatch):
    benchmark = study.benchmark
    original_observer = benchmark.ParameterAdaptiveInductionEKF
    original_replay = benchmark.TimestampedCurrentObserver
    original_foc = benchmark.CurrentOnlySpeedFOC
    def fake(**job):
        obs = benchmark.ParameterAdaptiveInductionEKF(job["nominal"], np.eye(2)*.001)
        replay = benchmark.TimestampedCurrentObserver(obs, robust_nis_limit=25.)
        controller = benchmark.CurrentOnlySpeedFOC(job["nominal"], SpeedFocConfig())
        assert job["method"] == "joint_coupled"
        assert controller.config.torque_limit == .6
        assert not obs.coupling_config.unknown_biases
        for k in range(450):
            replay.correct((0., 0.), k)
            replay.predict((0., 0.), .0001)
        return dict(method=job["method"]), []
    monkeypatch.setattr(benchmark, "run_trial", fake)
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    row, _ = study.execute(dict(nominal=motor, arm="projected_known"))
    assert row["method"] == "projected_known" and row["information_updates"] == 1
    assert benchmark.ParameterAdaptiveInductionEKF is original_observer
    assert benchmark.TimestampedCurrentObserver is original_replay
    assert benchmark.CurrentOnlySpeedFOC is original_foc
