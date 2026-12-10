import numpy as np
import pytest

from control.finite_prior_residual_bank import FinitePriorResidualBank, NOISE_BANK


def make(n=8):
    rng = np.random.default_rng(301)
    s = rng.normal(0., .1, (n, 2, 7))
    b = rng.normal(0., .01, (n, 2, 2))
    r = np.array([[.01, .003], [.003, .04]])
    return FinitePriorResidualBank(np.zeros((n, 2)), s, b, r), r


def test_every_noise_and_class_absolute_likelihood_matches_dense_covariance():
    model, r = make()
    n = len(model.predicted)
    residual = np.random.default_rng(302).normal(0., .1, (n, 2))
    actual = model.log_likelihoods(residual)
    for k, (rho, scale) in enumerate(NOISE_BANK):
        temporal = rho**np.abs(np.arange(n)[:, None]-np.arange(n)[None, :])
        covariance = np.kron(temporal, r*scale**2)
        for label in range(6):
            component = model.components[k]
            caches = component["impulse"] if label == 4 else [component["models"][label if label < 4 else 4]]
            values = []
            # Undo the triangular whitening map to recover raw directions.
            from control.current_residual_evidence import temporal_whiten
            whitening = temporal_whiten(np.eye(2*n).reshape(n, 2, 2*n), r*scale**2, rho).reshape(2*n, 2*n)
            for cache in caches:
                direction = np.linalg.solve(whitening, cache[0])
                full = covariance+direction@direction.T
                z = residual.ravel()
                values.append(-.5*(2*n*np.log(2*np.pi)+np.linalg.slogdet(full)[1]+z@np.linalg.solve(full, z)))
            maximum = max(values)
            expected = maximum+np.log(np.exp(np.array(values)-maximum).mean())
            assert actual[k, label] == pytest.approx(expected, abs=2e-10)


def test_mixture_is_joint_normalized_inference_not_average_class_posteriors():
    model, _ = make()
    scores = np.zeros((4, 6))
    scores[0, 0] = 8.
    scores[1:, 1] = 1.
    result = model.infer(scores)
    expected = np.exp(scores-scores.max())
    expected /= expected.sum()
    np.testing.assert_allclose(result["posterior"], expected.sum(axis=0))
    assert result["action"] == "nominal"
    assert sum(result["noise_posterior"]) == pytest.approx(1.)
    assert model.infer(scores, include_bias=False)["posterior"][5] == 0.


def test_zero_information_does_not_create_physical_evidence():
    model = FinitePriorResidualBank(np.zeros((8, 2)), np.zeros((8, 2, 7)), np.zeros((8, 2, 2)), np.eye(2))
    result = model.infer(model.log_likelihoods(np.zeros((8, 2))))
    np.testing.assert_allclose(np.array(result["posterior"])[[0, 1, 2, 3, 5]], result["posterior"][0])
    assert result["action"] == "reject"


def test_invalid_windows_models_and_indices_rejected():
    model, _ = make()
    with pytest.raises(ValueError):
        model.log_likelihoods(np.zeros((4, 2)))
    with pytest.raises(ValueError):
        model.infer(np.zeros((4, 6)), noise_indices=[0, 0])
    with pytest.raises(ValueError):
        model.infer(np.full((4, 6), np.nan))
    with pytest.raises(ValueError):
        model.infer(np.zeros((4, 6)), reject_cost=-1)
