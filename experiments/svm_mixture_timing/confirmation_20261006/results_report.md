# Joint motor/sensor uncertainty plus acquisition timing

MIXTURE_TIMING_GAIN

7200 paired scenarios; 28800 decisions; 100 common seed clusters; zero failures.
Training-selected fixed mixture timing: {'nominal_scale': 'uniform_p15', 'drift': 'uniform_p15'}.
Primary loss 1.0155001 -> 0.9962342, reduction 1.897%; difference CI95 [-0.030880947672380945, -0.00785179676343133].

| Method | Normalized loss | Flux phase RMSE rad | Speed RMSE rad/s | Exact-component coverage95 | Interval width rad |
|---|---:|---:|---:|---:|---:|
| mixture_fixed | 1.0155001 | 0.050292 | 1.800864 | 0.9246 | 0.184031 |
| mixture_hybrid | 0.9962342 | 0.048819 | 1.797409 | 0.9237 | 0.178675 |
| single_fixed | 1.0155080 | 0.050409 | 1.799998 | 0.9227 | 0.182442 |
| single_greedy | 0.9938565 | 0.049046 | 1.793994 | 0.9154 | 0.175931 |

Secondary comparisons (not multiplicity-adjusted primary endpoints):
[
  {
    "candidate": "mixture_fixed",
    "baseline": "single_fixed",
    "candidate_loss": 1.0155000870719424,
    "baseline_loss": 1.015508032189072,
    "difference": -7.945117129793262e-06,
    "difference_interval": [
      -0.0013464002933096205,
      0.0014097502673246973
    ],
    "relative_reduction_percent": 0.0007823785610483469,
    "confidence": 0.95,
    "seed_clusters": 100,
    "improvement_screen_passed": false
  },
  {
    "candidate": "mixture_hybrid",
    "baseline": "single_greedy",
    "candidate_loss": 0.9962342205697794,
    "baseline_loss": 0.9938564683802972,
    "difference": 0.002377752189482201,
    "difference_interval": [
      -0.0013056943075860623,
      0.006161611922990286
    ],
    "relative_reduction_percent": -0.2392450283447145,
    "confidence": 0.95,
    "seed_clusters": 100,
    "improvement_screen_passed": false
  }
]

All physical waveforms and current/torque/copper/event cost ledgers match exactly between arms. Budget is seven two-axis sample events, fourteen scalar current values.
Mixture credible endpoints are actual one-dimensional Gaussian-mixture quantiles, not moment-normal intervals. Empirical coverage still needs checking under nonlinear/mismatched physics.
Absolute likelihood weighting includes full marginal covariance determinant and quadratic residual, not an unweighted average of estimators.
Motor/noise/settling component families are favorable declared hypotheses around the generator; this is not universal unknown-damage robustness or a unique passport identification.
Synthetic anchors, ideal switching and one 350 us window remain. No causal EKF/FOC, MCU deadlines or hardware sensor identification. No novelty claim.

## Provenance

{
  "source_input_match": true,
  "training_match": true,
  "raw_results_sha256": "7ef907fba9cde23a056bd04c1cfc0559047301fdfa9c8fce42458d2879b9247e"
}
