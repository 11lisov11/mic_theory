from __future__ import annotations

from tools.study_consensus_vote_diagnostics import run_study


def test_vote_diagnostics_account_for_every_step() -> None:
    summary, rows = run_study(seed_offset=40400, seeds=1, steps=12)
    assert len(rows) == 3
    for row in rows:
        assert row["decisions"] == 12
        assert (row["two_thirds_vote"] + row["no_two_thirds_vote"]
                + row["no_feasible"]) == 12
    assert summary["hardware_claim"] is False
