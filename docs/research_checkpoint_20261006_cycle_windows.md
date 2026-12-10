# Checkpoint: causal adaptive acquisition, temporal limits and observation export

Supersedes research_checkpoint_20261006_phase_balanced.md. Read
docs/cycle_window_innovation_protocol.md and docs/cycle_window_innovation_research.md.
Hardware untouched/OFF;64 pre-existing tracked dirty entries unchanged. No
goals/newthreads/automation edits/commits/push/hardware/network control. All
old sources/raw preserved. No novelty, universal control or hardware approval.

## Newly Frozen Source / Interface

control/cycle_window_innovation.py,
tools/study_cycle_window_innovation.py,
tests/test_cycle_window_innovation.py,
docs/cycle_window_innovation_protocol.md NOW FROZEN with the earlier66sources.
Do NOT edit them; improvements must be a new version. Derived report/auditor
not raw dependencies, can refine independently without changing raw evidence.

CycleWindowInnovation inherits frozen PhaseBalancedInnovation, observes SAME
measuredcurrent minus timestampprior current and estimated rotorFLUX phase;
sensorR whitening, every10th100us step, fluxnorm>=.02Wb. Two acquisition arms
on unchanged fixed80 joint10 command history. No true angle/speed/bias/motor
parameters/case label enters acquisition algorithm. Capture old harmonic AND
phase windows and scores for exact same-input identity checks.

At each100ms endpoint, try100/200/300/400/500/600ms lookback in order; samples
must be already received and strictly prior to endpoint. Geometry uses shortest
passing phase_statistics (same >=60 samples,30deg gap). Guarded additionally
needs full coverage in EARLY/LATE halves, vector discrepancy <=.25+.1*max(norms);
shortestpassing window, latehalfphaseDCnorm score. Actualoldestage<=601ms with
delay. This is an exploratory consistency test, NOT temporal certification.
Both temporal_certified=False always. Missing output is explicit ABSTENTION.

## Prerequisites / Nonidentifiability Counterexample

250ms toyphaseperiod at1kHz, endpoint800ms, identityR, noisefree stationary
toyDC[.2,-.1]+odd3: fixed100ms fails coverage; geometry300ms andguard500ms
recover vector to~1.49e-16. ToyalphaDC+1step at550ms: geometryacceptsstalemixture
[1.1,-.1], guarded rejects. Constantphase rejects. These are conditional toy
prerequisites, not identified physicalmotor dynamics or confidence calibration.

If KNOWN temporalLipschitzL bounds residual variation, positivephaseweights add
<=L*oldestage to priorconditionalinterpolationbound. LUNKNOWN for actualmodel
innovations; earlylateagreement cannot identify it. Never compute a certified
motor error bound by substituting the engineering tolerance or GaussianR.

Important retained analytic ambiguity: phi(t)=omega*t, observedcos(phi(t))^2
equals stationarymodel .5+.5cos(2phi) (uniformphaseDC.5) AND timevaryingodd
model cos(omega*t)*cos(phi) (instantaneous uniformphaseDC0). SAME trajectory;
earlylate agree; geometry ANDguard bothaccept. Thus guard not general stationarity
certificate, no controlmode authorization. This is a signalmodel counterexample,
not a verified physicalinvertermechanism. Odd13alias/phasewarp limits remain.

## All72 Training Replays

Consumed108204--108209 x4cases x3distortions,2.5s unchangedjoint10fixed80.
All72complete;all72 EIGHT historicalcontrollermetrics match rtol1e-9/atol1e-10.
All72 harmonic ANDphase windows/scores exactlymatch prior frozen runs.
No newseed or finalholdout opened, no tracking/efficiency/controller gain claim.

NEW DESCRIPTIVE acquisition result (NOT statisticalconfirmation): low-speed
accepted ticks fixed100ms14/306=4.57516%;geometry232/306=75.81699%;
guarded194/306=63.39869%. Across6seedclusters eachaveraging3distortions,
geometry fractions .54902,.78431,.84314,.74510,.80392,.82353;
guarded .45098,.62745,.74510,.62745,.64706,.70588. ALL6directionallyhigher
than fixed's0,0,.13725,0,.13725,0, but no posthoc significanceclaim.
Registeredpilot acquisition gate BOTHmeans>=.5 passes. This is availability
of diagnostic estimates, NOT motor measurement access or accurate realbias.

Runeligibility>=80%accepted17ticks: lowgeometry11/18 eligible;guard0/18;
previousfixed0/18. Acrossall72:geometry64eligible,guard51eligible. Agecap
actualmaximum.6003s. Wholetrajectorygeometry399rejectedphasewindows;
guard399phase+195halfcoverage/temporaldisagreement rejections. No softening
after outcomes or treatingNA aszero. More availability is not automatically
more trustworthy, and guard loses coverage on normalregimes too.

Full registered classification/acquisition gate FAILS. Geometrynominal/composite
complete eligible sixseedcell AUROC1.0vsbothalternatives (trainingdescriptive);
drift108204constant13/17ineligible, preventingprimaryHolmfamily. Composite
rawsignp.015625 butHolmNone forBOTHcases. Guardbothprimarycasesineligible;
no familytests. No survivor analysis or newcontrol law claim.

## Export / Independent Causal Replay Audit

Export observations.json contains178684 measured-current-prior sample rows,
12.759MB, columns sample_index,received_index,estimated_flux_phase,
whitened_current_innovation_alpha,beta. This is NOT a true-state trace.
It is also NOT RAW measuredcurrent/commandvoltage: cannot reconstruct alternate
observer states/likelihoods from this file alone. Future current-only diagnostics
on same baseline can replay it without rerunning plant; parallelobserver study
requires new legitimate measuredcurrent/knowncommand logging, not truth recovery.

tools/audit_cycle_window_observations.py reconstructs every endpoint from ONLY
the observationprefix alreadyreceived then. All72jobs x25windows=1800 outputs,
including all attemptedspans, exactly reproduced. All chronology/schema/truthfield
guards verified.5additionalunit tests cover schema/futuretime/mismatch/read-only.
Auditor is derived, not frozen rawsource; auditorSHAstored in auditJSON.

## Artifacts / Verification

experiments/cycle_window_innovation/training_replay_20261006/results.json,
observations.json,prerequisite.json,analysis.json,causal_observation_audit.json,
scientific_regressions.xml/scientific_regressions_final.xml and twoPNG/SVGfigures.
Report includes all72armresults, age/coverage, per-seed acquisition andcounterexample.
MonochromeTimesNewRoman figures visuallychecked; firsttemporalfigure hadannotation-
legend overlap, fixedderivedgenerator andrenderedagain: no remainingoverlaps.

RawSHA45ad7d2286f9b9a23fa6eed54a2cf76cb4d0717d153ace221bf3d17e4d6bdbd4.
ObservationsSHA9b090b7ac705aa349ed53c99701a37048de71d172eb3e2ef3c961fbd73a835b8.
PrerequisiteSHA8336d20c40502e419d12aa01adf08b21f4e2bdec84bd6eb4c4229306e7e50420.
70source dependencies + priorbundle unchangedverified. Runtime191.02s HOSTonly.
13newunit tests pass. Initial57scientificfiles301passed44.20s. Added5audit tests;
FINAL58files306passed40.33s,0errors/fail/skips, finalJUnitXML. Sets overlap:
do not sum them or call this fullrepo tests. All requiredprocessescompleted.

## Next Concrete Research

Don't keep extending lookback or weakening gates: temporalphase ambiguity is
now explicit. Investigate controlled temporal contrast / phase-time decorrelation
to distinguish stationaryphase response from a PRESPECIFIED boundedparametric
temporal nuisance family. First theoreticaltoy prerequisite: two different causal
phase-time schedules with same declared average phaseadvance/excitationbudget
should break the SPECIFIC cos(omega*t)*cos(phi) alias; include ambiguous/unexcited
controls, noisy commonseeds, errors and assumptions. Arbitrary timevarying
nuisance withoutregularity remains nonidentifiable; don't claim universality.
Those toyphase schedules are NOT yet legal equivalent-torque IPMcommands.

Then map any successful conditional sensing idea to actual permissible motor
probe commands/current constraints/torque costs before claiming control gain.
Or build legitimate common-command current-only paralleljoint10/joint12 observers
with bumplessPI and calibrated residualmodel comparisons. Need export of measured
current/knowncommands (not provided by innovation-onlydataset) for that track.
Actual closed-loop candidate must beat strongfixed10/12 and disturbanceobserver,
fresh preregistered seeds and untouched finalholdout, no tuning on final data.

Final110200--110219/old99200--99219 LOCKEDUNOPENED. Consumed108204--108209 remain
consumed. No absolute mechanicalshaftangle in linearisotropic plant; estimated
fluxphase is notshaftangle.80Hzreference modulation is notPWMcarrier. No
switchinggate/deadtime/core/saturation/hardwarevalidation, no uniqueidentification
from nameplate, no publishednovelty or safehardwarestart claim.
