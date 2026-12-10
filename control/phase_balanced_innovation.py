"""Phase-balanced current-only diagnostic; conditional interpolation, no certificate."""

import numpy as np

from control.current_innovation_symmetry import InnovationSymmetry


def phase_statistics(*, estimated_phase, whitened_innovation):
    phase = np.asarray(estimated_phase, dtype=float)
    values = np.asarray(whitened_innovation, dtype=float)
    if (phase.ndim != 1 or values.shape != (len(phase), 2)
            or not np.all(np.isfinite(phase)) or not np.all(np.isfinite(values))):
        raise ValueError('finite estimated phases and measured-current innovations required')
    result = dict(accepted=False, reason='insufficient_samples', samples=len(phase),
        unique_phases=0, max_gap_rad=None, interpolation_bound_factor=None,
        phase_dc_vector=None, phase_dc_norm=None, paired_even_rms=None, paired_odd_rms=None)
    if len(phase) < 60:
        return result
    phase = np.mod(phase, 2*np.pi)
    # Repeated phases have equal-valued interpolation nodes, averaged causally.
    unique, inverse, counts = np.unique(phase, return_inverse=True, return_counts=True)
    sums = np.zeros((len(unique), 2))
    np.add.at(sums, inverse, values)
    nodes = sums/counts[:, None]
    result['unique_phases'] = len(unique)
    gap = np.diff(np.r_[unique, unique[0]+2*np.pi])
    max_gap = float(np.max(gap))
    result.update(max_gap_rad=max_gap, interpolation_bound_factor=float(np.sum(gap**3)/(24*np.pi)))
    if len(unique) < 3 or max_gap > np.pi/6+1e-12:
        result['reason'] = 'insufficient_phase_coverage'
        return result
    next_nodes = np.roll(nodes, -1, axis=0)
    dc = np.sum(.5*(nodes+next_nodes)*gap[:, None], axis=0)/(2*np.pi)
    # The primary mean is the EXACT integral of the cyclic linear interpolant.
    # 48-grid antipodal sums are secondary diagnostics, not quadrature for DC.
    grid = np.arange(48)*(2*np.pi/48)
    extended_phase = np.r_[unique[-1]-2*np.pi, unique, unique[0]+2*np.pi]
    extended_values = np.vstack((nodes[-1], nodes, nodes[0]))
    interpolated = np.column_stack([np.interp(grid, extended_phase, extended_values[:, j]) for j in range(2)])
    opposite = np.roll(interpolated, 24, axis=0)
    even, odd = .5*(interpolated+opposite), .5*(interpolated-opposite)
    result.update(accepted=True, reason=None, phase_dc_vector=dc.tolist(), phase_dc_norm=float(np.linalg.norm(dc)),
        paired_even_rms=float(np.sqrt(np.mean(np.sum(even**2, axis=1)))),
        paired_odd_rms=float(np.sqrt(np.mean(np.sum(odd**2, axis=1)))))
    return result


class PhaseBalancedInnovation(InnovationSymmetry):
    """Read-only shared samples for frozen first-harmonic and new phase estimators."""

    def __init__(self, covariance):
        super().__init__(covariance)
        self.phase_windows = []

    def _close(self, received_index):
        samples = self.samples.copy()
        block = self.block
        super()._close(received_index)
        result = phase_statistics(estimated_phase=[s[0] for s in samples],
            whitened_innovation=np.array([s[1] for s in samples]).reshape(-1, 2))
        result.update(start_s=block*.1, end_s=(block+1)*.1, available_at_s=received_index*.0001)
        if received_index < (block+1)*1000:
            result.update(accepted=False, reason='incomplete_window', phase_dc_vector=None,
                phase_dc_norm=None, paired_even_rms=None, paired_odd_rms=None)
        self.phase_windows.append(result)


def phase_run_score(windows):
    relevant = [w for w in windows if w['start_s'] >= .8-1e-12 and w['end_s'] <= 2.5+1e-12]
    accepted = [w for w in relevant if w['accepted']]
    blocks = [round(w['start_s']*10) for w in relevant]
    eligible = len(relevant) == 17 and set(blocks) == set(range(8, 25)) and len(accepted)/17 >= .8
    return dict(eligible=eligible, expected_windows=17, accepted_windows=len(accepted), coverage=len(accepted)/17,
        score=float(np.median([w['phase_dc_norm'] for w in accepted])) if eligible else None)
