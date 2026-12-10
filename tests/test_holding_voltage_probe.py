import numpy as np

from control.holding_voltage_probe import holding_plans
from control.energy_probe_design import design
from tools.study_energy_probe import cases, make_case, independent_history


def test_holding_voltage_sampling_and_extra_switch_budgets():
    for case in cases():
        motor, anchor, _ = make_case(case)
        plans, quiet = holding_plans(anchor, motor)
        integrals = []
        for p in plans+[quiet]:
            np.testing.assert_allclose(p["voltages"].T@p["dwells"]/sum(p["dwells"]), p["holding_voltage"], atol=1e-12)
            np.testing.assert_array_equal(p["dwells"], quiet["dwells"])
            assert min(p["dwells"]) >= 8e-6 and max(p["dwells"]) <= 50e-6*(1+1e-12)
            assert p["events"] == quiet["events"]+p["additional_events"]
            integrals.append(float(np.sum(p["dwells"]*np.sum(p["voltages"]**2, axis=1))))
        np.testing.assert_allclose(integrals[:12], integrals[0], atol=1e-12)
        assert integrals[-1] <= integrals[0]


def test_holding_predictor_matches_independent_integration():
    motor, anchor, covariance = make_case(cases()[35])
    plans, quiet = holding_plans(anchor, motor)
    for p in (plans[0], quiet):
        predicted = design(anchor, motor, covariance, p)["predicted"]
        actual, _ = independent_history(anchor, p, motor)
        np.testing.assert_allclose(predicted, actual, atol=5e-7, rtol=3e-6)
