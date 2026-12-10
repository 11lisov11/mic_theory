# Checkpoint: fixed odd-voltage observers and isolated numerical-guard repair

Supersedes research_checkpoint_20261006_common_command.md. Latest report:
docs/odd_voltage_observer_research.md. This was heartbeat mic08:16UTC;
final response is exactly one nonempty heartbeat XML block. No hardware commands.

## Frozen New Observer Work

These5 source/protocol files NOW FROZEN by the experiment's source_sha256:
control/odd_voltage_induction_ekf.py,
control/odd_voltage_observer_replay.py,
tools/study_odd_voltage_observers.py,
tests/test_odd_voltage_observers.py,
docs/odd_voltage_observer_protocol.md. Do not edit them after these outcomes.
Derived reporter/auditor remain separate from the frozen observer experiment.

Odd12: x10 plus2 additive voltage coefficients d_j*tanh(i_est_j/.05 A).
Constant+odd14: x10 plus constant2 then odd2. Fixed zero mean, independent1V^2
prior, nuisance Q=0, no selector/tuning/truth warmstart. Basis uses OWN estimated
intermediate current at EVERY RK4 stage; analytic Jacobian includes its slope.
Known converter drop at command boundary and delayed stored-input/Q replay
are unchanged. Strict existing received-current/command tape, no new labels or
plant inputs. Common-command source and baseline outputs are immutable.

29 new tests passed BEFORE outcomes: nearzero/transition/saturated basis and
all12/14 Jacobian directions; independent state-only RK4; zero-prior reduction
to joint10; constant-only reduction to old joint12; causal prefix/schema,
no mutation; PSD and delayed state dimensions. Focused combined preflight60
passed. No silent patch of historical mode labels or observer classes.

## Outcomes And Exact Repeat

experiments/odd_voltage_observers/consumed_pilot_20261006/results.json
SHA232fdc4444ec7f5503888c7d2c5d94171a45ccfdad8282a843c1c3d1f8ede111.
All24 new arms complete25000 steps/2.5s,0 failures. All24 full repeats EXACTLY
match every output dictionary (prediction digests, finalx/P, score, downweight
and delayed-replay counts). Source12 tapes share ONE CONSUMED seed108204;
not12 independent clusters and not new validation. No p-values.

Descriptive Odd12 measured-current PRIOR prediction RMS/joint10 ratios on
current_sign histories: nominal.854884,drift.855568,composite.874238,slow.882141.
NLL decreases all4. Point RMS reductions11.79--14.51% are NOT statistically
established motor-control gains. Constant+odd14 is similar on odd distortion
and similar to strong constant-only on constant distortion. Odd-only remains
poor on constant disturbance. No-distortion low-speed Odd12 RMS worsens.4453%
while NLL improves. Retain every outcome; don't promote only favorable rows.

Scoring noisy received-current timestamp PRIOR before correction/robust inflation,
sample>=8000, same commands and received data. Scores are not true speed/flux,
efficiency, calibrated uncertainty or a deployed/new control law. Alpha/beta
odd basis is a restricted comparator, not full phase-domain converter physics.

## Old Regression Failure And Separate Repair

61 scientific files363tests:362passed/1failed/0errors/0skips47.76s. Do NOT claim
all363 passed. Failure: old test_isotropic_current_disk_projection.py,
test_induction_voltage_map_is_isotropic_across_estimated_speeds_and_params.
Independent old-test-only rerun also failed without importing the new observer.

Saved frozen_projection_guard_diagnostic.json repeats all40 registered draws
seed120601 (old numerical test seed, NOT motor validation/holdout). Legacy
absolute offdiagonal tolerance1e-20 fails3/40; maximum normalized isotropy
residual5.376917421058005e-16 (2.42machineeps). True gain should be a scaled
rotation for frozen-speed isotropic electrical dynamics. Old source untouched.

Added UNUSED versioned roundoff_isotropic_current_projection.py: same frozen
voltage map and two-disk optimizer, Gram/scalar normalization, reject residual
above64machineeps, final unchanged voltage/current feasibility checks.
tests/test_roundoff_isotropic_current_projection.py11passed: all40 old draws,
five gain scales1e-8..1e8 and trueanisotropy1e-8 rejection, invalidmaps rejected.
Separate roundoff_projection_tests.xml. Do not sum overlapping test runs or
pretend this retroactively fixes historical evidence. This projection is NOT
substituted into source controllers/odd pilot; future studies must explicitly
freeze their use of the new variant.
Guard SHA0688a0aa2125d047298decfabe6805fe868fded18d2e4d5b0924cee096a1f504,
test SHAeffcddf05490e41fed22e78a078e7daa644eb6349a4920c9ed3151ccec9c973e.

## Integrity / Status

83frozen sources (old78 plus new5) verified unchanged at end. Tracked64dirty
entries/status hash unchanged794d71203b01a764b624a7f67b4bdbc4e32da4cf5fe581d31c92e4bcfc2bf0c5.
No reset/cleanup/commit/push/serial/hardware commands. All sessions completed.
Raw/tape/source/bundle checks before/after. Plot monochromeTimesNewRoman
visually checked; legend moved OUTSIDE plot so minima are not obscured.
Final report retains old regression failure and all adverse outcomes.

GitHub issue1 checked, still exploratory; no new scientific novelty claim.
Earlier broad historical-source inventory contains conflicts from past revisions;
do NOT merge every experiments/*.json source dict and call that one freeze.
The current registered common-command plus temporal-contrast chains UNION78
were checked consistently; newer odd-raw adds5 =>83 consistent frozen sources.

## Next Concrete Work

1. Freeze a new acquisition/cluster protocol using unchanged fixed observers
   and common joint10 source on consumed108205--108209, all4cases x3distortions.
   Capture full histories with the frozen read-only wrappers and verify source
   identities against historical full-loop raw. Keep seed108204 as existing
   descriptive pilot, not new test evidence. Pair arms by actual common tape.
2. Compare per-seed clustered RMS/NLL, preserve all failures; no selection or
   tuning using final holdouts. No motor control benefit from replay alone.
3. Test odd-coefficient/stator-resistance confounding and predictive confidence,
   phase-domain mismatch, sign-dependent current-noise/timestamp robustness.
   At very small current tanh(i/.05) is locally linear, so don't interpret
   coefficient contraction as physical parameter identification without a rank
   check. Need causal measured-input diagnostics before any selector.
4. For new projected-controller experiments, explicitly register versioned
   roundoff guard and regression proof without editing old frozen baselines.
5. Only then declare new bumpless closed-loop selector/handoff/guard protocol,
   independent validation and controlled statistical comparison to strong arms.

Motor110200--110219/99200--99219 and synthetic820700--820747 remain locked.
Current ideal isotropic motor still supplies NO absolute mechanical-angle signal.
80Hz flux-reference excitation is not PWM carrier. AIR56B2 F2prior is fitted,
not uniquely recovered from nameplate. No AItraining, firmware deployment,
power readiness, efficiency/statistical superiority or novel-law declaration.
