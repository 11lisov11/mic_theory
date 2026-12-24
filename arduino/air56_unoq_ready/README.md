# AIR56 UNO Q Deploy Package

> **Standalone Uno Q prototype.** This document covers the STM32U585 experiment. The [current MIC plan](https://github.com/11lisov11/mic_practice/blob/main/docs/MIC_HARDWARE_STATUS_RU.md) assigns one NUCLEO-G474RE to each IPM05F and uses Uno Q for coordination, diagnostics and logging. The prototype does not establish hardware readiness for channels A or B.

This package implements the earlier AIR56 split-control prototype for Uno Q.

Important: in this repository `UNO Q` means the split board architecture:

- `Qualcomm Dragonwing QRB2210` on Linux for the AI decision layer
- `STM32U585` for hard realtime FOC, safety, rate limiting, and fallback

This package is not a classic AVR Arduino Uno sketch.

## Current Readiness

Research/release readiness is complete for the 3-motor project. Hardware deployment is split into two states:

- Ready in repo: protocol, Linux bridge, safety gates, id_ref supervisor path, startup checks, mock firmware compile target, and bring-up documentation.
- Must be supplied per board: the real STM32U585 FOC/inverter hardware adapter that maps telemetry and `id_ref` commands to the actual current loop.

The firmware no longer contains fake production sensor readings inside `air56_unoq_example.ino`. Production builds include `air56_unoq_hw_port.h`, which declares the required `air56_foc_*` symbols. A separate mock adapter exists only for loopback and compile-smoke checks.

## Directory Layout

- `firmware/air56_unoq_example/`
  - `air56_unoq_example.ino`: STM32U585 protocol/safety loop
  - `air56_unoq_hw_port.h`: production FOC/inverter adapter contract
  - `air56_unoq_hw_port_template.cpp.example`: copy-and-fill template for the real STM32U585 project
  - `air56_unoq_hw_mock.h`: mock adapter for no-motor loopback only
  - `platformio.ini`: reproducible STM32U585 PlatformIO targets
- `linux/`
  - `run_air56_unoq_bridge.sh`: Linux launch wrapper
  - `run_air56_unoq_bridge.ps1`: Windows/bench launch wrapper
  - `air56_unoq_bridge.service`: env-based systemd unit
  - `air56_unoq_bridge.env.example`: `/etc/default` template
- `../../tools/air56_unoq_bridge.py`: QRB2210 Linux AI bridge
- `../../tools/air56_unoq_stage0_loopback.py`: protocol self-test for Stage 0
- `../../tools/air56_unoq_analyze_stage4_ab.py`: analyzes physical Stage 4 FOC vs MIC/AI A/B CSV logs
- `../../tools/air56_unoq_build_hardware_report.py`: builds the physical Stage 0-4 report from board logs
- `../../tools/air56_unoq_validate_hw_binding.py`: validates STM32U585 pinout/scaling/fault binding and production adapter source
- `../../tools/air56_unoq_hardware_acceptance.py`: physical Stage 0-4 acceptance validator
- `../../tools/air56_unoq_hardware_release_gate.py`: final release-ready aggregator for binding, hardware acceptance, deploy smoke, and coverage evidence
- `../../tools/air56_unoq_package_hardware_release.py`: packages final release evidence and SHA-256 hashes
- `../../tools/run_air56_unoq_deploy_smoke.py`: one-command repo-side deploy smoke runner
- `../../docs/air56_unoq_bringup.md`: staged hardware bring-up protocol
- `hardware_logs_template/`: fail-safe Stage 0-4 log templates for real bring-up evidence
- `hardware_binding.template.json`: fail-safe STM32U585 hardware binding manifest template
- `hardware_acceptance_report.template.json`: fill from real board logs before claiming hardware-ready

## STM32U585 Firmware Build

Mock/loopback compile-smoke target:

```bash
pio run -d arduino/air56_unoq_ready/firmware/air56_unoq_example -e air56_unoq_stm32u585_mock
```

If PlatformIO is not installed on the workstation, run the host static compile smoke:

```bash
python tools/check_air56_unoq_firmware_static.py --mode mock
python tools/check_air56_unoq_firmware_static.py --mode production-port
```

The `production-port` smoke does not prove the real inverter HAL. It proves the
firmware source links without `AIR56_UNOQ_USE_MOCK_HW` when a board-side
implementation of the `air56_foc_*` contract is supplied.

Validate the real board binding manifest and adapter source before Stage 1:

```bash
cp arduino/air56_unoq_ready/hardware_binding.template.json \
  .tmp_pytest/air56_unoq_hardware_binding.json

python tools/air56_unoq_validate_hw_binding.py \
  --manifest .tmp_pytest/air56_unoq_hardware_binding.json \
  --out-json .tmp_pytest/air56_unoq_hardware_binding_summary.json
```

The checked-in `hardware_binding.template.json` intentionally fails. A real pass requires board ID/revision, STM32U585 build target, UART pins, current/Vdc/speed/P_in scaling, fault lines, safe-disable evidence, and production adapter source that implements every `air56_foc_*` symbol without mock/stub code.

Run the full repo-side deploy smoke:

```bash
python tools/run_air56_unoq_deploy_smoke.py
```

Run the production-critical coverage gate:

```bash
python tools/check_air56_unoq_coverage_gate.py
```

Validate real hardware acceptance after Stage 0-4 runs:

```bash
python tools/air56_unoq_analyze_stage4_ab.py \
  --foc-no-load-csv <real_foc_no_load.csv> \
  --foc-load-step-csv <real_foc_load_step.csv> \
  --ai-no-load-csv <real_ai_no_load.csv> \
  --ai-load-step-csv <real_ai_load_step.csv> \
  --max-current-rms-a <air56_safe_current_limit> \
  --out-json .tmp_pytest/stage4_ab_summary.json

python tools/air56_unoq_build_hardware_report.py \
  --board-id unoq-air56-bench-001 \
  --operator bench \
  --stage0-json arduino/air56_unoq_ready/hardware_logs_template/stage0_loopback.json \
  --stage1-json arduino/air56_unoq_ready/hardware_logs_template/stage1_foc_only.json \
  --stage2-json arduino/air56_unoq_ready/hardware_logs_template/stage2_telemetry.json \
  --stage2-csv arduino/air56_unoq_ready/hardware_logs_template/stage2_telemetry.csv \
  --stage3-json arduino/air56_unoq_ready/hardware_logs_template/stage3_ai_tight.json \
  --stage4-json .tmp_pytest/stage4_ab_summary.json \
  --out-json arduino/air56_unoq_ready/hardware_acceptance_report.filled.json

python tools/air56_unoq_hardware_acceptance.py \
  --report arduino/air56_unoq_ready/hardware_acceptance_report.filled.json

python tools/run_air56_unoq_deploy_smoke.py \
  --out-json .tmp_pytest/air56_unoq_deploy_smoke.json

python tools/check_air56_unoq_coverage_gate.py \
  --coverage-json .tmp_pytest/coverage_air56_unoq_gate.json

python tools/air56_unoq_hardware_release_gate.py \
  --binding-manifest .tmp_pytest/air56_unoq_hardware_binding.json \
  --hardware-report arduino/air56_unoq_ready/hardware_acceptance_report.filled.json \
  --deploy-smoke-json .tmp_pytest/air56_unoq_deploy_smoke.json \
  --coverage-json .tmp_pytest/coverage_air56_unoq_gate.json \
  --out-json .tmp_pytest/air56_unoq_hardware_release_gate.json

python tools/air56_unoq_package_hardware_release.py \
  --package-tag air56_unoq_real_bringup_001 \
  --out-dir .tmp_pytest/air56_unoq_hardware_release_package \
  --binding-manifest .tmp_pytest/air56_unoq_hardware_binding.json \
  --hardware-report arduino/air56_unoq_ready/hardware_acceptance_report.filled.json \
  --deploy-smoke-json .tmp_pytest/air56_unoq_deploy_smoke.json \
  --coverage-json .tmp_pytest/coverage_air56_unoq_gate.json
```

The checked-in `hardware_logs_template/` files intentionally do not pass. Replace them with real board logs before using the generated report as completion evidence.

Current gate:

- total AIR56 deploy subset: `>=75%`
- protocol, Stage 0 loopback, firmware static compile, deploy smoke runner, Stage 4 A/B analyzer, hardware binding validator, hardware report builder, hardware acceptance validator, hardware release gate, hardware release packager: `>=95%`
- Linux bridge helper/runtime module floor: `>=75%`

Production port target:

```bash
pio run -d arduino/air56_unoq_ready/firmware/air56_unoq_example -e air56_unoq_stm32u585_port
```

The production target intentionally does not define `AIR56_UNOQ_USE_MOCK_HW`. It must be linked with board code implementing:

- `air56_foc_get_omega_meas_rad_s()`
- `air56_foc_get_omega_ref_rad_s()`
- `air56_foc_get_id_amp()`
- `air56_foc_get_iq_amp()`
- `air56_foc_get_vdc_volt()`
- `air56_foc_get_irms_amp()`
- `air56_foc_get_pin_watt()`
- `air56_foc_get_status_bits()`
- `air56_foc_set_id_ref_amp(float id_ref_amp)`

Use `air56_unoq_hw_port_template.cpp.example` as the starting point for that board code.

Do not connect a motor with `AIR56_UNOQ_USE_MOCK_HW` enabled.

## Linux Bridge

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Run manually:

```bash
MIC_THEORY_ROOT=/opt/mic_theory \
SERIAL_PORT=/dev/ttyHS0 \
BAUD=921600 \
CONFIG=/opt/mic_theory/config/env_research_air56_025kw.py \
MODE=hybrid \
CRC=1 \
DISABLE_ON_FAULT=1 \
./arduino/air56_unoq_ready/linux/run_air56_unoq_bridge.sh
```

Install systemd service:

```bash
sudo cp arduino/air56_unoq_ready/linux/air56_unoq_bridge.env.example /etc/default/air56_unoq_bridge
sudo editor /etc/default/air56_unoq_bridge
sudo cp arduino/air56_unoq_ready/linux/air56_unoq_bridge.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now air56_unoq_bridge
```

The bridge performs startup checks before entering control:

- config file exists
- primary checkpoint exists
- secondary hybrid checkpoint exists when enabled
- serial transport can open the configured port
- CRC and fault-disable launch mode are explicit in the env file

On shutdown or fatal runtime error it sends one best-effort fallback command: `enable_ai=0`, `id_ref=base`.

## Guardrails

- MCU telemetry/command period: `10 ms`
- command timeout fallback: `100 ms`
- speed telemetry scale: `rad/s * 128` in int16, chosen so AIR56 nominal speed fits without wraparound
- STM32U585 always owns FOC, current limits, faults, and fallback
- QRB2210/Linux only adjusts `id_ref`; it does not own the fast current loop
- frequent fallback/gate events mean the first suspects are sensor scaling, speed feedback, UART stability, or FOC current-loop tuning

## AIR56 Verified Research Gain

Strict verified release: `paper/ieee_2026/data/step28/20260412_postrestore_ai_3motors_release`.

AIR56 release metrics:

- `avg_power_saving_pct_mean = +1.024%`
- `avg_power_saving_pct_min = +0.901%`
- `avg_eta_gain_pct_mean = +0.123%`
- `avg_eta_gain_pct_min = +0.104%`
- `start_stop_power_saving_pct_mean = +1.835%`
- `start_stop_power_saving_pct_min = +1.528%`

These are simulation/release results. Physical AIR56 acceptance must be proven with the staged bring-up protocol before calling the board deployment complete.
