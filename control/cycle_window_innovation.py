"""Causal adaptive phase acquisition; empirical consistency is not certification."""

import math

import numpy as np

from control.phase_balanced_innovation import PhaseBalancedInnovation, phase_statistics, phase_run_score

SPANS = (1000, 2000, 3000, 4000, 5000, 6000)
ARMS = ('geometry', 'guarded')


def cycle_windows(*, observations, end_index, received_index):
    """Columns: sample index, received index, estimated phase, whitened innovation2."""
    data = np.asarray(observations, dtype=float).reshape(-1, 5)
    if (type(end_index) is not int or type(received_index) is not int
            or end_index < 0 or received_index < end_index or not np.all(np.isfinite(data))
            or np.any(data[:, :2] < 0) or np.any(data[:, :2] != np.floor(data[:, :2]))
            or np.any(data[:, 1] < data[:, 0]) or np.any(np.diff(data[:, 0]) <= 0)
            or np.any(np.diff(data[:, 1]) < 0) or np.any(data[:, 0] >= end_index)
            or np.any(data[:, 1] > received_index)):
        raise ValueError('complete chronological past observations and causal endpoint required')
    output = {arm: dict(accepted=False, reason='insufficient_phase_coverage', score=None,
        span_s=None, oldest_age_s=None, phase_dc_vector=None, discrepancy=None,
        tolerance=None, temporal_certified=False) for arm in ARMS}
    attempts = []
    for span in SPANS:
        if end_index < span:
            continue
        selected = data[data[:, 0] >= end_index-span]
        whole = phase_statistics(estimated_phase=selected[:, 2], whitened_innovation=selected[:, 3:5])
        attempt = dict(span_s=span*.0001, whole=whole, early=None, late=None,
            discrepancy=None, tolerance=None, guarded_accepted=False)
        age = float((received_index-selected[0, 0])*.0001) if len(selected) else None
        fresh = age is not None and age <= .601+1e-12
        if whole['accepted'] and fresh:
            if not output['geometry']['accepted']:
                output['geometry'].update(accepted=True, reason=None, score=whole['phase_dc_norm'],
                    phase_dc_vector=whole['phase_dc_vector'], span_s=span*.0001, oldest_age_s=age)
            early = selected[selected[:, 0] < end_index-span/2]
            late = selected[selected[:, 0] >= end_index-span/2]
            first = phase_statistics(estimated_phase=early[:, 2], whitened_innovation=early[:, 3:5])
            second = phase_statistics(estimated_phase=late[:, 2], whitened_innovation=late[:, 3:5])
            attempt.update(early=first, late=second)
            if first['accepted'] and second['accepted']:
                discrepancy = float(np.linalg.norm(np.array(first['phase_dc_vector'])-second['phase_dc_vector']))
                tolerance = .25+.1*max(first['phase_dc_norm'], second['phase_dc_norm'])
                attempt.update(discrepancy=discrepancy, tolerance=tolerance,
                    guarded_accepted=discrepancy <= tolerance)
                if discrepancy <= tolerance and not output['guarded']['accepted']:
                    output['guarded'].update(accepted=True, reason=None, score=second['phase_dc_norm'],
                        phase_dc_vector=second['phase_dc_vector'], span_s=span*.0001, oldest_age_s=age,
                        discrepancy=discrepancy, tolerance=tolerance)
        attempts.append(attempt)
    if output['geometry']['accepted'] and not output['guarded']['accepted']:
        output['guarded']['reason'] = 'insufficient_half_phase_coverage_or_temporal_disagreement'
    return dict(arms=output, attempts=attempts, available_at_s=received_index*.0001,
        evaluation_end_s=end_index*.0001)


class CycleWindowInnovation(PhaseBalancedInnovation):
    def __init__(self, covariance):
        super().__init__(covariance)
        self.observations = []
        self.cycle_windows = []

    def observe(self, **kwargs):
        super().observe(**kwargs)
        index, received = kwargs['sample_index'], kwargs['received_index']
        flux = np.asarray(kwargs['prior_flux'])
        if index % 10 == 0 and np.linalg.norm(flux) >= .02:
            innovation = self.whitening@(np.asarray(kwargs['measured_current'])-kwargs['prior_current'])
            self.observations.append([index, received, math.atan2(flux[1], flux[0]), *innovation.tolist()])

    def _close(self, received_index):
        end = (self.block+1)*1000
        start = self.block*.1
        super()._close(received_index)
        if received_index >= end:
            result = cycle_windows(observations=self.observations, end_index=end, received_index=received_index)
        else:
            result = dict(arms={a: dict(accepted=False, reason='incomplete_window', score=None,
                span_s=None, oldest_age_s=None, phase_dc_vector=None, temporal_certified=False) for a in ARMS}, attempts=[])
        result.update(start_s=start, end_s=end*.0001)
        self.cycle_windows.append(result)


def cycle_score(windows, arm):
    if arm not in ARMS:
        raise ValueError('registered acquisition arm required')
    adapted = [dict(start_s=w['start_s'], end_s=w['end_s'], accepted=w['arms'][arm]['accepted'],
        phase_dc_norm=w['arms'][arm]['score']) for w in windows]
    result = phase_run_score(adapted)
    relevant = [w['arms'][arm] for w in windows if w['start_s'] >= .8-1e-12 and w['end_s'] <= 2.5+1e-12]
    accepted = [w for w in relevant if w['accepted']]
    result.update(mean_span_s=float(np.mean([w['span_s'] for w in accepted])) if accepted else None,
        max_oldest_age_s=max((w['oldest_age_s'] for w in accepted), default=None),
        temporal_certified=False)
    return result
