from dataclasses import replace

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control import information_projected_parameter_coupling as coupling


def make_observer(**kwargs):
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    return coupling.InformationProjectedInductionEKF(motor, np.eye(2)*.001,
        coupling_config=coupling.InformationCouplingConfig(window_steps=16), **kwargs)


def test_information_map_is_a_rotation_equivariant_contraction():
    rng = np.random.default_rng(17)
    u, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    f = np.diag([0., 1., 100.])
    k = coupling.information_contraction(dict(conditional_fisher=f))
    np.testing.assert_allclose(k, np.diag([0., .5, 100/101]))
    rotated = coupling.information_contraction(dict(conditional_fisher=u@f@u.T))
    np.testing.assert_allclose(rotated, u@k@u.T, atol=1e-14)
    assert np.linalg.eigvalsh(rotated).min() > -1e-14
    assert np.linalg.eigvalsh(rotated).max() < 1.
    with pytest.raises(ValueError):
        coupling.information_contraction(dict(conditional_fisher=-np.eye(3)))


def test_direct_warmup_and_projected_logs_leave_estimator_unchanged():
    obs = make_observer()
    obs.x[6:] = [.3, -.1, .2]
    before_x, before_p = obs.x.copy(), obs.p.copy()
    direct = obs.controller_motor()
    assert direct.rs == pytest.approx(obs.nominal.rs*np.exp(.3))
    obs.coupling_matrix = np.diag([0., .5, 1.])
    filtered = obs.controller_motor()
    assert filtered.rs == obs.nominal.rs
    assert filtered.rr == pytest.approx(obs.nominal.rr*np.exp(-.05))
    assert filtered.lm == direct.lm
    np.testing.assert_array_equal(obs.x, before_x)
    np.testing.assert_array_equal(obs.p, before_p)
    with pytest.raises(ValueError):
        obs.controller_motor(confidence=True)


def test_replay_does_not_duplicate_live_intervals_and_counts_only_received_samples(monkeypatch):
    obs = make_observer()
    replay = coupling.InformationHistoryReplay(obs, history_steps=16, robust_nis_limit=25.)
    actual_predict = obs.predict
    prediction_calls = []
    def count_predict(voltage, dt):
        prediction_calls.append(1)
        return actual_predict(voltage, dt)
    monkeypatch.setattr(obs, "predict", count_predict)
    recorded = {}
    def fake_history(anchor, commands, dt, nominal):
        recorded["anchor"] = anchor.copy()
        recorded["commands"] = np.array(commands)
        return np.zeros((len(commands), 2)), np.zeros((len(commands), 2, 13))
    def fake_information(sensitivity, covariance, **kwargs):
        recorded["sample_count"] = len(sensitivity)
        return dict(conditional_fisher=np.eye(3), eigenvalues=np.ones(3))
    monkeypatch.setattr(coupling, "predicted_parameter_history", fake_history)
    monkeypatch.setattr(coupling, "conditional_parameter_information", fake_information)
    # Two-interval delay, one dropout at sample5. Sample0 and the unavailable
    # last three samples are not in the post-step information history.
    for k in range(16):
        sample = k-2
        if sample >= 0 and sample != 5:
            replay.correct((0., 0.), sample)
        replay.predict((0., 0.), .0001)
    assert len(prediction_calls) > 16
    assert recorded["commands"].shape == (16, 2)
    np.testing.assert_array_equal(recorded["anchor"], np.zeros(9))
    assert recorded["sample_count"] == 12
    assert obs.information_updates == 1
    assert obs.information_propagated_steps == 16
    assert obs.information_samples == 12
    np.testing.assert_allclose(obs.coupling_target, np.eye(3)*.5)
    assert .5 < obs.coupling_matrix[0, 0] < 1.


def test_sparse_or_outlier_only_window_holds_target_without_manufacturing_information():
    obs = make_observer()
    replay = coupling.InformationHistoryReplay(obs, robust_nis_limit=25.)
    for k in range(16):
        if k == 1:
            replay.correct((100., 100.), k)
            assert replay.raw_nis > 25.
        replay.predict((0., 0.), .0001)
    assert obs.information_updates == 0
    assert obs.information_skipped == 1
    np.testing.assert_array_equal(obs.coupling_target, np.eye(3))


def test_invalid_interval_does_not_advance_live_history():
    obs = make_observer()
    replay = coupling.InformationHistoryReplay(obs)
    with pytest.raises(ValueError):
        replay.predict((0., 0.), .001)
    assert replay.index == 0 and replay.voltages == []
    with pytest.raises(ValueError):
        replace(obs.coupling_config, smoothing_s=float("nan"))


def test_real_zero_history_contains_no_artificial_parameter_information():
    obs = make_observer()
    replay = coupling.InformationHistoryReplay(obs, robust_nis_limit=25.)
    for k in range(16):
        replay.correct((0., 0.), k)
        replay.predict((0., 0.), .0001)
    assert obs.information_samples == 15
    np.testing.assert_allclose(obs.last_information["eigenvalues"], 0., atol=1e-15)
    np.testing.assert_allclose(obs.coupling_target, 0., atol=1e-15)
