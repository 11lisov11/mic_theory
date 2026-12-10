# Estimated-current-dependent voltage nuisance: preregistered consumed pilot

Frozen design before replay outcomes, 2026-10-06. Host-only research; no hardware.

Hypothesis: explicit odd voltage nuisance can improve received-current PRIOR
prediction relative to joint10 and constant-only joint12, without relying on
true current, speed, angle, applied voltage or disturbance labels. This is not
a new control law, a shaft-angle mechanism or a controller-benefit experiment.

Two fixed additional arms, both reported on every tape:

- joint12_odd: x10 plus unknown d_alpha/d_beta; voltage increment
  d_j*tanh(i_est_j/0.05 A).
- joint14_constant_odd: x10 plus c_alpha/c_beta then d_alpha/d_beta;
  increment c_j+d_j*tanh(i_est_j/0.05 A).

Each nuisance coefficient starts at zero mean, independent 1 V^2 prior, Q=0.
Scale 0.05 A is an explicit assumed basis, not inferred motor/converter physics.
No tuning, selector, truth warmstart or coefficient clipping is allowed in this
pilot. Same x10/P10/Q10/R/history/robust settings as each recorded source prior.
At each RK4 stage the odd basis uses that observer's own intermediate estimated
current. The analytic Jacobian includes its current dependence. The known
converter drop retains the frozen common-command recipe (estimated current at
the command boundary; delayed replay uses stored inputs/Q).

The source is immutable common_command_observers/consumed_pilot_20261006,
raw SHA 6ace9f3d8f3c0dda9e3f31b1852545dbb9061d56bdf10755ab8e275501fd77b4:
12 case/distortion tapes, 25000 steps each, ONE already consumed seed108204.
Use all of them; no new acquisition or seed. Both new arms receive identical
commands and received measured currents to the two existing fixed baselines.
Case/distortion labels are evaluator-only, never arguments to replay_tape.

Before outcomes: derivative and RK4 Jacobians checked by independent central
differences near zero and saturated basis; independent state-only RK4 reference;
zero-nuisance/zero-variance reduction to joint10; constant-only reduction to the
existing joint12; Joseph covariance PSD; causal timestamp/prefix/schema checks;
no tape mutation. Do not edit frozen historical implementations.

Score received samples at timestamps >=8000 before correction/robust inflation:
measured-current prediction RMS, Gaussian NLL with logdet(P_i+R), raw NIS and
NIS>25 fraction. Retain all failures and non-completions. Compare all four fixed
arms on each tape; no selective omission of adverse cases. No p-values or
statistical superiority from 12 correlated histories of a single consumed seed.
Prediction scores are not physical speed/flux accuracy, control performance,
efficiency or calibrated uncertainty. No final holdout consumption.

After the pilot: extend to other already consumed training seed clusters with
design unchanged, then independent frozen validation if the hypothesis merits
it. No universal observation claim and no deployment from this experiment.
