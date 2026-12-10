# Checkpoint: fresh noisy full-startup study completed; conditional benefit

Supersedes research_checkpoint_20261006_voltage_bias.md. Read the prior report
and docs/voltage_bias_full_loop_protocol.md. Hardware untouched/OFF. Unrelated
tracked changes/deletions preserved. No old frozen module changed.

New control/voltage_bias_fixed80_foc.py uses ORIGINAL conditional fixed80 blocks
for bothjoint10/joint12bias-aware arms. tools/study_voltage_bias_full_loop.py
starts physicalmotor/observer/fulltimestampreplay at0; noise/impulses/quantization/
dropouts/delay and actualspeedramp, load/Rsdrift retained. No pending-history
approximation. Truecurrent/speed/distortion/parameters evaluation/modelonly;
policy receives currents only. extra stationarynormal1V orcurrent_sign1V*tanh
(truecurrent/.05A) isASSUMEDerror not identified inverterphysics. Biascandidate
sameprior1V^2/Q0 as frozen shortpreview; no retuning ortruebias input.

PREREGISTERED144jobs:6NEWexploratoryseedclusters108204--108209 x4cases
nominal/parameter_drift/composite/slow_composite xdistortionnone/constant/
current_sign x2armsjoint10/bias_projected x2.5s. All144 preserve failures.
FULLREGISTRY108204--108209 NOW RESERVED/CONSUMED once this run opened. Do not
classify them as unopened again, even if a process is interrupted.
Final110200--110219 andold99200--99219 remain LOCKEDUNOPENED. No novel law/AI/
hardware/absolute mechanicalangle/final confirmation claim.

Before openingfreshseeds, firstshadow attempt preserved at
experiments/voltage_bias_full_loop/fresh_training_20261006/prerequisite.json:
nominal108200 matchedexactly, composite108201 differed(~.48%tracking) because
globalvsblock-local excitation arithmetic changed quantizedsamples. Reused
the frozen ConditionalSpectralCommissioningFOC blocks instead, no tolerance
relaxation. Two secondshadowOLD runs then matched six metrics relative1e-9/
absolute1e-10. Failed dict.update call caught/fixed by unit tests BEFORE first
shadow; firstpatch verificationfailed atomically, no partialedit. No newseed
was opened in abortedshadow. Existingfrozen manifests remainunchanged.

Completedrun outputdirectory
experiments/voltage_bias_full_loop/fresh_training_phase_matched_20261006.
Baseline identity PASS, all144trials complete with0failures/unsuccessfulsolvers.
Newcode/protocol/tests/analyzer frozen by source hashes: do NOT edit these.
Newreport tool is DERIVED/not rawfrozendependency and may be refined.

tools/analyze_voltage_bias_full_loop.py: SEED-level paired sign tests for two
prespecifiedprimarycases(parameter_drift/composite) underconstantbias, Holm
FWER.05, testsdirection/median-type improvementNOTmeanratio. SIXseed pairs,
no timepointpseudo-replication, failurespreclude eligible significance. Primary
effectmeantrackingratio<=.8both. Additional finitegrid gates: allcomplete,
all12cellmeantrackingregret<=1.1,Cu/commandnormcost<=1.05, no increasedbreachcount/
peak, no newfailures/solverbad, equalreferencebudget. ActualtrackingMAE[.8,2.5),
NOT prior100msestimatedrisk. Additional noninferioritygates descriptiveonly.
ReportEVERYcell/seed/failure, evenifprimarybenefit emerges butfullgatefails.
Bias95ellipseoccupancy timepointsCORRELATED, notconfidenceinterval/calibration.

10newunit tests passed. 378combinedtests passed39.77s but this testprocess began
before phase-reference repair; rerun finaltests after successfulfullstudy.

## Results (ALL Registered Gates Retained)

Conditional primary result: constantbias in parameter_drift ANDcomposite,
candidate beats joint10 onALL6seedpairs in eachcase. Paired one-sided signp
.015625, Holmadjustedp.03125 BOTH cases. This is conditional exploratory
statistical direction evidence under the prescribed simulation seeddistribution,
NOT meanpercentageconfidence/finalholdout/novelty/hardware proof.
Meantracking ratios .025955176/.114769261 (97.40%/88.52%lower) butseed108204
has catastrophicbaselineMAE336.539/53.199rad/s and dominates means. Allsixpairs
shown; SUPPLEMENTARYdescriptive medianpaired ratios .263987769/.246485866
(73.60%/75.35%lower). Median was NOT a preregistered significance statistic;
do not advertise mean97%as typicalgain or a bound. No failedpairdiscarded.

FULLGATE FAILS. Registered failures: finitegridtrackingregret, commandvoltage
normcost<=1.05, no increasedworstpeak in EVERYcase/distortion. Othergatespass:
allcomplete, primaryeffect>=20%, primaryHolmsignificance,Cu<=1.05, breachcount
notincreased,0newfailures/solverbad,equalreferencebudget. Primarybenefit not
equivalent to a globally superior regulator. Do NOT deploy orclaimfullpass.

Actualtracking ratio candidate/base bycase xdistortion:
nominal:none1.121439787,constant.048512251,current_sign1.034199134;
parameter_drift:none1.005878908,constant.025955176,current_sign.991635748;
composite:none1.096886348,constant.114769261,current_sign1.110945498;
slow_composite:none1.235909717,constant.133517097,current_sign.988225741.
Thus zeroextraerrorregret+12.14%nominal/+23.59%slow; mismatchedcurrent_sign
regret+11.09%composite (primarygeneralization gate fails). Not erase these.

Command-voltage normcost ratio underconstantbias1.11262nominal/1.18243drift/
1.08470composite/1.10650slow (allover5%gate). Originalunmodeledbaseline often
fails tracking/stalls, so candidate restores speed at greater voltage; this is
not equivalent to efficiency gain. Cu lower but rotor/core/switching losses
absent. No reinterpretation/relaxation of registered gate after outcomes.

Totalresearch1.35A criterion breachSTEPS joint10=14078,candidate=11 across144
runs. The11candidatebreaches occur nominal/current_sign, peak1.368054A; not0
allcases and notsafehardware. Worstconstantbias peak joint10=6.928969A vsnew
1.291635A; highbaselinecurrent recorded, numerical20Aguard nothardwaretrip.
Peakstrictgate fails none/drift1.297918->1.301608 andnone/composite1.281882->
1.292085, even thoughbelow1.35. Keep them; no relaxed tolerance postselection.

Bias95ellipse timeoccupancy is badly calibrated in manycases; e.g composite/
constant ranges .000588 to .444412 across6seeds,slow .03565 to .40535. Highly
correlatedtimepoints, NOT confidenceintervals. Thisinvalidates naive posterior-
confidence switching/risk certificates; improve calibration before using them.
No newcontrolalgorithm may receive truebias/errors/angle/speed to choose arm.

## Artifacts And Final Verification

docs/voltage_bias_full_loop_research.md (all12cells/seedpairs/gates/occupancy),
tools/report_voltage_bias_full_loop.py generated monochrome TimesNewRoman
full_loop_comparison.png/svg, visuallycheckedclean. Figure80Hz isFLUXREFERENCE
modulation, notPWMcarrier. No actualswitchinggate/deadtime/nonlinearsaturation.
Outputdirectory results.json/analysis.json/prerequisite.json/focused_tests.xml/
focused_tests_final.xml plusfigure. RawSHA
95f9e609c1e93a47f0104afd0885c434975ace51546a44013c533cd8e0fa2f71.
PrerequisiteSHAe62e8d66057cbec4474069ae543ca47f70c1c05b4f24a9626997c04df5fe5414.
58sourcedependencies+bundle unchangedverified. Hostruntime427.12s NOT MCUspeed.
Postrepaircombined378tests passed47.03s;2extra blockphasenumericregressiontests
passed. Final380tests passed38.07s,0errors/failures/skips, JUnit
focused_tests_final.xml. All neededexecsessionsfinished; no requiredprocess
left running at finalresponse.

## Next Concrete Hypothesis / Scope

Do not keep nuisance augmentation ALWAYS enabled or trust its GaussianP12
ellipse. Investigate CURRENT-only discrimination of stationary voltagebias
versus rotating/current-dependent parameter error, with calibrated confidence
and explicit default/reference mode. Maintain bothstrongfixed80 joint10 and
joint12baselines; current-dependenterror needs appropriate disturbanceobserver
comparison. No truecase/distortion/angle/speed label in decision rule.

Promising inspectable signal: antipodal/current-phase symmetry of whitened
innovation under finitebalanced probing; stationarybias versus odd-current
parameter/converterresiduals may have different sum/difference components.
Use ONLY estimatedfluxphase/current/timestamps, notmechanicalangle. Atpoor
excitation/zeroelectricalfrequency discriminationmayremain unobservable; record
that explicitly. Neither Bayesianmode selection nor symmetrycancellation alone
is presumed novel; literaturecheck required before any novelty assertion.

Firstwork on these nowCONSUMEDtraining trajectories, nofinalholdout/tuning.
Register a causal mode gate/ablation and identify calibrated measurable residuals
before freshfull-loopruns. Smooth bumpless switching,PIcontinuity,currentfilter
and common input histories of parallel observers. Reject uncalibratedconfidence
instead of assigning truebiasperfectly. If wantingfreshvalidation, preregister
and verify a NEW exploratory seedrange;108204--108209 cannotbeunseenagain.
Final110200--110219/old99200--99219 remainLOCKEDUNOPENED.
