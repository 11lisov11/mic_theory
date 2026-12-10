import pytest

from tools import analyze_current_budget_flux as analysis


def test_actual_envelope_violation_cannot_be_hidden_by_passing_relative_kernel(monkeypatch):
    def fake(result, nominal):
        return dict(practical_screen_pass=True, training_selection=dict(nominal=dict(slow="none_f80_q00001")))
    monkeypatch.setattr(analysis.kernel, "analyze", fake)
    raw = dict(stage="exploratory current-budget flux commissioning",
        settings=dict(current_reference_limit_a=1.25, actual_current_envelope_a=1.35),
        rows=[dict(method="none_f80_q00001", scenario="nominal", peak_current_a=1.36,
                   current_reference_limit_a=1.25, actual_current_envelope_a=1.35, actual_current_envelope_violated=True)])
    result = analysis.analyze(raw, None)
    assert not result["practical_screen_pass"] and not result["actual_envelope_selected_pass"]
    raw["rows"][0]["actual_current_envelope_violated"] = False
    with pytest.raises(ValueError):
        analysis.analyze(raw, None)
