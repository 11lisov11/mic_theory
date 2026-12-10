# Joint state/parameter task risk: verified prerequisite, not a new controller

2026-10-06. Continuation of issue1 and the rejected conditional spectral
commissioning score. Read `joint_task_information_protocol.md` and
`joint_task_derivative_check_protocol.md`. No hardware, firmware, new motor
trials, new seed clusters or final holdout were used.

## Main result

Implemented and verified a fourteen-coordinate joint known-input sensitivity
and finite-prior covariance calculation. Unlike the previous four-parameter
voltage score, it retains initial current, rotor flux, speed and load uncertainty,
as well as logRs/Rr/Lm/common leakage, two voltage biases and two current offsets.
There is NO mechanical-angle coordinate or ground-truth channel.

On40 reused estimated anchors, the future speed/flux task changes input ranking
in13/40 windows versus the PARAMETER task of the SAME joint posterior, at the
registered central prior. That establishes that task definition matters for
these local calculations, not that the new choice improves actual control.
Most of the differences are in the slow case (8/10 windows).

ALL560 scaled directional derivatives, spanning40 recorded anchors and14
coordinates, agree with independent current-flux RK4 central differences.
Worst absolute normalized derivative discrepancy1.574982589e-8; worst
error/tolerance ratio.0002882654. Zero state/coordinate checks failed.
This is a numerical/model-consistency result, NOT a speed-error bound.

Verdict: VERIFIED NUMERICAL PREREQUISITE; NO CONTROL-GAIN OR NOVELTY CLAIM.

## Mathematical contract

At a CURRENT-DERIVED estimated anchor, integrate the existing augmented
induction model with known voltage histories. Differentiate the RK4 stages,
including constant voltage-bias forcing. Measurement current sensitivity adds
two current-offset columns; these do NOT affect open-loop physical states.
Zero flux magnitude is explicitly nondifferentiable and rejected as a task.

For accepted current sensitivities S, measurement covariance R and finite
physical-coordinate prior P0=L L^T, whiten Z=R^(-1/2) S L. The normalized batch
covariance is C=(I+Z^T Z)^-1 and P=L C L^T. The implementation uses the right
singular vectors, including unobserved directions for short histories; it does
not subtract nearly equal matrices to manufacture tiny/negative variances.
No received samples => exactly P0. Larger measurement noise increases
covariance in unit tests. Correlated alpha/beta noise is whitened jointly.

The common speed/flux task H is derived from one fixed80 input history followed
by20ms of held last voltage. The score averages tr(H_k P H_k^T) over its200
future steps, with speed scale1rad/s and flux scale.02Wb. EVERY candidate sees
the same H, estimated anchor, sample mask, covariance and prior. This prevents
changing the task or anchor merely to shrink its score.

Initial state and nuisance prior standard deviations are assumed, not measured:
[.05A,.05A,.02Wb,.02Wb,5rad/s,.1Nm,.2,.2,.2,.2,1V,1V,.01A,.01A]. Global
multipliers.5/1/2 were registered before replay, with no best-prior tuning.
The current batch model assumes independent temporal errors and no evolving
parameter/process noise; real delayed/quantized/gated currents are NOT thereby
given a calibrated posterior. No rotor-angle observability is invented.

## Common-anchor replay audit

Source is the FROZEN48trial first spectral pilot108200--108201, not new data.
Only fixed10/40/80 estimated40ms voltage histories are replayed at ALL five
windows(.25,.35,.8,1.3,1.7s), four cases and two seeds. There are40 anchors,
360 frequency/prior score cells and120 rankings. All cells are retained;0failed.

| Prior SD multiplier | Joint task vs old data-only parameter choice | Joint task vs same-posterior parameter choice | Joint task chooses80 | Mean local variance ratio to80 |
|---:|---:|---:|---:|---:|
| .5 | 13/40 | 12/40 | 18/40 | .766994 |
| 1 | 12/40 | 13/40 | 18/40 | .727719 |
| 2 | 13/40 | 13/40 | 17/40 | .681815 |

Three of40 anchors change the joint-task choice across the prior multipliers.
At the central prior, differences versus same-posterior parameter selection
are nominal2/10, drift2/10, composite1/10, slow8/10. These are correlated windows
from only TWO historical training seeds, not120 independent validation samples.

The old parameter score removes nuisance/state directions without finite priors.
The additional SAME-posterior ablation separates task choice from that change
in prior/nuisance treatment. Neither is a closed-loop performance comparison.

Lower selected predicted variance is guaranteed by selecting the minimum score
among candidates INCLUDING80. Ratios.77/.73/.68 therefore cannot be presented
as23/27/32% speed-error improvement. There is no independent measurement of
task covariance coverage, actual future error, losses or control performance.

## Why the current approximation must NOT be deployed

Cross-replaying other controller trajectories' recorded voltages at a common
anchor is a counterfactual known-input replay. It does not recompute the current
projection at this new anchor or differentiate live policy/PI/observer feedback.
It is not an equal-cost or certified-feasible candidate action.

Counterfactual replay peak reaches2.379978639A;51/360 score cells exceed the
research1.35A criterion. The common held-voltage future reaches4.424164058A;
198/360 score cells share futures exceeding that criterion. Counts repeat the
same underlying histories across priors/frequencies, NOT independent violations
or failures of the original protected motor trials. The original measured
simulation trajectories and raw evidence are unchanged.

Holding voltage for20ms while omitting current-loop feedback is demonstrably
not a suitable operating-drive preview. Derivative correctness does not fix
this modeling omission. No new selector is integrated into the operating FOC,
and none of these voltages were sent to hardware.

## Independent checks and implementation fixes

Unit checks cover all14 state/current/task tangents; identity with the frozen
current helper; direct Bayes matrix agreement; prior/noise monotonicity;
no-data behavior; strict received-mask handling; short-window null directions;
zero-excitation parameter information; explicit zero-flux task rejection;
failed-cell retention; exact ties preferring80; ignored poisoned truth fields.

Structurally independent plant tests cover speeds-3/0/120rad/s, current/flux
values, motor-parameter and voltage-bias derivatives. The further40anchor check
uses ALL200future task steps,14 scaled directions, and no actual motor/speed
fields. Perturbation step1e-5 times the registered physical standard deviation;
tolerance5e-5*(1+largest absolute scaled analytic derivative) per direction.
Independent nominal state agreement is also checked. All560 directions pass.

An initial audit run rejected floating timestamps(.35000000000000003) as keys.
This was fixed BEFORE the successful evidence run: use unique integer steps
and validate timestamp/grid consistency. Duplicated or shifted windows are
rejected. A strict exact-zero covariance assertion was also replaced by a
numerical tolerance for SVD roundoff, without relaxing observability tests.

Final combined focused test run:319 passed in35.02s, zero failures/skips;
see focused_tests.xml. The first317test regression run passed34.11s, and the
two independent-check tests passed. PNG/SVG rendered and visually inspected.
Frozen earlier source dependencies and the new evidence source hashes match.

## Reproduction and provenance

Commands from C:/mic_theory, with fresh output paths for reruns:

```powershell
python -m tools.audit_joint_task_information experiments/conditional_spectral_commissioning/pilot_20261006 --jobs 8 --out NEW_AUDIT_DIRECTORY
python -m tools.verify_joint_task_derivatives experiments/conditional_spectral_commissioning/pilot_20261006 --jobs 8 --out NEW_CHECK_JSON
python -m tools.plot_joint_task_audit NEW_AUDIT_DIRECTORY
```

Audit artifact directory: experiments/joint_task_information/prerequisite_20261006.
results.json,scores.csv,rankings.csv,derivative_check.json,focused_tests.xml,
joint_task_audit.png/svg. Audit runtime2.35s; independent check2.34s,8hostworkers.
No runtime statement establishes an MCU deadline.

Audit rawSHA:
09c3166d9bc467555c7f14896b40411bf710b1da0e4f1fe57e04fb95d3eeb26e.
Derivative checkSHA:
d4e56eb487dde3ef77c40eec0251580f461c19831f9df9b9716df0794f54c1fa.
Source training rawSHA:
9c19a7d6cd4a16977d23acf15fca139f997057cef3a24dc2c6e8d62d539ec385.
Both new artifacts capture dependency hashes; source/bundle checks passed.
No successful evidence dependency was modified afterward.

## Next: a CURRENT-ONLY coupled closed-loop preview

Do not use perfect-state feedback in the next uncertainty rollout. Keep latent
hypothetical motor state separate from observer estimates: controller voltage
depends on observer estimates and deterministic PI memory; the observer sees
ONLY hypothetical currents with the declared delay/noise/dropout model. Local
uncertainty is initialized from the current-derived estimated anchor, NEVER
from the actual simulated plant or its speed/angle.

Propagate policy/current-projection/antiwindup, plant error, current-only
observer correction and PI memory together. Check the resulting sensitivities
against paired perturbation rollouts, including active-set changes that make
local derivatives nondifferentiable. Derive the common future speed/flux task
under that coupled model, not held voltage. Reject infeasible candidate futures
and keep a projected fixed80 fallback. A fallback is not a case-label oracle.

Only AFTER these checks register fresh training comparisons versus fixed80 at
the same excitation/current budget and independent noise; include state/load
and drift families, model mismatch, worst-case regret and computational costs.
Use final confirmation seeds only for a frozen candidate passing training.
No new seed consumed this turn;108204--108209 still unused subject to ledger
recheck;110200--110219 remains LOCKED UNOPENED. New-law/dissertation novelty
requires primary-literature comparison and independent performance evidence.
