# Training-only current-innovation symmetry prerequisite

Registered 2026-10-06 before outcomes of this diagnostic. NOT a new control law,
not confirmation, no mechanical-angle signal, no novelty assertion. Motivation:
joint12 improves constant-bias tracking but regresses in some unbiased regimes;
its covariance ellipse is uncalibrated. Do not use that ellipse to select modes.

## Algebra And Limits

For a residual z(phi)=a0+ac*cos(phi)+as*sin(phi), the antipodal sum is 2*a0
and difference is 2*(ac*cos(phi)+as*sin(phi)). Fixed invertible sensor-noise
whitening preserves this decomposition. This is an exact algebraic statement
for that assumed harmonic residual, NOT a theorem that actual EKF innovations
have this form or identify the physical voltage bias. Feedback/adaptation may
cancel stationary innovations; load transients and unmodeled higher harmonics
may contaminate the DC component. Limited phase sweep makes components hard to
distinguish. A scalar DC magnitude is not a bias voltage estimate or calibrated
confidence/probability. Estimated rotor-FLUX phase is not shaft angle.

## Instrumentation (No Change To Command/Observer)

Rerun ONLY the consumed training seeds108204--108209 x4 original cases x3
original distortions under frozen fixed80 joint10,72 runs. Original noisy2.5s
startup/constraints/command/noise shared unchanged with historical joint10 arm.
Capture measured current minus timestamp PRIOR current immediately before the
same frozen replay correction. Phi=atan2(prior estimated rotorflux), sensorR
fixed to original anisotropic covariance, NOT time-varying adaptive stateP.
Use Cholesky whitening of sensorR only; dimensionless residuals, NOT independent
standard normal samples. No true state/speed/bias/distortion/case to diagnostic.
Wrapper/process-local instrumentation only; no live-control interface.

On sample-index multiples10 at100us nominal steps, take residual and phase if
estimated fluxnorm>=.02Wb. Fixed1000-step blocks (100ms). Fit both whitened axes
on [1,cos(phi),sin(phi)] by least squares. Accept only >=60 retained samples,
>=10of12 phase sectors, designcondition<=10. Otherwise ABSTAIN, never report
unobservable zero as no-bias confidence. Window available only after closure
using samples received so far; delayed samples use THEIR timestamp prior/phase.
Report all windows, skipped lowflux windows, coverage, unexplained RMS and
even/odd components. No posthoc outlier trimming or coverage threshold changes.

Run primary score = median accepted-window norm(a0) on [.8,2.5)s;17 windows.
Require >=80% accepted windows AND all17 windows represented. Any physical
failure/incomplete run or metric-identity mismatch makes run ineligible. Missing
score cannot count as zero or be omitted to obtain a favorable separation.
Even-energy fraction is SECONDARY descriptive, not selected in place of primary.

Hypothesis: constant error produces higher score than BOTH none and current_sign
for the SAME seed. In primary cases parameter_drift/composite record six joint
differences d=max(score_none,score_current_sign)-score_constant (negative win).
Use the existing six-seed sign test and TWO-test Holm family. Since seeds were
used in earlier research and hypothesis was prompted by those outcomes, pvalues
are exploratory diagnostics, NOT fresh independent confirmation. No time-window
pseudoreplication. No test if any required run is ineligible; no survivor tests.

Diagnostic gate: all72 runs complete and match historical frozen-arm metrics
rtol1e-9/atol1e-10; all72 score coverage eligible; primary both Holm p<=.05;
fixed primary-score pairwise AUROC>=.75 against BOTH nonconstant conditions in
EVERY case. AUROC is descriptive on training clusters; no confidence claim.
Failure rejects this diagnostic as sufficient for causal mode selection; no
automatic switching based on true labels, no parameter tuning after outcomes.

No NEW seed used. Final110200--110219/99200--99219 LOCKED UNOPENED. Same averaged
linear isotropic motor with fitted F2prior, not identifiable from nameplate alone.
80Hz is flux-reference modulation, not PWM carrier. No hardware commands. No
controller gain claim because the controller is deliberately identical. Later
decision rules need shared-voltage parallel observers, bumpless PI continuity,
appropriate disturbance-observer baseline and fresh prespecified validation.
