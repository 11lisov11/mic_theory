# Frozen finite-prior residual/noise bank protocol

Hypothesis: normalized model averaging over noise correlation/scale reduces
diagnostic risk versus the best training-selected fixed noise model. A
structured Rr/Lm residual hypothesis may prevent false load/Rs adaptation.
It represents those two parameter directions, not every unknown cause.
No closed-loop or mechanical-angle improvement is being tested.

Training seeds 82200--82219 select the minimum-risk fixed model among four
rho/SD pairs: (0,1), (0,1.5), (0.6,1), (0.6,1.5). No other fitting.
Confirmation seeds 83200--83299 remain untouched until the fixed selection
is saved. Both stages use the same 24 speed/window/noise scenarios and six
equally frequent causes: nominal, load, Rs, joint, impulse, Rr/Lm model bias.
Thus training has 2880 windows; confirmation 14400 windows, 115200 decisions
but only 100 independent seed clusters. Two anchor speeds 3/150 rad/s,
historical windows 1.6/12.8 ms, true rho 0/0.3/0.6 and noise SD scale 1/1.5.
True rho 0.3 is not a bank component and tests intermediate misspecification.

Every noise/class likelihood includes stationary noise determinant, full
quadratic residual, finite five-state anchor prior and latent class amplitudes.
The six class priors and four noise priors are uniform. The same window
jointly infers latent noise/cause: no plug-in noise fitting or double counting.
Gaussian prior SD: initial current 0.005 A each, flux 0.001 Wb each, speed
0.2 rad/s; load 0.05 Nm, Rs 1 ohm; Rr 10%, Lm 5%; impulse 0.5 A each axis.
The Rr/Lm directions are calculated from nominal finite differences, retaining
leakage inductances. Generator amplitudes match the declared scales: this is
a favorable prior, not universal physical calibration. All methods see the
same generator currents, initial error, amplitudes and noise seed.

Eight methods: four full fixed models, full noise bank, bank without the bias
hypothesis, historical projected IID reference and always reject. Main fairness
comparison uses full fixed models with exactly the same class/anchor priors.
Historical results are not relabelled or overwritten; projected reference has
no model-bias class and is an explicit compatibility ablation.

Risk: wrong accepted class 1, correct 0, reject 0.4. Model-bias classification
is not itself permission to adapt parameters. Accepted coverage/error,
false load/Rs/joint diagnoses on bias windows, Brier and confident errors are
reported, alongside every scenario/cause. Posterior correctness is checked
against dense covariance calculations before running confirmation.

Two prespecified primary screens:

1. Full bank vs training-selected fixed model on the balanced full test grid.
2. Full bank vs bank-no-bias on model-bias windows only.

Paired bootstrap of seed means, 10000 resamples, analysis seed 97313, two-sided
97.5% percentile difference intervals. A gain requires upper bound below zero;
these approximate two-comparison intervals are not all-method simultaneous
coverage guarantees. Other comparisons are exploratory CI95. No failed windows
may be silently excluded; any failure suppresses superiority statements.
Mean across scenarios cannot hide per-scenario regressions. Do not tune on test
seeds; later changes need fresh validation cohorts.

Constant [30,10] V historical windows and synthetic anchor estimates are used.
The independent nonlinear RK4 plant is still the same ideal linear magnetic
model family; no nonlinear saturation, real sensor calibration, boot sequence,
switching physics, or MCU deadline is validated. Full classifier runtime is
host timing, not embedded timing. No hardware/firmware commands are allowed.

```powershell
python tools/study_finite_prior_residual_bank.py --stage train --out experiments/finite_prior_residual_bank/training_20261004
python tools/study_finite_prior_residual_bank.py --stage test --selection experiments/finite_prior_residual_bank/training_20261004/results.json --out experiments/finite_prior_residual_bank/confirmation_20261004
```
