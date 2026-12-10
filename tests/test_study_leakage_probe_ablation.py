import numpy as np

from control.current_only_induction_ekf import ObserverMotor
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF
from control.control_relevant_probe_selector import predict_probe_path
from tools import study_leakage_probe_ablation as study


def test_fixed_forecast_proxy_contains_estimated_leakage_not_true_or_nominal_leakage():
    m = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    obs = LeakageAdaptiveInductionEKF(m, np.eye(2)*.001)
    obs.x[:] = [.7, .5, .35, .03, 120., .3, .1, -.1, -.16, .18]
    proxy = study.ForecastPointEstimate(obs)
    assert proxy.nominal.leakage != m.leakage
    np.testing.assert_array_equal(proxy.x[:6], obs.x[:6])
    np.testing.assert_array_equal(proxy.x[6:], np.zeros(3))
    # Compare the frozen companion's point-state propagation with the full model.
    states, _ = predict_probe_path(proxy.x, [[12., 48.]], .0001, proxy.nominal, information=False)
    from control.leakage_adaptive_induction_ekf import augmented_transition
    expected, _ = augmented_transition(obs.x, np.array([12., 48.]), .0001, m)
    np.testing.assert_allclose(states[0, :6], expected[:6], atol=1e-13)


def test_runner_uses_ten_state_observer_with_no_truth_and_restores_factories(monkeypatch):
    original = study.benchmark.ParameterAdaptiveInductionEKF
    controller_original = study.benchmark.CurrentOnlySpeedFOC
    def fake(**job):
        obs = study.benchmark.ParameterAdaptiveInductionEKF(job["nominal"], np.eye(2)*.001, active=(True, True, True))
        assert obs.x.shape == (10,) and obs.q_spectral.shape == (10,)
        from control.current_only_speed_foc import SpeedFocConfig
        foc = study.benchmark.CurrentOnlySpeedFOC(job["nominal"], SpeedFocConfig())
        assert foc.config.torque_limit == .6 and foc.mode == "none"
        return dict(method="joint_coupled"), []
    monkeypatch.setattr(study.benchmark, "run_trial", fake)
    m = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    row, _ = study.execute(dict(nominal=m, arm="joint10_none"))
    assert row["estimated_motor"]["leakage"] == m.leakage
    assert study.benchmark.ParameterAdaptiveInductionEKF is original
    assert study.benchmark.CurrentOnlySpeedFOC is controller_original
