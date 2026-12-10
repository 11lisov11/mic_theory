import pytest

from tools.analyze_energy_probe import analyze, METHODS
from tools.study_energy_probe import cases


def synthetic():
    rows = [dict(seed=s, case=c["name"], stratum=t, method=m, energized=c["flux"] > 0,
                 plan="passive" if m == "passive" else "forward_0", normalized_loss=2. if c["flux"] > 0 else 1.,
                 flux_phase_error_rad=.1 if c["flux"] > 0 else None, speed_error_rad_s=2., phase_variance=1.,
                 events=0 if m == "passive" else 8, current_rms_a=.1, sampled_peak_a=.2,
                 sampled_torque_sd_nm=.01, copper_energy_j=.01, torque_impulse_nms=0.)
            for s in (1, 2) for c in cases() for t in ("nominal_scale", "drift") for m in METHODS]
    return dict(rows=rows, stage="test", failures=[], seeds=2, seed_offset=1,
                selected_fixed=dict(nominal_scale="forward_0", drift="forward_0"))


def test_complete_paired_analysis_and_undefined_flux_phase():
    result = analyze(synthetic())
    assert result["primary"]["difference_interval"] == [0., 0.]
    assert result["primary"]["seed_clusters"] == 2
    assert result["paired_trials"] == 144
    assert not result["primary"]["improvement_screen_passed"]


def test_missing_duplicate_or_invented_phase_cannot_claim_improvement():
    for kind in ("missing", "duplicate", "phase", "events", "risk"):
        data = synthetic()
        if kind == "missing":
            data["rows"].pop()
        elif kind == "duplicate":
            data["rows"].append(data["rows"][0])
        elif kind == "phase":
            data["rows"][0]["flux_phase_error_rad"] = 0.
        elif kind == "events":
            data["rows"][0]["events"] = 9
        else:
            data["rows"][0]["normalized_loss"] = 0.
        with pytest.raises(ValueError):
            analyze(data)
    data = synthetic()
    data["failures"] = [dict(error="test")]
    assert "primary" not in analyze(data)
