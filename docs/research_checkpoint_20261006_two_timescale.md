# Research checkpoint: spectral commissioning and current-reference safety gap

Read `two_timescale_commissioning_research.md`. Supersedes checkpoint
`research_checkpoint_20261006_commissioning.md`. Preserve ALL earlier frozen files.

This turn272full2.5s trials/6.8million live100us steps. No numerical failures,
2.8A violations or voltage clipping; TWO1.35A extra research-envelope breaches.
244focused tests passed/JUnit in current-budget pilot; three PNG/SVGs viewed clean,
source/input hashes match. No hardware, firmware, git or automation mutations.
Preserve dirty config/env.py,control/scalar_vf.py,mic_ai/core/env.py,ident files,
and existing .tmp_pytest deletions.

New control/two_timescale_commissioning.py: finite5%flux-reference sinusoid300--
1300ms plus optional100ms fast d-axis burst. Same mean/RMS budget for integer
frequency cycles; actual current/copper/flux measured separately, EVALUATION ONLY.
LIVE estimated histories do not count delayed replay twice; received/rawNIS<=25
post-step masks, estimated anchors never replaced with future/true state.

128factorial0/2/5/10Hz x2fast x2RsQ x4cases x2seeds104200--104201 CONSUMED.
Best10Hz controls denseMAEchanges nominal-6.53%,drift-11.60%,composite-19.90%,slow
-4.86%; no BOTHcase>=20%pass. RawSHA
3efc96dd7857d72573a461bb0bc2a2663d4808f2847a8437fd82a936431d9485.

Separate80follow-up0/10/20/40/80Hz/commonRsQ1e-5;105200--105201 CONSUMED.
Best eligible drift burst80Hz speed-48.88%,peak+4.33%; compositebest10Hz-19.00%,
no globalpass. Some raw nominal80Hz/composite40Hz speed gains are REJECTED by
current-peak criterion; do not advertise those unqualified cells. RawSHA
2fb19a7e8508e2e5896b4df65e8793c56ada07bc2defe52b56ea6184f0ad14f8.

Separate64common1.25A CURRENT-REFERENCE limit all cells0/10/40/80Hz,106200--
106201 CONSUMED. Best eligible speed changes-21.70%,-8.92%,-9.08%,-3.76%;no pass.
Seed106200/drift/no_fast80Hz actualpeak1.366866A;fast80Hz1.365073A exceed1.35A,
despite1.25A references. Actual-current cap is NOT enforced by reference ellipse.
RawSHAd5f8dd0557db1cb2fd990323ec77d24bd65369639f1ce9d1dcf84470aba3b85a.

New four_parameter_current_information.py includes leakage as FOURTH target:
all14tangents FD checked,data-only nuisance projection before prior;zero-input/
noise/rotation/unit invariance.1360causal histories audited without propagation
failure. Local parameter posterior-trace/eigenvalue is NOT actual controlgain,
calibrated coverage or mechanical shaft-angle information.

Prepared predictive_current_voltage_projection.py: exact FROZEN-SPEED electrical
ZOH current-affine map/estimated converter drop;SciPy SLSQP nearest voltage under
predicted-current+voltage constraints, explicit infeasibility.5tests pass.
NOT used in pilots/firmware; NOT actual-current or timing proof. Existing discrete
ai_pwm_gateway was READ ONLY, not replaced. Next apply filter FAIRLY to all strong
fixed/no-modulation references/candidates, with correct current-loop backcalc
and speed anti-windup;supervisor handles infeasibility;check actual envelopes and
uncertainty/model residuals. Register new protocol/source/seed range first.

Unused104202--9,105202--9,106202--9 training;110200--110219 confirmation untouched
and LOCKED.99200 was previously reserved; use prior checkpoints for the ledger; don't
reuse consumed97200 or tune/open confirmation merely to rescue failed criteria.
No universal/new-law success or novelty established; all means are two-seed pilots.
