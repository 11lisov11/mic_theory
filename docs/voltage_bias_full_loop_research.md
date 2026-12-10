# Fresh-seed noisy full-startup voltage-bias comparison

## Registered Scope

144 runs: six NEW exploratory seedclusters108204--108209 x4cases x3distortions
x2fixed80 arms;2.5s perrun. Full physical startup/load/Rsdrift and actual
speed ramp, Gaussiancurrentnoise/impulses/quantization/dropouts/delay where
applicable. Timestamp ring starts at0 with full10/12D priors; no missing
pre-horizon history. Policy receives currents only, never true voltagebias,
speed, flux or motor parameters. True state is evaluation/model only.

Same6seeds are shared across cases/arms/distortions. Six seedclusters, NOT
millions of time samples, are the statistical units. Final holdoutUNOPENED.
Constant extra bias is a seeded normal(0,1V) two-axis vector. current_sign
is the assumed mismatched1V*tanh(actualcurrent/.05A) disturbance. Neither
is identified hardware behavior. Current1.35A is a research alpha-beta
criterion, not phase RMS/IPM authorization. F2prior is fitted, not uniquely
deduced from nameplate. Linear averaged-voltage isotropic model only.

Initial shadow attempt aborted BEFORE newseed opening: global/reference
phase versus frozen block-local phase altered quantized samples. Reused
the original fixed80 block implementation; no tolerance relaxation.
Two registered old reference runs then reproduced six metrics within
relative1e-9/absolute1e-10. Aborted prerequisite evidence retained.

## All Case Outcomes

| Case | Extra voltage | Complete runs base/new | Tracking MAE base/new rad/s | Tracking ratio | Copper ratio | Voltage-cost ratio | Peak base/new A | Breach steps base/new |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| nominal | none | 6/6 | 0.738216/0.827865 | 1.12144 | 0.999051 | 0.999513 | 1.303785/1.289939 | 0/0 |
| nominal | constant | 6/6 | 38.9037/1.88731 | 0.0485123 | 0.875984 | 1.11262 | 6.928969/1.286108 | 4030/0 |
| nominal | current_sign | 6/6 | 1.21087/1.25228 | 1.0342 | 0.999087 | 1.00576 | 1.502790/1.368054 | 145/11 |
| parameter_drift | none | 6/6 | 0.532362/0.535492 | 1.00588 | 0.995619 | 1.00033 | 1.297918/1.301608 | 0/0 |
| parameter_drift | constant | 6/6 | 60.3253/1.56575 | 0.0259552 | 0.881674 | 1.18243 | 6.860025/1.284900 | 4823/0 |
| parameter_drift | current_sign | 6/6 | 2.13732/2.11944 | 0.991636 | 0.990915 | 0.995184 | 1.378439/1.292842 | 69/0 |
| composite | none | 6/6 | 0.548618/0.601772 | 1.09689 | 0.998451 | 0.999476 | 1.281882/1.292085 | 0/0 |
| composite | constant | 6/6 | 13.5149/1.5511 | 0.114769 | 0.957262 | 1.0847 | 1.906896/1.291635 | 3793/0 |
| composite | current_sign | 6/6 | 2.32491/2.58284 | 1.11095 | 0.986943 | 0.996441 | 1.609412/1.287592 | 434/0 |
| slow_composite | none | 6/6 | 1.13838/1.40694 | 1.23591 | 0.99781 | 0.990417 | 1.321893/1.307193 | 0/0 |
| slow_composite | constant | 6/6 | 11.9138/1.5907 | 0.133517 | 0.938578 | 1.1065 | 1.699401/1.290038 | 347/0 |
| slow_composite | current_sign | 6/6 | 2.84279/2.80932 | 0.988226 | 0.986549 | 0.922249 | 1.609412/1.279793 | 437/0 |

## Prespecified Primary Tests

One-sided paired SEED sign test: improvement probability null<=.5 under
the specified independent simulated seed distribution. Holm family of TWO
cases (parameter_drift/composite,constant distortion),alpha.05. Direction
test, not a confidence bound on the mean percentage or universal behavior.
No failed pair discarded, no optional seed additions, no test of timepoints.

parameter_drift: eligible=True; tracking ratio=0.0259552; test={'wins': 6, 'losses': 0, 'ties': 0, 'nontied_seeds': 6, 'p_one_sided': 0.015625}; Holm p=0.03125.
Supplementary DESCRIPTIVE median paired ratio=0.263987769; not a preregistered significance test or effect confidence interval.
- Seed108204: baseline=336.539, candidate=2.37738, difference=-334.162; eligible=True.
- Seed108205: baseline=3.33574, candidate=0.927133, difference=-2.4086; eligible=True.
- Seed108206: baseline=7.64132, candidate=1.91061, difference=-5.73071; eligible=True.
- Seed108207: baseline=4.301, candidate=1.19748, difference=-3.10353; eligible=True.
- Seed108208: baseline=4.84137, candidate=1.86752, difference=-2.97385; eligible=True.
- Seed108209: baseline=5.29328, candidate=1.11441, difference=-4.17888; eligible=True.

composite: eligible=True; tracking ratio=0.114769; test={'wins': 6, 'losses': 0, 'ties': 0, 'nontied_seeds': 6, 'p_one_sided': 0.015625}; Holm p=0.03125.
Supplementary DESCRIPTIVE median paired ratio=0.246485866; not a preregistered significance test or effect confidence interval.
- Seed108204: baseline=53.199, candidate=2.39141, difference=-50.8076; eligible=True.
- Seed108205: baseline=3.48346, candidate=0.894014, difference=-2.58945; eligible=True.
- Seed108206: baseline=7.72821, candidate=1.9291, difference=-5.79911; eligible=True.
- Seed108207: baseline=4.35103, candidate=1.22965, difference=-3.12138; eligible=True.
- Seed108208: baseline=7.36393, candidate=1.79204, difference=-5.57189; eligible=True.
- Seed108209: baseline=4.96375, candidate=1.07036, difference=-3.89339; eligible=True.

## Full Gate

Registered gates: {'all_complete': True, 'primary_effect': True, 'primary_family_significant': True, 'finite_grid_tracking_regret': False, 'finite_grid_copper': True, 'finite_grid_voltage_cost': False, 'no_increased_breaches': True, 'no_increased_peak': False, 'no_new_failures': True, 'equal_reference_budget': True}.
Full gate passed: False. Completed trials144/144; failed0.

Primary benefit does NOT imply transfer if no-bias/mismatch/current/cost
gates fail. Cost/noninferiority gates are finite-sample descriptive, not
additional certified confidence tests. Current peaks for failed runs are
partial trajectories, not evidence of safe operation. Report all effects,
not just the most favorable case. This compares nuisance augmentation
against a bias-unmodeled reference, not a new information-seeking law.

Mean tracking ratios can be dominated by a catastrophic baseline seed:
seed108204 has very large errors under constant bias. Six paired values
and supplementary median ratios are retained to avoid advertising a
mean-ratio improvement as a typical improvement or an error bound.
A primary sign-test result is conditional statistical evidence for the
specified simulated distortion distribution, not final confirmation.
No claim of universal superiority when ANY registered full gate fails.
80Hz is FLUX-REFERENCE modulation, not PWM switching carrier. Actual
gate timing/deadtime/saturation/core/switching losses are not simulated.

## Posterior Check

For complete candidate none/constant runs, bias95%ellipse occupancy below
uses the2D Gaussian chi-square cutoff. Timepoints are correlated; the
occupancy is diagnostic, NOT a calibrated independent coverage interval.
Parameter/model mismatch and Qchoice can invalidate a Gaussian posterior.

- nominal/none: perseedoccupancy=[{'seed': 108204, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}, {'seed': 108205, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}, {'seed': 108206, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}, {'seed': 108207, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}, {'seed': 108208, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}, {'seed': 108209, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}]
- nominal/constant: perseedoccupancy=[{'seed': 108204, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}, {'seed': 108205, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}, {'seed': 108206, 'failure': None, 'bias_95_ellipse_occupancy': 0.5119411764705882, 'bias_ellipse_invalid_samples': 0}, {'seed': 108207, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}, {'seed': 108208, 'failure': None, 'bias_95_ellipse_occupancy': 0.020764705882352942, 'bias_ellipse_invalid_samples': 0}, {'seed': 108209, 'failure': None, 'bias_95_ellipse_occupancy': 0.9907058823529412, 'bias_ellipse_invalid_samples': 0}]
- parameter_drift/none: perseedoccupancy=[{'seed': 108204, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}, {'seed': 108205, 'failure': None, 'bias_95_ellipse_occupancy': 0.9941176470588236, 'bias_ellipse_invalid_samples': 0}, {'seed': 108206, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}, {'seed': 108207, 'failure': None, 'bias_95_ellipse_occupancy': 0.046941176470588236, 'bias_ellipse_invalid_samples': 0}, {'seed': 108208, 'failure': None, 'bias_95_ellipse_occupancy': 0.953764705882353, 'bias_ellipse_invalid_samples': 0}, {'seed': 108209, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}]
- parameter_drift/constant: perseedoccupancy=[{'seed': 108204, 'failure': None, 'bias_95_ellipse_occupancy': 0.2813529411764706, 'bias_ellipse_invalid_samples': 0}, {'seed': 108205, 'failure': None, 'bias_95_ellipse_occupancy': 0.47405882352941175, 'bias_ellipse_invalid_samples': 0}, {'seed': 108206, 'failure': None, 'bias_95_ellipse_occupancy': 0.23029411764705882, 'bias_ellipse_invalid_samples': 0}, {'seed': 108207, 'failure': None, 'bias_95_ellipse_occupancy': 0.36005882352941176, 'bias_ellipse_invalid_samples': 0}, {'seed': 108208, 'failure': None, 'bias_95_ellipse_occupancy': 0.17423529411764707, 'bias_ellipse_invalid_samples': 0}, {'seed': 108209, 'failure': None, 'bias_95_ellipse_occupancy': 0.34952941176470587, 'bias_ellipse_invalid_samples': 0}]
- composite/none: perseedoccupancy=[{'seed': 108204, 'failure': None, 'bias_95_ellipse_occupancy': 0.9798235294117648, 'bias_ellipse_invalid_samples': 0}, {'seed': 108205, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}, {'seed': 108206, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}, {'seed': 108207, 'failure': None, 'bias_95_ellipse_occupancy': 1.0, 'bias_ellipse_invalid_samples': 0}, {'seed': 108208, 'failure': None, 'bias_95_ellipse_occupancy': 0.6620588235294118, 'bias_ellipse_invalid_samples': 0}, {'seed': 108209, 'failure': None, 'bias_95_ellipse_occupancy': 0.9430588235294117, 'bias_ellipse_invalid_samples': 0}]
- composite/constant: perseedoccupancy=[{'seed': 108204, 'failure': None, 'bias_95_ellipse_occupancy': 0.018705882352941176, 'bias_ellipse_invalid_samples': 0}, {'seed': 108205, 'failure': None, 'bias_95_ellipse_occupancy': 0.44441176470588234, 'bias_ellipse_invalid_samples': 0}, {'seed': 108206, 'failure': None, 'bias_95_ellipse_occupancy': 0.1928235294117647, 'bias_ellipse_invalid_samples': 0}, {'seed': 108207, 'failure': None, 'bias_95_ellipse_occupancy': 0.23852941176470588, 'bias_ellipse_invalid_samples': 0}, {'seed': 108208, 'failure': None, 'bias_95_ellipse_occupancy': 0.000588235294117647, 'bias_ellipse_invalid_samples': 0}, {'seed': 108209, 'failure': None, 'bias_95_ellipse_occupancy': 0.3114705882352941, 'bias_ellipse_invalid_samples': 0}]
- slow_composite/none: perseedoccupancy=[{'seed': 108204, 'failure': None, 'bias_95_ellipse_occupancy': 0.04017647058823529, 'bias_ellipse_invalid_samples': 0}, {'seed': 108205, 'failure': None, 'bias_95_ellipse_occupancy': 0.04229411764705882, 'bias_ellipse_invalid_samples': 0}, {'seed': 108206, 'failure': None, 'bias_95_ellipse_occupancy': 0.5491176470588235, 'bias_ellipse_invalid_samples': 0}, {'seed': 108207, 'failure': None, 'bias_95_ellipse_occupancy': 0.0641764705882353, 'bias_ellipse_invalid_samples': 0}, {'seed': 108208, 'failure': None, 'bias_95_ellipse_occupancy': 0.08905882352941176, 'bias_ellipse_invalid_samples': 0}, {'seed': 108209, 'failure': None, 'bias_95_ellipse_occupancy': 0.021058823529411765, 'bias_ellipse_invalid_samples': 0}]
- slow_composite/constant: perseedoccupancy=[{'seed': 108204, 'failure': None, 'bias_95_ellipse_occupancy': 0.111, 'bias_ellipse_invalid_samples': 0}, {'seed': 108205, 'failure': None, 'bias_95_ellipse_occupancy': 0.04782352941176471, 'bias_ellipse_invalid_samples': 0}, {'seed': 108206, 'failure': None, 'bias_95_ellipse_occupancy': 0.035647058823529414, 'bias_ellipse_invalid_samples': 0}, {'seed': 108207, 'failure': None, 'bias_95_ellipse_occupancy': 0.04988235294117647, 'bias_ellipse_invalid_samples': 0}, {'seed': 108208, 'failure': None, 'bias_95_ellipse_occupancy': 0.3206470588235294, 'bias_ellipse_invalid_samples': 0}, {'seed': 108209, 'failure': None, 'bias_95_ellipse_occupancy': 0.4053529411764706, 'bias_ellipse_invalid_samples': 0}]

## Next

Do not reopen these seeds as confirmation or retune on the final holdout.
If fullgate fails, isolate the failing noise/mismatch regime using old
training trajectories and current-only confidence diagnostics. Preserve
a strong fixed80 baseline and include disturbance-observer alternatives
before claiming an information-seeking law superior. Freeze any new rule
and primary gates BEFORE reserving fresh experiments. No novelty, final
confirmation, absolute shaft-angle observability or hardware approval.

## Reproduce

`python -m tools.study_voltage_bias_full_loop --out <FRESH_DIRECTORY> --jobs 8`
`python -m tools.analyze_voltage_bias_full_loop <DIRECTORY>`
`python -m tools.report_voltage_bias_full_loop <DIRECTORY>`

Raw SHA256 `95f9e609c1e93a47f0104afd0885c434975ace51546a44013c533cd8e0fa2f71`. Host runtime427.12s; no MCU timing claim.
Source hashes and bundle frozen/rechecked. Final tests in checkpoint.
