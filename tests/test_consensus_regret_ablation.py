from __future__ import annotations

from tools.study_consensus_regret_ablation import run_study


def test_ablation_pairs_motor_and_uses_no_truth() -> None:
    summary, rows = run_study(seed_offset=40200, seeds=2,
                              steps=12, repeats=200)
    assert len(rows) == 12
    assert summary["true_state_or_angle_delivered_to_policy"] is False
    assert summary["analysis"]["mean_current_tracking_error_a"]["cell_count"] == 3
    for known, candidate in (rows[index:index + 2]
                             for index in range(0, len(rows), 2)):
        assert known["actual_rs_ohm"] == candidate["actual_rs_ohm"]
