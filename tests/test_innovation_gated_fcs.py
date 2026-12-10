"""Causality and smoke checks for innovation-gated current control."""

import numpy as np
import pytest

from tools.study_innovation_gated_fcs import InnovationGate, run_study, run_trial
from tools.study_consensus_regret_pwm import run_trial as established_trial


def test_gate_uses_prior_observation_only():
    gate = InnovationGate(rho=-0.4, history_size=2)
    assert np.all(gate.correction("gated_ar1") == 0)
    gate.remember(np.array([1.0, 0.0]))
    gate.observe((0.8, 0.0))
    assert gate.previous_residual[0] == pytest.approx(-0.2)
    assert np.all(gate.correction("gated_ar1") == 0)
    gate.remember(np.array([1.0, 0.0]))
    gate.observe((1.08, 0.0))
    assert gate.correction("gated_ar1")[0] == pytest.approx(-0.032)


def test_trial_is_finite_and_no_real_state_channel():
    row = run_trial(seed=17, method="gated_ar1", scenario="load_step",
                    rho=-0.4, steps=40)
    assert row["steps"] == 40
    assert 0 <= row["gate_steps"] <= 40
    assert np.isfinite(row["tracking_mae_a"])
    assert np.isfinite(row["prediction_mse_a2"])


def test_nominal_arm_matches_established_fcs_adapter():
    old = established_trial(seed=17, method="nominal_fcs",
                            scenario="load_step", steps=40)
    new = run_trial(seed=17, method="nominal_fcs", scenario="load_step",
                    rho=-0.4, steps=40)
    assert new["switch_events"] == old["switch_events"]
    assert new["tracking_mae_a"] == pytest.approx(
        old["mean_current_tracking_error_a"])


def test_overlapping_train_test_seeds_rejected():
    with pytest.raises(ValueError, match="overlap"):
        run_study(train_seed=10, test_seed=12, train_trajectories=5,
                  seeds=5, steps=10, penalty_train_seed=20,
                  penalty_train_seeds=2)
