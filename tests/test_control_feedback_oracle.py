from __future__ import annotations

from tools.study_control_feedback_oracle import run_study


def test_feedback_oracle_study_pairs_motor_draws() -> None:
    summary, rows = run_study(
        seed_offset=37000, seeds=1, steps=8,
        scenarios=("load_step",),
        controller_specs=(("foc_svm_key_baseline", 1, 1),))
    assert summary["trial_pairs"] == 1
    assert len(rows) == 2
    assert rows[0]["randomized_rs_ohm"] == rows[1]["randomized_rs_ohm"]
    assert rows[0]["state_requested_calls"] > 0
    assert rows[0]["state_delivered_calls"] > 0
    assert rows[1]["state_requested_calls"] > 0
    assert rows[1]["state_delivered_calls"] == 0
    assert summary["dynamic_duration_gate_pass"] is False
