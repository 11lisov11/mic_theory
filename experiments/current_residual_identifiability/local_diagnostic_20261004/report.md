# Local load/Rs identifiability diagnostic

local model-linearized information only; no control or novelty advantage demonstrated

Initial states here are synthetic estimates, not measured motor operation. The independent current samples are assumed to share a known covariance, with no temporal correlation.
Five initial-state directions are nuisance variables; load and Rs are target directions. Column scales are declared physical perturbations. Rank two alone is not statistical detectability.
The zero-current/zero-flux unexcited condition gives zero local information for both targets. No estimator or AI can infer those perturbations from this model's identical zero-current trajectory.

| Estimated speed rad/s | Horizon ms | Probe | Probe RMS V | Weakest scaled singular value | Residual cosine |
|---:|---:|---|---:|---:|---:|
| 0 | 1.6 | none | 0.0 | 0.150175 | 0.81050 |
| 0 | 1.6 | constant | 3.0 | 0.173199 | 0.79747 |
| 0 | 1.6 | rotating_1250_hz | 3.0 | 0.165605 | 0.75427 |
| 0 | 1.6 | four_axis | 3.0 | 0.156069 | 0.79466 |
| 0 | 6.4 | none | 0.0 | 1.19334 | 0.00019 |
| 0 | 6.4 | constant | 3.0 | 1.16721 | -0.13124 |
| 0 | 6.4 | rotating_1250_hz | 3.0 | 1.19062 | 0.00915 |
| 0 | 6.4 | four_axis | 3.0 | 1.1911 | 0.00078 |
| 0 | 25.6 | none | 0.0 | 5.43665 | 0.01861 |
| 0 | 25.6 | constant | 3.0 | 5.1379 | -0.02861 |
| 0 | 25.6 | rotating_1250_hz | 3.0 | 5.42736 | 0.01632 |
| 0 | 25.6 | four_axis | 3.0 | 5.43218 | 0.01749 |
| 3 | 1.6 | none | 0.0 | 0.145321 | 0.82201 |
| 3 | 1.6 | constant | 3.0 | 0.165453 | 0.81661 |
| 3 | 1.6 | rotating_1250_hz | 3.0 | 0.160582 | 0.76884 |
| 3 | 1.6 | four_axis | 3.0 | 0.150921 | 0.80751 |
| 3 | 6.4 | none | 0.0 | 1.24092 | 0.04353 |
| 3 | 6.4 | constant | 3.0 | 1.22866 | -0.07121 |
| 3 | 6.4 | rotating_1250_hz | 3.0 | 1.23838 | 0.05170 |
| 3 | 6.4 | four_axis | 3.0 | 1.23891 | 0.04421 |
| 3 | 25.6 | none | 0.0 | 5.41527 | -0.05557 |
| 3 | 25.6 | constant | 3.0 | 5.10665 | -0.10724 |
| 3 | 25.6 | rotating_1250_hz | 3.0 | 5.40813 | -0.05747 |
| 3 | 25.6 | four_axis | 3.0 | 5.41141 | -0.05663 |
| 150 | 1.6 | none | 0.0 | 0.0413363 | -0.42838 |
| 150 | 1.6 | constant | 3.0 | 0.032778 | -0.54117 |
| 150 | 1.6 | rotating_1250_hz | 3.0 | 0.0441548 | -0.31901 |
| 150 | 1.6 | four_axis | 3.0 | 0.0418938 | -0.40880 |
| 150 | 6.4 | none | 0.0 | 0.747603 | -0.09158 |
| 150 | 6.4 | constant | 3.0 | 0.69781 | -0.27426 |
| 150 | 6.4 | rotating_1250_hz | 3.0 | 0.744212 | -0.11827 |
| 150 | 6.4 | four_axis | 3.0 | 0.747225 | -0.09442 |
| 150 | 25.6 | none | 0.0 | 14.5695 | 0.87198 |
| 150 | 25.6 | constant | 3.0 | 14.6083 | 0.86286 |
| 150 | 25.6 | rotating_1250_hz | 3.0 | 14.5853 | 0.87162 |
| 150 | 25.6 | four_axis | 3.0 | 14.5708 | 0.87194 |

This is a diagnostic foundation for excitation-aware residual classification, not its validation. The short horizon need not be long enough to detect the weakest direction against measurement noise.
Probes have equal vector RMS, not equal copper losses, final flux, mean voltage, torque disturbance or switching burden. The constant probe changes mean voltage; periodic probes have zero mean. Do not advertise a control improvement from this table.
Unknown Rr/Lm, correlated ADC errors, closed-loop endogenous voltage plans and finite parameter changes need separate validation. No held-out controller seeds were used to design this diagnostic.
