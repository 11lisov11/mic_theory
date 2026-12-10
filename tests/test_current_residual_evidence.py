import numpy as np
import pytest

from control.current_residual_evidence import LABELS, WindowResidualEvidence, temporal_whiten, decision


def make():
    rng = np.random.default_rng(195)
    return WindowResidualEvidence(np.zeros((16, 2)), rng.normal(size=(16, 2, 7)), np.eye(2)*.01, [1.]*7)


def test_temporal_whitening_matches_dense_stationary_covariance():
    n, rho = 8, .6
    r = np.array([[.01, .005], [.005, .04]])
    temporal = rho**np.abs(np.arange(n)[:, None]-np.arange(n)[None, :])
    covariance = np.kron(temporal, r)
    value = np.random.default_rng(19).normal(size=(n, 2))
    whitened = temporal_whiten(value, r, rho).ravel()
    np.testing.assert_allclose(whitened@whitened, value.ravel()@np.linalg.solve(covariance, value.ravel()), rtol=1e-12)


def test_low_rank_bayes_factor_matches_dense_covariance_likelihood():
    model = make()
    residual = model.project(np.random.default_rng(19).normal(size=32))
    lowrank = model.physical_models[-1]
    direction = lowrank[0]
    covariance = np.eye(32)+direction@direction.T
    expected = -.5*np.linalg.slogdet(covariance)[1]+.5*(residual@residual-residual@np.linalg.solve(covariance, residual))
    assert model.score(residual, lowrank, "bayes") == pytest.approx(expected, abs=1e-10)


def test_posterior_normalization_reproducibility_and_no_false_zero_information():
    model = make()
    measured = np.random.default_rng(18).normal(size=(16, 2))
    a, b = model.evaluate(measured), model.evaluate(measured)
    assert a == b and sum(a["posterior"]) == pytest.approx(1.)
    zero = WindowResidualEvidence(np.zeros((8, 2)), np.zeros((8, 2, 7)), np.eye(2), [1.]*7)
    result = zero.evaluate(np.zeros((8, 2)), information_guard=True)
    assert result["action"] == "reject"
    assert result["weakest_scaled_sensitivity"] == 0.
    np.testing.assert_allclose(result["posterior"][:4], [result["posterior"][0]]*4)


def test_nuisance_direction_does_not_create_physical_evidence():
    model = make()
    measured = temporal_whiten(model.predicted, model.covariance, 0.)
    # Covariance is 0.01 I, so undo its whitening for a nuisance-only residual.
    measured += (model.nuisance[:, 0]*3.).reshape(16, 2)*.1
    actual = model.evaluate(measured)
    expected = model.evaluate(np.zeros((16, 2)))
    np.testing.assert_allclose(actual["posterior"], expected["posterior"], atol=1e-12)


def test_decision_minimizes_declared_zero_one_risk_with_reject():
    assert decision([.2]*5) == "reject"
    assert decision([.8, .05, .05, .05, .05]) == "nominal"
    assert decision([.5, .2, .1, .1, .1], reject_cost=0.) == "reject"
    with pytest.raises(ValueError):
        decision([1.]*5)


def test_invalid_covariance_ar_window_or_mode_rejected():
    with pytest.raises(ValueError):
        temporal_whiten(np.zeros((8, 2)), np.eye(2), 1.)
    model = make()
    with pytest.raises(ValueError):
        model.evaluate(np.zeros((8, 2)))
    with pytest.raises(ValueError):
        model.evaluate(np.zeros((16, 2)), mode="oracle")


def test_impulse_mixture_matches_dense_likelihood_at_every_position():
    model = make()
    residual = model.project(np.random.default_rng(23).normal(size=32))
    expected, actual = [], []
    for cached in model.impulse_models:
        direction = cached[0]
        covariance = np.eye(32)+direction@direction.T
        expected.append(-.5*np.linalg.slogdet(covariance)[1]+.5*(residual@residual-residual@np.linalg.solve(covariance, residual)))
        actual.append(model.score(residual, cached, "bayes"))
    np.testing.assert_allclose(actual, expected, atol=1e-10)


def test_linear_generative_calibration_matches_declared_bayes_risk():
    rng = np.random.default_rng(196)
    n, rho = 16, .6
    h, r = rng.normal(0., .1, (n, 2, 7)), np.eye(2)*.04
    model = WindowResidualEvidence(np.zeros((n, 2)), h, r, [1.]*7, rho=rho)
    empirical, predicted = [], []
    for _ in range(1000):
        cause_index = int(rng.integers(0, 5))
        cause = LABELS[cause_index]
        noise = rng.multivariate_normal(np.zeros(2), r, n)
        for k in range(1, n):
            noise[k] = rho*noise[k-1]+np.sqrt(1.-rho**2)*noise[k]
        coefficients = np.zeros(7)
        coefficients[:5] = rng.normal(0., .1, 5)
        if cause in ("load", "joint"):
            coefficients[5] = rng.normal()
        if cause in ("rs", "joint"):
            coefficients[6] = rng.normal()
        measured = np.einsum("nij,j->ni", h, coefficients)+noise
        if cause == "impulse":
            measured[int(rng.integers(n))] += rng.normal(0., .5, 2)
        result = model.evaluate(measured)
        empirical.append(.4 if result["action"] == "reject" else float(result["action"] != cause))
        predicted.append(min(.4, 1.-max(result["posterior"])))
    assert abs(np.mean(empirical)-np.mean(predicted)) < .05
