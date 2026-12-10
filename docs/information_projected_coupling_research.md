# Causal information-projected parameter coupling: exploratory result

2026-10-06. Frozen protocol: `information_projected_coupling_protocol.md`.
Evidence: `experiments/information_projected_coupling/pilot_20261006/`.
Raw SHA256: dacd47207bf0d893239ca82793938de00d5357967f7c53a89e85b2bbcbee5fdb.
All recorded experiment source hashes match. No hardware, flashing or git push.

## What changed

Implemented a chronological current/voltage-only directional filter between
the unchanged joint state/parameter EKF and FOC. Each40ms estimated-history
window computes data-only parameter information, removes six initial states
and optionally four constant converter/sensor biases, and attenuates weakly
informed parameter directions. No true rotor angle or plant parameter enters
this filter. Compared against direct adaptive coupling, nominal-FOC/joint EKF,
and the previous diagonal-confidence heuristic on identical exogenous seeds.

Unlike collecting evidence in EKF.predict, the live replay wrapper counts each
physical interval once. Delayed repropagation adds no samples; dropouts and
NIS-downweighted readings cannot create proxy information. Tests cover delayed
index alignment, dropout/outlier omission, warm-up identity, zero information,
rotation-equivariant contraction, invalid intervals and scoped factory restoration.
The unchanged estimator is not modified by filtering its controller outputs.

## Actual closed-loop pilot, not a confirmation

40 full2.5s trajectories:5arms x4cases x2 common seeds98200--98201.
Total1,000,000 live plant steps at100us. Zero numerical failures and zero
2.8A current-envelope breaches in these40 trials. Fourteen new focused tests;
expanded cumulative focused regression152passed in7.19s. Host12process pilot
wall time63.92s; host runtime is NOT MCU realtime/deadline evidence.
Sixteen projected trials each produced62 information updates:992updates and
396,800 extra model/tangent integration steps, in addition to observer replay.

| Case | Direct MAE, rad/s | Unknown-bias projected MAE | MAE change | Mean peak change | Copper change |
|---|---:|---:|---:|---:|---:|
| Nominal | 1.62411 | 1.50920 | -7.08% | -0.04% | approximately0% |
| Parameter drift | 1.14473 | 1.05159 | -8.14% | +0.72% | -1.83% |
| Composite | 0.91694 | 0.85703 | -6.53% | +3.14% | -2.10% |
| Slow composite,3rad/s reference | 2.28968 | 2.22787 | -2.70% | +3.59% | -7.51% |

Known-bias/state-only ablation changes speed MAE versus direct by-6.27%,+3.60%,
-9.70%,+1.03%, respectively. These are TWO-SEED DESCRIPTIVE MEANS. Neither arm
passes the prespecified>=20% reduction in both degraded cases. No significance
or generalizable improvement claim follows. Reserved99200--99219 remains untouched;
do not burn a confirmation set to rescue a failed practical screen.

Nominal joint-estimator/nominalFOC reduces MAE75.98% relative to direct coupling
but increases mean peak52.82%: it is NOT an acceptable equal-peak improvement.
In the slow case every arm has both recoveries censored;2.23rad/s error against
3rad/s demand is still a severe limitation, not solved sensorless operation.
Unknown-bias projection raises steady torque SD10.64% in the composite case;
small MAE improvements do not mean simultaneous improvement of all metrics.
Projected host per-trial runtimes are1.18--1.62x direct, depending on replay delay.

## Interpretation and next hypothesis

Simply attenuating low-information parameter directions is insufficient for
the requested large practical gain. The local information proxy can change
substantially while actual speed control improves only modestly. Constant-bias
nuisance elimination is useful as an experimental-design safeguard, not by itself
a new useful drive law. The live EKF still does not identify converter offsets;
correlated/endogenous closed-loop errors and drift can miscalibrate this proxy.

Next isolated hypothesis: preserve direct adaptive coupling and USE control-
relevant information to SELECT an excitation sequence, rather than shrinking
the estimated parameter vector. For a finite common-energy, zero-mean probe
library, score predicted command variance tr[G(I+F_projected)^-1 G^T] under
estimated states, with predicted current/voltage/torque constraints. Compare
against the strongest training-selected fixed probe with IDENTICAL energy,
and against the no-probe direct adaptive reference. Report costs and failure
tails; let neither a weak fixed observer nor free extra excitation create an
apparent innovation. Start by checking whether the ranking predicts actual
closed-loop benefit, not just the local covariance score.

Freeze a new protocol and source before executing this next hypothesis.
Use fresh training seeds after documenting the consumed98200--98201 pilot.
Keep confirmation seeds locked until a useful, adequately supported candidate
and its strong baselines have been selected. The excitation controller and its
confirmation are NOT implemented by this report. No novelty, absolute shaft-
angle, global robustness, switching-level or hardware claim is made.

## Reproduction

`python -m tools.study_information_projected_coupling --out <new-directory> --jobs 12`
reproduces the explicitly consumed pilot seeds, NOT a fresh confirmation.
`python -m tools.analyze_information_projected_coupling <directory>` validates
the common-seed grid, physical pairing and source hashes and emits JSON/CSV,
Markdown and Times New Roman monochrome PNG/SVG. The rendered figure was
opened and checked: labels, legend and bars are separated, no overlap.

Existing unrelated dirty configuration/scalar/identification changes preserved.
