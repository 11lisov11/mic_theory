# Measurement co-design hypotheses, not novelty claims

2026-10-06. User asked for unusual combinations rather than simply adding AI
to an existing controller. Every item below has a falsifiable mechanism and
a cost-matched baseline. "No one combined these" is NOT established by this
ledger; primary literature and experimental comparisons are still required.

## H1: state sensing plus physical/sensor self-calibration

Change ADC timing, not motor voltage. Optimize the worst target posterior
variance together with normalized uncertainty of Rs/Rr/saturation and sensor
settling amplitudes. A measurement that is not immediately best for speed/flux
may help distinguish a sensor artifact from real motor evolution. Test with
unchanged SVM, same sample count, unknown sensor decay/parameter drift and
strong trained fixed timing. This is the implemented calibration_greedy arm,
weight 0.15 fixed before confirmation 93200--93299. It is not presumed better
than state-only timing; the estimator already accounts for nuisance covariance,
so an explicit calibration term may be redundant or harmful.

## H2: nuisance-null temporal current contrasts

Choose times and a covariance-whitened temporal weighting whose first-order
response to resistance/settling uncertainty is zero, while preserving speed
or flux sensitivity. Unlike relying on a narrow prior, this asks whether the
data retain target information after nuisance projection. Compare to finite-
prior Bayesian timing/update on fresh holdouts. If the projected target rank
vanishes, the method must admit insufficient information; it cannot fabricate
an encoder signal. Potential price: contrast amplification of noise and weaker
state information. Standard projection/robust experimental design are known;
the application/constraints must earn any claimed contribution.

## H3: coded ADC aperture with fixed acquisition budget

Vary aperture lengths and timestamps, not inverter energy. Near-linear motor
evolution and exponential sensor settling average differently over acquisition
windows, potentially making the sensor pole identifiable. Hold total sample-
and-hold occupancy and scalar-channel count equal, include exact averaged noise
covariance and real feasible windows. Benchmark strongest fixed widths/timing
and H1. Do not claim a gain from longer integration/fewer-noise samples bought
with extra acquisition time. Current stage has fixed 2 us aperture; H3 remains
prospective and needs separate seeds and hardware-feasibility assumptions.

## H4: bounded temporal coding against PWM-synchronous bias

Use a known balanced timing code over multiple ordinary PWM periods to change
sensor transient/aliasing signatures without changing useful voltage. Fit motor
state and sensor bias jointly with the exact timestamp ledger. Compare to fixed
synchronous timing at equal sample count/latency; include colored drift so
IID-noise whitening does not create false confidence. Plausible downside: more
model/timestamp error, unequal effective latency or loss of causal control
bandwidth. Sampling dither/anti-aliasing are established ideas; novelty is open.

## Rejected shortcut: symmetry alone diagnoses all parameter drift

Rotating every input, output and covariance through the same exact C6 symmetry
gives equivalent model estimates even when a scalar resistance prior is wrong.
An ensemble of such copies does not independently reveal that shared error.
Use symmetry for audit/calibration only when an explicit non-equivariant sensor
mechanism is present; do not manufacture disagreement or count rotated copies
as independent measurements.

## Evidence rules

No true shaft angle/speed/flux in working selectors. Use encoder truth only in
training/scoring. No claim of absolute angle in the symmetric energy model.
Use strongest trained fixed references, common disturbance paths, untouched
holdouts and trajectory-level uncertainty for overlapping windows. Report
coverage, failure counts, computation and acquisition latency, not only an
average error reduction. Integrate with causal EKF/FOC only after a meaningful
cost-matched sensing effect survives mismatched sensor/motor physics.
