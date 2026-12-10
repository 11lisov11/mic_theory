# Causal adaptive phase windows: acquisition and temporal-consistency ablation

Registered2026-10-06 before new outcomes; isolated diagnostic, NOT newcontroller.
No newseed, finalholdout, hardware or true state in algorithms. Old66dependencies
and rawfiles remain frozen. Same originaljoint10fixed80plant/control/noise.

At each original100ms blockendpoint, use ONLY past received measuredcurrent-
timestampprior innovations and estimated rotorFLUX phase. Same fluxnorm.02Wb,
every10th100us sample, fixed sensorR whitening. Try durations100,200,300,400,500,
600ms IN THIS ORDER, never more than600ms nominalspan or601ms actualoldestage
includingdelay. No futurepoint, trueangle/speed/distortion/case label passed.

Geometryarm: choose shortest duration passing frozen phase_statistics(>=60
samples, maxcircle gap30deg). Score wholewindow phaseDCnorm. Guardedarm: require
that BOTH timestamp halves independently pass samegeometry; their phaseDCvectors
must differ <=.25+.1*max(normearly,normlate) in sensorR units. Choose shortest
passingduration, score LATEHALFphaseDCnorm, reject if none. Fixed threshold is
an EXPLORATORYengineering criterion, NOT probabilistic calibration, confidence
or a temporalLipschitz bound. No thresholdretuning after seeing outcomes.

Store span/actualage, earlylatephasegeometry, discrepancies/tolerances, all
failedattempts and raw current-only observations [sampleindex,receivedindex,
estimatedphase,whitenedinnovationalpha,beta]. Missing output is ABSTENTION,
never0. Finitehistory maxage limits stale measurements but doesnot ensure that
the current physicalmotor state is accurately represented. The new score
refers to an acquired historicalphasewindow, NOT instantaneous identifiedbias.

## Conditional Theory And Unresolved Ambiguity

Existing curvaturemeanerror bound remains conditional on stationary mapping.
If known temporalLipschitz bound||f(t,phi)-f(T,phi)||<=L*|T-t| holds, positive
phaseweights add <=L*oldestage to the knowninterpolation bound. Guardedarm uses
latehalf so its actualmeasurementage is smaller, but L is UNKNOWN in motor
loops. Earlylate agreement cannot supply it. Don't manufacture confidence.

Explicit adversarialexample: phi(t)=omega*t, observedinnovation=cos(phi(t))^2.
HypothesisA has stationary residual .5+.5*cos(2phi) with phaseDC.5; hypothesisB
has timevarying odd function f(t,phi)=cos(omega*t)*cos(phi), whose instantaneous
uniformphaseDC is0. Their ONE sampledtrajectory is IDENTICAL. Halfwindow means
can agree and temporalguard pass under BOTH, despite different interpretations.
This is a deterministic nonidentifiability example, not evidence to discard.
Aliasedodd13, poorcoverage, phasewarp and uncalibratednoise limitations remain.

## Prerequisites

Fixed toyphaseperiod250ms,1000Hz observations, endpoint800ms, identityR. Stable
signalb=[.2,-.1]+[cos(3phi),.3*sin(3phi)] must be rejected byfixed100ms coverage
but acquired by geometric and guarded rolling variants with error<.01; agecap
holds. Abruptb increasesalpha by1 at550ms: geometric may averageold/new values,
guarded must ABSTAIN (not count this as a measurement). Retain estimatedphase
constant case asunobservable. Phase-lockedtemporalalias toy above must be
recorded as passing despite instantaneous hypothesisBDC0; no globalcertification.
Tests also check causality/order/dropouts/receipt-delay, shortpartialwindows,
no truth interface, exactreadonly oldwindow/score and controlleridentity.

## Training Replay And Registered Decision

All72consumedtraining108204--108209 x4cases x3distortions, same2.5s startup/load/
Rsdrift/noise/delay/quantization. Eight historicalcontrollermetrics and BOTH
prior harmonic/phase windows andscores match before eligibility. Rawcurrent-only
observations are saved for future offline causaldiagnostics; nottruecurrents.
Window endpoints[.8,2.5)s include17ticks; scoring>=80%accepted/all17 represented.
Earlierlookback is allowed butcausal, actualage reported. Failures retained.

Acquisitionhypothesis: geometry ANDguarded meanacceptedtick fraction on ALL18
slow_composite trainingruns each>=.5 (fixed100ms oldfraction retained). This is
descriptivepilotgate, not freshstatisticalvalidation; don't addseeds optionally.
Classificationgate for EACHarm: all72complete/identical/scoreeligible; sixseed
jointdifference max(none,current_sign)-constant in drift/composite; two-test
sign/Holm.05; AUROCconstant-vs-both>=.75allfourcases. Same missing-score rules,
no survivortests. Report everycell/arm, includingguardloweravailability.
This changes ACQUISITION notcontrol, so no trackingefficiencygainclaim.

Require all toyprerequisites before replay. Freeze geometry andtemporalguard
before results; don't soften them because low-speed coverage fails. Final
110200--110219/99200--99219 remain LOCKEDUNOPENED. Fixedjoint10/joint12 and
disturbanceobserver comparisons stillneeded for an actual mode-selector.
No novel-law/absoluteangle/hardware/PWMgate validation.80Hz fluxreference!=PWM.
