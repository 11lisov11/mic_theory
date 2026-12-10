import numpy as np
import pytest

from control.current_only_induction_ekf import CurrentOnlyInductionEKF, ObserverMotor
from control.timestamped_current_observer import TimestampedCurrentObserver


def make():
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    return CurrentOnlyInductionEKF(motor, np.eye(2)*.0001)


def test_zero_delay_is_exactly_original_filter():
    a, b = make(), TimestampedCurrentObserver(make())
    for k in range(15):
        y = (.01*np.sin(k), .01*np.cos(k))
        a.correct(y)
        b.correct(y, k)
        a.predict((2., 1.), .0001)
        b.predict((2., 1.), .0001)
    np.testing.assert_allclose(a.x, b.observer.x, rtol=0, atol=0)
    np.testing.assert_allclose(a.p, b.observer.p, rtol=0, atol=0)


def test_delayed_update_matches_chronological_offline_filter_and_recorded_q():
    delayed = TimestampedCurrentObserver(make(), history_steps=8)
    commands = [(2.+k, 1.-k) for k in range(6)]
    for k, command in enumerate(commands):
        delayed.observer.q_spectral[5] = .001*(k+1)
        delayed.predict(command, .0001)
    delayed.observer.q_spectral[5] = 9.
    for sample_index in range(3):
        delayed.correct((.01*sample_index, -.02), sample_index)
        expected = make()
        for k, command in enumerate(commands):
            if k <= sample_index:
                expected.correct((.01*k, -.02))
            expected.q_spectral[5] = .001*(k+1)
            expected.predict(command, .0001)
        np.testing.assert_allclose(delayed.observer.x, expected.x, atol=1e-12)
        np.testing.assert_allclose(delayed.observer.p, expected.p, atol=1e-12)
        assert delayed.observer.q_spectral[5] == 9.


def test_outlier_downweighting_limits_state_jump_and_preserves_nominal_r():
    raw, robust = TimestampedCurrentObserver(make()), TimestampedCurrentObserver(make(), robust_nis_limit=25)
    raw.correct((1., -1.), 0)
    robust.correct((1., -1.), 0)
    assert np.linalg.norm(robust.observer.x[:2]) < np.linalg.norm(raw.observer.x[:2])
    assert robust.downweighted == 1
    np.testing.assert_array_equal(robust.observer.r, np.eye(2)*.0001)


def test_timestamp_and_history_errors():
    wrapped = TimestampedCurrentObserver(make(), history_steps=2)
    for _ in range(4):
        wrapped.predict((0., 0.), .0001)
    with pytest.raises(ValueError, match="older"):
        wrapped.correct((0., 0.), 0)
    with pytest.raises(ValueError, match="future"):
        wrapped.correct((0., 0.), 5)
    wrapped.correct((0., 0.), 3)
    with pytest.raises(ValueError, match="unique"):
        wrapped.correct((0., 0.), 3)


def test_persistent_sequence_is_not_forever_treated_as_isolated_noise():
    wrapped = TimestampedCurrentObserver(make(), robust_nis_limit=25., persistent_samples=4)
    for k in range(4):
        wrapped.correct((10.*(k+1), 0.), k)
        wrapped.predict((0., 0.), .0001)
    assert wrapped.high_nis_run == 4
    assert wrapped.downweighted == 3


def test_missing_sample_breaks_persistent_sequence():
    wrapped = TimestampedCurrentObserver(make(), robust_nis_limit=25., persistent_samples=4)
    for k in range(3):
        wrapped.correct((10.*(k+1), 0.), k)
        wrapped.predict((0., 0.), .0001)
    wrapped.predict((0., 0.), .0001)
    wrapped.correct((100., 0.), 4)
    assert wrapped.high_nis_run == 1
    assert wrapped.downweighted == 4
