from tools.audit_control_method_coverage import FAMILIES, ROOT, inspect_file


def test_inventory_does_not_miss_planned_controller_families():
    assert {"scalar_vf", "foc_current_pi", "dtc_hysteresis", "fcs_mpc", "sliding_mode_super_twisting", "neural_policy"} <= FAMILIES.keys()
    for paths in FAMILIES.values():
        assert all((ROOT/path).exists() for path in paths)


def test_legacy_full_state_interface_is_flagged_not_silently_certified():
    result = inspect_file(ROOT/"control/dtc_baseline.py")
    assert any("measured_state" in row["requires_contract_audit"] for row in result["interfaces"])


def test_current_only_foc_does_not_accept_true_state_keywords():
    result = inspect_file(ROOT/"control/current_only_speed_foc.py")
    assert not result["interfaces"]
