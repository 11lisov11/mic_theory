# Frozen diagnostic protocol: leakage mismatch versus useful excitation

Date2026-10-06. Sequential hypothesis formed AFTER the48trial input-selection
pilot100200--100201:4V equal-budget probing worsened degraded-case speed control,
despite reducing its local information objective. Do not edit or reframe that
frozen result. Cyclic information selection was worse than fixed d-axis.

H: an omitted leakage-inductance degree of freedom causes probing to misattribute
fast current response to Rs/Rr/Lm/speed. Allow a single common positive leakage
scale while preserving nominal stator/rotor leakage ratio, then test whether
fixed d-axis probing becomes helpful beyond an equally strong unprobed adaptive
observer. This is an identification/model-mismatch ablation, NOT novel control
or a complete causal proof of every prior degradation.

New estimated state10: current2/flux2/speed/load/logRs/logRr/logLm/logLeakage.
Ls=Lm+exp(logLeakage)*nominalLls; Lr=Lm+exp(logLeakage)*nominalLlr.
Positive inductance matrix; analytic full continuous/RK4 state Jacobians,
Joseph covariance. Same parameter priorSD.2/density1e-5/logbound+/-.7/loadQ.01.
Same directly coupled FOC and same timestamp replay/robust current correction.
Only additional freedom is leakage; no real leakage/plant state passed to policy.
The .85Lm/1.2leakage stress family happens to fit this common-scale representation;
explicitly report this model-family limitation and do not imply universal validity.

32trajectories:4cases x2fresh common seeds101200--101201 x4arms:
joint9_none,joint10_none,joint9_d_axis,joint10_d_axis. JSON seed-field search found
these seeds unconsumed. Future101202--101209 training; confirmation110200--110219
still locked and unused. Duration2.5s,current2.8A,torque.6Nm,Vdc325V,Ts100us.
Use frozen external plant/loop/noise/loads/dropouts/delay/quantization.

Fixed d-axis4V word/20ms admission is the frozen prior probe controller with the
same .005Nm mean/.03Nm RMS incremental torque and2.6A predicted current thresholds.
For forecasts only, snapshot estimated CURRENT controller motor as the nominal
motor and set the proxy log3 tozero: this exactly represents its point estimate
without dropping its newly estimated leakage. No information selector is used
in this ablation; it would need a NEW four-parameter nuisance-projected formulation.
Runtime voltage clipping and realized input-energy accounting remain unchanged.

Primary within-new-model comparator: joint10_d_axis versus joint10_none.
Also report all four arms and old-model contrasts. Practical screen:>=20% speed
MAE reduction in both drift/composite against joint10_none; peak<=+5%, torqueSD
<=+10%, copper<=+1%; nominalMAE<=+10%; all candidate trajectories complete and
no2.8A breaches. Also compare joint10_none against strong joint9_none, separately.
No winner may be selected solely by comparing corrected-model probe to a knowingly
misspecified-model probe. Two seeds only; no statistical confirmation. Actual
parameter estimates/errors are diagnostics/metrics only, never a policy input.

No hardware/switching-level/absolute shaft-angle/novelty claim. Do not tune this
pilot after seeing outcomes or consume held-out seeds to rescue a failed screen.
