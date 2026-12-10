# Checkpoint: stationary voltage-bias observer ablation

Supersedes research_checkpoint_20261006_coupled_preview.md. Read
voltage_bias_observer_research.md and BOTH voltage_bias_observer protocols.
Related issue1 speed/flux prerequisite, not absolute shaft-position solution.
No hardware/firmware/ST-Link/serial/WiFi/power/git/automation actions. Preserve
all unrelated tracked dirty changes and old .tmp_pytest deletions.
DO NOT EDIT any source frozen in parent, v1 or v2 manifests; add versions instead.

## New Code

control/voltage_bias_induction_ekf.py: joint12=[state6,logRsRrLmLeak4,biasAlphaBeta2].
Only measured current2 in correction; stationary additive-voltage hypothesis.
Exact continuous and RK4 discrete tangents including bias/log coupling; Joseph
covariance, same log bounds+/-.7. Bias mean0/prior1V^2/Q0, no arbitrary fitted
drift hyperparameter or true bias/speed/flux input. restore_joint10 copies real
estimated x/P/Q into12, independent bias prior. controller_motor logs6:10 ONLY.

control/bias_aware_coupled_preview.py adapts the immutable frozen preview with
scoped process-local patches and a read-only ten-state view for finite-burst
controller. bias_observer estimates bias but retains original current filter;
bias_projected additionally shifts current-voltage-map offset by gain*estimated
bias. Same disk constraints/objective/PI/antiwindup/reference and physical prior.
These patches are NOT thread-safe; never live-control/firmware APIs.

tools/verify_voltage_bias_transition.py independent motor implementation from
mic_practice, sixteen estimated anchors,twelve dirs,200known-input steps,held0V,
anchored bias[.7,-.4]V; FD1e-5*STD12 and registered tolerance5e-5*(1+maxnormalized
derivative). Independent state agreement and192/192directions passed. Maximum
error/tolerance4.12607816e-5. Known-input numerical prerequisite only, NOT a
closed-loop policy derivative/calibrated uncertainty/safety certificate.

## Preserved V1 Failure And Repair

V1 promotion happened at controller construction, AFTER the timestamp replay
ring captured a10D time0 prior. Delayed first correction rewound joint12 to10,
then Joseph12 residual could not accept10-row gain. ALL448 new-arm delayed
latent points failed (224perarm), centers failed too. Failure string broadcast
(12,2)/(10,2), completed3steps. This is a scope/interface bug, not motor instability
or safe clipping. No failed point discarded or surviving weight renormalized.
V1 numerical baseline reproduction passed and independent transitions passed,
but both overall registered diagnostic gates FAILED due to these exceptions.

V1 rawSHA2c71abd7ade1c6ed0a4f1b8f5ca44213e48344e7c52795d3da9da38eba894bcf,
runtime77.31s. Code/raw/test artifacts remain immutable in
experiments/voltage_bias_observer/prerequisite_20261006. Earlier358tests passed
but missed ACTUAL delayed feedback in new preview adapters: anti-oracle maskall
test plus direct12D replay test were insufficient to cover replay construction.
Initial newtest collection import failed, repaired testfixture BEFORE v1run.

control/bias_aware_coupled_preview_v2.py promotes x/P/Q before replay construction.
tools/study_voltage_bias_observer_v2.py repeats IDENTICAL equations/gates/prior/
points/references/seeds.8new regressiontests actual delayed corrections+dropouts,
v1bug retention/first3commandidentity/no-oracle; all pass. V1 aggregate used false
branch_changed compatibility placeholders; those are NOT branch measurements.
V2 removes these unused per-point/summary fields; no branch-stability statistic
may be inferred from V1 placeholders. Bothv1/v2sources preserved under manifests.

## Repaired OLD-Grid Results

Same16 OLD anchors108200--108201 x4cases x2times(.35/.8s), fixed80only,3arms x
(28cubaturepoints+center)=1392full100ms forecasts. Eacharm448latentpoints+16centers.
No NEW motorseeds/holdout. No future randomnoise/dropout/impulses/quantization/
onlineparameterdrift/processdraws; currentdelay0/3 retained but3pending pre-horizon
samples omitted. Actual speed reference HELD atanchor, not full speedramp.
CapturedP10+ASSUMEDindependentstationary1Vbias/.01Acurrentoffset priors unchanged.
Pure voltage cubature supports +/-sqrt14V=+/-3.741657V, NOT +/-1V. Prior uncalibrated.

Fixed80 joint10 shadow matches previous frozen80 risks/peaks/reference budgets
relative1e-9/absolute1e-10. Allnewpoints+centers now complete,0solverfailures,
reference budgets exactlyequal under registeredtolerance. All diagnostic gates
PASS for both newarms, including >=20%degradedrisk,case<=10%regret,currentbreaches
<=halfbaseline,worstpeaknotincreased,0failures,copper<=1.05baseline,centerabsolute
regret<=1e-6. This is OLD diagnostic evidence, NOT statistical confirmation.

Metric is weighted squared speedESTIMATIONerror(1rad/s scale)+squaredfluxnorm
ESTIMATIONerror(.02Wbscale), not controltrackingMAE. Meanrisk joint10 ->projected:
nominal117.522398->.316383063 (ratio.002692109),
parameter_drift125.346704->.343633581 (ratio.002741465),
composite125.594931->.329423319 (ratio.002622903),
slow_composite38.840291->2.587575758 (ratio.066620916).
93.34--99.74%DIAGNOSTIC risk decrease under MATCHEDstationarybias model/oldanchors.
Do NOT call it93--99%speedtracking improvement, efficiency or robustglobalgain.

Research1.35A alpha-beta currentcriterion breaches:joint10=46/448,
bias_observer=0/448,bias_projected=0/448. Maximumcurrent1.853403687->1.310656971
observeronly ->1.261958100estimated-biasprojection. Strong improvement comes
mainlyfrom separate nuisance estimation; filterreducesremainingmaximum further.
Finitepoints notworstcase/probabilistic safety and NOT hardwareauthorization.
Weighted statorCu ratios projected .8761495/.9103243/.9073921/.9290185 cases;
7.10--12.39%lower diagnostic statorenergy, not total drive losses oractualefficiency.
Zero-biascenterrisk0 allarms (exactmatchedmodel/noise0 sanity check, not real
commissioning/noise-regret evidence). Core/rotor/switching losses unmodeled.

## Artifacts And Verification

experiments/voltage_bias_observer/repaired_20261006:
results.json/derivative_check.json/analysis.json/voltage_bias_ablation.png/svg/
focused_tests.xml/focused_tests_final.xml. Monochrome TimesNewRoman plot visually
inspected clean. docs/voltage_bias_observer_research.md generated by
tools/report_voltage_bias_observer.py (derived, not frozenrawdependency).
Rawv2SHA d7da8bde47ad84fc4fdb4750600cfeee4502fc9f1b8d0a2950122f8804b2d1c9.
Derivativev2SHA18dbdc83e7d6cfdf7bfc22f100cc28c014a5f31e87a236f3f27bba925644cb2b.
53v2sources+bundle verifiedunchanged; priorfinite/v1hashes also unchanged.
V2runtime174.68shost ONLY, NOT MCU timing. Final368tests passed40.88s,0errors/
failures/skips. All needed execsessions complete, no process shouldremain.

## Next Research Step

Treat joint12+bias-aware projectedFIXED80 as the STRONG reference for subsequent
information-seeking policies. Nuisance-state augmentation itself is not claimed
novel. Biasmatched simulation improvement does NOT establish dissertationnovelty
or beat other established disturbance observers. Do not claim nonlinearAI/PWM
novelty from this correction or sensorlessabsolute mechanicalangle estimation.

Before freshtrials register full-startup speedramp/noisytest protocol with:
matchedconstantbias,bias0noise-regret,currentdependent voltageerror/modelmismatch,
parameterdrift,currentoffset,assumedprior mismatch; identical physical seedpairs,
sameexcitation/currentlimits/feasiblefallbacks, failuresretained. Clonecomplete12D
timestampreplayfromstartup (no pending-history omission), realPI/filtercoupling.
Addproper disturbanceobservercomparators; verify input/transition/projection
Jacobian/no-oracle behavior before using actual performance results. Measure
coverage/calibration and hostcost; no arbitraryprior shrinkage until gatespass.
Freshpairedseed inference, clusterbySEED not times/latentpoints. Finalholdout
remainsclosed until selection+primarymetric/regret/current/costgates frozen.

Seedledger unchanged:107200--107209consumed,108200--108203consumedearlier.
108204--108209stillUNUSEDtraining(subjecttoledgerrecheck).110200--110219final
LOCKEDUNOPENED,99200--99219olderreservedunopened. Hardware OFF, no firmwarechanges.
