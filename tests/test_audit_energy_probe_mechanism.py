import numpy as np

from tools.audit_energy_probe_mechanism import recovered_hessian
from tools.study_energy_probe import cases, make_case
from models.energy_saturated_induction import magnetic_quantities


def test_opposite_pulse_limit_converges_to_energy_hessian():
    motor, anchor, _ = make_case(cases()[30])
    expected = magnetic_quantities(anchor[:4], motor)[2][:2, :2]
    errors = [np.linalg.norm(recovered_hessian(anchor, motor, t)-expected) for t in (1e-6, 1e-7)]
    assert errors[1] < .2*errors[0]
    np.testing.assert_allclose(recovered_hessian(anchor, motor, 1e-7), expected, rtol=5e-4, atol=.01)
