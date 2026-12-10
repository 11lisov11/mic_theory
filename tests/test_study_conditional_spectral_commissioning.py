import numpy as np

from control.current_only_induction_ekf import ObserverMotor
from tools import study_conditional_spectral_commissioning as subject


def test_all_fixed_frequency_blocks_recover_prior_common_filtered_reference():
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    for frequency in (0, 10, 40, 80):
        job = dict(nominal=motor, seed=108200, case="nominal", duration=.42)
        expected, expected_trace = subject.frozen.execute(dict(job, profile="none", frequency=frequency, projection=True))
        row, trace = subject.execute(dict(job, mode=f"fixed{frequency}"))
        assert row["failure"] is None and row["completed_steps"] == 4200
        for k in ("peak_current_a", "copper_energy_j", "flux_reference_norm_budget_wb2s"):
            np.testing.assert_allclose(row[k], expected[k], rtol=1e-9, atol=1e-9)
        for a, b in zip(trace, expected_trace):
            for k in ("speed_true", "speed_estimated", "current_a", "parameter_logs"):
                np.testing.assert_allclose(a[k], b[k], rtol=1e-8, atol=1e-8)
        assert row["preview_runtime_s"] == 0. and row["forecast_failures"] == 0
        assert [d["selected_frequency_hz"] for d in row["spectral_decisions"]] == [frequency]*2
