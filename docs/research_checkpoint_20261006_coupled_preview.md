# Checkpoint: current-only coupled preview and finite voltage-bias audit

Supersedes research_checkpoint_20261006_joint_task.md. Read
current_only_coupled_preview_research.md and the two new preregistered protocols.
Issue1 remains open: this is a RELATED current-only speed/flux prerequisite,
not a solution to absolute shaft-angle observability in the isotropic model.
No hardware/firmware/serial/WiFi/power/git/automation mutations this turn.
Tracked unrelated dirty changes/deletions preserved. Do not modify frozen sources.

## New Tracks And Evidence

control/current_only_coupled_preview.py separates hypothetical physical6/log4/
voltage-bias2/current-offset2 from copied observer.x10/P10/Q/R and real PI memory.
Observer receives ONLY generated currents, original sample indices, delay0/3;
controller receives ONLY observer estimates. Projection recomputed each100us.
No perfect speed/flux/parameters fed to policy. Missing-current anti-oracle tests:
changing hypothetical speed/parameters/bias changes model but not commands or
observer estimates. Zero-delay sample0 not reused. Delayed pending pre-horizon
samples omitted (warmup approximation); future reference speed held at anchor.

tools/study_current_only_coupled_preview.py reproduces8 OLD fixed80 baselines,
108200--108201 x4cases, same physics/randomness, captures16 estimates after current
correction before command at3500/8000steps. Tracking/estimation/peak/copper/torque/
reference-budget identity tolerance relative1e-10/absolute1e-12 all passed.
Snapshots contain no actual motor/speed/load/angle. No NEW independent motor seeds.

96 full100ms futures:10/40/80Hz xpoint/common-noise x16anchors.0failures,
0hypothetical1.35A criterion breaches; max0.944211649A. Equal complete-cycle5%
reference budgets. Future common-noise uses one registered realization peranchor.
20ms local maps:224/224directions converge at paired central1e-4/5e-5*STD;
0branch changes/nonconvergent maps,16/16anchors locally usable. This is numerical
FD convergence, NOT independent analytic derivatives/calibration/global smoothness.
57shortpreview calls peranchor (912total) plus96full previews,57.02shost runtime.

control/coupled_finite_belief.py and tools/audit_coupled_finite_belief.py add a
PRE-REGISTERED finite assumed prior audit. Captured joint P10 +independent1V
stationary-alpha/beta voltagebias/.01A currentoffset priors. Cholesky spherical-
radial14D rule28points, +/-sqrt14*factorcols, weight1/28; mean/cov checked.
IMPORTANT: pure voltage points are +/-3.741657V, not +/-1V; calibration absent.
16anchors x3frequencies x(28points+center)=1392full100ms forecasts,136.49shost.
No future random noise/dropout/quantization/impulses/drift/processdraws in this audit.
No failed point discarded/weightsrenormalized. Risk is physical-minus-estimated
speed squared (1rad/s scale)+flux-norm squared (.02Wbscale), NOT command tracking.

All1344latent points complete;0solver failures;127hypothetical1.35A breaches,
max1.853403687A. Only8/48candidatecells pass finite-point current criterion.
191/1344points change feedback branch versus corresponding frequency center.
ALL127breaches from pure voltagebias columns10/11:65/62 respectively.
ALL191branchchanges fromsamecolumns:96/95. Other prior directions remain quiet
on this specific grid; not universal robustness proof. Constant stationarybias
is an assumed nuisance, NOT experimentally demonstrated inverter behavior.
10jointobserver cannot estimate that bias separately; causal explanation beyond
grid isolation must be checked with nuisance-observer ablation, not assumed.

Diagnostics minchoice:13/16anchors NONEfeasible;40/80/10Hz eachselectedonce.
Min/80riskratio <=1 byconstruction where80feasible, NOT control gain. Allfreq
risks/currents retained. Do not deploy selector/fallback80 when80 also infeasible.
Finitecubature is not worst-case/p-confidence safety. No hardwareapproval,
statisticalgain/newlaw/novelty/efficiencyclaim. Calibratedrisk not established.

Artifacts experiments/current_only_coupled_preview:
prerequisite_20261006/captures.json/results.json/focused_tests.xml;
finite_belief_20261006/results.json/analysis.json/finite_belief_audit.png/svg/
focused_tests.xml/focused_tests_final.xml. Figure visually inspected clean.
tools/report_coupled_preview.py is a DERIVED report/plot tool, not frozenrawsource.

RawparentSHA2dc4d7b5c6e29ab3604c67b779a6063e1cb820e409bd033c61446bd1fbe24d64.
RawfiniteSHA766f6489e879f9e5b33db9ac3674ae57d25c2206d47ca7eddf041adcb0a3537e.
OldspectralSHA9c19a7d6cd4a16977d23acf15fca139f997057cef3a24dc2c6e8d62d539ec385
andoldjointSHA09c3166d9bc467555c7f14896b40411bf710b1da0e4f1fe57e04fb95d3eeb26e
unchanged; allsourcehashes andbundlehash checked. Parent38/finite42dependencies.

Tests: preliminary19newpreviewtests+4cubaturetests+3reportgrid/hash tests passed;
combined338then342passed. Final345passed35.64s,0failures/errors/skips, JUnit
focused_tests_final.xml. All execsessions completed; no needed process running.

## Next Concrete Hypothesis

Do NOT keep searching spectrum frequencies to compensate for unmodeled constant
voltagebias. First add an isolated CURRENT-only joint12 EKF with separately
estimated alpha/beta voltagebias, keeping latent hypotheticalbias UNKNOWN to
policy. Registered ablation against frozen joint10: same samples/PI/projection/
priors/voltage support, bothbias0 and finitebias cases. Check augmented transition
Jacobian independently, delayed replay Q and no-oracle behavior first. Current
projection must account for estimatedbias; not just improve estimator plots.
Constantbias model scope explicit; current-dependent distortions separate track.

Before results register gates for bias0 regret, speed/flux estimation, current-
criterion breaches, solverfailures, excitation/voltage/coppercost and hosttiming.
Oldanchors only prototypediagnostics; freeze selectionbefore fresh full-loop
common-seed trials. Nuisance covariance must be calibrated rather than arbitrarily
shrunk until allpoints pass. Risk selector fallback80 ONLY if same criterion
passes; allcandidatesfail ->explicit reject, not fakefeasibility.

Include actual speedcommand ramp, complete pre-horizon timestamp replay and
noise/drift corners before any livecontroller use. Still no true shaftangle
observable in this model; don't rebrand speed/flux result as rotorposition proof.

Seedledger unchanged:108200--108203 CONSUMED earlier;107200--107209consumed.
108204--108209untouchedtraining (recheckledgerbefore use).110200--110219final
LOCKEDUNOPENED,99200--99219olderreservedunopened. No fresh seedclusters thisturn.
