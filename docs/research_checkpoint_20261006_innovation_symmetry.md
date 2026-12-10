# Checkpoint: training-only innovation symmetry diagnostic completed

Supersedes research_checkpoint_20261006_full_loop.md as the next starting point.
Read docs/current_innovation_symmetry_protocol.md and
docs/current_innovation_symmetry_research.md. Hardware untouched/OFF. The64
pre-existing tracked dirty entries remain unchanged; no commit/push/cleanup.
GitHub issue#1 read again; no new literature novelty assertion.

## New Frozen Prerequisite

control/current_innovation_symmetry.py, tools/study_current_innovation_symmetry.py,
tests/test_current_innovation_symmetry.py and protocol are NOW FROZEN by raw
source hashes. DO NOT edit them or any prior frozen dependency. Make a separate
version for improvements. Derived report/counterexample tools may be refined.

Current-only collector gets measured current, timestamp-prior estimated current
and rotor-FLUX two-vector. It never gets true angle, speed, bias, case/distortion
or physical motor parameters. Prior phase belongs to delayed SAMPLE time, not
receipt time. Fixed sensorR Cholesky whitening, not adaptiveP/Gaussian calibration.
Observe every10th100us index with fluxnorm>=.02Wb;1000-step/100ms windows.
Least-squares [1,cos(phi),sin(phi)] on two whitened residual axes. >=60 retained
samples, >=10of12 sectors, designcondition<=10; otherwise explicit ABSTENTION.
Partial windows/duplicate timestamps/noncausal finish fail acceptance. Run score
median intercept norm on[.8,2.5)s, all17windows represented, >=80% accepted.
Scalar intercept is not volts, confidence, or absolute mechanical angle.

No controller mode changes, no new seed clusters. Reran72 loops: consumed
108204--108209 x4cases x3distortions under ORIGINAL joint10 fixed80. Callback
observes priors BEFORE frozen chronological correction; frozen run_trial remains
unchanged. All72 physical loops complete and all EIGHT historical metrics match
rtol1e-9/atol1e-10. Instrumentation is read-only/process-local, not live API.
Old joint12 fixed80 controller evidence remains a separate strong baseline;
do not combine its differently commanded innovations as common-input likelihood.

## Results / Honest Decision

All72 complete, all72 identity matches,14/72 runs insufficient score coverage.
All rejected windows are inadequate phase coverage (484 across all72 entire
trajectories); no physical simulation failures. Of14ineligible runs,12are
slow_composite, plus nominal/constant seed108204 and drift/constant108204.
Slow coverage in accepted windows/17, seedorder108204..108209:
none14,8,12,12,14,0; constant0,11,15,11,12,8;
current_sign14,13,15,13,14,11. Threshold not relaxed after outcomes.

Composite: all18 runs eligible, primary score separates constant from BOTH
none/current_sign for ALL6 seeds, descriptive AUROC1.0against each. Constant
scores1.199..8.198 versus alternatives.105.. .202. Jointdifferences allnegative.
One-case exploratory signp.015625, but registered two-test family has ineligible
drift case: Holm p remains None for BOTH. NO family significance/fresh validation
claim. Never discard missing scores and calculate a survivor AUROC/test.

REGISTERED DIAGNOSTIC GATE FAILS: allcoverageeligible=False,
primary_exploratory_separation=False,allcaseAUROC=False; identity/complete=True.
No new controller tested, therefore NO tracking/energy improvement claim. This
is useful partial training separation, not a calibrated causal selector.

## Analytic Counterexample (Important For Next Variant)

Derived tools/report_current_innovation_symmetry.py::odd_harmonic_counterexample
and tests/test_current_innovation_symmetry_counterexamples.py demonstrate:
z(phi)=[cos(3phi),0] is exactly antipodal-ODD and uniformphaseDC=0, but sampling
density w=(1+.6*cos(3phi))/(2pi) yields timeweightedintercept.3. Orthogonal
first-harmonic LS recovers this despite all12bins andcondition1.41421.
100deterministicquantile samples: intercept.2999999055, evenfraction.999999999998,
antipodal defect2.22e-15, unexplainedRMS.6403. Existing gate ACCEPTS thewindow.
This is a deterministic analytic conditional counterexample, not a statistical
motor result. The field called even_norm is ONLY the fitted-intercept proxy;
it is not guaranteed physical-even component beyond first-harmonic assumptions.
Do not rename/redefine rawscore or patch the frozen run to hide counterexample.

## Artifacts / Tests

experiments/current_innovation_symmetry/training_diagnostic_20261006/results.json,
analysis.json, odd_harmonic_counterexample.json, PNG/SVG figure, JUnit evidence.
RawSHA69f2789718b7fbf5a1c5081f066904affb66bbcfd0a86f5a0e64e1d89435da7e.
62source dependencies + bundle checked unchanged. Runtime189.25s HOST only.
Parentfull-loop rawSHA95f9e609c1e93a47f0104afd0885c434975ace51546a44013c533cd8e0fa2f71.
Report generated/checksrawsummaryandsources. Monochrome TimesNewRoman PNG
visually inspected; axes call score fittedintercept, each legend displays
scoredruns/6 (missing/abstention explicit). No overlaps found.

Initial newtestcollection import from tests package failed; fixed BEFORE new
experiment by local nominal helper (tests is not importable package). Initial
reportpatchverification failed atomically, no partialedit; corrected later.
12new unit tests pass. Focused parentdependency regression68passed5.48s.
Broader scientific54files264passed46.60s. Added1analyticcounterexampletest;
FINAL55files265passed36.77s, no failures/errors/skips, scientific_regressions_final.xml.
Sets overlap: do not sum these counts or claim full repository test suite.
All required exec sessions completed before finalresponse.

## Next Concrete Step

New isolated PHASE-PAIRED variant, not more tuning of intercept threshold.
Explicit equal phase-sector weighting/opposite-phase pairs should cancel
arbitrary antipodal-odd harmonics rather than only first harmonic. Account
for interpolation gap/noise, nonstationarity, phase-estimation error and causal
timestamps; sparse coverage remains abstention, NOT manufactured confidence.
First prerequisite: algebraic cancellation and counterexample above, odd1/3/5/9
harmonics, phase-wrap/reversal, sensor anisotropy, partial coverage and slowly
varying amplitude. Derive conditional interpolation-error bound; unknown bound
does not become a motor safety/error guarantee. Freeze new scope before outcomes.

Current raw windows store aggregate coefficients, NOT all underlying innovation/
phase samples; cannot reconstruct phase-paired metric from these aggregates.
Need new process-local collection of those signals on consumed training runs;
never reconstruct them from true speed/current/bias. Keep strong fixed10/12
references and add disturbance-observer comparison for actual controller study.
Only after reliable current-only signal, design common-command parallel observers
and bumpless PI/mode changes; THEN fresh preregistered full-loop tests.

Consumed108204--108209 remain consumed. Final110200--110219 andold99200--99219
remainLOCKEDUNOPENED. No actual PWMcarrier/gate/deadtime/nonlinearhardware model,
no unique motor identification from passport, no shaftangle/novel-law/safety/
deployment approval. Do not open finalholdout to compensate for this gatefailure.
