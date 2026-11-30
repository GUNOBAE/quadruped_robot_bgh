# Firmware status and host integration

[Hardware overview](../README.md) · [Pinout](PINOUT.md)

The repository includes a [compiled diagnostic firmware](../firmware/README.md) for RP2354A. It provides an initial MCU and peripheral bring-up path while keeping every servo output disabled. The motion-control contract below describes the next implementation stage.

## Available diagnostic firmware

| Area | Implemented in the supplied image |
| --- | --- |
| Build | Cortex-M33 / RP2354A cross-build using Pico SDK 2.2.0; recorded protocol and unit-conversion checks pass |
| PWM state | Both PCA9685 OE pins remain HIGH; both controllers are initialized asleep and full-off; motion-enable requests are rejected |
| Host link | 115200-baud framed UART with length, version, CRC and sequence validation |
| Fault handling | Nominal 250 ms session timeout and 500 ms hardware watchdog |
| INA229 | Device checks and triggered bus-voltage, shunt-voltage and die-temperature reads; raw counts, converted units, validity and timestamps |

See the [firmware README](../firmware/README.md) for the exact protocol, build instructions and UART probe, and [firmware/VALIDATION.json](../firmware/VALIDATION.json) for toolchain versions, checks and hashes. Compiled outputs are available as [ELF](../firmware/artifacts/robot_hat_bringup.elf), [BIN](../firmware/artifacts/robot_hat_bringup.bin) and [HEX](../firmware/artifacts/robot_hat_bringup.hex).

This diagnostic image has not run on the physical Rev B PCB. Motion control, joint calibration, calibrated current/power/energy/charge/SOC reporting and USB CDC are not implemented. Its application protocol uses UART only; the USB connector and ROM bootloader are separate hardware capabilities.

## Future motion-control contract

The following requirements extend the diagnostic implementation into a calibrated robot controller. They are not a list of completed features.

### Ownership

| Processor | Responsibility |
| --- | --- |
| Raspberry Pi | High-level control, ROS integration, motion planning, camera processing, direct IMU acquisition, OLED rendering, audio playback |
| RP2354A | Command validation, calibrated pulse conversion, PCA9685 updates, output-enable control, communication watchdog, INA229 acquisition, status and fault reporting |

The MCU reports commanded joint targets and PWM state. Standard three-wire hobby servos do not return measured joint positions through these PWM-only connectors. Telemetry must not label commanded values as measured positions.

### Required MCU behavior

1. Keep both PCA9685 outputs disabled during reset and initialization. Configure complete, valid PWM register values before enabling either device.
2. Use a separate driver instance for each I²C peripheral. A fault on the expression bus must not indefinitely block the leg-control task.
3. Validate packet length, protocol version, sequence number, checksum, command age, channel count, and numeric range before modifying outputs.
4. Apply per-joint limits, direction, neutral offset, and rate limits from an explicit configuration. Start without permitting motion if calibration is missing or incompatible.
5. Maintain one active command owner. UART and USB must not concurrently update servo targets. A service session must explicitly acquire ownership and leave the outputs in a defined state on disconnect.
6. Use a command watchdog and hardware watchdog. Define the fault response in terms of actual output-enable behavior and servo model behavior; an MCU reset alone does not clear the PCA9685 output registers.
7. Read INA229 with explicit calibration, unit conversion, and overflow handling. Report data validity and sample timestamps alongside electrical measurements.
8. Preserve a reproducible firmware identifier and configuration version in status responses. Avoid acknowledging a motion command until it has been accepted by the control task.

The initial PWM period and watchdog timeout must be selected from the actual servos and control-loop requirements. They are configuration decisions, not properties implied by using a PCA9685.

### Host protocol

The diagnostic frame format and current responses are defined in the [firmware protocol documentation](../firmware/README.md#protocol-v1). The future motion implementation must complete `SET_TARGETS`, `ENABLE_OUTPUTS`, calibrated `GET_POWER`, and fault-recovery behavior. UART and a future USB CDC transport may share that framed protocol, with versioned motion and ownership extensions implemented on both ends.

Transport bandwidth is not the same as end-to-end control latency. Measure host scheduling delay, frame reception time, MCU scheduling, I²C transactions, PWM update timing, and servo response under representative load.

### Raspberry Pi integration

The Pi uses the 40-pin header for normal communication. BNO08x requires its sensor-hub protocol, interrupt handling, and report configuration on the dedicated SPI bus. The OLEDs share a different SPI interface and have separate chip-select, data/command, and reset pins. The MAX98357A uses I²S, with shutdown control assigned away from the UART pins.

Port the existing working robot code after its exact servo mapping and calibration are available. Keep the legacy `test_code/callibration.py` as a historical reference rather than treating it as the new hardware driver.
