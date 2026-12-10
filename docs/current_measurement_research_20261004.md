# Measured-current research checkpoint, 2026-10-04

Status: **two tested ideas not promoted to a dissertation contribution**.
The experiments are synthetic, host-only inner-current-loop tests. Nothing
here establishes inverter, firmware, motor-start, or mains readiness.

## Scientific question

Can a drive controller use only physically available stator-current samples,
the applied switch vector, and the known DC-bus voltage to obtain a robust
and *nontrivial* improvement under motor-parameter uncertainty? The target is
simultaneous improvement in true-current tracking and switching activity, not
merely a smaller error against a noisy next measurement. Plant rotor angle,
flux, speed, and exact load torque must never enter the operating algorithm.

The existing eight-controller comparison in
`docs/control_methods_measurement_audit.md` has an oracle-state channel and
cannot answer this question. The present track uses the measured-current-only
FCS adapter instead. It does not yet close a speed or torque loop.

## Hypothesis 1: C6 current-residual geometry

The candidate rotates each one-step alpha-beta current residual into the
nearest of six sectors determined by the *measured* current direction, then
fits a trajectory-block split-conformal error box. Comparators are a raw
global box, six separate sector boxes, continuous rotation by the measured
angle, and an applied-voltage-sector ablation. All use the same trajectory
split, scale quantile, and calibration rule. The prior C6 result based on the
simulator's hidden 5D state cannot be used for a sensorless claim.

The pilot used two splits (20 training, 60 calibration, 80 test trajectories
each). It did not favour C6. Without retuning, an independent holdout used
20 splits, each with 100 training, 200 calibration, 300 untouched test, and
60 parameter-shifted trajectories. Every trajectory has 40 evaluated PWM
steps after burn-in. Thus 6,000 untouched in-distribution trajectories were
evaluated per method. The unit of conformal calibration is a whole
trajectory, not an individual correlated PWM step.

| Method | Mean 2D box area, A^2 | Covered / 6000 | OOD mean coverage |
| --- | ---: | ---: | ---: |
| Raw global | 0.0090338 | 5730 | 94.17% |
| C6, measured current | 0.0090594 | 5732 | 94.17% |
| Continuous measured-current rotation | 0.0090151 | 5735 | 94.17% |

The C6/raw paired area ratio was 1.0035, with a split-bootstrap 95% interval
of [0.9843, 1.0226]; C6 was smaller in 9/20 splits. Against the stronger
continuous-rotation comparator the ratio was 1.0057 [0.9890, 1.0219],
smaller in 8/20 splits. There is no demonstrated compression of uncertainty.
The parameter-shifted set is diagnostic only; ordinary split conformal does
not guarantee its coverage. Source hashes, all five methods, and all split
rows are retained in `experiments/current_residual_c6/holdout_20261005.json`
and its paired analysis file.

## Hypothesis 2: causal innovation correction in FCS

Across 100 diagnostic trajectories, successive residual components had
about -0.40 lag-one correlation. A separate training set fitted a fixed
AR(1) coefficient of -0.3992. At sample k the controller may use only the
*previously observed* residual, current measurement and its own model state;
it cannot inspect future samples. A gated variant applies this correction
only after a rolling 32-step history shows a smaller measured prediction
error than the uncorrected predictor. A fixed-AR(1) ablation checks whether
the gate itself adds value.

The independent comparison used 30 paired motor/noise seeds per scenario,
2,000 PWM steps per run. A nominal FCS baseline had switching penalty
0.0025 A^2/event. A second, stronger nominal baseline had its penalty chosen
from a fixed grid on separate training seeds to approximate the gated
candidate's *average* switching count; the selected value was 0.0030.
The same plant draw and noise stream were used across controllers for each
seed. Closed-loop trajectories may diverge after decisions. The numbers below
are means: true-current tracking MAE in A / switch events per run.

| Scenario | Nominal FCS | Matched-penalty FCS | Fixed AR(1) | Gated AR(1) |
| --- | ---: | ---: | ---: | ---: |
| Load step | 0.09392 / 572.1 | 0.09556 / 504.1 | 0.09496 / 537.3 | 0.09426 / 551.3 |
| Stator-resistance error | 0.11289 / 489.8 | 0.11395 / 430.1 | 0.11322 / 463.6 | 0.11309 / 475.0 |
| 3x measurement noise | 0.09379 / 779.2 | 0.09470 / 706.7 | 0.09534 / 594.3 | 0.09524 / 610.7 |

Relative to matched-penalty FCS, the gated method tracks better under a load
step by 0.00129 A, but switches 47 more times; under resistance error it
tracks better by 0.00085 A, but switches 45 more times. Under 3x noise it
switches 96 fewer times, but tracks worse by 0.00054 A. Paired whole-seed
bootstrap intervals adjusted across these six primary contrasts exclude zero
in all six directions (details in the analysis JSON). This is an observed
**trade-off, not Pareto superiority**. Matching the penalty on average also
does not equalize switching in every scenario. The simpler fixed-AR(1)
comparator is close to the gated candidate, so there is no demonstrated
incremental benefit of the gate either.

The negative residual correlation is consistent with the two consecutive
current measurements sharing noise with opposite signs in a one-step
innovation. An AR correction can therefore improve prediction of the *next
noisy measurement* while encouraging the action selector to follow sensor
noise. This interpretation is a mechanism hypothesis, not a proven noise
decomposition; it needs a dedicated ablation with ADC/offset/PWM-timing
models and direct comparison of noiseless plant-current error.

More formally, if `y_k = i_k + n_k` and the nominal one-step predictor has
local measurement sensitivity `A`, its innovation can be approximated by

`e_k = y_(k+1) - i_hat_(k+1|k) ~= d_k + n_(k+1) - A n_k`,

where `d_k` is the unmodelled *physical* current increment. With independent
white sensor noise of covariance `Sigma_n` and slowly varying `d_k`, the
lag-one covariance includes `-A Sigma_n`, while the zero-lag variance
includes `Sigma_n + A Sigma_n A^T`. In a 100-trajectory diagnostic at the
default 0.01 A noise, empirical per-axis residual variances were about
`2.01e-4 A^2` and lag-one covariances about `-8.1e-5 A^2`, giving correlations
near -0.40. This supports testing the decomposition but does not identify
`A`, `d_k`, or the motor's true state by itself. Without assumptions on their
time scales, measurement noise and plant bias are not separately
identifiable from a single innovation sequence.

## What would qualify as an article contribution

The next falsifiable candidate is a **two-timescale, measurement-consistent
innovation decomposition**: estimate a slow motor/inverter-model bias and a
fast sensor-noise component separately from the same current/voltage history;
correct the plant prediction only with the slow component; and permit a
probing vector only when its predicted information gain exceeds a predeclared
switching/current-ripple budget. The question is whether this achieves a
*new Pareto point* at low speed and with parameter drift, not whether it can
reduce a single error metric. The operating policy still sees no true rotor
angle. A proposed study must include at least nominal FCS with a tuned
switching penalty, conventional disturbance-observer/RLS or Kalman-style
current estimation, and an established sensorless observer as strong
comparators. Tune on training motors, then freeze all parameters before
testing independent motor families, noise/offset/dropout and load profiles.
Report paired tracking, torque/speed estimation, current-limit events,
switching, computation cost, and failures. An encoder may be used only as
evaluation truth in an explicitly sensor-equipped experiment, never as an
input to the sensorless policy.

This is a candidate research programme, **not a claim that the proposed
combination is new to the world's literature**. Prediction-error
compensation and online identification are already represented by work on
[induction-machine predictive control](https://doi.org/10.19783/j.cnki.pspc.240094),
[incremental FCS current prediction](https://doi.org/10.1109/JESTIE.2024.3356976),
and [data-driven RLS compensation](https://arxiv.org/abs/1911.12065).
Conformal uncertainty in control also has prior art such as
[Conformal Reachability](https://arxiv.org/abs/2602.03799).
A paper needs an explicit difference from these methods, a strong ablation,
and independent evidence, not a new acronym alone.

## Reproduce

```text
python -m pytest tests/test_current_residual_c6.py tests/test_analyze_current_residual_c6.py tests/test_innovation_gated_fcs.py tests/test_analyze_innovation_gated_fcs.py -q -p no:cacheprovider
python tools/study_current_residual_c6.py --seed 20261005 --splits 20 --train 100 --calibration 200 --test 300 --ood 60 --steps 40 --out experiments/current_residual_c6/holdout_20261005.json
python tools/analyze_current_residual_c6.py --input experiments/current_residual_c6/holdout_20261005.json --out experiments/current_residual_c6/holdout_analysis_20261005.json
python tools/study_innovation_gated_fcs.py --train-seed 50300 --penalty-train-seed 51300 --penalty-train-seeds 10 --test-seed 60300 --train-trajectories 100 --seeds 30 --steps 2000 --out experiments/innovation_gated_fcs/matched_holdout_20261004.json
python tools/analyze_innovation_gated_fcs.py --input experiments/innovation_gated_fcs/matched_holdout_20261004.json --out experiments/innovation_gated_fcs/matched_analysis_20261004.json
```

All generated artifacts were created in the current dirty/untracked workspace;
they are not yet evidence of clean-checkout reproducibility. No script in
this checkpoint commands connected hardware.
