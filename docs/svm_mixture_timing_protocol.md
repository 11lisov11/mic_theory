# Frozen joint motor/sensor/ADC design follow-up

After 93200--93299 results, before new train 94200--94219 and test 95200--95299.
No old confirmation reuse. Generator, 36 cases, priors, SVM, ADC aperture,
blanking/jitter and seven two-axis sampling events remain as in the previous
ADC timing track. Four methods see the same actual currents/noise pool.

Combination: finite acquisition timing plus motor-degradation uncertainty plus
sensor-decay/noise uncertainty. Eight equal-prior Gaussian window components:
motor family nominal (Rs/Rr/kappa prior scale1, no Lm deviation) or broad
(scale2, Lm SD10% preserving leakage), sensor decay 2/4 us, noise correlation
12/24 us. Initial current is conditioned consistently in the nominal Lm
finite difference. Absolute normalized current likelihoods retain all noise,
nuisance/prior determinants and quadratic residual terms; never average
component posteriors without the corresponding evidence weights.

Mixture acquisition greedily minimizes worst target covariance trace plus
0.15 mean normalized physical/sensor nuisance variance. Weight is inherited
unchanged, not tuned after looking at confirmation. Strong fixed timing is
selected among the same eight rules with the SAME mixture estimator on the
new training cohort separately for each generator stratum. Primary: mixture
acquisition+mixture update vs training-selected fixed+mixture update, normalized
energized loss, common seed means, 10000 bootstrap resamples, seed101314,
CI95. One primary screen; upper endpoint <0 for confirmed gain.

Secondary controls: training-selected fixed+single nominal compensated update
and previous state-only greedy timing+single nominal update. They isolate
mixture/update/timing effects but are not the strong fair primary reference.
Report phase/speed errors, posterior coverage, component weights and unchanged
physical cost/conversion count. Any failed trial suppresses superiority claims.

Positive physical generation remains nonlinear/log-perturbed whereas inference
uses local Gaussian tangents, including a phenomenological saturation family.
Mixture means/covariance do not identify a literal physical damage mechanism.
No assertion that combining these established statistical tools is novel.
No causal EKF/FOC, real ADC transfer function or embedded deadline is validated.
