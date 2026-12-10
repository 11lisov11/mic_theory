# Checkpoint: restricted temporal-contrast sensing prerequisite completed

Supersedes research_checkpoint_20261006_cycle_windows.md. Read
docs/temporal_contrast_probe_protocol.md and docs/temporal_contrast_probe_research.md.
Hardware untouched/OFF, pre-existing64 trackeddirty entries unchanged. No goal,
threads, automation edits, commit/push/hardware/serial/network control. All old
70frozen sources and evidence untouched. This was a normal user 'continue' turn,
not a heartbeat; final response is normal Russian prose, not heartbeatXML.

## New Isolated TOY Scope (Not Motor Control)

control/temporal_contrast_probe.py, tools/study_temporal_contrast_probe.py,
tests/test_temporal_contrast_probe.py and protocol NOWFROZEN by raw4sourcehashes.
Do not edit them. Derived tools/report_temporal_contrast_probe.py may be refined.

Externally commandedphasecoordinate is ASSUMEDfaithfullyrealized in matched
sensingtoy. It is NOT unknowntrue rotorangle or estimatedmotorfluxstate. Known
omega2pi*4, responseX=[1,cos2phi,sin2phi,cos(omega*t)cosphi,sin(omega*t)cosphi],
unknownTheta5x2, trueDCTheta[0] evaluationONLY. Estimator receivesknownprobephase/
times/measuredresponse/declaredrho, neverTheta/truerealizedphase/actualnuisancefreq.
GLS stationaryAR1 whitening, rankrevealingSVD: rank5/cond<=1e6 elseABSTAIN,
no fake pseudoinverse/ridge estimate when DC unidentifiable. No confidence claim.

Unprobedphi=omega*t givescol4=.5col1+.5col2, exactrankdeficiency. Perturbing
phase-time schedule breaks THIS restrictedalias. Arbitrarytimevariation without
regularity remainsnonidentifiable; not solved by this model.

## Equal-Budget Multisines / Strong Fixed Baseline

.5s,N1000,delta.1rad, harmonics1/3/5 of2pi/T. a1^2=x,a3^2=1-1.5x,a5^2=.5x.
Allcodedarms same4piadvance/endpoints, deviationenergy.0025rad^2s, derivative
energy3.55305758439rad^2/s; analyticpeak<=.18rad/rate<=6rad/s. Notmotorvoltage,
Cu/torque/switchingenergy equivalence. Actualpeaks maydiffer despite upperbounds.

Armsunprobedstructuralnull(notbudgetmatched),single3(x0),fixed_plus(x1/3positive,
STRONGfixedanalyticreference),fixed_minus(sameamp oppositefifthsign,ABLATIONnot
strongbenchmark),planned(minimaxgeometry over9x8signedgrid,noise0/.6, noobserved
response/modeltruth inchoice). ALL72candidateentriesfeasible; includesduplicates.

Planner selected EXACTfixed_plus coefficients [.57735026919,.70710678119,
.408248290464]. No addedadaptivity/optimizationgain above strongfixedcode.
Smallphase nullcombination yields shared differencefrequency between3/5; relative
signs altercontrast atsamepowerspectrum andderivativeenergy. Notgenericnovelty.
Matchedconditionalvariance factorsiid single.399252793,plus.316255476,
minus.537142001;rho.6single1.591129383,plus1.261285521,minus2.137557392.
Exact expectedmatchedRMSEratios .890010327/.890336047 (~11% gain), known linear
toyGaussian assumptions. Keep actualforecast not cherry-pickedMonteCarlomean.

## Fresh Synthetic Results / All Gates Preserved

RegisteredSYNTHETIC820600--820647 ALL48 NOWCONSUMED,4casesx5arms=960rows.
UnknownTheta/noise commonacrossarms,48seedclustersNOT1000timepoints pertrial.
MatchediidGaussiananisotropicR andmatchedAR1rho.6; stressesrealizedphasewarp
.05sin(omega*t) andnuisancefreq+5%, unknowntoestimator. No AIR56motorplant used.
14newunittests passed BEFORE openingseeds; rank/noisefreeguard persisted.

All768codedrowscomplete;192unprobedrowscorrectlyabstain. No discardedfailures.
Primarymatchediid planned/single3RMSE=.8542901069 (14.57099% lower),33/48wins,
rawsignP.00664164078,HolmP.01328328156. PrimarymatchedARratio=.8522190466
(14.77810% lower),32/48wins,rawP.01465247336,HolmP.01465247336. Two-testfamily
directional significance passes for THIS syntheticseeddistribution/assumptions,
NOT magnitudeconfidence or motor/hardware validation. NOtimepointpseudorep.

BOTH >=15%practicaleffects FAIL ratio<=.85 target. Geometryalreadypredicted~11%
beforeoutcomes; targetNOTrelaxed to14.5 orroundedtopass. Fixed_plus/plannedRMSE
ratio=1.0 BOTHcases (identicalcode/estimates). No scientificallynewcontrol law.
Stressphasewarp ratio=.85512708797; temporal+5%frequencyratio=2.76392711462
(~176.39% worse vs single3). Covariance/design assumptions matter critically.
FULLTRANSFERGATEFAIL: matched_effect=False,stress_nonregret=False; otherspass.
Do not hide opposite-signarm happens to be BESTunderphasewarp (RMSE.0207373
vsplus.0598561). Reportallarms rather than choosing favorablebaselinepercase.

AllarmRMSEs(single/plus/minus/planned):
matchediid .01659536/.01417725/.01864497/.01417725;
matchedAR .03319810/.02829206/.03727211/.02829206;
phasewarp .06999668/.05985606/.02073728/.05985606;
temporalwarp .15628759/.43196752/.69489739/.43196752.

## Literature Boundary

Browsed primarypapers; no genericphaseoptimizationnoveltyclaim:
https://arxiv.org/abs/1612.04568 phase-coupledmultisines2016;
https://www.sciencedirect.com/science/article/pii/S2405896320317766 constrained
electricdrivetrainmultisineidentification2020;
https://ieeeiciea.org/2006/download/keynote2A.pdf Holtz sensorlessanisotropy/
switchingtransientoverview. Report links placednear correspondingclaims. This
limitedcheck is notexhaustivepriorart proof. Needprecisemechanism/motor-specific
claim beforepublicationnovelty. Controlledtoyphase doesn't create shaftangle
information in an isotropicmotor model.

## Evidence / Verification

experiments/temporal_contrast_probe/fresh_synthetic_20261006/results.json,
planning.json,prerequisite.json,analysis.json,scientific_regressions.xml,
twoPNG/SVGfigures. Reportshowsallcases/arms,all48pairsbothprimarytests,forecast
vs finiteMCpointestimates, practical/stressfailures andstrongfixedequivalence.
MonochromeTimesNewRomanfigures visuallycheckedclean,nooverlaps.

RawSHA976e679c32cd308dd9be23a695983e63f0e148548ee013063efafe957bba5b9d.
PlanningSHAf2e08731d079030a53fd3303852fc038b4a79e43f84bb24e4bbc97a5279fc831.
PrerequisiteSHA387089b740e34b97471f8d24081ec6529060cfd0fd79b2bac0f11cfeaae23933.
4new+70historicalsources recheckedunchanged, deterministic960rowsummary verified.
Hostruntime.7052s NOTembedtiming.14newtests pass;59focusedscientificfiles
320passed39.52s,0errors/fail/skips. Notfullreposuite; overlappingrunsnotadded.
All requiredexec processescomplete. No newsyntheticholdout or motorholdout used.

## Next Concrete Work

Stop optimizing signs on this restrictedtoy: selectedcodealreadystrongfixed
and fails nuisancefrequencytransfer. Move to actualCURRENT-only motor evidence:
new isolated read-only logger exports measuredcurrent+sample/receiptindices,
knowncommandvoltage+timesteps andnominalobserverconfig. Oldinnovation-only
dataset cannot reconstruct alternate observers; NEVERrecover rawcurrents from
trueplantstate to bypass this. Reuse consumedtrainingseeds initially.

Run causal paralleljoint10/joint12 observers with SAMECOMMANDHISTORY, no policy
changes initially. Compare actualreceivedcurrentpredictions, timestampreplay,
outlier/downweighting, nuisancecalibration andhypothesisseparation under all
oldnone/constant/current_signcases. Add appropriatecurrent-dependent/oddvoltage
disturbanceobserver baseline if needed, not just pickweak fixed10 again.
No selecting arm usingtruecase/bias/error/angle. Freezeprotocol BEFORE outcomes.

ActualselectorrequiresbumplessPI,currentconstraintmap,calibratedlikelihood/
confidence,thoroughtransitions THEN freshfull-loopseeds/finalholdout. Could
follow temporalcontrastideas only afterlegalmotorprobe/current/torquecostmapping.
No newlaw/AI/controlsuperiority claim from toyGLSphase-sensing improvement.

Synthetic820600--820647 consumed. FurtherSYNTHETIC820700--820747LOCKEDUNOPENED.
MOTOR110200--110219/old99200--99219LOCKEDUNOPENED. Motor108204--108209 remain
consumed. No trueunknownangle inalgorithm, no absoluteangle sensing fromlinear
isotropicplant, no PWMgate/hardware/deploy/safetyvalidation.80Hzreference!=carrier.
