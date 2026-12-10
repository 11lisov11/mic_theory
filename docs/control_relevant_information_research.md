# Control-relevant information with state and sensor/converter confounding

2026-10-06. Isolated continuation after the causal adaptive-FOC confirmation.
The previous confidence heuristic did not improve direct parameter coupling.
This diagnostic tests why a small posterior covariance alone may be misleading.

## Derivation and implementation

`control/control_relevant_parameter_information.py` propagates current-response
tangents for the nine-state log-Rs/Rr/Lm model plus two constant input-voltage
errors. Two constant sensor-current offset columns are appended to measurements.
All RK4 tangent stages include the input derivative `I_2/L_sigma`; all13 columns
match independent central finite differences. The controller input is an
estimated state, not ground-truth speed/flux/angle. No hardware is operated.

For whitened parameter targets `A` and nuisance directions `B`, define
`A_perp=(I-U_B U_B^T)A`, `F=A_perp^T A_perp`. Here B includes all six initial
state directions, voltage error and current offset; its span is normalized
before a declared relative SVD rank test. This is a flat-nuisance *data-only*
matrix, not a finite nuisance prior masquerading as measured information.
Only after projection, use target prior `I_3` to form `P=(I_3+F)^-1`.

Cloned FOC instances compute local voltage-command sensitivity `G` with frozen
live integral states. Prior/conditional command-variance proxies are
`tr(GG^T)` / `tr(GPG^T)`. The relevant target is not necessarily the smallest
parameter covariance: a weakly observable direction can be nearly irrelevant
to the immediate command, and conversely a command-relevant direction can be
strongly confounded. This is a local mathematical proxy, not speed RMSE proof.

Direct checks: zero excitation creates zero parameter information; raising R
weakens information; adding nuisance directions cannot strengthen F; invertible
nuisance reparameterization preserves F; rotating all output/covariance/command
maps together preserves F and the trace. No apparent gain may come merely from
choosing a favored alpha-beta frame. Unknown absolute mechanical angle remains
unobservable in the underlying symmetric model.

## Completed deterministic audit

`tools/audit_control_relevant_information.py` evaluates36 synthetic anchors:
speeds0/3/150rad/s, horizons2/10/40ms, ordinary averaged rotating voltage and
three16V zero-mean averaged perturbations. Predicted current peaks and equal
added voltage-energy budgets are recorded. These are NOT Monte Carlo control
trials, not causal observed anchors and not legal/torque-equivalent PWM proofs.

At150rad/s over40ms, ordinary drive's weakest normalized parameter-information
eigenvalue falls from1.19303 (assuming current/voltage biases known) to.00728238
(biases treated as nuisance): about164times smaller. This is an important
confounding mechanism, not a164times improvement in any physical drive metric.

At3rad/s/40ms all weak-direction eigenvalues remain below.005 even with the
tested two-axis excitations. This blocks an inference that all three parameters
are accurately identified. The cyclic/paired-axis plans lower the local command
variance proxy vs one-axis probing at equal added voltage budget, but they also
change the actual current trajectory. At3rad/s/40ms predicted peaks are1.1458A
(one axis),1.1826A(paired),1.2074A(cyclic), versus.9261A ordinary. No practical
closed-loop winner is declared on the basis of these proxies.

The frozen protocol and SHA256-tagged JSON/CSV/report are under
`docs/control_relevant_information_protocol.md` and
`experiments/control_relevant_information/local_audit_20261006/`.
No new control-confirmation seeds were consumed and prior holdouts were not tuned.
All frozen source/input hashes match. Expanded focused regression:138tests passed.

## Next falsifiable candidate

Replace confidence-by-covariance-contraction with an update/excitation policy
that distinguishes command-relevant, data-identifiable directions from nuisance
directions. First compare against direct joint-EKF FOC and an equally constrained
fixed probe. Require real closed-loop tracking/current/copper/ripple benefits
on new motor/seed cohorts, not merely larger Fisher eigenvalues. Explicitly add
colored noise, time-varying bias, nonlinear saturation, causal observation
anchors and gate-level timing before a deployment conclusion.

SVD projection, Fisher information, sensitivity-based input design and dual
control are established mathematics. This document derives an implementation
foundation; it does not claim those ideas or their combination are unpublished.

Closest methodological primary sources already include
[nuisance-hardened compression,2019](https://arxiv.org/abs/1903.01473), which
constructs summaries insensitive to nuisance parameters to leading order, and
[optimal input design for identification for control](https://www.diva-portal.org/smash/get/diva2%3A471655/FULLTEXT01.pdf),
which explicitly ties experimental information to application performance.
Neither source validates our induction-drive implementation; they prevent a
broad novelty claim for nuisance projection or control-oriented input design.

## Reproduction

```powershell
python -m pytest tests/test_control_relevant_parameter_information.py tests/test_audit_control_relevant_information.py -q
python -m tools.audit_control_relevant_information --out experiments/control_relevant_information/local_audit_NEW
```

The fitted F2 motor prior and linear induction law are unvalidated hardware
assumptions. Mathematical response independence, sensor offsets and constant
voltage errors are declared simplifications, not uniquely inferred AIR56 data.
