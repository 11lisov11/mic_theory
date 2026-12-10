# Current-only drive: delay, impulses and parameter bias

## Research question

Does the earlier energy-gated load observer remain useful when measurements
are delayed, impulsive or missing, and when the nominal motor model is wrong?
Can a short persistence rule distinguish isolated corrupt samples from a
sustained model residual without oracle labels?

This track implements eight combinations and a frozen 576-trial protocol.
It does not implement every motor-control family worldwide. Coverage is
audited separately in `experiments/control_method_coverage/coverage.md`.

## Measurable contract

The observer receives two stator-current components with sample indices,
historical reconstructed voltage commands and the time step. The controller
receives estimated current, rotor flux, speed and load torque; the requested
speed and constant declared DC-link voltage are exogenous inputs. Actual
speed/flux/load and impulse/dropout labels never enter the observer/controller.
Known covariance and nominal parameters are calibration priors; the method is
therefore **model-based sensorless**, not an identified or model-free AI drive.

The external RK4 plant is implemented separately from the observer, but uses
the same family of linear induction-machine equations. This limits physical
independence. Its AIR56B2 parameters are a fitted simulation prior, not measured
hardware identification. A nominal passport alone cannot uniquely establish
all resistance, inductance, inertia and loss parameters.

## Delay mechanism

For `y_k = H x_(k-d) + e_k`, a naive innovation uses `H xhat_k` rather than
`H xhat_(k-d)`. Locally its deterministic bias is approximately
`-d Ts H f(x_k,u_k)` plus estimation/model errors. Model and delay biases can
accidentally cancel; lower MAE in one composite case does not prove that
ignoring timestamps is generally correct.

`TimestampedCurrentObserver` saves prior states/covariances, voltages and the
process-noise density actually chosen for each interval. A delayed current
updates its own retained prior; elapsed predictions are then replayed. The
current process-noise setting is restored. Samples must be chronological and
unique; too-old, duplicate and future samples are rejected. Packet reordering
is **not** supported. The selected test has a known three-sample (0.3 ms)
delay, not jitter or uncertain timestamps.

## Robust and persistence variants

Raw innovation statistic: `nu = r' (H P H' + R)^(-1) r`.
For `nu > 25`, the robust arm temporarily uses `R_eff = R nu/25`; otherwise
it keeps nominal R. Nominal R is restored after correction. This is a simple
robust reference, not an exact implementation of every Huber/correntropy
algorithm in the literature.

The persistence arm stops inflating R after four consecutive above-threshold
samples. A missing index breaks the sequence. This is a testable heuristic,
not a proved classifier of physical load, parameter drift and sensor faults.
No true impulse label is used. In capped arms the existing energy gate also
uses the correction's innovation covariance, so robust weighting and gate
activation are coupled; the arm pairs expose this interaction rather than
calling it a pure controller-only change.

## Experiment and limitations

See `docs/current_observer_stress_protocol.md` for the pre-run local protocol.
Training/pilot seeds are 77200--77201. Independent confirmation uses
78200--78211, eight methods and six scenarios: 576 trials but only twelve
independent seed clusters. Runs last 2.5 s, with Ts=100 us; speed-loop
bandwidth is 80 rad/s, fixed load Q density 0.01, gated values 0.0001/0.01.

Noise is correlated and anisotropic; scenarios add 0.3 ms delay, impulsive
noise, quantization, dropout, Lm mismatch, leakage mismatch and within-run
Rs drift. Lm mismatch is static, not a magnetic saturation model. Slow
composite targets 3 rad/s; the others target 150 rad/s, not necessarily rated
shaft speed or a specified supply frequency. No pooled score hides this
change of scale. Speed tracking and estimation MAE use t>=0.8 s; steady
torque/current SD use t>=1.7 s; peak current uses the full run.

Replayed voltages are reconstructed from estimated currents; plant voltage
drop uses actual currents only inside plant physics. This differs from the
earlier benchmark's direct measured-current voltage reconstruction. Do not
pool both sets or attribute their numerical difference solely to new code.

The model has averaged voltage, not gate-level switching. It does not validate
dead time, shoot-through, BKIN, interlocks, harmonics, thermal losses, power
efficiency or MCU deadlines. Mean trial peak is not a guaranteed worst-case
current. Replay counts are a computational proxy, not execution-time proof.
Absolute mechanical shaft angle remains outside the observation contract.

## Prior art and novelty boundary

- [Zerdali: Adaptive Extended Kalman Filter for Speed-Sensorless Control of Induction Motors](https://doi.org/10.1109/TEC.2018.2866383).
  Adaptive EKF is established prior art; naming a new gate does not establish novelty.
- [Research on the Control Algorithm for a Brushless DC Motor Based on an Adaptive Extended Kalman Filter](https://pmc.ncbi.nlm.nih.gov/articles/PMC12899720/).
  This adjacent BLDC study differentiates sporadic outliers and persistent
  statistical drift using innovation-dependent weighting/adaptation. It is
  not an induction-drive reproduction, but blocks a broad claim that this
  distinction alone is new.
- [Enhanced Robustness of DFIG Rotor Speed Estimation Using a Correntropy-Based Weighted Extended Kalman Filter](https://www.mdpi.com/2227-7080/14/8/483).
  Robust innovation weighting is also studied for doubly fed induction
  generators. DFIG evidence does not automatically validate a cage-motor implementation.

These are bounded prior-art checks, not an exhaustive novelty search. The
present experiment tests simple references, not full reproductions of those
papers. It may reveal a useful regime or a failure mechanism; neither one
alone proves a previously unpublished general control law.

## Reproduction

```powershell
python -m pytest tests/test_timestamped_current_observer.py tests/test_current_observer_stress.py tests/test_analyze_current_observer_stress.py tests/test_control_method_coverage.py -q
python tools/study_current_observer_stress.py --seeds 12 --seed-offset 78200 --jobs 12 --out experiments/current_observer_stress/confirmation_20261004
python tools/analyze_current_observer_stress.py experiments/current_observer_stress/confirmation_20261004
python tools/audit_control_method_coverage.py
```

Raw results, SHA256 provenance, paired intervals, all-arm CSV, first-seed
traces and monochrome PNG/SVG figures are saved together. Historical pilot
outputs retain their historical hashes; later source versions must not be
misrepresented as exact reproductions of an earlier pilot.

## Confirmation results

All 576 trials completed; no numerical failures or missing scores. Frozen
controller/study sources and the parameter-bundle SHA256 still match.
Generated figures were visually checked for overlapping labels.

The two prespecified speed-tracking comparisons are:

| Scenario and comparison | Baseline MAE rad/s | Candidate MAE rad/s | Change | Ratio CI97.5 |
|---|---:|---:|---:|---|
| Delay: timestamped fixed vs unaligned fixed | 1.76847 | 1.04066 | -41.15% | 0.4115--0.7628 |
| Impulses: robust timestamped fixed vs timestamped fixed | 1.05806 | 1.03873 | -1.83% | 0.9491--0.9996 |

The first gain costs +5.98% in mean trial peak current and roughly four
EKF predictions per interval rather than one. Estimation MAE falls 44.01%,
steady torque SD 74.17% and current SD 77.56%; those secondary metrics are
exploratory. The second gain is small and its interval nearly touches one;
larger independently frozen cohorts are needed before a strong general claim.
It reduces steady torque SD 37.55% and current SD 36.79%; mean trial peak
changes +0.014%, with a wide interval encompassing no change.

Parameter drift: fixed tracking MAE 6.26272 rad/s; simple robust weighting
5.66305 rad/s (exploratory). Composite: fixed 6.47904 vs robust 5.79478.
However, the robust arm downweights about 43% of samples in these scenarios:
it is not merely removing the rare imposed impulses. The persistence rule
downweights about 13% and yields approximately 6.19 / 6.41 rad/s; it does
not solve parameter adaptation and is not promoted as the next controller.

Slow composite is unresolved: fixed MAE about 5.79 rad/s with a 3 rad/s
reference; robust about 5.53 and capped about 5.01. Zero numerical failures
does not mean acceptable control accuracy. The earlier gated observer's
advantage cannot be generalized to arbitrary degradation. In this new
contract the capped arm also raises mean peak current in nominal/delay cases.

Exact scores and all exploratory paired intervals are in
`experiments/current_observer_stress/confirmation_20261004/analysis.json`.
These effects improve the simulation implementation, not the scientific
novelty status or hardware release status.

## Local sensitivity foundation

Implemented `control/current_residual_sensitivity.py`: analytical RK4 tangent
propagation for all six initial states and stator resistance. Each of the
seven columns matches independent central finite differences in tests.
The diagnostic whitens predicted current derivatives and projects out five
initial-state nuisance directions; its two remaining directions concern
initial load torque and Rs. Scaled singular values expose weak local
distinguishability. Rank alone is not noise-resilient identification.

`tools/study_residual_identifiability.py` tests 36 deterministic combinations:
three synthetic estimated speeds, three horizons and four voltage plans.
They are not independent Monte Carlo controller trials. At the declared
scales/noise, shortest-window weakest singular values are below one;
neither a simple residual threshold nor a short persistence run establishes
the physical cause of a residual. A zero-current/zero-flux unexcited machine
provides exactly zero local load/Rs information, a direct consequence of
the model equations. Added probe voltage is not automatically useful at
every horizon. These facts motivate excitation-aware classification.

Raw diagnostic and all settings are under
`experiments/current_residual_identifiability/local_diagnostic_20261004`.
It assumes an accurate nominal model and temporally independent noise;
unknown Rr/Lm, delayed correlated errors and nonlinear saturation remain
unvalidated. No control gain is inferred from its information matrix.

## Next defensible novelty candidate

The next isolated experiment should separate physically predicted residual
directions for load torque and Rs from impulsive measurement contamination,
conditional on excitation and local identifiability. A four-sample threshold
is too little evidence of the underlying cause. Include strong fixed-Q,
simple robust and established adaptive references, with equal tuning budgets.
First derive/finite-difference-check sensitivities, then design a new training
cohort; reserve a new motor/seed cohort before inspecting results. Add a
nonlinear saturation plant and longer reversal/weakening profiles separately.
Do not reuse this confirmation set for tuning or claim all regimes solved.
