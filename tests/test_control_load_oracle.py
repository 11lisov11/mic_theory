from __future__ import annotations

from tools.study_control_load_oracle import run_study


def test_load_oracle_audit_preserves_pairs_and_masks_state() -> None:
    summary, rows = run_study(
        seed_offset=39000, seeds=2, steps=8,
        scenarios=("load_step",),
        controller_specs=(("foc_svm_key_baseline", 1, 1),),
        bootstrap_repeats=200)
    assert summary["trial_pairs"] == 2
    assert summary["analysis"]["cell_count"] == 1
    assert len(rows) == 4
    for known, hidden in (rows[0:2], rows[2:4]):
        assert known["measurement_policy"] == "load_known"
        assert hidden["measurement_policy"] == "load_hidden"
        assert known["randomized_rs_ohm"] == hidden["randomized_rs_ohm"]
        assert known["state_delivered_calls"] == hidden["state_delivered_calls"] == 0
        assert known["load_requested_nonzero_calls"] > 0
        assert hidden["load_requested_nonzero_calls"] > 0
        assert known["load_delivered_nonzero_calls"] == known["load_requested_nonzero_calls"]
        assert hidden["load_delivered_nonzero_calls"] == 0
