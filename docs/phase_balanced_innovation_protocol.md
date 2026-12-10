# Phase-balanced current innovation: conditional prerequisite and training replay

Registered2026-10-06 BEFORE outcomes. Separate variant; all earlier frozen
sources/raw remain untouched. No new controller, new seeds, holdout or hardware.

## Conditional Algebra (Not A Physical Voltage-Bias Theorem)

Let whitened phase residual f(phi)=b+g(phi) be a stationary2pi-periodic function
with g(phi+pi)=-g(phi). Then its uniform-phase mean is b and its antipodal mean
(f(phi)+f(phi+pi))/2=b, irrespective of phase sampling density. This holds for
arbitrary continuous odd harmonics in the EXACT continuous function, not
arbitrary unresolved harmonics of finite sampled data. Estimated rotor-FLUX
phase is not mechanical shaft angle. EKF current residual is not voltagebias.

For f in C2 with known norm(f''(phi))<=H, cyclic linear interpolation on exact
phase nodes with gaps h_i has integrated mean error at most
H*sum(h_i^3)/(24*pi) <= H*h_max^2/12. Proof: norm(f-I_f) on one segment is
bounded by H*(phi-a)*(b-phi)/2; integrating gives H*h_i^3/12, summing and
dividing by2pi gives the bound. Convex interpolation/positive trapezoidal
weights mean bounded node contamination <=eta adds <=eta to mean error.
Known phase error <=epsilon and true-phase Lipschitz K add <=K*epsilon.
Temporal variation must be separately bounded; stationary mapping otherwise
fails. NoiseR alone supplies NONE of H/eta/K/epsilon/temporal bounds.
No data-derived curvature certificate or Gaussian95% confidence substituted.

## New Measurable Diagnostic

Keep frozen sample extraction: measuredcurrent minus timestamp-prior current,
estimatedfluxphase at SAMPLE timestamp, fixed sensorR whitening, every10th step,
fluxnorm>=.02Wb,100ms blocks. Both estimators share exactly the same samples and
command history on the original joint10 fixed80 loop. Merge identical modulo2pi
phase nodes by average innovation, sort nodes, interpolate periodically.
New primary phaseDC is EXACT trapezoidal integral of cyclic linear interpolant,
not quadrature on chosen48grid. The48uniform nodes serve antipodal even/odd RMS
SECONDARY diagnostics only; do not select a favorable score after outcomes.

Accept only >=60 samples, >=3distinct phases, max circular gap<=pi/6(30deg).
Otherwise ABSTAIN, never zero. Keep100ms window/17window[.8,2.5)s primary median
norm of phaseDC and >=80%coverage/all17 represented. Fixed maxgap choice is
geometric coverage, NOT a guarantee without smoothness/bandwidth assumptions.
Full-cycle timevariation/merging across turns may corrupt phase statistics.

## Prerequisites Before Motor Replay

Synthetic registered grid: odd harmonics1/3/5/9, density strengths0/.3/.6/.85
w=(1+c*cos(n*phi))/(2pi),100quantile samples, sensor covariance from the original
anisotropic calibration. Fixed zeroDC and fixed b=[.2,-.1] each (32cases).
Measure actual vector mean error vs truewhitenedb, frozen harmonic-intercept
error, known derivative bound, gap/coverage, antipodal defect, reference noise
free samples. Harmonic1 is an exactly representable LS baseline, may beat new
interpolation; report it too. Exact mathematical/synthetic truth EVALUATION only.

Primary artifact-repair prerequisite: old cos3/density.6/identityR counterexample
intercept.3 versus new integral; require >=90%reduction and conditional curvature
bound satisfied. This is a deterministic analytic comparison, NOT statistical
motor-control improvement. Tests include constantrecovery, evenharmonicnotodd,
phasewrap/rotation/reversal, duplicatephases, irregularcoverage, missingdata,
anisotropicwhitening and additive bounded-contaminationbound.

Explicit adversarial scope: odd13harmonic on13equallyspaced distinct phases,
repeated8times, can sample as constant1 and fool gapgate. Record this unresolved
alias; do not claim exact arbitrary-odd cancellation in finite data. Curvature
bound should be too large to give false assurance. Slowlytimevarying odd signal
and phasewarp are reported descriptive stress; no promised motor identifiability.
Fixed stress examples on originalcos3/density.6/identityR: amplitude ramp1->1.04
over100samples (extra boundednodecontamination.04); estimatedphase warp
phi_hat=phi+.05*sin(3phi) (Lipschitz3, extra bound.15). Report both nonzero residual
DCs and conditional augmented bounds. These are known toy bounds, not inferred
motor confidence. Neither stress chosen as a motor detection threshold.

## Training Replay / Comparisons

All72 consumed108204--108209 x4cases x3distortions, original2.5s noisy joint10
fixed80. Frozen harmonic statistic and new statistic computed on same priors.
All eight historical controller metrics must match rtol1e-9/atol1e-10. Repeated
oldwindow/score summaries must exactly match prior diagnostic (runtimeexcluded).
Failures preserved, any incomplete/identity mismatch scores ineligible. Keep
all windows and gaps/bound factors, no truedata supplied to algorithm.

Same prespecified diagnostic gate as old: all72complete/identity/coverage,
primarydegradedcases drift/composite sixseed jointdifference
max(none,current_sign)-constant; two-test sign/Holm alpha.05; allfourcases
AUROCconstant-vs-both>=.75. Missing score means no survivor analysis. Tests on
reused training seeds exploratory only, NOT fresh independent confirmation.
No threshold tuning, adaptivewindowextension or relaxedcoverage after outcomes.
Newseeds0,final110200--110219/99200--99219 LOCKEDUNOPENED.

Later actual controller must compare against fixed joint10/joint12 and appropriate
disturbance observer with causal common-input parallel observers and bumplessPI.
Neither this phase balancing nor antipodal cancellation presumed novel. Current
model averagedlinear isotropic, no actualPWMgates/deadtime/saturation.80Hz is
flux-reference modulation, not PWMcarrier. No shaft-angle/efficiency/deploy claim.
