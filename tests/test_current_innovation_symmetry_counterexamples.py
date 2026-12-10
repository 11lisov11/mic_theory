import pytest

from tools.report_current_innovation_symmetry import odd_harmonic_counterexample


def test_nonuniform_phase_density_aliases_odd_harmonic_into_intercept():
    result = odd_harmonic_counterexample()
    window = result['accepted_window']
    assert window['accepted'] and window['phase_bins'] == 12
    assert window['design_condition'] < 2.
    assert result['uniform_phase_mean'] == [0., 0.]
    assert result['exact_antipodal_defect'] < 3e-15
    assert window['even_norm'] == pytest.approx(.3, abs=2e-7)
    assert window['even_fraction'] > .999
    assert window['unexplained_rms'] > .6
