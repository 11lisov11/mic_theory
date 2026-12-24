"""Amplitude-invariant Clarke convention. Research metadata only, never a trip setting."""
import math

# Frozen October comparisons only. Do not use these numbers for hardware protection.
OCTOBER_ALPHA_BETA_MARKER_A = 1.35
OCTOBER_DQ_COMMAND_BUDGET_A = 1.25


def sine_references(line_rms_a):
    """Balanced single-frequency steady state, delta load, no circulating current."""
    if not math.isfinite(line_rms_a) or line_rms_a <= 0:
        raise ValueError("positive finite catalogue line RMS required")
    return dict(line_rms_a=line_rms_a, line_sine_peak_a=math.sqrt(2)*line_rms_a,
                delta_winding_rms_a=line_rms_a/math.sqrt(3),
                delta_winding_sine_peak_a=line_rms_a*math.sqrt(2/3))


def pooled_rms(copper_j, resistance_ohm, duration_s):
    """sqrt(integral(i_a²+i_b²+i_c²)/(3T)), one constant R per phase.

    Use the resistance and currents of the SAME equivalent circuit.
    Also valid with zero sequence if copper_j includes all three currents.
    """
    if not all(math.isfinite(x) for x in (copper_j, resistance_ohm, duration_s)):
        raise ValueError("finite energy, resistance and duration required")
    if copper_j < 0 or min(resistance_ohm, duration_s) <= 0:
        raise ValueError("invalid energy, resistance or duration")
    return math.sqrt(copper_j/(3*resistance_ohm*duration_s))


def report_current(peak_ab_a, copper_j, rs_y_ohm, duration_s, *, complete):
    """Switched equivalent Y model. Leave incomplete and hardware decisions unknown."""
    if not math.isfinite(peak_ab_a) or peak_ab_a < 0:
        raise ValueError("invalid alpha-beta peak")
    return dict(current_basis="equivalent_y_line_amplitude_clarke_v2",
                peak_alpha_beta_a=peak_ab_a,
                line_rms_pooled_a=pooled_rms(copper_j, rs_y_ohm, duration_s) if complete else None,
                legacy_october_peak_above_marker=peak_ab_a > OCTOBER_ALPHA_BETA_MARKER_A,
                hardware_overcurrent=None)
