# Common-command current-only observer pilot

## What Changed

Implemented a strict working tape of received measured alpha/beta currents,
sample/receipt indices, actual commanded voltage returns,100us intervals and
nominal initial observer configuration. Unknown plant states, physical applied
voltages, actual motor parameters and case/distortion labels are rejected.
Read-only wrappers preserve the frozen controller. Independent causal replay
starts at time zero; both fixed observers see the SAME command/measurement history.
Each subtracts the declared converter-drop law evaluated at its OWN current estimate.
Delayed correction reuses that observer's previously stored inputs and Q.
The old innovation-only export cannot provide these alternate-observer inputs.

Acquisition gate passed: **True**. Historical8metric identities:
12/12. EXACT source-joint10 replay identities:
12/12 (final x/P, all predictive-score digests,
downweight and delayed-replay counts). Known command intervals:
300000; actually received current samples:
299202. Observer failures retained:
0/24.

## All Registered Outcomes

One already consumed seed108204,12correlated case/distortion histories, NOT12
independent seed clusters or fresh validation. No p-values or superiority claim.
Two fixed arms: joint10; joint12 with constant alpha/beta additive-voltage states,
zero prior mean,1V^2 covariance,Q=0. No selector, policy change, artificial truth
warmstart or calibration from actual nuisance labels. More flexible model is not
automatically better; retain every distortion and failure.

Scores use timestamp PRIOR before correction or robust inflation, for received
sample timestamps>=.8s. Columns show joint10 / joint12. RMS is prediction versus
NOISY measured current, not physical speed/current error. NLL includes logdet
and residual terms of the declared Gaussian predictive distribution. Under impulses
or nonlinear mismatch, lower NLL does not certify calibrated uncertainty.

| Evaluation case / distortion | RMS10 A | RMS12 A | NLL10 | NLL12 | NIS10 | NIS12 | NIS>25 frac10 | frac12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| nominal / none | 0.0320232158 | 0.0320232756 | -5.26411892 | -5.26407391 | 2.12092454 | 2.12109103 | 0.00252941176 | 0.00252941176 |
| nominal / constant | 0.793822255 | 0.0327585046 | 806.430001 | -5.18297952 | 1625.29261 | 2.2853888 | 0.779235294 | 0.00370588235 |
| nominal / current_sign | 0.0375677113 | 0.037679009 | -4.28134871 | -4.27323305 | 4.08913075 | 4.10488171 | 0.0164117647 | 0.0162941176 |
| parameter_drift / none | 0.0321728115 | 0.0321720921 | -5.26020922 | -5.26016057 | 2.12793841 | 2.12800521 | 0.00235294118 | 0.00235294118 |
| parameter_drift / constant | 1.12703557 | 0.0355455095 | 1221.0824 | -5.12266857 | 2454.49872 | 2.40953954 | 0.652823529 | 0.00235294118 |
| parameter_drift / current_sign | 0.0380251805 | 0.0380365246 | -4.3300419 | -4.32897266 | 3.99155606 | 3.99369628 | 0.0146470588 | 0.0147058824 |
| composite / none | 0.0362935003 | 0.0362898138 | -4.09806829 | -4.09836165 | 4.45177413 | 4.45123202 | 0.00236532435 | 0.00236532435 |
| composite / constant | 0.284722061 | 0.0379875297 | 106.648593 | -3.9573139 | 225.844275 | 4.74108873 | 0.744840636 | 0.00289752232 |
| composite / current_sign | 0.0417183252 | 0.0417212641 | -3.04548433 | -3.04377698 | 6.56109359 | 6.56532791 | 0.0175034002 | 0.0183312637 |
| slow_composite / none | 0.0378258641 | 0.0377758299 | -4.03719366 | -4.03746978 | 4.59028916 | 4.59029594 | 0.00177399326 | 0.00130092839 |
| slow_composite / constant | 0.140707168 | 0.039631517 | 6.53616241 | -3.91980665 | 25.7088721 | 4.82886545 | 0.0815445568 | 0.00224705813 |
| slow_composite / current_sign | 0.0427355608 | 0.0442168552 | -3.53790893 | -3.43339045 | 5.58694252 | 5.79993408 | 0.00573591154 | 0.00762817101 |

![All12 descriptive comparisons](C:/mic_theory/experiments/common_command_observers/consumed_pilot_20261006/common_command_scores.png)

## Interpretation And Limits

On this ONE consumed seed, constant-distortion measured-current prediction RMS
ratios joint12/joint10 are .04127/.03154/.13342/.28166 across nominal/drift/
composite/low-speed cases (descriptive point reductions71.83--96.85%). These are
NOT tracking improvement or independent statistical results; some source joint10
histories already had severe divergence. No-distortion ratios are near1, while
current-sign distortion ratios are1.00296/1.00030/1.00007/1.03466: no gain and
up to3.47% worse measured-current prediction. GaussianNLL also disfavors joint12
in all four current-sign cases. Keep these adverse outcomes and the strong
odd-nuisance comparator requirement; do not advertise only constant-distortion wins.

The acquisition/replay infrastructure is a prerequisite for comparing hypotheses
without changing the generated data through different feedback policies. Data
are still collected in closed loop by joint10, so not an unbiased demonstration
that joint12 would control better. Predictive residuals/NLL do not uniquely identify
speed, flux or motor parameters; none of these metrics is controller efficiency.
This single-seed pilot must NOT be used to optimize a mode selector, declare new
scientific novelty or open final holdouts. A constant-bias arm is not a sufficient
strong comparator against a current-dependent/odd converter disturbance.

Next: implement an explicit estimated-current-dependent nuisance comparator,
verify its transition Jacobian and zero-nuisance reduction, replay on common tapes;
then extend preregistered consumed-cluster diagnostics/calibration before any
fresh closed-loop mode-selection study. Do not retrofit the physical plant into
the observer or infer raw currents from evaluator truth.

Task context: [GitHub issue1](https://github.com/11lisov11/mic_theory/issues/1).
This linear isotropic motor track still supplies no absolute mechanical-angle
sensing mechanism; common-command records do not change that physical limitation.
80Hzflux-reference excitation is NOT the PWM carrier. AIR56B2 F2prior is fitted,
not uniquely identified by nameplate. No hardware commands, deployment, power
readiness, novel-law, statistical-superiority or total-efficiency claims.

## Reproduce And Integrity

All24 offline repeats EXACTLY match every stored arm output. Focused scientific regression: 334tests, 0failures/0errors/0skips in45.903s; NOT full repo suite. 14new contract/causality/read-only tests passed before the12full histories. Monochrome Times New Roman plot visually checked; no overlaps.

`python -m tools.study_common_command_observers --out <FRESH_DIRECTORY> --jobs 6`
`python -m tools.report_common_command_observers <DIRECTORY>`
`python -m tools.audit_common_command_observers <DIRECTORY> --jobs 6`

RawSHA `6ace9f3d8f3c0dda9e3f31b1852545dbb9061d56bdf10755ab8e275501fd77b4`. Each of12working files has its ownSHA inraw;
62frozen source hashes verified by reporter. Host runtime
105.361s, NOT MCU timing. Final motorholdouts110200--110219/99200--99219
and synthetic820700--820747 remain LOCKEDUNOPENED; no new seeds consumed.
