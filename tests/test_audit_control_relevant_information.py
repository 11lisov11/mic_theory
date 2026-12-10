import numpy as np

from control.current_only_induction_ekf import ObserverMotor
from tools.audit_control_relevant_information import experiment


def test_fixed_plans_have_common_zero_mean_budget_and_reproduce():
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    results = [experiment(motor, 3., .002, plan) for plan in ("axis", "paired_axes", "cyclic_axes")]
    assert all(r["probe_voltage_energy_v2s"] == .512 for r in results)
    for row in results:
        np.testing.assert_array_equal(row["probe_sum_v"], [0., 0.])
        assert row["predicted_peak_current_a"] > 0
        assert row["bias_eigenvalues"][0] >= 0
        assert row["bias_command_variance_v2"] >= row["no_bias_command_variance_v2"]-1e-8
    assert results[0] == experiment(motor, 3., .002, "axis")
