# Current-constrained spectral commissioning: fresh-seed results

2026-10-06. Continues `two_timescale_commissioning_research.md`; earlier raw
evidence/source files were NOT edited.352new complete2.5s motor trajectories,
8.8million live100us steps;269focused tests passed in20.15s. No hardware,
firmware, automation or git mutations. Preserve unrelated dirty files.

## Implemented and registered before trials

`control/current_constrained_commissioning.py` adds the previously prepared
estimated one-step current/voltage projection with explicit supervisor stop on
infeasibility. The simulated plant never receives an infeasible fallback.
Current PI has dq back-calculation after the FINAL voltage correction. ALLarms
share estimated iq-limit speed anti-windup; projected arms additionally reject
outward speed integration when projection reduces q voltage. No parameter,
state, covariance or Q freeze; no true angle/speed/flux/motor supplied to policy.

Every arm uses1.25A current REFERENCE norm. Filtered arms use1.25A PREDICTED norm.
The separately measured1.35A envelope is a research criterion, not a nameplate
rating/phase-RMS/IPM hardware protection threshold. Every prior physical seed,
noise/load setting, torque.6Nm, joint10 observer/RsQ1e-5 and finite5%flux-reference
budget is matched. References and candidates receive the SAME filtering/gains.
The averaged linear model still has no absolute shaft-angle electrical signal.

## 1. Full on/off pilot:128 trajectories

`predictive_current_commissioning_protocol.md` and
`experiments/predictive_current_commissioning/pilot_20261006/`.
2fast profiles x4frequencies0/10/40/80Hz x2projection arms x4cases x2seeds
107200--107201, now CONSUMED. Runtime206.48s/12host workers.
RawSHA d5d4089430bf7aab0d66ba1ed4024cb45793151de752adc8c981aee627c6aa1b.

64unfiltered cells:8trials exceed the measured1.35A envelope;64filtered cells:
zero exceedances. All128complete; no infeasibility, numericalfailure, failed
SLSQP or2.8A breach/clipping. Worst actual peak1.411382A(unfiltered) versus
1.280897A(filtered). The filter generally trades some speed accuracy for reduced
current peaks; its same-cell speed contribution is not the large excitation gain.

A ONE-SHARED candidate ramp100ms +80Hzflux +projection was frozen after this
pilot. No case-dependent frequency lookup was promoted to an operational law.

## 2. Prospective eight-seed validation:224 trajectories

`predictive_current_validation_protocol.md` registered the one candidate and
seven matched cells BEFORE fresh seeds107202--107209, now CONSUMED. No tuning on
these eight seeds. LOCKED final confirmation110200--110219 remains unopened.
Seven cells: projected none0/ramp0/none10/none40/none80; projected candidate
ramp80; same candidate unfiltered. Four cases;2.5s/100us; runtime366.09s/12workers.
RawSHA 694b81798c86348f59579d2e38202823994c965efb778678776e930149c41075.
Evidence `experiments/predictive_current_commissioning/validation8_20261006/`.

The shared candidate relative to projected NO-excitation FOC:

| Case | Dense speed MAE before -> candidate,rad/s | Change | Ratio97.5% paired bootstrap interval | Mean peak change | Copper proxy change | Torque SD change |
|---|---|---:|---|---:|---:|---:|
| Nominal | 1.9286 -> .9589 | -50.28% | .436--.593 | +2.46% | +.100% | +1.32% |
| Parameter drift | 2.2062 -> .8329 | -62.25% | .286--.560 | +2.21% | +.105% | +2.33% |
| Composite noise/delay/drift | 1.8889 -> .8111 | -57.06% | .283--.702 | +2.03% | +.083% | +2.41% |
| Slow3rad/s | 2.3620 ->1.5676 | -33.63% | .520--.833 | +1.53% | +.190% | +1.77% |

Both unmodulated references (none0/ramp0) meet the unchanged primary>=20%mean
benefit screen in both degraded cases, and their upper97.5%ratio intervals stay
below.8. Declared lateMAE/current/copper/torqueSD/physical-flux cost screens pass.
Bootstrap20000resamples uses SEED pairs, not millions of correlated time samples.
This is a prespecified PROSPECTIVE EXPLORATORY result on8seeds, not final
confirmation, universal robustness, industrial safety or scientific novelty.
Slow3rad/s error1.57rad/s is STILL LARGE; it is not a solved near-zero drive.

The copper proxy includes only modeled winding losses. It is NOT efficiency:
core/switching/harmonic/acoustic losses are absent, especially relevant for flux
modulation. Reference mean/RMS equality is NOT equality of actual electrical
energy. Parent `probe_voltage_energy_v2s` is the requested additive voltage norm
BEFORE the final filter, not realized post-filter probe energy. The final
correction norm and actual copper/current are retained separately; do not claim
equal realized fast-probe energy after projection.

## 3. The stronger equally-excited reference changes the novelty verdict

Against projected80Hzflux WITHOUT the fast burst, the frozen candidate's speed
MAE changes nominal+2.08%,drift+.97%,composite+.10%,slow-.07%. Therefore the
fast burst has NO additional useful gain here. It must not receive credit for
the50--62%improvement against unmodulated FOC. All six fixed references, including
this equally-excited arm, are retained in the JSON/CSV/report and the figure.

Against its UNFILTERED twin, candidate speed MAE changes nominal+.48%,drift+5.85%,
composite+7.46%,slow+1.99%; mean peaks drop about5--6%. The filter's contribution
is observed constraint handling, not a speed-error improvement. Across32fresh
unfiltered candidate trials15exceed1.35A (399live steps; worst1.479549A).
Across192filtered reference/candidate trials zero exceed1.35A (worst1.310653A).
The frozen candidate itself has zero breaches across32trials, worst1.308156A.
Zero numericalfailure/infeasibility/SLSQPfailure/2.8A breach/clipping in224trials.
Never compare the unfiltered safety-ablation count with a different-arm count
as independent trials or declare a population zero-failure guarantee.

Current prediction has RMS errors and nonzero worst residual. Fresh validation
worst residual norm0.140639A;1.25A+this OBSERVEDmaximum=1.390639A>1.35A.
Thus there is no triangle-inequality actual-current certificate from the nominal
predictor, even though all filtered observed peaks are below1.35A. Future and
intersample residual bounds remain to be justified independently.

## 4. Local four-target information and exact projection geometry

640pilot+1120fresh validation histories=1760causal40ms windows audited, zero
propagation failures. Four targets Rs/Rr/Lm/common leakage; flat-nuisance initial
state/voltagebias/currentoffset projection precedes prior. No truth is used.
At800ms/drift, projected no-excitation weakest data information.02234 becomes
.86466 with80Hzflux only; posterior-trace proxy1.97162->.77188. Adding the fast
burst changes these to.81923/.80009, not an improvement. Under slow3rad/s the
weakest information remains small(.00680->.01777). Local proxies at estimated
anchors are NOT calibrated uncertainty, speed-gain proofs or shaft information.

`isotropic_current_projection_theory.md` derives a finite two-disk equivalent
of the estimated current/voltage constraint. New isolated
`control/isotropic_current_disk_projection.py` rejects non-isotropic gain rather
than approximating its ellipse. It is NOT substituted into the motor trials.
600synthetic estimated-state/request comparisons: zero feasibility differences
against SLSQP, command differences<=5.25e-12V; host median1.57x faster under the
paired benchmark conditions. This is engineering/theoretical progress, not a
new physical law or MCU10kHz timing guarantee.269focused tests pass; figure
`validation.png`/`.svg` was opened and checked for labels/legend/axis overlap.

## 5. Scientific status and next registered hypotheses

There is now a sizeable reproducible EXPLORATORY control effect, with confidence
intervals on fresh seed pairs and explicit safety costs. There is NOT yet a
new-law/dissertation novelty claim: the simple equally-excited80Hz reference
already provides essentially the same control benefit. The prior-art check in
the theory note records flux-pulse identification2003, combined sensorless
adaptation/overcurrent2006 and constrained predictive speed/flux control2020.

Next use projected80Hz/no-fast as a STRONG fixed reference, not unmodulated FOC
alone. Test a control-relevant four-target spectral selector with realized
post-filter voltage histories and equal per-block reference mean/RMS. Evaluate
10/40/80Hz over whole100mscycle blocks; no true angle/state/parameters or oracle
case selector. A useful adaptive contribution must beat that strong fixed
reference, not just recover its already-demonstrated excitation benefit.

Before final confirmation, stress a different physical family and independent
load/Rs-drift onset/phase, saturation/skin effect, separate leakage changes,
sensor gain/offset and converter error. The current one fitted linear motor/
common leakage family is insufficient for a universal claim. Determine a
defensible residual/uncertainty envelope rather than trusting the previously
undercovered Gaussian covariance. Do not simply pick a tighter predicted cap
from these validation peaks or assume modeled copper represents total losses.

Reproduction (NEWdirectories, never overwrite raw evidence):
`python -m tools.study_predictive_current_commissioning --out <new>`;
`python -m tools.analyze_predictive_current_commissioning <directory>`;
`python -m tools.study_predictive_current_validation --out <new>`;
`python -m tools.analyze_predictive_current_validation <directory>`;
`python -m tools.audit_two_timescale_information <directory> --jobs 12`;
`python -m tools.plot_predictive_current_study <validation directory>`.
All source/input hashes match. No hardware/firmware readiness implication.
