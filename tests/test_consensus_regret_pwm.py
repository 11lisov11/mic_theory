from __future__ import annotations

import pytest

from tools.study_consensus_regret_pwm import (
    correct_from_current, particle_models, run_study, select_vector,
)
from tools.run_safe_neural_horizon_pwm_study import _make_base_params
from dataclasses import replace


def test_current_correction_uses_measured_output_only() -> None:
    model = particle_models()[1]
    correct_from_current(model, (0.4, -0.2))
    currents = model.currents()
    assert currents.i_s_alpha == pytest.approx(0.4)
    assert currents.i_s_beta == pytest.approx(-0.2)


def test_policy_returns_legal_vector_without_truth_input() -> None:
    _, inverter = _make_base_params()
    inverter = replace(inverter, Vdc=80.0)
    models = particle_models()
    for method in ("nominal_fcs", "minimax_fcs", "consensus_regret"):
        vector, _ = select_vector(method, models, (0.0, 0.0),
                                  (0.2, 0.0), 0, inverter)
        assert 0 <= vector <= 7


def test_paired_study_uses_same_plant_draw() -> None:
    summary, rows = run_study(seed_offset=40000, seeds=1, steps=12,
                              scenarios=("load_step",))
    assert len(rows) == 3
    assert len({r["actual_rs_ohm"] for r in rows}) == 1
    assert summary["true_state_or_angle_delivered_to_policy"] is False
