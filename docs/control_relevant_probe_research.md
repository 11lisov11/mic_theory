# Control-relevant excitation and leakage-confounding ablation

2026-10-06. Two sequential, separately frozen exploratory hypotheses.80complete
2.5s trajectories,2,000,000live100us plant steps; no numerical failures, no2.8A
breaches, no voltage clipping in these pilots. Expanded focused regression:
187passed in5.76s; JUnit in the leakage pilot directory. No hardware/firmware/git
push/automation changes; unrelated dirty files preserved.

## 1. Equal-budget information-selected excitation

Protocol `control_relevant_probe_protocol.md`, source
`control/control_relevant_probe_selector.py`, evidence
`experiments/control_relevant_probe/pilot_20261006/`.
48trajectories,6arms/4cases/2seeds100200--100201; runtime98.89s/12host workers.
RawSHA94ef9d94aa3c7d4221f48b7798a64c305fa020f4d417b523367338548ec57670.

The new policy selects d-axis,q-axis,paired or cyclic4V four-chip words by
nuisance-projected controller-voltage uncertainty, subject to estimated current,
voltage and incremental mean/RMS torque constraints. Every complete word has
zero vector sum/equal voltage energy; its basis is ESTIMATED rotor-flux phase,
not shaft angle. Direct joint9 EKF/FOC coupling is unchanged. All probed arms
actually used36V2s per trajectory, no clipping; max accumulated word-sum error
6.6e-13V. V2s is an INPUT NORM BUDGET, not electrical energyJ or hardware loss.
Adaptive selection was mostly cyclic. Both the unprobed direct-adaptive reference
and all four fixed words were measured on identical exogenous seeds.

| Case | Adaptive speed MAE / no-probe,rad/s | MAE change vs no-probe | Torque SD change vs no-probe |
|---|---:|---:|---:|
| Nominal | .90685 / 1.17702 | -22.95% | +218.23% |
| Parameter drift | 3.03974 / .71479 | +325.26% | +220.02% |
| Composite | 2.78067 / .69896 | +297.83% | +179.31% |
| Slow3rad/s | 3.89134 / 1.52338 | +155.44% | +135.43% |

Training-selected admissible best fixed word:paired for nominal,d-axis otherwise.
Adaptive MAE changes versus those fixed references:-3.50%,+53.70%,+56.96%,+27.20%.
Equal-budget contract passed in EACH seed pair. No practical gain passes the
prespecified speed/ripple/loss screen. A nominal speed improvement bought with
3.18x torque SD is not the requested result. The information score did not
translate into useful robust control. This48trial result must NOT be rewritten
after adding a different observer. No confirmation holdout was opened.

## 2. A concrete missing degree of freedom

The frozen stress plant changes BOTH leakage inductances by20%, but the joint9
observer fixes their nominal values. Its high-frequency probe response can
therefore be fitted by changing other parameters. This motivated a NEW protocol
`leakage_probe_ablation_protocol.md` before fresh trials, not a retroactive edit.

Added `control/leakage_adaptive_induction_ekf.py`: full state10, one common
positive leakage scale, same logRs/Rr/Lm and dynamic state6. Derived all continuous
and differentiated-RK4 Jacobian columns analytically; verified by finite
differences. Inactive added state recovers the frozen joint9 observer. Positive
inductance matrix, Joseph correction and timestamp replay remain intact.
No actual leakage/angle/speed/plant state enters the algorithm. For fixed probe
forecasts only, a point-estimated motor snapshot is represented exactly by the
frozen predictor with zero proxy parameter logs; the new leakage is not omitted.

Evidence `experiments/leakage_probe_ablation/pilot_20261006/`:
32trajectories/4factorial arms/4cases/2FRESH seeds101200--101201;
runtime61.66s/12workers.
RawSHA44052bc088be6123d92ae1bbd312b11befe414a54d6af3273a1c386ae3d1bd47.

| Case | Final leakage error,new10 unprobed | Final leakage error,new10 probed | Speed MAE,new10 probed / old9 probed,rad/s | Speed MAE change,new10 probe vs new10 unprobed |
|---|---:|---:|---:|---:|
| Nominal | 12.771% | .333% | 1.52971 / 1.33700 | +.63% |
| Parameter drift | 11.137% | .346% | .99785 / 1.90533 | +.61% |
| Composite | 10.127% | .229% | .92234 / 1.78519 | +5.78% |
| Slow3rad/s | 2.053% | .504% | 2.44246 / 3.17969 | -2.09% |

Parameter error is mean absolute relative error at2.5s, evaluated against the
plant ONLY in the analyzer. These are TWO-SEED DESCRIPTIVE MEANS, not significant
or hardware-proven identification accuracy. Under drift/composite, adding leakage
freedom reduces the speed error of the PREVIOUSLY MISSPECIFIED probed controller
47.63%/48.33%. It also lowers probed Rr error from8.82%/8.12% to1.46%/1.44%.
This supports an omitted-leakage contribution to probe harm, not a complete
causal explanation for every degradation or a universal identifiability theorem.

Critically, the stronger new10 UNPROBED comparator has MAE.99181/.87197 in those
same degraded cases. The new10 probed candidate is .61%/5.78% worse than that
reference, so the apparent48% repair is NOT a new useful input policy. The new10
unprobed model improves composite MAE18.71% versus old9 unprobed, but worsens
nominal10.13%,drift4.36%,slow23.52%; do not select only its winning regime.
All slow recoveries remain censored. Current SD still increases with probing.

## Scientific conclusion and next falsifiable experiment

Verdict: MIXED / DIAGNOSTIC ONLY. A practical publication-ready new control law
has NOT been established. The current local information objective prefers inputs
that amplify a missing model direction; correcting that direction restores
probed control but does not beat an equally strong unprobed observer.
Parameter-information gain and closed-loop control gain must be kept separate.

Next hypothesis: use a SHORT commissioning burst to identify leakage, then turn
probing OFF, instead of persistent excitation. The useful measured object here
is high-frequency incremental leakage, not absolute rotor position. Compare
short burst against both unprobed and continuous-probe joint10, and a strong
equal-total-energy fixed burst; measure identification time, late speed error,
post-burst torque/current SD, current peaks, copper energy and parameter drift.
Do not freeze parameter covariance artificially or silently suppress uncertainty
to manufacture a gain. If a scheduling law is developed, its four-parameter
information objective must include leakage and actual disturbance/energy cost
and allow NO excitation when it has no control value.

Freeze another protocol/source and reserve fresh seeds BEFORE that experiment.
This short-burst controller is NOT implemented in this report.100202--100209 and
101202--101209 remain unused;110200--110219 is untouched and locked, as are the
previous reserved99200 holdouts. Do not promote either failed pilot into a
confirmation or call the familiar EKF extension novel by itself.

## Reproduction and checks

`python -m tools.study_control_relevant_probe --out <fresh-directory> --jobs 12`
and `python -m tools.analyze_control_relevant_probe <directory>` reproduce the
explicitly consumed first pilot, not fresh confirmation.
`python -m tools.study_leakage_probe_ablation --out <fresh-directory> --jobs 12`
and `python -m tools.analyze_leakage_probe_ablation <directory>` reproduce the
explicitly consumed factorial. Never overwrite existing raw evidence.
JSON includes pairing, every arm, failures, censoring, predicted constraints,
selected words, actual probe budgets and source/input SHA256. All hashes matched.
Both PNG figures were opened and checked; Times New Roman monochrome legends,
axes and bars fit without overlap. SVG counterparts and aggregateCSV are included.

Averaged linear induction family and fitted F2 prior; one common leakage scale
fits this particular stress family. Separate stator/rotor leakage-ratio changes,
nonlinear saturation, multiset motors, gate-level switching/dead-time/ADC and
hardware real-time timing are NOT validated. No power equipment was operated.
