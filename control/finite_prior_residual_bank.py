"""Normalized current-window likelihoods with finite anchor-state uncertainty."""

from dataclasses import replace
import math

import numpy as np

from control.current_residual_evidence import temporal_whiten
from control.current_residual_sensitivity import predicted_current_sensitivity


LABELS = ("nominal", "load", "rs", "joint", "impulse", "model_bias")
NOISE_BANK = ((0., 1.), (0., 1.5), (.6, 1.), (.6, 1.5))


def logsumexp(value, axis=None):
    value = np.asarray(value, dtype=float)
    maximum = np.max(value, axis=axis, keepdims=True)
    result = maximum+np.log(np.sum(np.exp(value-maximum), axis=axis, keepdims=True))
    return float(result.ravel()[0]) if axis is None else np.squeeze(result, axis=axis)


def model_bias_directions(estimated, voltages, dt, motor):
    """Nominal finite differences for Rr (10%) and Lm (5%), not actual errors."""
    directions = []
    for name, scale in (("rr", .10*motor.rr), ("lm", .05*motor.lm)):
        epsilon = scale*1e-3
        values = []
        for sign in (1., -1.):
            change = sign*epsilon
            if name == "rr":
                varied = replace(motor, rr=motor.rr+change)
            else:
                varied = replace(motor, lm=motor.lm+change,
                                 ls=motor.ls+change, lr=motor.lr+change)
            prediction, _ = predicted_current_sensitivity(estimated, voltages, dt, varied)
            values.append(prediction)
        directions.append((values[0]-values[1])*scale/(2.*epsilon))
    return np.stack(directions, axis=2)


class FinitePriorResidualBank:
    def __init__(self, predicted, sensitivity, bias_directions, covariance, *,
                 nuisance_sd=(.005, .005, .001, .001, .2),
                 target_sd=(.05, 1.), impulse_sd=.5, noise_bank=NOISE_BANK):
        self.predicted = np.asarray(predicted, dtype=float).copy()
        s, bias = np.asarray(sensitivity, dtype=float), np.asarray(bias_directions, dtype=float)
        sd, targets = np.asarray(nuisance_sd, dtype=float), np.asarray(target_sd, dtype=float)
        if (self.predicted.ndim != 2 or self.predicted.shape[1] != 2 or len(self.predicted) < 2
                or not np.all(np.isfinite(self.predicted)) or s.shape != (*self.predicted.shape, 7)
                or bias.shape != (*self.predicted.shape, 2) or not np.all(np.isfinite(s))
                or not np.all(np.isfinite(bias)) or sd.shape != (5,) or targets.shape != (2,)
                or np.any(sd <= 0) or np.any(targets <= 0)
                or not np.all(np.isfinite(sd)) or not np.all(np.isfinite(targets))
                or not math.isfinite(impulse_sd) or impulse_sd <= 0):
            raise ValueError("invalid predictions, directions or finite prior scales")
        self.noise_bank = tuple(noise_bank)
        if not self.noise_bank:
            raise ValueError("nonempty noise bank required")
        self.components = []
        r = np.asarray(covariance, dtype=float)
        n = len(self.predicted)
        for rho, scale in self.noise_bank:
            if not math.isfinite(scale) or scale <= 0:
                raise ValueError("positive finite noise SD scale required")
            scaled_r = r*scale**2
            h = temporal_whiten(s, scaled_r, rho).reshape(2*n, 7)
            b = temporal_whiten(bias, scaled_r, rho).reshape(2*n, 2)
            nuisance = h[:, :5]*sd
            physical = h[:, 5:7]*targets
            # Finite nuisance priors stay inside every class covariance.
            models = [self.cache(nuisance), self.cache(np.column_stack((nuisance, physical[:, 0]))),
                      self.cache(np.column_stack((nuisance, physical[:, 1]))),
                      self.cache(np.column_stack((nuisance, physical))),
                      self.cache(np.column_stack((nuisance, b)))]
            impulse = []
            for index in range(n):
                direction = np.zeros((n, 2, 2))
                direction[index] = np.eye(2)*impulse_sd
                whitened = temporal_whiten(direction, scaled_r, rho).reshape(2*n, 2)
                impulse.append(self.cache(np.column_stack((nuisance, whitened))))
            # det(T_AR1 kron R) = det(R)^N (1-rho^2)^(2(N-1)).
            noise_logdet = n*np.linalg.slogdet(scaled_r)[1]+2*(n-1)*math.log(1.-rho**2)
            self.components.append(dict(rho=rho, covariance=scaled_r,
                noise_logdet=noise_logdet, models=models, impulse=impulse))

    @staticmethod
    def cache(direction):
        gram = np.eye(direction.shape[1])+direction.T@direction
        factor = np.linalg.cholesky(gram)
        return (direction, np.linalg.solve(factor.T, np.linalg.solve(factor, np.eye(len(gram)))),
                float(2.*np.log(np.diag(factor)).sum()))

    @staticmethod
    def lowrank_correction(z, cached):
        direction, inverse, logdet = cached
        b = direction.T@z
        return .5*float(b@inverse@b)-.5*logdet

    def log_likelihoods(self, measured):
        measured = np.asarray(measured, dtype=float)
        if measured.shape != self.predicted.shape or not np.all(np.isfinite(measured)):
            raise ValueError("finite measured history matching prediction required")
        residual = measured-self.predicted
        scores = []
        for component in self.components:
            z = temporal_whiten(residual, component["covariance"], component["rho"]).ravel()
            base = -.5*(len(z)*math.log(2.*math.pi)+component["noise_logdet"]+float(z@z))
            physical = [base+self.lowrank_correction(z, model) for model in component["models"]]
            impulses = [base+self.lowrank_correction(z, model) for model in component["impulse"]]
            impulse_score = logsumexp(impulses)-math.log(len(impulses))
            scores.append(physical[:4]+[impulse_score, physical[4]])
        result = np.asarray(scores)
        if not np.all(np.isfinite(result)):
            raise FloatingPointError("nonfinite window likelihood")
        return result

    def infer(self, likelihoods, *, noise_indices=None, include_bias=True, reject_cost=.4):
        values = np.asarray(likelihoods, dtype=float)
        if values.shape != (len(self.components), 6) or not np.all(np.isfinite(values)):
            raise ValueError("finite noise-by-class likelihood grid required")
        if not math.isfinite(reject_cost) or not 0 <= reject_cost <= 1:
            raise ValueError("reject cost must be in [0,1]")
        indices = list(range(len(self.components))) if noise_indices is None else list(noise_indices)
        if (not indices or len(indices) != len(set(indices))
                or any(not isinstance(i, int) or not 0 <= i < len(self.components) for i in indices)):
            raise ValueError("unique valid noise model indices required")
        classes = list(range(6 if include_bias else 5))
        joint = values[np.ix_(indices, classes)]-math.log(len(indices))-math.log(len(classes))
        weights = np.exp(joint-logsumexp(joint))
        posterior = np.zeros(6)
        posterior[classes] = weights.sum(axis=0)
        winner = int(np.argmax(posterior))
        action = LABELS[winner] if 1.-posterior[winner] < reject_cost else "reject"
        return dict(action=action, posterior=posterior.tolist(),
                    noise_posterior=weights.sum(axis=1).tolist())
