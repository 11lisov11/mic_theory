# Registered pilot: control-relevant spectral block selection

2026-10-06 BEFORE new seeds108200--108201 (range108200--108209 reserved, checked
unused). Final confirmation110200--110219/older99200--99219 remain UNOPENED.
Hypothesis: a causal four-target command-risk selector can outperform the strong
fixed80Hz reference, not merely an unmodulated weak reference.

Six arms fixed0/10/40/80/adaptive_information/adaptive_command x4frozen physical
cases x2fresh common seeds =48trajectories,2.5s/100us. Every arm has NO fastburst,
same joint10 observer/RsQ1e-5/torque.6Nm/reference current1.25A and predicted-current
projection1.25A, with the same anti-windup. Actual research envelope1.35A.
Nonzero arms excite flux reference5% of.35Wb from300--1300ms in TEN complete
100msblocks;10/40/80Hz each has whole cycles perblock and identical zero mean,
amplitude and squared-reference budget(.0000153125Wb2s/block). Phase restarts at
zero perblock; fixed-frequency commands must recover the frozen constant-frequency
reference. No case-dependent scheduling or true mechanical angle/state/parameters.

At each block boundary adaptive arms simulate each candidate from COPIED live
current-derived estimated10 and motor. Current commanded speed reference is
held throughout the100ms preview: NO actual future disturbances/reference/truth.
Parameters fixed in preview; current/speed PI and projected-voltage anti-windup
cloned; no future measurement or EKF correction assumed. The REALIZED ESTIMATED
postfilter/converter-drop voltage plan feeds four-target current sensitivities.
All future samples are hypothetically available with live calibratedR: dropouts/
NIS/delay effects are NOT predicted or claimed calibrated.

Data-only initial-state/voltagebias/currentoffset nuisance projection precedes
an identity target prior (four log scales.2), NOT the undercovered live covariance.
Information arm minimizes trace(P); command arm minimizes trace(G P G^T), where
G is a finite-difference4target FINAL projected voltage derivative on a cloned
endpoint FOC, with its integrated states held fixed. This is LOCAL COMMAND risk,
NOT true closed-loop tracking risk. No live state/P/Q/integrator mutation during
planning. Exact score ties prefer80Hz. Infeasible forecasts are retained/rejected;
no feasible candidate => explicit simulated supervisor stop, never unsafe fallback.

Freeze all candidate/gate/score settings before trials; no post-hoc cost weights.
Primary >=20%mean denseMAE benefit over FIXED80Hz in BOTH drift/composite cases,
nominal<=10%deterioration, lateMAE<=+5%,peak<=+5%,copper<=+1%,torqueSD<=+10%,
actualflux<=+5%, no1.35A/2.8A/clipping/numerical/infeasibility. Keep every fixed
reference and adaptive-information ablation on commonseed pairing. All failures
retained; no holdout selection to rescue an adverse pilot. Record perblock plans,
choices, information/control proxy, whole reference budgets, timing, actual
speed/current/copper/flux/torque metrics and prediction residuals (EVALUATION ONLY).
Two-seed pilot is NOT statistical confirmation or novelty proof; if it passes,
freeze and register fresh prospective validation before opening confirmation.
One averaged linear fitted motor family only; no hardware/MCU timing/physical
current guarantee, no efficiency claim from copper proxy alone.
