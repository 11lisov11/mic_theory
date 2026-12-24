# MIC AI · Induction-drive research

**MIC bench target · 24 December 2026.** Two NUCLEO-G474RE controllers are planned, one per IPM05F (A and B). Uno Q handles scenario coordination, logging and diagnostics. Start with a single channel. Dual-inverter operation is a simulation study. Hardware receipt, compatibility and timing remain unverified. The NUCLEO-G431RB board was discarded. Its firmware is archived for reproducibility.

[Hardware status](https://github.com/11lisov11/mic_practice/blob/main/docs/MIC_HARDWARE_STATUS_RU.md) · [Porting and validation tasks](CODEX_TASKS_RU.md)

[Рукопись v5, PDF](https://github.com/11lisov11/mic_practice/blob/9c930fe7b2926ea4603d57231dbc0d11f9fb3b6f/docs/dissertation_2_9_3/MIC_dissertation_v5.pdf) · [Данные и сборка рукописи](https://github.com/11lisov11/mic_practice/blob/9c930fe7b2926ea4603d57231dbc0d11f9fb3b6f/docs/MIC_REVISION_V5_RU.md) · [Сравнение 600 точек](https://github.com/11lisov11/mic_practice/blob/9c930fe7b2926ea4603d57231dbc0d11f9fb3b6f/docs/dissertation_2_9_3/MIC_loss_summary_v4.csv)

[Проверка +3 рад/с и разбор статей](research/mic_speed/README_RU.md) · [Парные пуски при изменении сопротивления](research/mic_speed/tracking.csv) · [Правила проверки](research/mic_speed/PROTOCOL_RU.md)


[Проверка наблюдателя и потерь](research/mic_validation/) · [Текст статьи](research/mic_validation/ARTICLE_RU.md) · [Обзор работ и патентов](research/mic_validation/PRIOR_ART_RU.md)

[Токи и единицы](docs/CURRENT_BASIS_RU.md) · [Новые расчёты](research/current_basis/) · [Виртуальный стенд](research/current_basis/MIC_lab.html)

Simulation, estimation and supervisory control for induction motors. This repository contains the machine models, controller comparisons, experiment protocols and publication artifacts. The companion [MIC AI Drive Bench](https://github.com/11lisov11/mic_practice) tracks the planned hardware and preserves the earlier STM32G431 firmware.

## Research data and replication

The [experiment directory](experiments/) contains protocols, summaries and small tables. For full-resolution tables, extract [mic-experiment-tables.zip](https://github.com/11lisov11/mic_theory/releases/tag/experiment-tables-2026-12-10) at the repository root. The archive preserves relative paths and includes a SHA-256 manifest. The [AIR56 rotor dataset](https://github.com/11lisov11/mic_theory/releases/tag/air56-rotor-data-2026-12-10) contains simulation outputs, CAD and figures. The [TEBTRANS replication package](https://github.com/11lisov11/mic_theory/tree/codex/tebtrans-2026-results/paper/tebtrans_2026) includes the article and its parameter-identification experiments.

## Current results

| Research track | Evidence | Scope |
| --- | --- | --- |
| Coded PWM and rotor observability | [Methods and results](docs/info_optimal_coded_pwm_research.md), [trial tables](experiments/info_optimal_coded_pwm/) | The symmetric model gives no absolute mechanical-angle information. The added harmonic is hypothetical and periodic. On blind seeds, adaptive probes missed the 30% P95 error-reduction target against fixed probes at equal budget. |
| Confidence under motion | [Motion holdout](experiments/info_optimal_coded_pwm/confidence_transfer_holdout/summary.json), [predictive surprise](experiments/info_optimal_coded_pwm/predictive_surprise_holdout/summary.json) | A standstill confidence gate admitted large errors under motion. Predictive surprise showed no demonstrated advantage over matched random selection on the independent holdout. |
| Supervisory flux optimization | [Three-motor benchmark package](paper/ieee_2026/data/step28/20260412_postrestore_ai_3motors_release/), [verification report](paper/ieee_2026/data/step28/20260412_postrestore_ai_3motors_release/VERIFY_SUBMISSION_CANDIDATE.json) | Software benchmark for AIR56, AL31 and AO2. The verification report records the publication-package checks for that run. |
| Safe neural-horizon PWM | [Method and baseline audits](docs/safe_neural_horizon_pwm_research.md) | Host-side controller research, including baseline strength and algorithm-identity checks. |

The coded-PWM results are simulations with prescribed motion and synthetic observation channels. Hardware and safety validation are separate milestones. The [Uno Q deployment prototype](docs/air56_unoq_bringup.md) describes a separate STM32U585 experiment. Its results do not validate either G474RE channel.

## Reproduce a small experiment

Use Python 3.10 or newer. Run from the repository root.

```sh
python -m pip install -r requirements.txt
python -m pytest -q tests/test_info_optimal_coded_pwm.py tests/test_predictive_rotor_surprise.py
python tools/run_info_optimal_coded_pwm_study.py --suite smoke --seeds 1 --steps 80 --seed-offset 6000 --out outputs/coded-pwm-demo
```

The demo is a one-seed execution check. The [research report](docs/info_optimal_coded_pwm_research.md#reproduce) records the full seed ranges, commands, comparisons and limitations. Use [Step 28 tooling](tools/reproduce_ieee_step28.py) to regenerate a publication bundle. Some trained checkpoints require separate inputs listed in the [checkpoint registry](config/checkpoint_registry.json).

## Repository map

| Path | Contents |
| --- | --- |
| [`models/`](models/), [`config/`](config/) | Machine models, motor parameters, environments and study configurations |
| [`control/`](control/), [`mic_ai/`](mic_ai/) | Control, state estimation, training and evaluation |
| [`tools/`](tools/), [`tests/`](tests/) | Experiment runners, validation and regression tests |
| [`experiments/`](experiments/), [`paper/`](paper/) | Reproducible evidence and publication bundles |

Use [CITATION.cff](CITATION.cff) to cite the software. Cite the release or commit used for a result. Code is distributed under the [MIT License](LICENSE).
