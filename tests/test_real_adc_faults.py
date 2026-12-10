import math
import numpy as np
from control.current_only_induction_ekf import ObserverMotor
from control.leakage_adaptive_induction_ekf import augmented_derivative, motor_from_logs
from control.real_edge_adc import Acquisition, adc_options, duties, edges, gate, update_wrap_history, finish_history, choose_option
from control.current_fault_bank import CurrentFaultBank, NAMES, derivative, transition
from models.switched_induction_pilot import SwitchedInduction
from control.current_fault_kernels import fast_transition
from scipy.linalg import expm
from models.switched_induction_kernels import physical_derivative

MOTOR = ObserverMotor(8., 20., .485, .484, .482, .00008, .00012, 1)


def test_counter_wrap_is_not_a_gate_edge_and_history_survives_duty_change():
    cfg = Acquisition()
    d = duties([0., 0.], 325.)
    history = finish_history(d, -cfg.period, np.full(3, -math.inf), cfg)
    np.testing.assert_allclose(history, -25e-6)
    updated = update_wrap_history(d, d, 0., history, cfg)
    np.testing.assert_array_equal(updated, history)
    options = adc_options(d, 0., history, cfg)
    assert len(options) == 3
    np.testing.assert_allclose([z['past_age'] for z in options], 26.2e-6, atol=1e-15)
    changed = np.array([.9, .2, .6])
    options = adc_options(changed, 0., history, cfg, adaptive=True)
    assert options
    for z in options:
        margin = cfg.aperture/2+cfg.jitter
        assert z['past_age'] >= cfg.settling+margin-1e-15
        assert all(gate(changed, z['time']+s*margin, cfg.period)[p] == 0
                   for s in (-1, 1) for p in z['pair'])
    # d=1 -> d=.5 really changes gate at wrap and must blank the first sample.
    updated = update_wrap_history(np.ones(3), d, 0., history, cfg)
    assert not adc_options(d, 0., updated, cfg)
    assert edges(np.zeros(3), cfg.period) == edges(np.ones(3), cfg.period) == []


def test_batch_jacobian_against_independent_finite_difference_including_aperture():
    rng = np.random.default_rng(72)
    x = np.tile([.4, -.3, .2, .1, 35., .1, .08, -.05, -.1, .03, .7, -.4, .12, 0., 0.], (len(NAMES), 1))
    x[:, :4] += rng.normal(0., .005, (len(NAMES), 4))
    u = np.array([12., -7.])
    _, analytic = derivative(x, u, MOTOR, aperture_active=True)
    for j in range(15):
        h = 1e-6*max(1., float(np.max(np.abs(x[:, j]))))
        delta = np.zeros_like(x); delta[:, j] = h
        fd = (derivative(x+delta, u, MOTOR, aperture_active=True)[0]-
              derivative(x-delta, u, MOTOR, aperture_active=True)[0])/(2*h)
        np.testing.assert_allclose(analytic[:, :, j], fd, rtol=2e-6, atol=3e-5)
    _, jac = transition(x, u, 1e-6, MOTOR, aperture_active=True)
    for j in (0, 4, 6, 8, 10, 12):
        delta = np.zeros_like(x); delta[:, j] = 1e-6
        fd = (transition(x+delta, u, 1e-6, MOTOR, aperture_active=True)[0]-
              transition(x-delta, u, 1e-6, MOTOR, aperture_active=True)[0])/(2e-6)
        np.testing.assert_allclose(jac[:, :, j], fd, rtol=3e-6, atol=2e-7)


def test_zero_inverter_batch_matches_existing_joint_motor_equations():
    x = np.tile([.4, -.3, .2, .1, 35., .1, .08, -.05, -.1, .03, 0., 0., 0.], (len(NAMES), 1))
    f, jac = derivative(x, np.array([12., -7.]), MOTOR)
    original_f, original_jac = augmented_derivative(x[1, :10], np.array([12., -7.]), MOTOR)
    np.testing.assert_allclose(f[1, :10], original_f, rtol=1e-12, atol=1e-9)
    np.testing.assert_allclose(jac[1, :10, :10], original_jac, rtol=1e-12, atol=1e-9)


def test_compiled_transition_matches_separate_reference_all_hypotheses():
    x = np.tile([.4, -.3, .2, .1, 35., .1, .08, -.05, -.1, .03, .7, -.4, .12, 0., 0.], (len(NAMES), 1))
    motor_array = np.array([MOTOR.rs, MOTOR.rr, MOTOR.ls, MOTOR.lr, MOTOR.lm, MOTOR.inertia, MOTOR.friction, MOTOR.pole_pairs])
    for n in (13, 15):
        for dt in (1e-6, 25e-6):
            expected = transition(x[:, :n], np.array([12., -7.]), dt, MOTOR, aperture_active=n == 15)
            actual = fast_transition(x[:, :n], np.array([12., -7.]), dt, motor_array, n == 15)
            for a, b in zip(actual, expected):
                np.testing.assert_allclose(a, b, rtol=1e-11, atol=1e-10)


def test_resistive_inverter_is_exactly_indistinguishable_from_stator_resistance():
    a = SwitchedInduction(motor_from_logs(MOTOR, [math.log(1.3), 0., 0., 0.]))
    b = SwitchedInduction(MOTOR, resistive_drop=.3*MOTOR.rs)
    a.x = b.x = np.array([.4, -.3, .2, .1, 35., 0., 0., 0.])
    np.testing.assert_allclose(a.derivative(a.x, (120., -70.), .1, False, 2e-6),
                               b.derivative(b.x, (120., -70.), .1, False, 2e-6), rtol=1e-14, atol=1e-11)
    for k in range(50):
        u = (100.*math.sin(k), 70.*math.cos(k))
        a.step(u, .1, 1e-6); b.step(u, .1, 1e-6)
    np.testing.assert_allclose(a.x, b.x, rtol=1e-13, atol=1e-12)


def test_finite_aperture_likelihood_precedes_correction_and_psd_covariance():
    bank = CurrentFaultBank(MOTOR)
    for _ in range(220):
        bank.predict([3., 1.], 98e-6)
        bank.begin_aperture(); bank.predict([3., 1.], 2e-6, aperture_active=True)
        prior = bank.x[:, 13:15].copy()
        s = bank.p[:, 13:15, 13:15]+np.eye(2)*.0001
        y = np.array([.03, -.02]); error = y-prior
        expected = .5*(np.einsum('mi,mi->m', error, np.linalg.solve(s, error[..., None])[..., 0])
                       +np.linalg.slogdet(s)[1]+2*math.log(2*math.pi))
        old = bank.nll_sum.copy()
        bank.correct_aperture(y, np.eye(2)*.0001, score=True)
        np.testing.assert_allclose(bank.nll_sum-old, expected, atol=1e-11)
        assert np.linalg.eigvalsh(bank.p).min() > -1e-9
        assert np.isfinite(bank.weights).all() and abs(bank.weights.sum()-1) < 1e-12
    bank.weights[:] = 0.; bank.weights[4] = 1.; bank.nis[:] = 0.
    assert bank.decision()['label'] == 'uncertain'
    assert bank.decision()['reason'] == 'resistive_structural_ambiguity'


def test_physical_aperture_integral_converges_and_no_future_input_is_used():
    a, b = SwitchedInduction(MOTOR), SwitchedInduction(MOTOR)
    initial = np.array([.4, -.3, .2, .1, 35., 0., 0., 0.])
    a.x = initial.copy(); b.x = initial.copy()
    a.step([0., 0.], .1, 2e-6, aperture_active=True)
    for _ in range(20): b.step([0., 0.], .1, .1e-6, aperture_active=True)
    np.testing.assert_allclose(a.x[6:8], b.x[6:8], rtol=1e-10, atol=1e-10)
    left, right = CurrentFaultBank(MOTOR), CurrentFaultBank(MOTOR)
    for _ in range(10):
        for bank in (left, right):
            bank.predict([3., 1.], 98e-6)
            bank.begin_aperture(); bank.predict([3., 1.], 2e-6, aperture_active=True)
            bank.correct_aperture([.03, -.02], np.eye(2)*.0001, score=True)
    np.testing.assert_array_equal(left.x, right.x)
    np.testing.assert_array_equal(left.p, right.p)
    before = left.x.copy(); right.predict([-100., 50.], 1e-6)
    np.testing.assert_array_equal(left.x, before)


def test_continuous_process_noise_matches_exact_linear_van_loan_covariance():
    for active in (False, True):
        bank = CurrentFaultBank(MOTOR)
        if active: bank.begin_aperture()
        bank.p[:] = 0.
        n = bank.x.shape[1]
        a = derivative(bank.x, np.zeros(2), MOTOR, aperture_active=active)[1]
        h = 2e-6 if active else 25e-6
        expected = []
        for j in range(len(NAMES)):
            q = np.diag(np.pad(bank.q[j], (0, n-13)))
            block = np.block([[a[j], q], [np.zeros((n, n)), -a[j].T]])
            value = expm(block*h)
            expected.append(value[:n, n:]@value[:n, :n].T)
        bank.predict(np.zeros(2), h, aperture_active=active)
        np.testing.assert_allclose(bank.p, expected, rtol=2e-5, atol=1e-11)
        assert np.linalg.eigvalsh(bank.p).min() > -1e-12


def test_compiled_physics_matches_independent_scalar_equations():
    for errors in (dict(), dict(constant=(1.2, -.7)), dict(phase_drop=1.7), dict(resistive_drop=2.3)):
        plant = SwitchedInduction(MOTOR, **errors)
        for ia in (-.5, -.001, .0, .003, .7):
            x = np.array([ia, -.17, .2, .1, 35., 0., 0., 0.])
            expected = plant.derivative(x, (120., -70.), .1, True, 2e-6)
            actual = physical_derivative(x, np.array([120., -70.]), plant.motor_array,
                                          plant.error_array, .1, True, 2e-6)
            np.testing.assert_allclose(actual, expected, rtol=1e-13, atol=1e-10)


def test_nearly_coincident_gate_edges_allow_tiny_positive_intervals():
    bank = CurrentFaultBank(MOTOR)
    plant = SwitchedInduction(MOTOR)
    bank.predict(np.array([100., -70.]), 1e-12)
    plant.step(np.array([100., -70.]), .1, 1e-12)
    assert np.isfinite(bank.x).all() and np.isfinite(plant.x).all()


def test_equal_shunt_pair_costs_have_stable_explicit_tie_rule():
    cfg = Acquisition(); d = duties([0., 0.], 325.)
    history = finish_history(d, -cfg.period, np.full(3, -math.inf), cfg)
    options = adc_options(d, 0., history, cfg)
    assert choose_option(options)['pair'] == (0, 1)
    for k in range(3):
        altered = [{**v, 'covariance': v['covariance']+np.eye(2)*(1e-16 if j == k else 0.)}
                   for j, v in enumerate(options)]
        assert choose_option(altered)['pair'] == (0, 1)
