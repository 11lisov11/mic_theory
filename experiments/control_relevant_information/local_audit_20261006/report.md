# Control-relevant conditional information: deterministic screen

36 synthetic-anchor local cases; NOT independent control trials or a new-law result.

| Speed rad/s | Horizon ms | Plan | Weakest information eigenvalue (unknown biases) | Residual command variance V2 | Predicted peak A | Probe V2s |
|---:|---:|---|---:|---:|---:|---:|
| 0 | 2 | ordinary | 6.7638e-16 | 15.366 | 0.9256 | 0.000 |
| 0 | 2 | axis | 7.0556e-09 | 14.027 | 1.1458 | 0.512 |
| 0 | 2 | paired_axes | 8.8396e-07 | 9.3145 | 1.1458 | 0.512 |
| 0 | 2 | cyclic_axes | 1.8727e-06 | 10.292 | 1.2073 | 0.512 |
| 0 | 10 | ordinary | 9.5974e-12 | 15.366 | 0.9257 | 0.000 |
| 0 | 10 | axis | 4.8977e-07 | 9.6869 | 1.1458 | 2.560 |
| 0 | 10 | paired_axes | 4.9035e-05 | 8.7715 | 1.1458 | 2.560 |
| 0 | 10 | cyclic_axes | 9.424e-05 | 8.8484 | 1.2073 | 2.560 |
| 0 | 40 | ordinary | 1.3058e-07 | 14.433 | 0.9257 | 0.000 |
| 0 | 40 | axis | 0.0002312 | 8.095 | 1.1458 | 10.240 |
| 0 | 40 | paired_axes | 0.0043003 | 7.7594 | 1.1823 | 10.240 |
| 0 | 40 | cyclic_axes | 0.0056538 | 7.7272 | 1.2073 | 10.240 |
| 3 | 2 | ordinary | 8.6595e-16 | 15.366 | 0.9258 | 0.000 |
| 3 | 2 | axis | 4.7206e-09 | 13.392 | 1.1458 | 0.512 |
| 3 | 2 | paired_axes | 8.7242e-07 | 9.3144 | 1.1458 | 0.512 |
| 3 | 2 | cyclic_axes | 2.0657e-06 | 10.514 | 1.2074 | 0.512 |
| 3 | 10 | ordinary | 2.9654e-11 | 15.365 | 0.9261 | 0.000 |
| 3 | 10 | axis | 8.7822e-07 | 9.6898 | 1.1458 | 2.560 |
| 3 | 10 | paired_axes | 3.8013e-05 | 8.7692 | 1.1458 | 2.560 |
| 3 | 10 | cyclic_axes | 0.0001033 | 8.8261 | 1.2074 | 2.560 |
| 3 | 40 | ordinary | 4.7763e-07 | 13.671 | 0.9261 | 0.000 |
| 3 | 40 | axis | 0.00021961 | 7.3977 | 1.1458 | 10.240 |
| 3 | 40 | paired_axes | 0.0037708 | 7.0532 | 1.1826 | 10.240 |
| 3 | 40 | cyclic_axes | 0.004968 | 7.0073 | 1.2074 | 10.240 |
| 150 | 2 | ordinary | 4.7169e-10 | 15.364 | 0.9436 | 0.000 |
| 150 | 2 | axis | 1.0999e-06 | 12.807 | 1.1530 | 0.512 |
| 150 | 2 | paired_axes | 3.8964e-06 | 9.3044 | 1.1530 | 0.512 |
| 150 | 2 | cyclic_axes | 3.364e-05 | 9.2153 | 1.2207 | 0.512 |
| 150 | 10 | ordinary | 6.3999e-08 | 15.219 | 0.9436 | 0.000 |
| 150 | 10 | axis | 7.071e-06 | 9.571 | 1.1530 | 2.560 |
| 150 | 10 | paired_axes | 0.00015769 | 8.6481 | 1.1956 | 2.560 |
| 150 | 10 | cyclic_axes | 0.00028352 | 8.6149 | 1.2207 | 2.560 |
| 150 | 40 | ordinary | 0.0072824 | 5.8135 | 0.9594 | 0.000 |
| 150 | 40 | axis | 0.0074399 | 0.75504 | 1.1530 | 10.240 |
| 150 | 40 | paired_axes | 0.011889 | 0.48425 | 1.2158 | 10.240 |
| 150 | 40 | cyclic_axes | 0.012867 | 0.47181 | 1.2207 | 10.240 |

All probes have zero mean; equal nonzero probe-energy budgets within a horizon.
Added averaged voltage is not a legal gate-level PWM/switching proof or a torque-equivalent action.
Unknown current offsets/constant voltage errors and all six initial states are nuisance directions.
Information is projected without nuisance priors; unit log-parameter prior is used only afterwards.
Controller variance is a local voltage-command proxy, not speed RMSE or credible-coverage proof.
No true angle, speed or plant state enters this diagnostic; anchors are synthetic assumed estimates.
