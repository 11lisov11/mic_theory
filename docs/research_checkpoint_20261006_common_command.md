# Checkpoint: common-command acquisition and causal observer replay completed

Supersedes research_checkpoint_20261006_temporal_contrast.md. Latest report:
docs/common_command_observer_research.md; frozen preregistration:
docs/common_command_observer_protocol.md. This was heartbeat mic07:28UTC;
final must be nonempty heartbeat XML NOT ordinary final prose.

## New Work / Scope

FROZEN by new raw4source hashes:
control/common_command_observer_replay.py,
tools/study_common_command_observers.py,
tests/test_common_command_observer_replay.py,
docs/common_command_observer_protocol.md. Do not edit these after outcomes.
Derived reporter/auditor may be refined separately.

Strict working schema initial{nominal,x10,P10,Q10,R2,history16,robust25},
steps{contiguousindex,dt100us,actual commandreturn voltage2,
measurementNoneOR{sampleindex,receiptindex,measuredcurrent2}}. No working seed,
case/distortion labels, true current/speed/shaft angle, physical applied voltage
or actual plant parameters. These remain evaluation metadata only. Labels in
file names are not supplied to replayer. Measured values are captured directly
from frozen correct calls, not reconstructed from old residuals or evaluator.

Read-only process-local wrappers around Timestamped init/correct/predict and
BiasAwareFixed80FOC.command; preserve every return value, estimate, P,Q and command.
Frozen full-loop source joint10 starts time0, block-local fixed80 phase preserved.
Observed unknown disturbances are never passed to alternate observer.

replay_tape(tape,mode,stop_index=None): only fixed joint10/joint12_constant arms;
starts initial legal prior, each observer receives SAME commands and measurements.
Each computes known converter drop on ITS OWN estimatedcurrent (math.hypot),
then Timestamped correction rewinds using THAT observer's stored prediction
input/Q. Joint12 constant voltage prior mean0/P1V^2/Q0, not true bias warmstart.
Strict schema/finite/PSD/causality/history/prefix guards, no mutation of tape.

## Frozen Consumed Pilot / Results

One CONSUMED seed108204 across all4cases x3distortions=12source histories.
These are12correlated histories, NOT12independent clusters or fresh validation.
25ksteps/2.5s each,300000knowncommand intervals,299202actuallyreceived currents.
Source row8metrics match historical full-loop rawrtol1e-9/atol1e-10 ALL12.
Exactjoint10 replay matches finalestimatedx/P, entire PRIOR-score digest,
downweight count/delay replay count ALL12; no tolerance rounding.
Bothfixedobserverarms complete24/24,0failures. AcquisitiongatePASS.
Final re-read all12 immutable files and repeated ALL24observer replays;
every returned dictionary matches stored arm EXACTLY. No requiredsessionrunning.

Scores at retainedsampleprior BEFOREcorrection/robust inflation:
squaredmeasuredcurrent residual,rawNIS,GaussianNLL=.5*(NIS+logdetS+2log2pi),
S=Pcurrent+R. Aggregate sampleindex>=8000. RMS/NLL against NOISY receivedcurrent,
NOTtruecurrent/speed/fluxperformance and NOT a calibratedconfidencecertificate.
Estimated-onlyspeed/logparameters/bias snapshots100ms. No modelselector.

Descriptivejoint12/joint10currentpredictionRMSratios:
nominal: none1.000001867/constant.041266800/current_sign1.002962589;
drift: .999977640/.031538942/1.000298330;
composite: .999898426/.133419692/1.000070444;
slow: .998677248/.281659546/1.034661870.
Constant case reductions71.83--96.85% on ONEalreadyconsumedseed, somebaseline
historiesseverelydiverged. NOT statisticallyvalidatedcontroller/efficiencygain.
Current-sign NLLjoint12 worse ALL4, residualworst+3.47%; preserveadverseoutcomes.
None essentiallyequal. Cannot choose arm using truecase/truebias/trueerror.
Needexplicitstrongodd/current-dependent nuisance comparator BEFORE selectors.

## Artifacts / Integrity

experiments/common_command_observers/consumed_pilot_20261006:
results.json,12working tapes(52,770,730bytes total),analysis.json,
replay_audit.json,scientific_regressions.xml,common_command_scores.png/.svg.
RawSHA6ace9f3d8f3c0dda9e3f31b1852545dbb9061d56bdf10755ab8e275501fd77b4.
Each tapeSHA inraw, source58historical+4new=62 inraw; UNIONallpast70+toy4+new4
=78frozen sources recheckedunchanged. Bundle/parentraw checked before/after.
Hostruntime105.361s NOT MCUtiming. New14tests BEFOREfullpilot;
final60scientificfiles334passed45.90s,0fail/errors/skips,NOTfullreposuite.
Do not sum overlappingtest runs. Originaltracked64dirtyfilesunchanged,including
five unrelatedmodifiedmodules+deletedtmp links. No reset/cleanup/commit/push.
Plot monochromeTimesNewRoman, visually checked clean. NLLsymlog axis retains
small adverse changes as well as large constant-bias gains; numeric table all12.

## Next Concrete Experiment

Add isolated estimated-current-dependent odd voltage nuisance observer, NOT
actual-current input to algorithm. Candidate smooth basis tanh(i_est/.05) with
unknown signed alpha/beta coefficients (scale is explicit assumed prior, not
identifiedphysics). Consider odd-only12 and constant+odd14 families, but choose
frozen comparator design/prior BEFORE outcomes, not after trying labels.
Verify continuous/RK4Jacobian against independent finite differences, zero-
nuisance dynamics reduction, timestamp12/14dimension replay, allreceivedcausal
tests. Avoid monkeypatching a mode label so odd arm is falsely calledconstant.
Use NEWreplay runner/version rather than editing frozen two-arm implementation.

Replay same12workingfiles first as CONSUMED exploratorypilot; no newseedclaim,
no tuning onfinalholdout. Then extend preregistered common-command acquisition
tootherconsumed108205--108209 for propercluster diagnostics/calibration. Data
collected byjoint10 are closed-loopconditional, not unbiasedcontrolvalidation.
Only after robustnuisancecomparator/causalcalibration/bumplessPI+projection
handoff/transitionguards: freshfull-loop protocol and statistical evidence.

Linear isotropicmodel stillNOelectricalabsolute mechanicalshaftangle signal.
80HzfluxreferencemodulationNOTPWMcarrier; AIR56B2F2fittedpriorNOTuniquely
derivednameplate. No novel law, AItraining, hardware/firmware/safetyauthorization.
Hardware OFF/untouched. Motor110200--110219/old99200--99219 andsynthetic
820700--820747LOCKEDUNOPENED;108204--108209/820600--820647remainconsumed.
