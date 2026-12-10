# Two-timescale excitation, frequency band and actual-current constraints

2026-10-06. Continues `leakage_commissioning_research.md` without editing earlier
evidence.272NEW complete2.5s trajectories/6,800,000live100us plant steps.
244focused tests passed in14.99s; JUnit in the common-current-budget pilot.
No numerical failures,2.8A breaches or voltage clipping in these three pilots.
There ARE two violations of the separately declared1.35A research envelope:
do not hide those behind the looser2.8A flag or the1.25A reference setting.

## 1. Registered fast/slow/Rs-density factorial

`two_timescale_commissioning_protocol.md`,
`control/two_timescale_commissioning.py`,
`experiments/two_timescale_commissioning/pilot_20261006/`.
128trajectories:fast none/ramp100ms xslow0/2/5/10Hz xtwoRsQ x4cases x2fresh
seeds104200--104201;233.40s/12host workers.
RawSHA3efc96dd7857d72573a461bb0bc2a2663d4808f2847a8437fd82a936431d9485.

Slow flux-reference variation is5%of.35Wb, enabled300--1300ms/integer cycles,
then OFF. Every nonzero frequency has the same zero-mean reference integral
and.000153125Wb2s norm budget. These are commanded-reference quantities, not
electrical energy or torque/actual-flux equivalence. Same joint10 observer,
current-derived state, torque schedule and parameter adaptation; no true angle,
speed, physical flux or actual parameters enter the policy. Physical flux peak
is recorded ONLY in a separate evaluation closure. Zero-slow cells exactly
recover the frozen earlier trajectories in regression tests.

| Case | Best eligible slow vs strong no-slow: denseMAE change | Current peak | Copper proxy | Torque SD | Physical flux peak |
|---|---:|---:|---:|---:|---:|
| Nominal | -6.53% | +1.04% | +.10% | -1.80% | +1.22% |
| Drift | -11.60% | +.70% | +.09% | +2.54% | +2.86% |
| Composite | -19.90% | +.79% | +.09% | +7.40% | +2.94% |
| Slow3rad/s | -4.86% | -.07% | +.12% | -2.18% | +.38% |

All selected slow cells use10Hz; slow case also uses the fast burst. These are
TWO-SEED TRAINING means, not statistically confirmed gains or an adaptive law.
The BOTH-degraded-case>=20% practical screen failed. Keep the19.90% result
as19.90%, not a rounded-up pass. Per-case choices are offline training selection.

## 2. Separately registered current-loop-frequency follow-up

After the previous result, NEW protocol `flux_corner_commissioning_protocol.md`
registered0/10/20/40/80Hz at unchanged5% amplitude/time/reference budget. No
historical trial or criterion was retuned.80trajectories/2fast x5frequencies x
4cases x2FRESH seeds105200--105201;131.68s/12workers, commonRsQ1e-5.
Evidence `experiments/flux_corner_commissioning/pilot_20261006/`;
rawSHA2fb19a7e8508e2e5896b4df65e8793c56ada07bc2defe52b56ea6184f0ad14f8.

| Case | Best eligible slow / strong no-slow | DenseMAE change | Current peak | Copper proxy | Torque SD |
|---|---|---:|---:|---:|---:|
| Nominal | none10Hz / none0Hz | -22.13% | +2.31% | +.10% | +2.40% |
| Drift | burst80Hz / none0Hz | -48.88% | +4.33% | +.16% | -.10% |
| Composite | none10Hz / none0Hz | -19.00% | +1.77% | +.08% | -2.51% |
| Slow3rad/s | burst20Hz / burst0Hz | -7.30% | +2.68% | +.06% | -.30% |

There is a large conditional drift-case mean reduction, but no universal
candidate passed BOTHcase criteria. Fixed80Hz nominal speed MAE.5253 versus
1.6089 appears even stronger, yet it is NOT eligible under the measured-current
peak criterion. Composite40Hz has MAE.5199 versus.7592 but is likewise excluded
by that criterion. Never announce those unqualified minima as acceptable wins.
Neither this conditional result nor a best-frequency lookup establishes novelty.

## 3. Common current-reference budget is not a physical-current guarantee

NEW `current_budget_flux_protocol.md` applies1.25A REFERENCE norm to EVERY
baseline/candidate, not just the excited arm. Same four fixed frequencies
0/10/40/80Hz and same amplitudes/controllers/physical seeds;64trajectories/2fast
x4frequencies x4cases x2fresh seeds106200--106201;104.22s/12workers.
Evidence `experiments/current_budget_flux/pilot_20261006/`;
rawSHAd5f8dd0557db1cb2fd990323ec77d24bd65369639f1ce9d1dcf84470aba3b85a.

Best eligible slow cells improve dense speedMAE nominal21.70%,drift8.92%,
composite9.08%,slow3.76%, but do not pass the global practical screen. All these
selected cells satisfy the extra measured1.35A envelope. However TWO OTHERcells
at seed106200/drift/80Hz reach1.366866A(no fast) and1.365073A(with fast).
The reference ellipse only limits requested d/q current; it does not guarantee
the actual transient current under uncertain estimates and control dynamics.
All failures/rejected cells remain visible. None was operated on real equipment.

## 4. Four-target data-only information, without assumed-known leakage

Added `control/four_parameter_current_information.py`: state6/logRs,Rr,Lm,leakage/
constant voltagebias2/currentoffset2; all14current tangents match finite
differences. Data-only flat-nuisance projection precedes the four-target prior.
Zero excitation creates no parameter information. Rotation/nuisance-unit/noise
monotonicity tests pass; treating leakage as uncertain cannot artificially
decrease other parameters' uncertainty versus assuming it known.

The live recorder captures40ms estimated-current/known reconstructed-voltage
histories at250/350/800/1300/1700ms. Delayed internal EKF replays cannot duplicate
live intervals; only actually received post-step samples with rawNIS<=25 count.
1040histories in the first two studies plus320in the current-budget study were
audited;1360complete audits with zero history-propagation failures.
`four_target_information.json/.csv` retains every window/seed and source hashes.

For the corner pilot at800ms under drift, unknown-bias weakest information
increases from.0120(no slow) to.7207(80Hz/no fast); four-target posterior-trace
proxy falls2.1045->.8213. Under slow3rad/s, the weakest eigenvalue remains only
.0052->.0169. These are LOCAL CONDITIONAL proxies at different estimated anchors,
not calibrated coverage, independent Monte Carlo evidence, full parameter
identification or absolute rotor-position information. The previous coverage
audit's warnings still apply; better information is not itself a control win.

## 5. Prepared next safety/control component, not yet used in these trials

`control/predictive_current_voltage_projection.py` is an isolated prototype.
It constructs the exact electrical ZOH current-affine map with ESTIMATED frozen
speed/motor and estimated held converter drop, then uses SciPy SLSQP to project
the requested voltage onto BOTH predicted-current and inverter-voltage constraints.
Returned feasibility is numerically rechecked; infeasibility is explicit and
the bounded fallback is NOT labeled safe. Tests check the map against independent
high-accuracy integration, unchanged feasible requests/state, joint feasibility,
infeasible tiny-bus handling and invalid inputs.

This module was NOT integrated into the preceding experiments or firmware and
has NO actual-current/hardware/MCU-deadline guarantee. It assumes a point motor
estimate/frozen speed and omits calibrated state/model uncertainty. The existing
`safety/ai_pwm_gateway.py` was inspected: it handles discrete gate/vector safety,
not this averaged-voltage projection; it was not replaced or edited.

Next separately registered experiment: apply a predictive-current filter with
the SAME constraints to all strong fixed/no-modulation baselines and candidates.
If used, account for current-loop back-calculation after projected voltage and
speed-integrator anti-windup when current-limited; simply adding an external
voltage clip would bias the comparison through windup. Treat infeasibility as
a supervisor event, not permission to continue unsafe raw voltage. Validate
actual current envelopes and model/measurement residuals; do not trust an
uncalibrated Gaussian band or the nominal prediction as physical proof.

## Verdict, limits and reproduction

MIXED / CONDITIONAL; no single global candidate passes the registered practical
screen and no new-law/statistical/novelty claim is made. We now have reproducible
conditional drive benefits AND a concrete transient-current constraint gap,
not a finished universal sensorless controller or publishable novelty proof.

Each runner/analyzer reproduces its explicitly CONSUMED pilot seeds in a NEW
directory: `study_two_timescale_commissioning` / `analyze_two_timescale_commissioning`,
`study_flux_corner_commissioning` / `analyze_flux_corner_commissioning`, and
`study_current_budget_flux` / `analyze_current_budget_flux` (all `python -m tools.*`).
`python -m tools.audit_two_timescale_information <directory> --jobs 12` repeats
the separate information audit.
All source/input hashes match; figures were opened and checked, monochrome Times
New Roman PNG/SVG with no overlaps. Raw traces/budgets/parameter errors/censoring
and unselected cells are retained. No hardware/firmware/git/automation changes.

Training seeds104200--1,105200--1,106200--1 are now consumed.104202--9/105202--9/
106202--9 remain unused training;110200--110219 confirmation stays untouched/LOCKED.
Do not open it to rescue failed global criteria or promote per-case lookup as an
operational algorithm. Register/check a fresh next range before experimentation.
One fitted linear averaged motor/common-leakage family only; no skin-effect/
nonlinear saturation/separate leakage ratio/multimotor/ADC/dead-time/gate-level
switching/full shaft-angle/hardware timing proof. Absolute mechanical shaft angle
still does not enter the ideal model's electrical dynamics.
