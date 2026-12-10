from control.current_only_induction_ekf import ObserverMotor
from tools import study_leakage_commissioning as commissioning
from tools import study_leakage_probe_ablation as factorial


def test_unprobed_and_continuous_profiles_match_their_frozen_strong_baselines_exactly():
    m = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    original_observer = commissioning.benchmark.ParameterAdaptiveInductionEKF
    original_controller = commissioning.benchmark.CurrentOnlySpeedFOC
    for profile, arm in (("none", "joint10_none"), ("continuous", "joint10_d_axis")):
        job = dict(nominal=m, seed=101200, case="nominal", duration=.27)
        reference, ref_trace = factorial.execute(dict(**job, arm=arm, save_trace=True))
        actual, trace = commissioning.execute(dict(**job, profile=profile))
        assert trace == ref_trace
        for key in ("peak_current_a", "copper_energy_j", "parameter_logs", "estimated_motor", "probe_voltage_energy_v2s"):
            assert actual[key] == reference[key]
        assert actual["failure"] is None
    assert commissioning.benchmark.ParameterAdaptiveInductionEKF is original_observer
    assert commissioning.benchmark.CurrentOnlySpeedFOC is original_controller
