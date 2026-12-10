# Prospective eight-seed check of one frozen candidate

2026-10-06, registered AFTER pilot107200--107201 and BEFORE107202--107209.
Freeze ONE operational candidate for every case: ramp100ms + finite80Hz5%flux
reference + estimated1.25A voltage projection/anti-windup. No case-dependent
frequency or true state. Same preceding motor/noise/load/observer and budgets.
No tuning/selection on these eight new seeds. LOCKED110200--110219 untouched.

Seven cells x4cases x8new seeds =224 trajectories, all2.5s/100us:
candidate ramp80on; candidate-ablation ramp80off; common projected fixed
references none0/ramp0/none10/none40/none80. All current-reference1.25A;
predicted limit1.25A, measured research envelope1.35A. No thresholds weakened.
The equally excited none80 reference separates the additional fast burst from
the slow flux excitation; a no-modulation comparison alone cannot prove a new
law. Include every cell/failure, raw traces, one-step residuals and host timing.

Primary compare candidate to BOTH fixed unmodulated references per degraded
case: >=20%mean denseMAE benefit, nominal deterioration<=10%; same lateMAE<=+5%,
peak<=+5%,copper<=+1%,torqueSD<=+10%,flux<=+5%, no measured1.35A/2.8A breach,
infeasibility/clipping/numericalfailure. Report ALL stronger excited references
individually as well. Never choose a different candidate after reading results.
Paired seed bootstrap20000resamples, fixedanalysis RNG121602; use97.5% intervals
for the two primary degraded-case ratios (conservative per-case coverage).
Seeds, not time samples or the seven correlated arms, are statistical units.
Bootstrap intervals with only8seeds are exploratory; no universal/novelty,
posterior-calibration, hardware-safety or final confirmation assertion.
