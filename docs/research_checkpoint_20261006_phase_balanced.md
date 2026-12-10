# Checkpoint: phase-balanced conditional repair and training replay completed

Supersedes research_checkpoint_20261006_innovation_symmetry.md. Read
docs/phase_balanced_innovation_protocol.md and
docs/phase_balanced_innovation_research.md before the next work.
Hardware untouched/OFF, pre-existing64 tracked dirty entries unchanged.
No goals, new threads, automation edits, commits, push, serial, WiFi, ST-Link
or power commands. Prior/final holdouts never opened. No novelty assertion.

## Frozen New Variant

control/phase_balanced_innovation.py,
tools/study_phase_balanced_innovation.py,
tests/test_phase_balanced_innovation.py,
docs/phase_balanced_innovation_protocol.md NOW FROZEN by this raw evidence.
Do not edit them or the prior62 sources; create a separate variant for next work.
Derived tools/report_phase_balanced_innovation.py can be refined independently.

PhaseBalancedInnovation inherits frozen current-only InnovationSymmetry sample
extraction, stores old and new windows from the SAME measuredcurrent-minus-
timestampprior innovation, sample estimatedfluxphase, sensorR whitening.
No true angle/speed/bias/case label/physicalparameters enter algorithms. Original
joint10 fixed80 run_trial remains unchanged. Priorjoint12 is separate strong
controller baseline; don't merge its different-input innovations as likelihoods.

phase_statistics(estimated_phase,whitened_innovation) sorts modulo2pi nodes,
averages exactduplicates, cyclic piecewiselinear interpolation. Exact trapezoidal
phase mean is PRIMARY (norm);48grid antipodal even/odd RMS are SECONDARYonly.
>=60 samples,>=3distinctnodes,maxcircularphasegap<=pi/6(30deg), otherwiseABSTAIN.
Same100ms blocks, fluxnorm>=.02Wb,every10th100us sample,17windows[.8,2.5),
>=80% coverage/all17 represented. No posthoc windowextension/score substitution.

## Conditional Theory / Prerequisites

For stationary periodic f(phi)=b+g(phi),g(phi+pi)=-g(phi), exact uniformphase mean
and antipodal sum recoverb independent ofdensity. This is NOT exact arbitrary
sampled-oddharmonic reconstruction. Under known C2 bound||f''||<=H, cyclic
linear mean error<=H*sum(h_i^3)/(24pi)<=H*h_max^2/12. Positiveconvexweights give
node contaminationeta<=extraeta; knownphaseerror epsilon adds knownLipschitzK
times epsilon. Temporalvariation needs ownbound. R DOESNOT identify bounds or
calibrate confidence, and innovationDC is NOT physicalvoltagebias.

32registerednoise-free cases: odd1/3/5/9 x density0/.3/.6/.85 x toyDC0/[.2,-.1],
100quantilephase samples from w=(1+c*cos(nphi))/(2pi), ORIGINALanisotropicR.
Both old LSfit andnewinterpolation compared against truewhitened toyDC ONLY
in evaluation. ALL32 knowncurvature bounds pass. Harmonic1oldLSis exact;
phaseinterpolation can be worse, report those rows. No universal estimatorgain.

IdentityR cos3/density.6 OLDcounterexample: oldDCerror.299999993836499,
new.003421128927629; ratio.0114037633264 =>98.8596% REDUCTION of THIS SYNTHETIC
alias, NOT tracking/efficiency/motor gain or statisticalnovelty. Bound.00573938746308
holds. NewquantileCDF uses fixed40001grid; earliercounterexampleused10001grid,
so tinyoldmean difference numerical only; BOTH comparators use identicalnew
samples. No changing phase/node/coverage thresholds after outcomes.

Retained explicit limitations:
- odd13 on13equalphases repeated8 givesconstant1, truephaseDC0, newgapgate
  accepts. Knownbound3.289868>1, correctlycan'tcertify. Repeatingaliasedphases
  doesnot addinformation. No finitegapgate withoutbandlimit/smoothness guarantee.
- cos3/density.6 amplitude1->1.04 ramp givesapparentDC.00348955150618;
  augmentedknownbound.04573938746308 holds (eta.04).
- estimatedphasewarp+.05*sin(3phi) givesapparentDC.0775658466781;
  augmentedknownbound.154441957298 holds (Lipschitz3*.05).
Allareknown synthetic assumptions, not measuredcalibration ormotor constants.

## Full Training Replay (No Control Changes)

72consumed108204--108209 x4cases x3distortions, originaljoint10fixed80 noisy2.5s
startup/commands/constraints/delay/replay. All72physicaltrialscomplete; allEIGHT
historicalcontrolmetrics match rtol1e-9/atol1e-10. ALL72 oldwindow arrays and
oldscore dictionaries EXACTLYequal previousdiagnostic. Sameinputfairness verified.
No newseed used; no oldseed masquerading as confirmation.

Newineligible20/72 vsold14/72. All18 slow_composite run scores NOW ineligible:
none/current_sign0/17 acceptedwindows eachseed; constant0,0,7,0,7,0.
Also nominal/constant108204 (10/17) anddrift/constant108204 (6/17). Both
estimators agree these latterineligible. Newrejectedwindows679, allphasecoverage.
This is strictergeometry givinghonestabstention, NOT a successfullow-speed
estimator, NOR worsetracking since regulatorcommands unchanged. No gate relaxed.

Compositeall18eligible, same6trainingseedconstant-vs-both AUROC1.0descriptive,
constant scores1.20484..8.37282, none.11769.. .20996/current_sign.11025.. .18148.
Jointdifferencesall6negative; rawonecase signp.015625. Driftcaseineligible means
HolmPNone forBOTHprimarytests. No family significance/confirmation claim.
REGISTEREDFULLDIAGNOSTIC GATE FAILS: coverage/significance/allcaseAUROCfalse;
allidentity/complete true. No actualmode-selector/controller improvementtested.

## Evidence / Verification

experiments/phase_balanced_innovation/training_replay_20261006/results.json,
prerequisite.json, analysis.json, scientific_regressions.xml, twoPNG/SVGfigures.
Report docs/phase_balanced_innovation_research.md shows all32toy andall72
training scores/missingness/gates, conditionalproof andcounterexamples.
MonochromeTimesNewRoman figures visually checked: nooverlaps, axesare diagnostic
nottrackinggain; slowempty panel explicitly saysinsufficientphasecoverage.

RawSHA738376512043ddeb80fe64bccee4d418eaf3007bedc731bd15337d0082be4816.
PrerequisiteSHAf9c72c807b5b9157776181cc6bb3c2f84c2882e604ac58f160400f15eb438523.
66sources + bundle verifiedunchanged. Runtime177.90s HOST, not MCUtime.
23newtests passed. Focusedscientific56files288passed44.05s, zeroerrors/fail/skips;
includes prior265 plus23new, NOT fullrepo suite orsum ofoverlappingruns.
All requiredexec sessions finished. Finalfrozen summary/source check required
after any derivedreport changes; neverpatch raw to claimpass.

## Next Step / Missing Work

Investigate NEW causal cycle-based/adaptive window variant to obtainphase
coverage at lowfluxrotation: stop only on sufficientlycomplete estimatedflux
cycle, with explicit maxage/staleness/timevariation gating. Not simple longer
window/higherconfidence: time/parameter/load changes can alias intoDC and
observerphase can be wrong. Existing100msphasevariant remains frozen/failing.

Prerequisite should compare equal-phase paired samples at differenttimes with
bounded temporaltrend; test ramps/loadchanges/phasemistracking/anisotropicnoise
and unresolvedharmonics withall counterexamples retained. Preserve abstention
when observability insufficient, do not emulate missing oppositephase withtruth.
Before an actual controlmode gate, sharedcommandparallelobservers, causal
predictive residual calibration andbumplessPI are still REQUIRED; strongfixed10/
fixed12 + appropriate disturbanceobserver baselines. No newcontrollerclaims
from intermediate diagnostic separation.

Consumed108204--108209 remainconsumed. Final110200--110219 andold99200--99219
remainLOCKEDUNOPENED. No absolute mechanicalangle inisotropiclinearplant;
estimatedfluxphase != shaftangle.80Hzreferenceexcitation != PWMcarrier.
No switchinggates/deadtime/saturation/coreloss/bearingcurrent/hardwarevalidation,
no uniquelyidentified motorparameters fromnameplate, no safety/deployapproval.
