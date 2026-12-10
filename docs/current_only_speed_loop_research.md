# Current-only speed control: AIR56B2 host research

## Question and scope

Can a causal innovation gate improve the speed-tracking / measurement-noise
tradeoff of sensorless induction-motor control? This track closes the speed
loop using measured stator currents and reconstructed commanded voltage.
It does not recover absolute mechanical shaft angle, operate hardware,
modify firmware, or certify safe power-stage operation.

The primary hypothesis is temporal innovation coherence in the *estimated*
rotor-flux frame. Energy-only adaptation is an ablation, not a novel concept.
Bounded energy adaptation tests the cost of limiting the transient increase
in load-process uncertainty.

## Measurement contract

The EKF has six states: stator current alpha/beta, rotor flux alpha/beta,
mechanical speed, and signed external load torque. Only the first two
states are directly measured. Rotor flux, speed and load are estimates.
The policy receives `observer.x`, reference speed, reconstructed bus voltage
and time. It never receives plant speed, flux, angle or load.

True plant states are used solely inside the plant, its physical voltage-drop
model, and evaluation. Voltage reconstruction uses *measured* current rather
than the true plant current. No encoder samples enter the policy.

The RK4 plant is a separate existing implementation in mic_practice.
The observer and plant implement the same linear induction-machine equations;
separate implementation is a numerical cross-check, not independent physical
validation. Analytic continuous and RK4-transition Jacobians are verified
against finite differences. Covariance correction uses Joseph form.

## Algorithm

Let `nu_k = y_k - H x_hat_(k|k-1)` and
`S_k = H P_(k|k-1) H^T + R`. Rotate both innovation and covariance by the
estimated rotor-flux angle before Cholesky whitening:

`w_k = chol(Rot_k S_k Rot_k^T)^(-1) Rot_k nu_k`.

For a causal window of N=32 samples, coherence uses
`C_k = ||sum_j w_j||^2 / N` with threshold 20.
Energy uses `E_k = mean_j ||w_j||^2` with threshold 10.
When the statistic exceeds its threshold, load process spectral density
is increased from 0.0001 to 0.1 for 100 samples, extending on subsequent
triggers. The bounded energy variant increases only to 0.01.
The interval is 100 microseconds: a 3.2 ms window and 10 ms hold.
Gating is disabled before 0.8 s; this is a reference/startup warmup,
not knowledge of the random load-change time.

These are empirical thresholds. Although a sum of independent, correctly
whitened Gaussian innovations would give a chi-square statistic, closed-loop
model error and correlation invalidate treating that approximation as a
proven false-alarm guarantee here.

All methods use the same limited averaged-voltage FOC with current PI,
speed PI, startup magnetization and anti-windup. Load feedforward uses the
estimated load, not the applied load. Fixed-density baselines use 0.0001,
0.001, 0.01 and 0.1. A PI arm without load feedforward is also retained.

## Frozen evaluation

The protocol is saved before test execution in
`experiments/current_only_speed_loop/holdout_protocol_20261004.json`.
Training/debug seeds are 73100, 73101, 73200, 73201. Test seeds are
74200 through 74219; no controller tuning is allowed after inspecting them.
There are eight methods, six scenarios and twenty seed clusters: 960 trials.

Scenarios: 150 rad/s startup/load, anisotropic correlated current noise,
30% extra stator resistance, 30 rad/s low speed, 3 rad/s very low speed,
and reversal from +150 to -150 rad/s. Nominal speed is about 284.84 rad/s,
so the very-low-speed reference is approximately 1.05% of nameplate speed.
Applied load start is uniform between 0.95 and 1.25 s; its magnitude is
uniform between 0.25 and 0.45 Nm. The signed load is held positive during
reversal: it is an external torque source, not a speed-opposing brake law.
Motor Rs, Rr, inertia and viscous friction vary independently by +/-5%.
Inductance uncertainty, saturation and thermal drift within a trial are
not covered by this experiment.

Current noise is white Gaussian: 0.01 A on each axis normally; in the
anisotropic arm it is 0.01/0.03 A with correlation 0.4. Measurement covariance
is fitted from 4000 independent synthetic standstill-noise samples.
This calibration assumes zero true current and must not be mistaken for
a completed hardware calibration.

Tracking/estimation MAE is scored from 0.8 s onward. Steady standard
deviations use 1.7 s onward, or 2.2 s onward for reversal. Peak current
includes startup. Current magnitude means alpha-beta vector norm, not line
RMS. Standard deviations are finite-window averaged-inverter variations,
not high-frequency switching ripple or THD. Failed/incomplete trials are
not silently filtered out.

Paired bootstrap resamples complete seed clusters, preserving dependence
among scenarios. Reported 95% intervals are exploratory and pointwise;
they do not certify simultaneous superiority across all metrics/methods.
The first-seed trace is fixed in advance and is not selected for best outcome.

## Motor and inverter limitations

The fitted AIR56B2 IEK prior comes from
`C:/mic_practice/artifacts/air56b2_fidelity_bundle.json`, F2 sample 128.
It is constrained by nameplate information but its circuit and mechanical
parameters are not identified measurements of the user's motor. Connection
assumption is delta 220 V. The inverter supplies limited averaged voltage
with a simple current-dependent drop at a synthetic 325 V bus.

This is not a simulation of individual switch gates, driver shutdown,
deadtime, DC-bus dynamics, switching losses, ADC quantization/delay,
Wi-Fi/UART timing, sensor faults or MCU execution deadlines. It does not
prove field-weakening performance, all-speed observability, global stability,
or that a connected stand is ready for mains power.

## Literature boundary

Innovation-adaptive speed/flux/load observers for induction machines are
already established. Examples include
[Zerdali, 2019](https://doi.org/10.1109/TEC.2018.2866383),
[Alonge et al., IECON 2006](https://doi.org/10.1109/IECON.2006.348088),
and [adaptive fading EKF, 2021](https://doi.org/10.1002/2050-7038.12684).
Consequently neither "EKF without encoder", "estimated load feedforward"
nor "innovation-dependent Q" is a valid broad novelty claim.

A more recent accessible journal page describes excitation-aware innovation
adaptation, but lists a future issue/publication date relative to this run;
it is not used to establish publication priority here. The older works
already suffice to establish broad prior art.

Any article claim must distinguish a specific gate, its physical mechanism
and its empirically verified Pareto tradeoff from full innovation-adaptive,
fading and strong-tracking observers. The fixed-Q grid and energy gate here
are strong *within this benchmark*, not proof of superiority over every
published adaptive observer. A new acronym does not establish novelty.

## First frozen result

All 960 trials completed. Pointwise seed-cluster bootstrap shows:

- Estimated-load feedforward reduces speed tracking MAE from 7.9551 to
  2.7885 rad/s, a 65.0% reduction. This is an established engineering
  improvement, not a new control principle.
- Energy-triggered Q increases reduce MAE from 1.7682 to 1.6902 rad/s
  relative to the fastest fixed-Q arm (4.4%, ratio CI95 0.9267--0.9889).
  Steady torque SD falls 90.3%, but mean trial peak current rises 18.5%.
- Bounded energy adaptation gives MAE 1.8555 rad/s: 4.9% worse than the
  fastest fixed-Q arm, while steady torque SD falls 91.2% and the mean
  trial peak is 0.9% lower. Against fixed Q=0.01, tracking ratio CI95 is
  0.9801--1.0336; that is *not* proof of equivalent performance.
- Temporal coherence is not the winning rule: it is slightly worse than
  fixed Q=0.1 for speed and raises peak current by 14.4%. Its advantage
  in steady variation does not establish overall superiority.

These comparisons fix speed PI bandwidth at 20 rad/s. A second experiment
therefore tunes this bandwidth on new *training-only* seeds before an
independent confirmation cohort. The first result must not be presented as
victory over jointly optimized conventional control. Its raw evidence and
plots remain unchanged.

## Artifacts and reproduction

Main outputs are `results.json`, `analysis.json`, `summary.csv`,
`results_report.md`, `aggregate.png/svg` and `trace.png/svg` under
`experiments/current_only_speed_loop/holdout_20261004`.
The raw results include source/input SHA256 digests and runtime.
The analysis records the SHA256 of the exact raw results.

```powershell
python -m pytest tests/test_current_only_induction_ekf.py tests/test_current_only_speed_loop.py tests/test_innovation_load_gate.py tests/test_analyze_current_only_speed_loop.py -q
python tools/study_current_only_speed_loop.py --seed-offset 74200 --seeds 20 --duration 2.5 --parameter-span 0.05 --jobs 12 --methods full_covariance_ekf full_covariance_load_ff fixed_load_q_0001 fixed_load_q_001 fixed_load_q_01 coherence_load_gate energy_load_gate energy_bounded_gate --scenarios startup_load anisotropic_noise resistance_error low_speed very_low_speed reversal --out experiments/current_only_speed_loop/holdout_20261004
python tools/build_current_only_speed_report.py experiments/current_only_speed_loop/holdout_20261004
```

The study currently depends on external mic_practice files. Input hashes
support provenance, but this is not yet a self-contained clean-checkout
research release. Preserve historical results instead of silently replacing
them after source changes.

## Joint bandwidth tuning protocol

The follow-up tunes each fixed-Q and each gated arm over speed PI bandwidths
20, 40 and 80 rad/s, while keeping current-loop bandwidth at 400 rad/s.
This finite grid maintains at least 5:1 loop-bandwidth separation; it is not
a claim of global tuning optimality. Training uses seeds 75200--75203,
all six scenarios, and 21 method/bandwidth settings: 504 trials.
Selection minimizes mean tracking MAE with all trials finite and peak
alpha-beta current <=2.8 A. Ripple is not optimized in this selection rule,
so its later comparison is an independently reported cost, not a tuned target.

The selected fixed arm is Q=0.01 with bandwidth 80 rad/s. Each gated arm
also selects 80 rad/s. Confirmation uses 76200--76219: 480 trials.
Motor/controller sources and input/selection hashes are checked; no
hyperparameters are changed after inspecting confirmation outputs.
The second raw study has its own directory and does not overwrite the
960-trial common-bandwidth result.

```powershell
python tools/study_speed_bandwidth_control.py --stage train --jobs 12 --out experiments/current_only_speed_loop/bandwidth_training
python tools/study_speed_bandwidth_control.py --stage test --selection experiments/current_only_speed_loop/bandwidth_training/results.json --jobs 12 --out experiments/current_only_speed_loop/bandwidth_confirmation
python tools/analyze_speed_bandwidth_control.py experiments/current_only_speed_loop/bandwidth_confirmation
```

## Confirmation verdict: MIXED / NICHE, with a positive measured tradeoff

The jointly tuned confirmation completed all 480 trials with no numerical
failures. The trained conventional baseline (Q=0.01, bandwidth 80 rad/s)
has speed tracking MAE 1.32609 rad/s. Bounded energy adaptation has
1.27022 rad/s: a 4.21% reduction. Paired ratio CI95 is 0.9273--0.9893;
the conservative per-comparison five-metric CI99 screen is 0.9175--0.9989.
This does not correct for selecting among three candidate families.

Relative to that baseline:

| Quantity | Fixed | Bounded energy | Change |
|---|---:|---:|---:|
| Tracking MAE, rad/s | 1.32609 | 1.27022 | -4.21% |
| Speed estimation MAE, rad/s | 1.25758 | 1.17874 | -6.27% |
| Mean trial peak current, A | 1.29320 | 1.43323 | +10.83% |
| Steady torque SD, Nm | 0.006112 | 0.001440 | -76.44% |
| Steady current SD, A | 0.010572 | 0.003122 | -70.47% |

The unbounded energy variant improves tracking 7.07% but increases mean
peak current 35.97%, making the bounded version the more conservative
research candidate, not an unconditional winner. The coherence variant
does not demonstrate a tracking advantage (CI95 includes one) and raises
peak current 30.47%; the primary coherence hypothesis is not supported.

This establishes a useful adaptive-control tradeoff **within the declared
linear averaged-inverter benchmark**. It does not establish efficiency
improvement, safe gate switching, or hardware readiness. Standard deviation
reductions must not be advertised as switching-loss or THD reductions.

Broad innovation-adaptive EKF prior art means this result is a reproducible
engineering/scientific finding, not yet a proven new control principle.
An article would need a more specific difference from established adaptive
observers and additional ablations, preferably physically identified motors.

Final confirmation artifacts are under
`experiments/current_only_speed_loop/bandwidth_confirmation`:
`results.json`, `analysis.json`, `results_report.md`, `confirmation.png/svg`,
and predetermined first-seed CSV traces. Both held-out cohorts together
contain 1440 method/scenario trials, but only 40 independent seed clusters;
do not treat all method trials as independent observations.

## Next evidence required

Before adopting a candidate: compare the complete fixed-Q Pareto grid and
known adaptive EKF implementations; run longer signed-load/ramp tests with
inductance mismatch, saturation, quantization and delayed sampling; then
use a new untouched cohort. Do not retune on the current holdout.

On hardware, first identify the motor, calibrate voltage/current channels,
validate inverter voltage reconstruction, and verify MCU computation timing
in an unpowered/low-voltage test. Encoder feedback may provide independent
evaluation truth but must not enter the sensorless policy. PWM/interlock
acceptance remains a separate hardware task.
