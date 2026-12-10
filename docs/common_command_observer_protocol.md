# Common-command current-only observer prerequisite

Frozen before outcomes on 2026-10-06. This is acquisition and offline replay,
NOT a controller-selector or novel-law validation. No hardware activity.

## Scope And Hypothesis

H0-prerequisite: read-only process-local wrappers preserve eight historical
full-loop metrics (rtol1e-9/atol1e-10); replay of joint10 using recorded received
currents and actual commanded voltages exactly reproduces final estimated x/P,
raw predictive-score digest, downweight count and delayed replay count.
No true speed, rotor angle, plant current, physical applied voltage, nuisance
label or actual motor parameters are admitted to the working tape or replayer.

The frozen reference is joint10/fixed80 full startup. The logger records command
return values directly, not by reversing estimated or physical voltage drops.
Initial nominal motor, estimated zero-state/covariance/R/Q and history/robust
settings are explicit. Known 100us commands are common to both observers.
Each observer subtracts the SAME declared converter-drop law evaluated at ITS
OWN current estimate before prediction. Timestamp corrections replay THAT
observer's previously stored prediction inputs/Q, preserving frozen behavior.
Initial joint12 constant additive-voltage prior is zero mean/1V^2 diagonal,
constant nuisance Q=0. This is an assumption, not calibrated converter physics.

Two fixed arms: joint10 and joint12_constant. Neither observer commands the
plant in replay. Labels only group evaluation rows outside the strict tape.
All working tape fields are allowlisted. Prefix outputs must not depend on later
input/measurement values. Store full measured-current/command tape; the old
innovation-only export cannot reconstruct alternate observers.

## Registered Consumed Pilot

One already CONSUMED motor seed108204, all four cases nominal/parameter_drift/
composite/slow_composite and all three distortions none/constant/current_sign.
12source histories x25000steps/2.5s; 24fixed-observer replays, same each history.
Capture complete startup; do not trim mismatches or failures. Source metrics
match parent raw95f9e609c1e93a47f0104afd0885c434975ace51546a44013c533cd8e0fa2f71.
This seed includes historical catastrophes and is intentionally NOT new evidence.
No independent-seed superiority test, tuning, threshold selection, AUROC or
claim of final validation from12correlated cases on one consumed seed.

## Fixed Diagnostic Scores

For every received sample compute innovation and covarianceP_i+R at its retained
timestamp prior BEFORE correction or robust R inflation. Save digest of sequence
[sample_index, receipt_index, squared current residual, rawNIS, GaussianNLL].
NLL=.5*(NIS+logdet(P_i+R)+2log(2pi)). This scores declared Gaussian predictive
distribution, not a calibrated confidence guarantee under impulse noise.
Aggregate only sample_index>=8000 (.8s), retain all received samples thereafter.
Report raw measured-current residual RMS, meanNIS/NLL and fractionNIS>25.
These may disagree: small residual alone is not a speed/flux identification proof.
No posterior-corrected residual scoring, no true state in working algorithm.
Snapshots every100ms contain estimated speed/parameterlogs/bias only.

## Go/No-Go

Acquisition gate requires12complete source loops,12historical identities,
12EXACTjoint10replay identities; all tape/source/bundle hashes unchanged.
Retain any joint12 failure as failure, no survivor-only score comparisons.
Passing the data gate authorizes only further OFFLINE research, not power.
Before any selection/control benefit claim add appropriate odd/current-dependent
nuisance baseline, more consumed training clusters, declared causal calibration,
then freeze fresh validation. Motor110200--110219/99200--99219 and synthetic
820700--820747 remain LOCKEDUNOPENED. No novelty/hardware/efficiency claim.
