# Research checkpoint: causal directional coupling pilot

Read `information_projected_coupling_research.md`, its frozen protocol and
`experiments/information_projected_coupling/pilot_20261006/results_report.md`.
This supersedes the latest `research_checkpoint_20261006_control_information.md`.

New isolated controller coupling uses Udiag(lambda/(1+lambda))U^T on the live
joint-EKF logRs/Rr/Lm passed to FOC; no estimator changes or excitation yet.
40ms causal data-only nuisance projection;10ms matrix smoothing; direct warm-up.
Collect windows in TimestampedCurrentObserver LIVE predict, never the replayed
EKF predict. Include only received post-step samples with rawNIS<=25; current
window anchor is estimated at its beginning; delayed tail is omitted.

40trials/5arms/4cases/2seeds98200--98201 now CONSUMED. All complete/no numerical
failures/no2.8A breaches. Unknown-bias projection meanMAE changes versus DIRECT
adaptive coupling nominal-7.08%,drift-8.14%,composite-6.53%,slow-2.70%; not>=20%.
Composite peak+3.14%,torqueSD+10.64%. Hostcost1.18--1.62x, not realtime evidence.
No candidate passed the prespecified practical pilot screen. Two seeds only;
no statistical confirmation or large/new-law gain. Reserved99200--99219 unopened.
Nominal-FOC/jointEKF speed advantage comes with+52.82%peak: do NOT claim victory.
All slow recoveries censored;3rad/s sensorless control still poorly accurate.

RawSHA dacd47207bf0d893239ca82793938de00d5357967f7c53a89e85b2bbcbee5fdb.
Source hashes match.14newtests,152cumulative focused passed. PNG/SVG viewed clean.
No hardware/firmware/gitpush/automation changes. Preserve all unrelated dirty
config/env.py,control/scalar_vf.py,mic_ai/core/env.py and identification files.

Next: separate explicit protocol for CURRENT/VOLTAGE-only, control-relevant
SELECTION of equal-energy zero-mean excitation; direct EKF coupling unchanged;
predicted current/voltage/torque constraints; best training-selected fixed probe
and no-probe direct adaptive baselines. First test ranking vs ACTUAL control,
then train/freeze/confirm if useful. Not yet implemented.98202--98209 unused,
but update seed ledger before reservation; do NOT tune against97200--97219 or
open99200--99219 after this failed practical screen.
