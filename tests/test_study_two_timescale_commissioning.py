from control.current_only_induction_ekf import ObserverMotor
from tools import study_two_timescale_commissioning as study
from tools import study_leakage_commissioning as frozen


def test_zero_slow_excitation_is_exact_frozen_reference_and_metrics_do_not_feed_policy():
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    module = study.benchmark.load_plant_module()
    original_step = module.CurrentFluxInductionMotorRk4.step
    original_replay = study.benchmark.TimestampedCurrentObserver
    for p in ("none", "ramp_100ms"):
        job = dict(nominal=motor, seed=102200, case="nominal", duration=.37, profile=p)
        expected, expected_trace = frozen.execute(job)
        row, trace = study.execute(dict(**job, frequency=0, density_name="q00001"))
        assert trace == expected_trace
        for k in ("parameter_logs", "estimated_motor", "peak_current_a", "copper_energy_j", "probe_voltage_energy_v2s"):
            assert row[k] == expected[k]
        assert row["actual_flux_peak_wb"] > 0.
        assert row["flux_reference_norm_budget_wb2s"] == 0.
        assert len(row["estimated_information_histories"]) == 1
    assert module.CurrentFluxInductionMotorRk4.step is original_step
    assert study.benchmark.TimestampedCurrentObserver is original_replay
