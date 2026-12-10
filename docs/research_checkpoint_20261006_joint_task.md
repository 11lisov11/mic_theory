# Checkpoint: joint task derivative prerequisite

Supersedes research_checkpoint_20261006_conditional_spectral.md. Read
joint_task_information_research.md plus the two joint_task protocols. Issue1
stillOPEN, updated2026-10-02T23:34:58Z. No hardware/firmware/git/automationchanges.
Unrelated tracked dirty files/deletions preserved. Do NOT edit frozen source
dependencies for either spectralpilot or newjointaudit/derivativecheck artifacts.

New control/joint_current_task_information.py: full14 known-input RK4 tangents
for initiali2/psi2/speed/load/logRsRrLmLeak4/voltagebias2/currentoffset2. Current
offsetaffectsmeasurementONLY. SVDfinitejointprior posterior withwholeunobserved
basis; no-data=>exactprior, zero-fluxnormtask=>explicitfailure, no angle/truth.
Risk is commonfuture normalizedspeed/flux variance, NOT closed-loop/certifiedrisk.

RegisteredpriorSTD [.05,.05,.02,.02,5,.1,.2,.2,.2,.2,1,1,.01,.01], multipliers
.5/1/2;400stepshistory +200stepsheldlastvoltage. Sameanchor/mask/R/prior/task
across fixed10/40/80 recordedinput histories at40anchors from OLD108200--1.
No newmotortrials/seeds/holdout.360scores/120ranks,0failures. Atcentralprior
jointtask choicechanges13/40vsSAMEjointposteriorparamtrace (slow8/10),12/40vs
olddata-onlyparamtrace. Otherpriorchangesvsfiniteparam12/40and13/40;prior-
sensitiveanchors3/40. MeanLOCALmin-taskvariance/80 ratios .766994/.727719/
.681815: selectionminimum makesratio<=1byconstruction, NOT actualerrorgain.

Counterfactual replaypeak2.379978639A,51/360above1.35A;heldfuturepeak4.424164058A,
198/360above. Thesearecorrelateddiagnosticcells, NOT original protectedmotortrial
violations. DO NOT deploythisknown-inputtaskasfeasible/current-safe selector.
Nextcoupledpreview must includeCURRENT-onlyobserver+controller/projection/PI,
separatehypothetical latentstate fromestimatedfeedback, notperfect-state feedback.

Independentderivativecheck40anchors x14directions=560;allpassed,0statefailures.
Full200futuresteps;centralFDstep1e-5*STD;maxnormalizedderivativeerror1.57498e-8,
maxerror/tolerance.0002882654. Testsalsoindependentstates/speed-3/0/120;novelty/
coverage/controlgain NOT inferred. Numericalprerequisitemerelycorrectforassumedmodel.

Initialfloatkeyauditabortbeforeevidencefixedwithintegergrid+regressiontest;
no rawsuccessoverwritten. SVDroundofftestuses1e-14propernumericaltolerance.
FinalcombinedfocusedJUnit319passed35.02s,0failures/skips. PNG/SVGvisualchecked.
Artifacts experiments/joint_task_information/prerequisite_20261006:
results.json/scores.csv/rankings.csv/derivative_check.json/focused_tests.xml/
joint_task_audit.png/svg. No running session should remain afterfinaltestpoll.
RawjointSHA09c3166d9bc467555c7f14896b40411bf710b1da0e4f1fe57e04fb95d3eeb26e.
DerivativeSHAd4e56eb487dde3ef77c40eec0251580f461c19831f9df9b9716df0794f54c1fa.
OriginalsourceSHA9c19a7d6cd4a16977d23acf15fca139f997057cef3a24dc2c6e8d62d539ec385.
Dependenciesandbundlechecked,8workerhostruntime2.35s/2.34s NOT MCUproof.

Next1 buildcoupledcontroller/current-onlyEKFprediction derivative model with
latent uncertainty separatefromobserverstate, delay/noise andrealPI/projection.
Knowncurrentmeasurementcorrection only; no true speed/angle/actualmotor inputs.
CheckFD+active-set nondifferentiability, thenregisterfreshpilot beforeanynewseeds.
Worst-caseregretgate/costs; projectedfixed80 strongestbenchmark. No caseoracle.
Preserve assumedfinitepriors/nonlinearcoverage limitations, addcalibration later.

Seedledger unchanged:108200--108203 CONSUMEDprior;108204--108209 stillunused
training(subjecttorecheck);107200--107209 consumedprior.110200--110219final
LOCKEDUNOPENED;99200--99219olderreservedunopened. No furthergainsclaimed.
