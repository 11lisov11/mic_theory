# Conditional spectral commissioning: control gain versus local risk

2026-10-06. Isolated continuation of issue1, simulation ONLY. Read protocols
`conditional_spectral_commissioning_protocol.md` and
`fixed_task_spectral_commissioning_protocol.md`. No firmware or equipment used.

## Result

Completed80 full2.5s motor trajectories (2million100us steps), across four
training seed clusters in two sequential pilots. Neither adaptive spectral
criterion meets the preregistered practical screen against strong fixed80Hz.
The correction to a common voltage task gives a small additional point gain in
the fresh degraded cases, but does not remove nominal/slow deterioration.
There is NO selected new controller, no statistical confirmation of benefit,
no hardware acceptance, and no established scientific novelty.

The useful outcome is a rejected objective with reproducible counterexample,
a strong benchmark, and a concrete next hypothesis rather than a weak-baseline
gain relabelled as innovation. Previous50--62% gains versus NO excitation remain
previous results, not new results or evidence for adaptive frequency selection.

## Registered comparison

AIR56B2 F2 sample128 remains a fitted prior, not uniquely identified nameplate
parameters. The independent RK4 plant and stress harness are unchanged.
Only estimated currents, flux, speed, load, four parameter logs and known bus/
commanded voltage enter policy previews. Physical states/parameters remain
evaluation-only. Absolute shaft angle is not used; an isotropic model cannot
provide its electrical observability. Rotor-flux phase is a different quantity.

All arms use the same projected current-reference envelope1.25A, simulated
actual-current criterion1.35A, torque cap.6Nm, no fast pulse, and5% flux-reference
modulation on.3--1.3s. Ten100ms blocks contain complete10/40/80Hz cycles.
Reference deviation integral is zero and squared budget.000153125Wb^2s in
every excited complete trajectory. This is NOT equal actual electrical energy
or total drive losses. Current amplitudes are research vector norms, not
phase-RMS/nameplate/IPM ratings or hardware protection certificates.

Each adaptive block previews three estimated100ms closed-loop histories at the
CURRENT held speed reference. Realized estimated postprojection/converter-drop
voltage enters the four-target Fisher calculation. Initial state/load,
voltage bias and current offset are projected out as nuisance directions.
The unit normalized-prior posterior proxy is P=(I+F)^-1. Information mode
minimizes tr(P); command mode minimizes tr(G_f P_f G_f^T), where G_f maps four
parameter perturbations to final voltage at that candidate's estimated endpoint.
The follow-up scores EVERY candidate using common G80 instead.

## First pilot: seeds108200--108201,48 trials

Six arms: fixed0/10/40/80, adaptive information, adaptive command. Dense speed
MAE change against fixed80 is shown below; positive values are WORSE.

| Case | Information,% | Candidate-task command risk,% | Command costs pass |
|---|---:|---:|---|
| Nominal | 0.00 | +60.18 | No |
| Parameter drift | 0.00 | +45.49 | No |
| Composite | 0.00 | +27.80 | No |
| Slow composite | +3.88 | +5.82 | Yes |

No incomplete trajectory, numerical/planner/solver failure, clipping or1.35A
breach. Worst actual peak1.296174569A. Runtime108.42s with12workers; histories
and all fixed references retained. Information mode exactly reproduces fixed80
outside the slow case. Two seed clusters are not a population-level conclusion.

## Mechanistic audit, then fresh common-task ablation

Rescoring the80 saved command-mode decisions with G80 changed only5 choices.
Only1 decision improved its own-task risk while worsening the common-task risk.
Thus changing the task map is NOT demonstrated to be the main reason for the
large degradation. Offline rescoring is not a counterfactual physical rollout.
The follow-up protocol was registered before the new seed pair was run.

Four arms x4cases x2NEW seeds108202--108203 =32 full trajectories. No gains,
noise settings, constraints, candidate frequencies or budgets were retuned.

| Case | Information MAE,% | Own-task MAE,% | Common-task MAE,% | Common peak,% | Common torque SD,% | Common costs pass |
|---|---:|---:|---:|---:|---:|---|
| Nominal | 0.00 | +48.89 | +48.89 | +1.82 | -0.01 | No |
| Parameter drift | 0.00 | -17.01 | -18.55 | +2.81 | -1.80 | Yes |
| Composite | 0.00 | -17.29 | -19.42 | +1.85 | +0.60 | Yes |
| Slow composite | -0.46 | +5.36 | +5.36 | -1.47 | -1.21 | No |

Common-task versus own-task MAE changes are0.00/-1.86/-2.57/0.00%, respectively.
The improvement is confined to ONE of the two fresh seeds in each degraded case;
the other seed has identical trajectories. Against fixed80 both fresh degraded
seed differences are negative, but both nominal differences are positive.
These are descriptive paired training observations, not significance claims.
The>=20% primary mean improvement is missed in BOTH degraded cases and nominal
<=10% deterioration is violated. Every practical screen therefore FAILS.
Do not quote only the18--19% favorable cells and omit earlier sign reversals.

No numerical, forecast, planning or solver failures, no current-envelope
breaches/clipping. Worst actual peak1.252927057A. Runtime95.18s,12workers.
Common-task preview cost9.89--12.41host seconds per1s excitation window;
these wall times include contention during the12worker host run. Neither the
parallel runtime nor these wall times establish MCU timing.
This implementation is NOT real-time firmware ready.

## Code and theoretical checks

The new common-task class preserves all candidate plans BEFORE selection.
Missing healthy80Hz reference causes simulated supervisor stop, never a
substituted easier task. An injected all-forecast-failed test verifies retained
diagnostics and no live state/integrator advance. This repairs a diagnostic
gap in the old class WITHOUT modifying its frozen successful trajectories.

The synthetic exact counterexample in `voltage_risk_task_limit.md` shows why
even the common voltage task is insufficient as a universal speed-risk
certificate: the2x4 map has at least two null directions. Valid information
matrices reduce voltage risk10fold while INCREASING another null-direction
task variance10fold. This is linear algebra, not a new motor-control law or a
demonstration that those exact matrices occur in the simulated motor.

Future speed/flux risk also depends on state/load/PI uncertainty and propagation,
which the parameter-only, fixed-state command derivative omits. That omission
is a hypothesis for the motor results, not an experimentally isolated cause.
No uncalibrated Gaussian/local-Fisher score is called a protection certificate.

Focused tests:297 passed41.83s after32trial run; the matrix counterexample test
also passed. The final combined JUnit records299 passed in33.24s after the
incomplete-planner analysis regression was added (zero failures/skips). Tests
reject altered seeds, pairing, scores, task map, decisions, budgets, failures
and actual-current breaches; fixed reference identity is checked numerically.
PNG/SVG figures for both pilots were rendered and visually inspected. The
current-axis lower range was corrected so no observed points are clipped.
Error bars show observed two-seed min--max, NEVER confidence intervals.

## Reproduction and provenance

`python -m tools.study_conditional_spectral_commissioning --jobs 12 --out NEW_DIR`
followed by its analyzer creates the first registered48trial design.
`python -m tools.study_fixed_task_spectral_commissioning --jobs 12 --out NEW_DIR`
followed by its analyzer creates the fresh32trial ablation. Reruns must NOT
overwrite raw evidence or be labelled new independent seed clusters.
`python -m tools.plot_spectral_commissioning DIR` reproduces figures.
Source hashes and bundle hash are verified at run completion and analysis.

Artifacts under `experiments/conditional_spectral_commissioning/`:
- `pilot_20261006/results.json`,analysis.json,aggregate.csv,results_report.md,
  task_risk_audit.json,spectral_comparison.png/svg,focused_tests.xml.
- `common_task_pilot_20261006/results.json`,analysis.json,aggregate.csv,
  spectral_comparison.png/svg,focused_tests.xml.
- `voltage_risk_counterexample_20261006.json` (synthetic, not a motor trial).

Raw SHA256 first pilot:
9c19a7d6cd4a16977d23acf15fca139f997057cef3a24dc2c6e8d62d539ec385.
Raw SHA256 common-task pilot:
184bd77af442ab33e2e1fa514ffec6bb9c7a829c73ee48f59e585fc26ce52d4b.
Source/bundle checks passed. No frozen pilot dependency was edited afterward.

## Next discriminating test

Keep fixed80 as the benchmark; do NOT select an algorithm using true case
labels. Build a common multi-step tracking task over ESTIMATED initial-state,
flux/speed/load and parameter uncertainty with current-projection/PI dynamics.
First verify its sensitivities against finite differences and whether rankings
change; then register new pilot seeds and a worst-case regret/cost screen.
Include missed/delayed samples and independently shifted drift/load families.
Only a candidate passing training screens should enter new prospective
multi-seed validation; do not spend the final holdout rescuing a failed proxy.
110200--110219 remains LOCKED, UNOPENED.108200--108203 now consumed;
108204--108209 remain unused training seeds, subject to ledger recheck.
