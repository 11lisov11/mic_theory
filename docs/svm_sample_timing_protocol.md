# Frozen no-extra-switching ADC timing protocol

New track, before generating train 92200--92219 and untouched test 93200--93299.
Do not tune using confirmation. Earlier 88200/89200/90200/91200 cohorts are consumed.
Reuse the explicit energy-saturation family, 36 cases, nominal-scale/drift
generator strata and synthetic current-conditioned equilibrium priors. This
stage is not yet causal EKF/FOC. Targets remain rotor-flux phase (only energized
cases) and initial speed, not absolute shaft position.

All arms use the SAME holding-SVM-only voltage waveform from the previous
study, no extra ring, identical motor initial deviations and continuous sensor
noise path per seed. Copper, torque/current histories and leg-event counts must
be bit-identical across arms. Budget: one initial sample and six additional
ADC conversions within 350 us. Finite aperture 2 us, post/pre-transition guard
8 us plus aperture and bounded jitter margin 0.2 us. Minimum conversion-center
separation 4 us. Candidate grid 5 us; no selection from future measured data.

Eight fixed rules: uniform phase offsets -0.3/-0.15/0/+0.15/+0.3, spread,
late and bracket (three early, three late samples). Rules snap to the nearest unused feasible slot. Select strongest fixed
rule on 20 training seeds separately for each stratum. Greedy design selects
six slots from nominal predicted sensitivity, minimizing worst finite-prior
target covariance over noise correlation times 6/24 us. Prior/noise objective
is not fitted to test truths. Strong fixed and proposed use the SAME compensated
estimator. A selected-fixed naive IID/instantaneous arm is a secondary ablation.
Second hybrid arm: calibration_greedy adds weight 0.15 times mean posterior
variance of normalized Rs/Rr/kappa and two sensor-settling amplitudes. Weight
is frozen without training/holdout tuning. This tests whether explicitly
combining state sensing and physical/sensor calibration helps under mismatch;
it is not assumed new or superior. It has the same seven-conversion budget.

Compensation includes two-point Gauss aperture averaging of predicted currents,
exact averaged exponential temporal noise covariance, independent white ADC
variance 0.25 times spatial covariance, jitter linearized covariance and two
unknown sensor settling-amplitude nuisance priors (SD 0.03 A). Initial sample
is instantaneous/stable, later samples have 2 us aperture. Non-overlapping
aperture covariance formula must be tested against numerical integration.

Generator: independent DOP853, same constitutive model as predictor; bounded
uniform timestamp jitter +/-0.2 us; additive voltage-step settling signature
with common seed-drawn amplitudes SD0.03 A each axis. Nominal-scale stratum
sensor decay/correlation times 2/12 us; drift stratum 4/24 us. Model assumes
2/12 us. Sensor values are explicit engineering assumptions, NOT a measured
IPM/Nucleo/ADC transfer function. Positive physical generator parameters use
the prior track's log perturbations. Noise covariance is generated on actual
jittered sample times then all methods take subsets of that same full path.

Two primary screens: greedy and calibration_greedy each vs training-selected compensated fixed rule, normalized
energized loss (flux-phase error/0.1)^2+(speed error/2)^2, both strata.
100 independent seed clusters; 10000 paired cluster bootstrap resamples,
analysis seed 100314, two-sided CI97.5 for two screens; upper difference endpoint <0 for gain.
Per-stratum, phase/speed, coverage and naive comparisons are exploratory.
Failed trials must not be discarded; any failure prohibits superiority claim.
All timings use the same latest observation deadline and conversion budget.

Store raw JSON, selected timings, hashes, CSV and visually verified PNG/SVG.
No firmware/hardware commands, no synthetic absolute-angle information,
no uniqueness of passport-derived parameters, no novelty or controller-stability
claim from single-window timing gain. Causal EKF anchors and actual sensor
identification remain a separate next-stage requirement.
