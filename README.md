# Quadruped Robot Dog

**English** · [한국어](README_KR.md)

A Raspberry Pi quadruped with 12 leg servos, a moving head, ears and tail, two displays, a camera, and audio. The electronics work consolidates control and sensing on a custom controller and replaces the hand-built servo breakout harness with named plug-in ports.

**Current focus: [Servo Distribution Rev C](hardware/robot_hat/rev_c/README.md) — ten front ports and seven rear ports for intact factory servo plugs, used with the existing Rev B controller.**

Rev C keeps the main controller PCB and channel map unchanged. Three fully assembled GH cables connect it to two new local power-distribution boards. Each servo plugs into a named **GND / V+ / PWM** header. Leg and auxiliary drive supplies are separate; the four head servo models and final power settings remain to be confirmed. Native KiCad files, wiring diagrams, and the precise prototype/release status are in the [Rev C project](hardware/robot_hat/rev_c/README.md).

**Rev B controller CAD status:** routing is complete, ERC reports zero violations, and PCB DRC reports zero errors and zero unconnected items. Nine retained warnings are documented in [Validation](hardware/robot_hat/rev_b/validation/VALIDATION.md). These results apply to Rev B; [Rev C validation](hardware/robot_hat/rev_c/validation/VALIDATION.md) is recorded separately. Neither CAD checks nor rendering establish physical fabrication or bench validation.

**Design files:** [KiCad project](hardware/robot_hat/rev_b/kicad/robot_hat_rev_b.kicad_pro) · [Schematic PDF](hardware/robot_hat/rev_b/manufacturing/schematic.pdf) · [Gerber ZIP](hardware/robot_hat/rev_b/manufacturing/robot_hat_rev_b_gerbers.zip) · [BOM / CPL](hardware/robot_hat/rev_b/manufacturing/) · [Validation](hardware/robot_hat/rev_b/validation/VALIDATION.md)

<p align="center">
  <img src="docs/images/v1-prototype.webp" width="720" alt="The original quadruped robot prototype">
  <br>
  <sub>The existing robot. Rev B is an electronics redesign, not a photograph of an assembled new PCB.</sub>
</p>

## Start here

| Read or inspect | Location |
| --- | --- |
| Factory-plug servo connection redesign | [Servo Distribution Rev C](hardware/robot_hat/rev_c/README.md) |
| Servo models, connector evidence, and voltage uncertainties | [Servo identification](hardware/robot_hat/rev_c/docs/SERVO_IDENTIFICATION.md) |
| Hardware project and revision status | [Robot Controller Rev B](hardware/robot_hat/rev_b/README.md) |
| Power and communication architecture | [Architecture](hardware/robot_hat/rev_b/docs/ARCHITECTURE.md) |
| Raspberry Pi and external connector assignments | [Pinout](hardware/robot_hat/rev_b/docs/PINOUT.md) |
| JLCPCB fabrication and assembly workflow | [Manufacturing](hardware/robot_hat/rev_b/docs/MANUFACTURING.md) |
| First-power and integration procedure | [Bring-up](hardware/robot_hat/rev_b/docs/BRINGUP.md) |
| Compiled diagnostic firmware and UART protocol | [Firmware](hardware/robot_hat/rev_b/firmware/README.md) |
| Original project notes | [September 2026 archive](docs/archive/README_2026-09-28.md) |

## What is being built

The main board consolidates control, sensing, low-voltage power conversion, and peripheral connections. Rev C distributes servo power locally beside external converters. The existing nominal 6 V units are candidates for the leg rails; auxiliary rails are selected against the actual head and tail models rather than automatically sharing 6 V.

| Function | Rev B design |
| --- | --- |
| Main computer | Raspberry Pi 5, connected through its 40-pin header |
| Actuator controller | RP2354A microcontroller with two PCA9685 PWM controllers |
| Actuation | 12 leg signals + 4 head/ear signals + 1 tail signal |
| Motion sensing | BNO085 IMU on a dedicated Raspberry Pi SPI interface |
| Battery monitoring | INA229 with an external high-side shunt before the power branches |
| Displays | Two external SPI OLED modules |
| Audio | MAX98357A I²S amplifier and an external speaker |
| Camera | Direct camera-to-Pi CSI connection; clearance is reserved on the add-on board |
| Service connection | USB-C to the microcontroller, USB 2.0 Full Speed |
| Fabrication target | Custom 75 × 56.5 mm HAT-style PCB, four layers, predominantly top-side SMT |

The 75 mm board width extends the 65 mm legacy HAT reference by 10 mm. Enclosure fit, camera/PCIe cable access, and cooler clearance still require a physical fit check.

The normal control path is **Pi UART → microcontroller → two independent I²C buses → PCA9685 PWM outputs**. The IMU, displays, and audio use separate Pi peripheral interfaces. USB-C is a service interface; the camera ribbon and PCIe ribbon keep their native Raspberry Pi functions.

## What has been demonstrated

The original robot was physically assembled and controlled with a separate hardcoded program. That working program has not yet been added to this repository. The historical [`test_code/callibration.py`](test_code/callibration.py) is a calibration example, not the Rev B firmware or a complete record of the robot's control software.

The new [diagnostic firmware](hardware/robot_hat/rev_b/firmware/README.md) has a successful RP2354A cross-build and [recorded protocol checks](hardware/robot_hat/rev_b/firmware/VALIDATION.json). It keeps PWM permanently disabled in this image while providing framed UART diagnostics, PCA9685 initialization, and INA229 bus-voltage/shunt-voltage/die-temperature telemetry. It has not run on the physical Rev B board. Motion control, calibrated battery current/energy/SOC, and USB CDC are not implemented.

The [hardware validation report](hardware/robot_hat/rev_b/validation/VALIDATION.md) records the completed CAD checks and remaining release work. Thermal performance, electrical noise, and operation on the robot will be evaluated on the manufactured prototype.

## Development sequence

1. Review the completed CAD checks and recorded exceptions for the routed revision.
2. Resolve component sourcing and verify the manufacturer’s assembly preview.
3. Assemble a small prototype batch and validate power, communication, and PWM behavior on the bench.
4. Port the existing control program to the documented connector and channel assignments.
5. Integrate the board with the robot, then continue locomotion, state estimation, and ROS 2 work.

The earlier plan to remove the head, ears, tail, speaker, and displays is retained in the archive as project history. The current electronics revision includes these functions.

## References and credits

Manufacturer documentation and design references are listed in [Sources](hardware/robot_hat/rev_b/docs/SOURCES.md). Historical photographs and wiring illustrations are retained in `docs/images/`. Third-party component libraries retain their respective licences; a project-wide hardware/software licence has not yet been selected.
