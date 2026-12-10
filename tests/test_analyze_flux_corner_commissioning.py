from tools import analyze_flux_corner_commissioning as analysis


def test_new_registered_grid_reuses_threshold_kernel_and_restores_globals(monkeypatch):
    original = analysis.kernel.METHODS, analysis.kernel.FREQUENCIES, analysis.kernel.DENSITIES
    def fake(result, nominal):
        assert result["stage"] == "exploratory two-timescale commissioning"
        assert analysis.kernel.FREQUENCIES == (0, 10, 20, 40, 80)
        assert analysis.kernel.DENSITIES == dict(q00001=1e-5)
        return dict(practical_screen_pass=False, statistically_confirmed=False)
    monkeypatch.setattr(analysis.kernel, "analyze", fake)
    raw = dict(stage="exploratory flux-corner commissioning")
    result = analysis.analyze(raw, None)
    assert raw["stage"] == "exploratory flux-corner commissioning"
    assert result["registered_stage"] == raw["stage"]
    assert (analysis.kernel.METHODS, analysis.kernel.FREQUENCIES, analysis.kernel.DENSITIES) == original
