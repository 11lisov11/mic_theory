import numpy as np
import pytest

from control.innovation_load_gate import InnovationLoadGate


def test_persistent_innovation_activates_but_alternating_does_not():
    persistent, alternating = InnovationLoadGate(), InnovationLoadGate()
    for k in range(32):
        a = persistent.update([1, 0], np.eye(2), [1, 0], enabled=True)
        b = alternating.update([(-1)**k, 0], np.eye(2), [1, 0], enabled=True)
    assert a == persistent.high
    assert b == alternating.low


def test_causal_warmup_and_disabled_reset():
    gate = InnovationLoadGate(window=4, threshold=2, hold_steps=2)
    for _ in range(3):
        assert gate.update([1, 0], np.eye(2), [1, 0], enabled=True) == gate.low
    assert gate.update([1, 0], np.eye(2), [1, 0], enabled=True) == gate.high
    assert gate.update([1, 0], np.eye(2), [1, 0], enabled=False) == gate.low
    assert not gate.values and gate.remaining == 0


def test_covariance_rotation_before_whitening():
    gate = InnovationLoadGate(window=2, threshold=1)
    covariance = np.diag([4., 1.])
    gate.update([2, 0], covariance, [0, 1], enabled=True)
    gate.update([2, 0], covariance, [0, 1], enabled=True)
    assert gate.statistic == pytest.approx(2.)


def test_invalid_mode():
    with pytest.raises(ValueError):
        InnovationLoadGate(mode="oracle")
