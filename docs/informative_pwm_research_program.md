# Research program: informative PWM for sensorless induction drives

Updated 2026-10-13. This is the ordered program agreed with the user, not a
claim that all phases or the dissertation novelty have been completed.

## Question

Can measured switching-current transients improve low-speed rotor-flux/speed
estimation at a justified torque/current/loss cost, after accounting for noise,
parameter uncertainty and useful average-voltage constraints?

Absolute shaft angle and rotor-flux orientation are different variables. The
ideal symmetric motor and the new rotationally invariant saturation extension
do not encode absolute mechanical angle. Do not turn flux-axis information
into a fictitious virtual absolute encoder.

## Ordered stages

1. **Implemented and checked:** isolated convex energy-based saturation model;
   current/flux reciprocity, positive Hessian, zero-saturation linear limit,
   rotational covariance, power balance and analytic sensitivity checks.
2. **Implemented and tested:** legal equal-voltage-budget Gray-ring candidates;
   finite-prior current-conditioned local design, no true-state feedback.
   Zero-mean single-window confirmation completed on fresh 100-seed cohort.
3. **Implemented and independently confirmed:** preserve useful
   average voltage with a holding SVM carrier and compare to carrier-only SVM.
   This addresses the zero-voltage-relaxation confound, without changing the
   physical model or reusing the old test seeds. The gain was not confirmed;
   do not promote extra probe rings into the working controller.
4. **Not completed:** causal EKF anchors, transient demodulation/current-slope
   measurements, calibrated colored noise, converter deadtime/ADC blanking and
   observability across operating trajectories rather than synthetic windows.
5. **Not completed:** bounded evidence-conditioned control in actual simulated
   FOC; matched strong fixed FOC and standard probing baselines; load steps,
   saturation families, delay/drift, current limits, long-horizon stability.
6. **Not completed:** hardware identification, physical validation, MCU deadlines
   and scientific novelty audit against the closest primary literature.

Stop/go decisions depend on evidence. Do not spend more probe energy merely to
make a modest estimation number look better. When ordinary current evolution
supplies equivalent information, additional excitation may have no value.

## Theoretical model

Let Lls, Llr and Lm be positive linear leakage/magnetizing priors. Define

    Ld = Lls + Llr
    ws = Llr/Ld, wr = Lls/Ld
    Lc = Lm + Lls*Llr/Ld
    delta = psi_s - psi_r, m = ws*psi_s + wr*psi_r
    H = |delta|^2/(2 Ld) + |m|^2/(2 Lc)
        + kappa*|m|^4/(4 Lc*psi_ref^2), kappa >= 0.

This is our explicit phenomenological research family, not a fitted AIR56
saturation curve. The implementation does not retrofit historical plants.

### Proposition 1: reciprocity and positive differential response

Currents are grad(H), so mixed derivatives are reciprocal. The map from
(psi_s,psi_r) to (delta,m) is invertible because ws+wr=1. Its quadratic energy
has a positive-definite Hessian. The quartic radial common-flux term is convex
for nonnegative kappa; adding it preserves positive definiteness. Consequently
the differential current/flux map is nonsingular and its inverse inductance
is positive definite. Unit tests independently differentiate H numerically.

### Proposition 2: the original linear model is recovered

At kappa=0, transforming the two quadratic terms back to stator/rotor flux
gives the inverse of the usual [[Ls,Lm],[Lm,Lr]] inductance matrix on both
axes. Its currents and state derivatives agree with the pre-existing linear
current/rotor-flux model. This is not evidence that a real machine has those
particular parameters; the F2 motor bundle is a prior, not unique nameplate ID.

### Proposition 3: physical power balance

Use amplitude-invariant Clarke scaling, Te=1.5*p*(psi_s cross i_s),
dot(psi_s)=u-Rs*i_s, dot(psi_r)=-Rr*i_r+p*omega*J2*psi_r and
J*dot(omega)=Te-load-B*omega. Rotational invariance gives

    d/dt [1.5 H + 0.5 J omega^2]
      = 1.5 u dot i_s - 1.5 Rs |i_s|^2 - 1.5 Rr |i_r|^2
        - B omega^2 - load*omega.

The electromagnetic conversion terms cancel. Copper/friction losses are
nonnegative. This is a constitutive-model property, not controller stability.

### Proposition 4: what the HF response can encode

The stator differential block is

    Hss = I/Ld + ws^2/Lc * [(1+kappa*q) I
                          + 2*kappa*m*m^T/psi_ref^2],
    q = |m|^2/psi_ref^2.

Its radial-minus-tangential eigenvalue difference is
2*ws^2*kappa*q/Lc. At zero common flux or kappa=0 it is isotropic. Nonzero
saturation exposes a magnetic axis, with pi-periodic ambiguity in this
instantaneous Hessian; it does not label absolute shaft position.

For opposite voltages at the same state, the instantaneous current derivative
difference is 2*Hss*u; state/resistance drift terms cancel at that instant.
Finite pulses do NOT keep the state fixed, so naive slope differencing needs
correction and a noise/ADC timing analysis. The counterfactual audit checks
convergence as pulse length tends to zero, not physical repeated-state resets.

### Proposition 5: mechanical angle remains unobservable

Adding theta_dot=omega does not change H, the other dynamics or current output.
Two trajectories differing only in initial theta have identical electrical
outputs for any common voltage history. Independent-of-theta measurement noise
therefore gives identical output distributions and zero information about
absolute initial shaft angle. A saturation-axis observer cannot defeat this
symmetry. No model parameter is supplied merely to force angle observability.

## Algorithm and its actual status

`control/energy_probe_design.py` propagates estimated-state/parameter tangents,
conditions initial flux perturbations on the same current estimate and uses
finite prior covariance. It selects the least worst target covariance trace
over rho=0/0.6. The linear update sees measured current only. This is a form of
robust Bayesian A-optimal experimental design, an established idea; implementation
and a small simulation gain are not sufficient evidence of novelty.

Noise whitening, proper nuisance uncertainty and passive controls are reused
from the preceding research. Each sequence has the same useful mean voltage
within its own experiment and the same active-order switching budget. Actual
torque/copper changes are always measured separately; no false torque-equivalence
claim is made from mean voltage alone.

## First confirmation: zero-mean packets

Train 88200--88219; untouched test 89200--89299. Fixed references selected among
12 orders separately for nominal-scale/drift strata. 7200 paired scenarios,
21600 decisions, 100 independent seed clusters, zero failures. Initial phase
is undefined at zero flux; those cases are not scored as phase estimates.

Primary normalized energized loss: fixed 0.8665608 vs adaptive 0.8536111,
reduction 1.494%; paired difference CI95 [-0.0200186,-0.0062889]. Observed
rotor-flux phase RMSE 0.043567 -> 0.041960 rad (-3.687%). Speed RMSE across
all cases 1.701936 -> 1.702400 rad/s (slightly worse, +0.027%). Two of 24
energized case aggregates regress; do not claim all-point improvement.

Matched-order cost: current RMS +8.250%, sampled peak +6.886%, sampled torque
SD -14.092%, copper energy +6.638%. These are 350 us packet costs, not whole
drive efficiency. Eight probe leg transitions remain exactly equal.

Crucial ablation: all-zero-vector control loss 0.8532476 vs adaptive 0.8536111;
adaptive-minus-quiet CI95 [-0.0012319,0.0019931], no confirmed advantage.
Adaptive copper energy is +64.724% against quiet control. Quiet means zero
voltage, NOT holding the nonzero equilibrium-maintaining voltage Rs*i_s;
its natural relaxation itself produces information. Thus this result does
not establish a useful HF-probing mechanism or a new drive-control law.

## HF signal sizing audit

In this common-flux saturation family, the most saturated tested equilibrium
(kappa=.4, flux=.3 Wb) has differential anisotropy only 0.140573%. This is a
conditional model number, not a measured value for AIR56.
At 16 V vector magnitude and 50 us, optimistic anisotropic paired signal is
0.254706 mA. Independent 10 mA endpoint sensor noise gives paired SD 14.142 mA
and single-pair SNR 0.01801. Roughly 27746 independent pairs would be needed
for SNR3 under that optimistic fixed-state, IID sizing argument. This is not
a recommendation to average that many physical pulses; states and noise drift.

Finite-pulse matrix bias also matters: at 50 us, the recovered response differs
from the instantaneous Hessian by 14.491% in relative matrix norm. At 0.1 us,
the discrepancy is 0.03218%, but useful signal shrinks drastically. This makes
the timing/noise/bias tradeoff a concrete research question. It does not rule
out stronger real HF leakage saturation or slot effects absent from this family.

## Follow-up: holding useful average voltage

Train 90200--90219 selected `forward_1` for nominal-scale and `reverse_0` for
drift from the same twelve order candidates. Untouched test 91200--91299:
7200 paired scenarios, 21600 decisions, 100 common seed clusters, zero failures.
The common SVM carrier holds nominal Rs*i_s packet-average voltage; ring
orders add eight matched leg transitions. The carrier-only arm has zero extra
probe transitions but still performs ordinary SVM switching.

Primary energized normalized loss: fixed 0.93475174 vs adaptive 0.93390315,
relative reduction 0.09078%, difference CI95 [-0.00179295,+0.00011429]. The
prespecified gain screen fails. Speed RMSE 1.8419765 vs 1.8418373 rad/s and
flux-phase RMSE 0.0424884 vs 0.0424103 rad show negligible differences.

Adaptive vs matched fixed: current RMS +2.659%, copper energy +4.098%, sampled
torque SD -8.427%. Carrier-only SVM loss is 0.93326845 and copper energy
0.00114536 J per packet versus adaptive 0.00121859 J (+6.394%). Extra rings
raise sampled torque SD by 83.902% compared to carrier-only SVM. Secondary
adaptive-minus-carrier loss difference +0.00063471, CI95
[+0.00000365,+0.00134141], is exploratory, not a separate multiplicity-adjusted
confirmation. It does not support adding excitation.

The conclusion is **NO CONFIRMED PRACTICAL GAIN FOR THIS PROBE FAMILY**,
not that sensorless HF methods are impossible. It concerns this magnetic model,
voltage family, prior, noise level and single-window task. The earlier 1.494%
zero-mean result cannot be promoted as useful drive-level PWM improvement.

Artifacts: `experiments/holding_voltage_probe/confirmation_20261006/`, raw
JSON, independently recomputed statistics, CSV and Times New Roman black/white
SVG/PNG. Extra and total transitions are explicitly separated (average total
10.222 for ring methods, 2.222 for carrier-only control). The report builder
checks source/input/training hashes and recomputes the saved analysis.

### Revised next hypothesis

Before generating additional pulses, use the existing holding-SVM transitions
as the sensing source. Test whether selecting feasible ADC sample windows and
correcting finite-pulse/resistance drift improves current-only estimation at
unchanged voltage history and switching cost. Compare to strongest trained
fixed sample timing and an ordinary causal current-only EKF on new cohorts.

This is a hypothesis, not an implemented new control law. It requires explicit
ADC settling/blanking, colored noise and actual observer anchors. If it succeeds,
bounded evidence-based excitation can be revisited only in trajectories where
ordinary transitions demonstrably lack sufficient information. Unknown HF
leakage/slot effects need their own physical model and measured identification;
do not enlarge their amplitudes simply to force the desired outcome.

## Evidence and reproduction

Protocols: `docs/energy_probe_protocol.md` and
`docs/holding_voltage_probe_protocol.md` (do not edit after freeze).
Data: `experiments/energy_probe/{training_20261006,confirmation_20261006,mechanism_audit_20261006}`.
Proper holding-voltage follow-up has separate data in
`experiments/holding_voltage_probe/` and never reuses the above test seeds.

```powershell
python tools/study_energy_probe.py --stage train --out experiments/energy_probe/training_20261006
python tools/study_energy_probe.py --stage test --selection experiments/energy_probe/training_20261006/results.json --out experiments/energy_probe/confirmation_20261006
python tools/analyze_energy_probe.py experiments/energy_probe/confirmation_20261006 --selection experiments/energy_probe/training_20261006/results.json
python tools/audit_energy_probe_mechanism.py --out experiments/energy_probe/mechanism_audit_20261006
python tools/study_holding_voltage_probe.py --stage train --out experiments/holding_voltage_probe/training_20261006
python tools/study_holding_voltage_probe.py --stage test --selection experiments/holding_voltage_probe/training_20261006/results.json --out experiments/holding_voltage_probe/confirmation_20261006
python tools/build_holding_voltage_probe_report.py experiments/holding_voltage_probe/confirmation_20261006 --selection experiments/holding_voltage_probe/training_20261006/results.json
```

Constitutive/analytic-prediction code is checked against dense finite differences;
actual trajectories use DOP853 instead of the predictor RK4. The constitutive
physics is shared, so this is integrator independence, not independent physical
validation. Hashes freeze sources, protocols, motor input and training selection.
Figures are black/white and visually checked. No power equipment is operated.

## Primary literature and novelty boundary

[Combes et al., 2015](https://arxiv.org/abs/1511.09349) analyzes low-speed IM
observability with an energy-based saturation model and HF injection. Their
work explains why saturation and suitable excitation can help, while some
virtual measurements can be nearly redundant. Our explicit convex family and
budgeted probe tests must be compared to that established foundation.
[Holtz, 2004](https://www.researchgate.net/publication/3171751_Elimination_of_Saturation_Effects_in_Sensorless_Position-Controlled_Induction_Motors)
uses PWM-synchronized responses and rotor-related inductance effects; those
effects are not automatically present in our symmetric common-flux model.
[Surroop et al., 2020](https://arxiv.org/abs/2009.04830) demonstrates PWM-induced
position estimation for PMSM, not an automatic result for a cage IM.

No claim is made that energy modeling, HF injection, information-based design
or neural control is new. A dissertation contribution still needs a precise
new algorithm/condition with demonstrated incremental value and prior-art audit.

## 2026-10-06 closed-loop continuation

The following ADC timing/mixture stages did not establish a large control gain;
their completed evidence is in `docs/svm_sample_timing_research.md`. The current
priority is now the causal degradation-control track documented in
`docs/parameter_adaptive_speed_research.md`. Its untouched 20-seed confirmation
shows 66--68% speed-MAE reduction against strongly tuned fixed-model observers
in two degraded regimes without a material mean-peak increase. This establishes
a useful ADAPTIVE reference, not a new law: direct parameter coupling was not
beaten by the confidence heuristic; nominal/very-low-speed limitations remain.
Further PWM/input-design hypotheses must beat these adaptive references on new
cohorts, not recycle the now-consumed holdout or compare only with fixed models.

## 2026-10-13 Anti-textbook literature integration

The engineering source and next hypotheses are recorded in
[Антиучебник в исследованиях асинхронного электропривода](antiuchebnik_research_20261013.md).
The priority is joint voltage/PWM and feasible current-acquisition design in a
causal closed loop, compared with both separate optimizations and the strong
parameter-adaptive FOC reference. Additional hypotheses concern flux-change
dynamics under saturation and stronger inverter-error observers. They remain
proposals, not new experimental results or established novelty. Preserve all
frozen protocols and used holdouts; allocate new cohorts only after a seed audit.

The subsequent user-requested 306-run exploratory pilot is now complete:
[results and interpretation](antiuchebnik_simulation_results_20261013.md).
Separate ADC timing performed best in the nominal ADC regime; joint selection
did not beat it. Flux slew exchanged copper energy for speed error/current
breaches, and signed-voltage inference failed under constant-bias mismatch.
No new candidate passed all strong-reference comparisons. These six-seed
pilot results do not open or replace the existing confirmation holdouts.

The subsequent primary-literature/geometry audit found a fictitious PWM-period
boundary transition in the ADC pilot. Its 35.74% nominal gain is NOT accepted
as dissertation control-gain evidence. Preserve the raw cohort and frozen code;
use a separate corrected acquisition model and standard zero-vector sampling
reference before retesting. The [13-source literature map and proposed research
question](dissertation_literature_audit_20261013.md) and
[deterministic correction audit](../experiments/antiuchebnik/ADC_INTERPRETATION_CORRECTION_RU.md)
supersede the prior positive interpretation of that ADC result.

## 2026-10-14 corrected ADC and fault discrimination pilot

The isolated corrected acquisition model and 192-run switched-plant pilot are
complete: [results](real_adc_fault_results_20261014.md). New research should
use `control/real_edge_adc.py` and `tools/study_real_adc_faults.py`; the old
ADC source remains frozen to reproduce its withdrawn result.

Current-vector measurement RMSE improved 8.87% at 150 rad/s and 1.71% at
3 rad/s. This did not establish universal control improvement from timing:
the high-speed tracking mean is dominated by two baseline tracking collapses
and its four-seed interval includes deterioration. Stable final classification
covered only the mixed Lm/phase-voltage case; other final labels were uncertain.

Causal model selection reduced aggregate tracking MAE by 13.85% / 31.05%
against the SAME adaptive-ADC motor observer at 150 / 3 rad/s. Absolute current
remains a limitation: 12/32 and 9/32 selected-controller trajectories exceed
the research 1.35 A criterion, with no reduction from that reference. Low-speed
stator copper increased 1.368%. These are exploratory, conditional results,
not MCU timing validation or a complete novelty claim.

The Rs versus resistive inverter counterexample produced 24/24 identical
input/measurement tape hashes while stator copper differed by 28.1–32.8%.
Current-only observations cannot separate those physical causes in this model.
The primary diagnostic coverage criterion was internally inconsistent: mandatory
abstention in 2/8 cases limits coverage to 75%, below its stated 80%. Preserve
that protocol and report the separate nonstructural coverage, still only 16.7%
for the selected controller. No threshold was retuned during the run.

Next work needs independent voltage-error information / admissible excitation,
absolute current containment, and standard IMM/commissioning baselines.
Additional shunt topologies, magnetic saturation, ADC offsets and device
deadtime waveforms were not covered by this corrected three-low-shunt pilot.

A subsequent read-only audit of a consumed peak-current trajectory found a
protocol deviation in the reused host FOC: its d reference is not clamped when
estimated Lm is low. The 1.25 A setting allowed 1.461 A reference for 594 steps.
Original tape/outcomes were reproduced unchanged. Control percentages above
describe that implementation, not a qualified gain under the stated reference
budget. Fix the full d/q reference and physical current containment before the
next constrained-control comparison; preserve this cohort and its audit.
