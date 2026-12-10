import pytest

from tools.analyze_svm_mixture_timing import METHODS, analyze
from tools.study_energy_probe import cases


def synthetic():
    rows = [dict(seed=s, case=c["name"], stratum=t, method=m, energized=c["flux"] > 0, adc_conversions=7,
                 waveform_sha256="same", normalized_loss=2. if c["flux"] > 0 else 1.,
                 flux_phase_error_rad=.1 if c["flux"] > 0 else None, speed_error_rad_s=2., phase_variance=1.,
                 phase_covered95=True if c["flux"] > 0 else None, phase_interval_width_rad=.4 if c["flux"] > 0 else None,
                 component_weights=[.125]*8 if m.startswith("mixture") else None,
                 events=2, current_rms_a=.1, sampled_peak_a=.2, sampled_torque_sd_nm=.01,
                 copper_energy_j=.01, torque_impulse_nms=0.)
            for s in (1, 2) for c in cases() for t in ("nominal_scale", "drift") for m in METHODS]
    return dict(rows=rows, stage="test", failures=[], seeds=2, seed_offset=1)


def test_complete_mixture_comparison_and_exact_interval_coverage():
    result = analyze(synthetic())
    assert result["primary"]["difference_interval"] == [0., 0.]
    assert result["waveform_and_cost_equality"]
    assert result["aggregate"][0]["phase_coverage95"] == 1.


def test_invalid_posterior_coverage_or_physical_cost_blocks_claim():
    for kind in ("weights", "undefined_interval", "cost", "missing"):
        data = synthetic()
        if kind == "weights":
            data["rows"][0]["component_weights"] = [.2]*8
        elif kind == "undefined_interval":
            data["rows"][0]["phase_covered95"] = True
        elif kind == "cost":
            data["rows"][0]["copper_energy_j"] = .03
        else:
            data["rows"].pop()
        with pytest.raises(ValueError):
            analyze(data)
    data = synthetic()
    data["failures"] = [{"error": "test"}]
    assert "primary" not in analyze(data)
