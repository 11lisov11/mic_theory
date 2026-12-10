# Research checkpoint: energy-based informative PWM foundation

Read `docs/informative_pwm_research_program.md` first. It contains the ordered
program, analytical propositions, both fresh-seed experiments, limitations,
reproduce commands and verified primary literature. Historical angle/slot
studies and the previous finite-prior bank artifacts were not overwritten.

## Completed this turn

New isolated convex magnetic-energy saturation family in
`models/energy_saturated_induction.py`, with analytic state/parameter tangents.
Tests check energy gradient/Hessian, reciprocity/positive definiteness,
zero-saturation equivalence, rotational covariance, physical power balance,
parameter derivatives and independent DOP853 integration accuracy.

`control/energy_probe_design.py`: twelve equal-budget Gray-ring plans,
current-conditioned synthetic prior, finite-prior robust A-optimal selection
over rho=0/0.6, measured-current-only linear update. Zero-flux phase remains
undefined and uninformative. C6 rotation/noise invariance tested.
No true mechanical angle/speed/flux enters a design/update. No hardware commands.

First frozen protocol `docs/energy_probe_protocol.md`, train 88200--88219,
test 89200--89299. 7200 paired scenarios, 21600 decisions, 100 seed clusters,
zero failures. Fixed `reverse_2` nominal / `reverse_5` drift. Primary normalized
loss reduction 1.494%, CI95 difference [-0.0200186,-0.0062889]. But zero-vector
relaxation is equally informative within error, with lower costs. That ablation
is not holding equilibrium voltage. Never cite 1.494% as drive-level success.

Counterfactual HF audit: `tools/audit_energy_probe_mechanism.py`. Common-flux
family kappa=.4/flux=.3 Wb has only 0.140573% differential anisotropy; optimistic
16 V/50 us paired signal 0.254706 mA vs paired noise SD14.142 mA. Naive finite
pulse matrix error 14.491% at 50 us. These are model/assumed-noise numbers, NOT
measurements of AIR56. This family excludes real HF leakage saturation/slot
details. Do not generalize a weak model signal to all real induction motors.

Fresh holding-voltage follow-up: `control/holding_voltage_probe.py`,
`tools/study_holding_voltage_probe.py`, frozen separate protocol. Common SVM
carrier preserves Rs*estimated_i average voltage; all twelve rings add exactly
eight transitions and share voltage-energy budget; identical sample times.
Train 90200--90219: fixed `forward_1` nominal / `reverse_0` drift.
Untouched test 91200--91299: 7200 paired scenarios, 21600 decisions, no failures.
Primary loss 0.93475174 -> 0.93390315 (-0.09078%), CI95 difference
[-0.00179295,+0.00011429]: gain NOT confirmed. Additional copper +4.098% vs
fixed and +6.394% vs carrier-only SVM. Carrier-only has slightly lower observed
loss and much less sampled torque variation. No extra ring deployment justified.

Reports/JSON/CSV/visually checked PNG/SVG:
`experiments/energy_probe/confirmation_20261006/`
`experiments/energy_probe/mechanism_audit_20261006/`
`experiments/holding_voltage_probe/confirmation_20261006/`
Report builder independently recomputes raw holding statistics and verifies
source/input/frozen training hashes. Figure uses Times New Roman, black/white.

## Guardrails and next step

Absolute mechanical angle is cyclic and unobservable in this model even with
common-flux saturation. Rotor-flux phase is NOT mechanical angle. The new
formulas are physically consistent phenomenology and local checks, not unique
AIR56 identification or a global controller-stability/observability theorem.
Finite priors may supply information missing from a flat-nuisance data-only
test. Prediction and independent integrator share the constitutive law.

Both experiment stages use synthetic zero-speed equilibrium anchors, not a
causal EKF. Positive generator parameters use log perturbations; saturation
stays zero at nominal zero. Prior is locally Gaussian, not exact global Bayes.
ADC blanking, deadtime, long trajectories, THD, converter loss and MCU deadlines
remain untested. Offline cached design speed is not an embedded timing claim.
No new-law/scientific-novelty claim is established.

Next concrete hypothesis: improve feasible sample timing/current-transient
demodulation on the SAME ordinary SVM voltage history, with no extra switching.
Compare strongest training-selected fixed timing and causal EKF anchors;
correct finite-pulse drift and include explicit measurement settling/noise.
Reserve fresh cohorts only after scanning prior uses. 88200/89200/90200/91200
ranges are consumed. 86200/87200 were earlier proposed but not consumed here.

Do not edit the frozen model/planner/runner/protocol and claim old hashes still
match. A changed algorithm needs new training/confirmation. Report-only builders
may render evidence without changing the stored raw results. Preserve dirty
config/env.py, control/scalar_vf.py, mic_ai/core/env.py and mic_ai/ident changes.
No commit/push or automation updates were made this turn.
