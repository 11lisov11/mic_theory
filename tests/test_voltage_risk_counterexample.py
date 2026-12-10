import numpy as np
import pytest

from tools.verify_voltage_risk_counterexample import counterexample


def test_valid_same_map_fisher_can_reduce_voltage_risk_and_increase_other_task_risk():
    result = counterexample()
    g = np.array(result["command_map"])
    h = np.array(result["other_task_map"])
    assert np.linalg.matrix_rank(g) == 2
    np.testing.assert_array_equal(g@h, np.zeros(2))
    for label in ("a", "b"):
        fisher = np.array(result["fisher_"+label])
        p = np.array(result["posterior_"+label])
        assert np.linalg.eigvalsh(fisher).min() >= 0
        assert np.linalg.eigvalsh(p).min() > 0
        np.testing.assert_allclose((np.eye(4)+fisher)@p, np.eye(4))
        assert result["command_risk_"+label] == pytest.approx(np.trace(g@p@g.T))
        assert result["other_task_variance_"+label] == pytest.approx(h@p@h)
    assert result["command_risk_ratio"] == pytest.approx(.1)
    assert result["other_task_ratio"] == pytest.approx(10.)
