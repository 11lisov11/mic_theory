"""Causal window evidence for load/Rs residuals and one current-sensor impulse.

Known voltage history and an anchor state estimate define the nominal window.
This host diagnostic is not connected to a deployed adaptation loop.
"""

import math

import numpy as np


LABELS = ("nominal", "load", "rs", "joint", "impulse")


def temporal_whiten(values, covariance, rho):
    """Stationary AR(1) covariance R: first sample keeps its stationary scale."""
    result = np.asarray(values, dtype=float).copy()
    if result.ndim not in (2, 3) or result.shape[1] != 2 or len(result) < 1 or not np.all(np.isfinite(result)):
        raise ValueError("finite (N,2) or (N,2,K) window required")
    r = np.asarray(covariance, dtype=float)
    if (r.shape != (2, 2) or not np.all(np.isfinite(r))
            or not np.allclose(r, r.T) or not math.isfinite(rho) or abs(rho) >= 1):
        raise ValueError("invalid covariance or AR coefficient")
    try:
        whitening = np.linalg.solve(np.linalg.cholesky(r), np.eye(2))
    except np.linalg.LinAlgError as error:
        raise ValueError("positive definite covariance required") from error
    result[1:] = (result[1:]-rho*result[:-1])/math.sqrt(1.-rho**2)
    return np.einsum("ij,nj->ni", whitening, result) if result.ndim == 2 else np.einsum("ij,njk->nik", whitening, result)


def decision(posterior, reject_cost=.4):
    p = np.asarray(posterior, dtype=float)
    if p.shape != (5,) or not np.all(np.isfinite(p)) or np.any(p < 0) or not np.isclose(p.sum(), 1.):
        raise ValueError("normalized five-class posterior required")
    if not math.isfinite(reject_cost) or not 0 <= reject_cost <= 1:
        raise ValueError("reject cost must be in [0,1]")
    index = int(np.argmax(p))
    return LABELS[index] if 1.-p[index] < reject_cost else "reject"


class WindowResidualEvidence:
    def __init__(self, predicted, sensitivity, covariance, scales, *, rho=0., impulse_std=.5):
        self.predicted = np.asarray(predicted, dtype=float).copy()
        s, scale = np.asarray(sensitivity, dtype=float), np.asarray(scales, dtype=float)
        if (self.predicted.ndim != 2 or self.predicted.shape[1] != 2 or len(self.predicted) < 4
                or not np.all(np.isfinite(self.predicted)) or s.shape != (*self.predicted.shape, 7)
                or not np.all(np.isfinite(s)) or scale.shape != (7,)
                or not np.all(np.isfinite(scale)) or np.any(scale <= 0)):
            raise ValueError("invalid nominal window or seven parameter scales")
        if not math.isfinite(impulse_std) or impulse_std <= 0:
            raise ValueError("positive impulse scale required")
        self.covariance, self.rho = np.array(covariance, dtype=float), rho
        h = temporal_whiten(s*scale, self.covariance, rho).reshape(-1, 7)
        nuisance = h[:, :5]
        u, values, _ = np.linalg.svd(nuisance, full_matrices=False)
        cutoff = max(nuisance.shape)*np.finfo(float).eps*values[0]
        self.rank = int(np.count_nonzero(values > cutoff))
        self.nuisance = u[:, :self.rank]
        self.targets = self.project(h[:, 5:7])
        self.dimension = h.shape[0]-self.rank
        self.smallest_singular = float(np.linalg.svd(self.targets, compute_uv=False)[-1])
        self.physical_models = [self.cache(self.targets[:, :1]), self.cache(self.targets[:, 1:]), self.cache(self.targets)]
        impulse_models = []
        for index in range(len(self.predicted)):
            basis = np.zeros((len(self.predicted), 2, 2))
            basis[index] = np.eye(2)*impulse_std
            direction = self.project(temporal_whiten(basis, self.covariance, rho).reshape(-1, 2))
            impulse_models.append(self.cache(direction))
        self.impulse_models = impulse_models

    def project(self, value):
        return value-self.nuisance@(self.nuisance.T@value)

    @staticmethod
    def cache(direction):
        gram = direction.T@direction
        _, logdet = np.linalg.slogdet(np.eye(gram.shape[0])+gram)
        return (direction, np.linalg.inv(np.eye(gram.shape[0])+gram),
                logdet, np.linalg.pinv(gram, rcond=1e-10), np.linalg.matrix_rank(direction))

    def score(self, residual, model, mode):
        direction, inverse, logdet, mle_inverse, rank = model
        projected = direction.T@residual
        if mode == "bayes":
            return .5*float(projected@inverse@projected)-.5*logdet
        return .5*float(projected@mle_inverse@projected)-.5*rank*math.log(self.dimension)

    def evaluate(self, measured, *, mode="bayes", reject_cost=.4, information_guard=False):
        value = np.asarray(measured, dtype=float)
        if value.shape != self.predicted.shape or not np.all(np.isfinite(value)):
            raise ValueError("measured window must match nominal window")
        if mode not in ("bayes", "bic_glrt"):
            raise ValueError("unknown evidence mode")
        residual = self.project(temporal_whiten(value-self.predicted, self.covariance, self.rho).ravel())
        scores = [0.]+[self.score(residual, model, mode) for model in self.physical_models]
        impulse_scores = np.array([self.score(residual, model, mode) for model in self.impulse_models])
        if mode == "bayes":
            maximum = impulse_scores.max()
            impulse_score = maximum+math.log(np.exp(impulse_scores-maximum).mean())
        else:
            impulse_score = float(impulse_scores.max())-math.log(len(impulse_scores))
        scores = np.array(scores+[impulse_score])
        posterior = np.exp(scores-scores.max())
        posterior /= posterior.sum()
        action = decision(posterior, reject_cost)
        guarded = information_guard and action in ("load", "rs", "joint") and self.smallest_singular < 1.
        if guarded:
            action = "reject"
        return dict(posterior=posterior.tolist(), action=action, information_guarded=bool(guarded),
                    weakest_scaled_sensitivity=self.smallest_singular,
                    posterior_is_bayesian=mode == "bayes")
