import pytest

from tools.analyze_svm_sample_timing import analyze, METHODS
from tools.study_energy_probe import cases


def synthetic():
    rows = [dict(seed=s, case=c["name"], stratum=t, method=m, energized=c["flux"] > 0,
                 adc_conversions=7, waveform_sha256="same", normalized_loss=2. if c["flux"] > 0 else 1.,
                 flux_phase_error_rad=.1 if c["flux"] > 0 else None, speed_error_rad_s=2., phase_variance=1.,
                 events=2, current_rms_a=.1, sampled_peak_a=.2, sampled_torque_sd_nm=.01,
                 copper_energy_j=.01, torque_impulse_nms=0.)
            for s in (1, 2) for c in cases() for t in ("nominal_scale", "drift") for m in METHODS]
    return dict(rows=rows, stage="test", failures=[], seeds=2, seed_offset=1)


def test_complete_paired_budget_and_two_screen_analysis():
    result = analyze(synthetic())
    assert result["paired_trials"] == 144 and result["decisions"] == 576
    assert result["waveform_and_cost_equality"]
    assert all(p["confidence"] == .975 and p["difference_interval"] == [0., 0.] for p in result["primary"])


def test_unequal_cost_waveform_missing_trials_and_invented_phase_are_rejected():
    for kind in ("missing", "duplicate", "cost", "voltage", "adc", "phase"):
        data = synthetic()
        if kind == "missing":
            data["rows"].pop()
        elif kind == "duplicate":
            data["rows"].append(data["rows"][0])
        elif kind == "cost":
            data["rows"][0]["copper_energy_j"] = .02
        elif kind == "voltage":
            data["rows"][0]["waveform_sha256"] = "different"
        elif kind == "adc":
            data["rows"][0]["adc_conversions"] = 8
        else:
            data["rows"][0]["flux_phase_error_rad"] = 0.
        with pytest.raises(ValueError):
            analyze(data)
    data = synthetic()
    data["failures"] = [dict(error="test")]
    assert "primary" not in analyze(data)
