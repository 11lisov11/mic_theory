"""Current-only causal harmonic diagnostic; not a switching/safety certificate."""

import math

import numpy as np


class InnovationSymmetry:
    """Fixed 100 ms blocks, using timestamp-prior flux phase and fixed sensor R."""

    def __init__(self, covariance):
        r = np.asarray(covariance, dtype=float)
        if r.shape != (2, 2) or not np.all(np.isfinite(r)) or not np.allclose(r, r.T):
            raise ValueError('finite symmetric sensor covariance required')
        self.whitening = np.linalg.solve(np.linalg.cholesky(r), np.eye(2))
        self.block = None
        self.samples = []
        self.windows = []
        self.last_sample = -1
        self.last_received = -1

    def observe(self, *, sample_index, received_index, measured_current, prior_current, prior_flux):
        if (type(sample_index) is not int or type(received_index) is not int
                or sample_index < 0 or sample_index <= self.last_sample or received_index < sample_index
                or received_index < self.last_received):
            raise ValueError('unique chronological causal sample required')
        arrays = [np.asarray(v, dtype=float) for v in (measured_current, prior_current, prior_flux)]
        if any(v.shape != (2,) or not np.all(np.isfinite(v)) for v in arrays):
            raise ValueError('finite measured/estimated two-vectors required')
        measured, predicted, flux = arrays
        block = sample_index//1000
        if self.block is not None and block != self.block:
            self._close(received_index)
        self.block = block
        self.last_sample = sample_index
        self.last_received = received_index
        if sample_index % 10 == 0 and np.linalg.norm(flux) >= .02:
            phase = math.atan2(flux[1], flux[0])
            self.samples.append((phase, self.whitening@(measured-predicted)))

    def _close(self, received_index):
        start = self.block*.1
        result = dict(start_s=start, end_s=(self.block+1)*.1,
            available_at_s=received_index*.0001, samples=len(self.samples),
            accepted=False, reason='insufficient_samples', phase_bins=0,
            design_condition=None, even_norm=None, odd_rms=None, even_fraction=None,
            unexplained_rms=None)
        if received_index < (self.block+1)*1000:
            result['reason'] = 'incomplete_window'
        elif len(self.samples) >= 60:
            phase = np.array([s[0] for s in self.samples])
            values = np.array([s[1] for s in self.samples])
            design = np.column_stack((np.ones(len(phase)), np.cos(phase), np.sin(phase)))
            occupied = len(np.unique(np.floor((phase+np.pi)/(2*np.pi)*12).astype(int)%12))
            condition = float(np.linalg.cond(design))
            result.update(phase_bins=occupied, design_condition=condition if np.isfinite(condition) else None)
            if occupied < 10 or not np.isfinite(condition) or condition > 10.:
                result['reason'] = 'insufficient_phase_coverage'
            else:
                coefficient = np.linalg.lstsq(design, values, rcond=None)[0]
                even = float(np.linalg.norm(coefficient[0]))
                odd = float(np.sqrt(.5*np.sum(coefficient[1:]**2)))
                unexplained = float(np.sqrt(np.mean(np.sum((values-design@coefficient)**2, axis=1))))
                result.update(accepted=True, reason=None, even_norm=even, odd_rms=odd,
                    even_fraction=even**2/(even**2+odd**2) if even**2+odd**2 > 0 else 0.,
                    unexplained_rms=unexplained)
        self.windows.append(result)
        self.samples = []

    def finish(self, *, received_index):
        if type(received_index) is not int or received_index < self.last_received:
            raise ValueError('causal finish time required')
        if self.block is not None:
            self._close(received_index)
            self.block = None
        return self.windows


def run_score(windows):
    """Fixed evaluation interval; absent/poor excitation means abstention, not zero."""
    relevant = [w for w in windows if w['start_s'] >= .8-1e-12 and w['end_s'] <= 2.5+1e-12]
    accepted = [w for w in relevant if w['accepted']]
    coverage = len(accepted)/17
    blocks = [round(w['start_s']*10) for w in relevant]
    eligible = len(relevant) == 17 and set(blocks) == set(range(8, 25)) and coverage >= .8
    result = dict(eligible=eligible, accepted_windows=len(accepted), expected_windows=17,
        coverage=coverage, score=None, supplemental_even_fraction=None)
    if eligible:
        result['score'] = float(np.median([w['even_norm'] for w in accepted]))
        result['supplemental_even_fraction'] = float(np.median([w['even_fraction'] for w in accepted]))
    return result
