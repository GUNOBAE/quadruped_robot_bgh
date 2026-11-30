# Robot Controller Rev B

Custom HAT-style control and peripheral board for the Raspberry Pi 5 quadruped, with four copper layers and a 75 × 56.5 mm outline. The design brings the microcontroller, PWM generation, IMU, battery monitor, audio amplifier, low-voltage regulation, and cable connections onto one PCB.

**Revision status: routed CAD candidate, Rev B.0.** ERC reports zero violations; PCB DRC reports zero errors and zero unconnected items. Nine retained warnings are documented in [Validation](validation/VALIDATION.md), together with the remaining fabrication and assembly checks. Prototype fabrication and bench validation are pending.

[![Robot Controller Rev B placement overview from the actual KiCad board](docs/images/robot_hat_rev_b_placement.png)](docs/images/robot_hat_rev_b_placement.svg)

*Placement overview generated from the current KiCad outline, pads, and footprints. Open the image for the scalable SVG.*

## Open the design

Open [`kicad/robot_hat_rev_b.kicad_pro`](kicad/robot_hat_rev_b.kicad_pro) in KiCad 9 or later. The matching schematic and board are editable source files. Review the project-local libraries along with the design rather than replacing parts from a similarly named library entry.

**Exports:** [Schematic PDF](manufacturing/schematic.pdf) · [Gerber ZIP](manufacturing/robot_hat_rev_b_gerbers.zip) · [BOM / CPL and assembly files](manufacturing/) · [Validation](validation/VALIDATION.md)

| Document | Purpose |
| --- | --- |
| [Architecture](docs/ARCHITECTURE.md) | Functional boundaries, power paths, and communication ownership |
| [Mechanical interface](docs/MECHANICAL.md) | Official Pi 5 registration, camera cables, port clearances and manual assembly |
| [Pinout](docs/PINOUT.md) | Raspberry Pi, MCU, and cable assignments |
| [Manufacturing](docs/MANUFACTURING.md) | JLCPCB order settings, BOM/CPL rules, and assembly review |
| [Bring-up](docs/BRINGUP.md) | Bench validation before installation on the robot |
| [Diagnostic firmware](firmware/README.md) | Implemented UART diagnostics, build instructions, and compiled artifacts |
| [Firmware status and roadmap](docs/FIRMWARE.md) | Implemented bring-up scope and future motion-control contract |
| [Sources](docs/SOURCES.md) | Manufacturer references and provenance |
| [Reproducing the outputs](docs/REPRODUCING.md) | Replay the saved routing and regenerate/check fabrication files |
| [Validation](validation/VALIDATION.md) | Results and remaining release conditions for this exact revision |

## Design at a glance

| Item | Design target |
| --- | --- |
| Board | Custom 75 × 56.5 mm outline, four copper layers, 1.6 mm nominal thickness |
| Mechanical interface | Raspberry Pi 40-pin header and 58 × 49 mm mounting-hole pattern |
| Processor | RP2354A with in-package flash |
| PWM | Two PCA9685 devices; 17 populated signal outputs |
| IMU | BNO085, directly connected to a dedicated Pi SPI interface |
| Battery monitor | INA229 over MCU SPI, with external Kelvin shunt wiring |
| Displays | Two SPI OLED connectors |
| Audio | MAX98357A and a two-wire speaker connector |
| Main supply | External 3S battery input, onboard 5.1 V conversion and local 3.3 V regulation |
| Service port | USB-C, USB 2.0 Full Speed device interface |
| Prototype order target | Five fabricated boards, two assembled boards |

The 75 mm width is 10 mm wider than the 65 mm legacy HAT reference. The Pi header and mounting pattern are retained, but this is not the standard-width outline. Camera and PCIe cable openings remain a physical-fit verification item. Check the actual enclosure, connector housings, cable bends, Pi cooler, and standoffs together before fabrication.

## What stays outside this PCB

The existing two 6 V buck converters and all servo supply wiring stay external. The front converter supplies six leg servos and four head/ear servos. The rear converter supplies six leg servos and the tail servo. Both supplies share the established system ground.

The board's three servo connectors carry **PWM only**: 6 signals at the front, 4 at the head, and 7 at the rear. They do not carry servo power or additional ground conductors. The external shared ground path remains an electrical requirement.

OLED modules, speaker, camera, battery, high-current shunt, and cable harnesses are external parts. A camera ribbon connects directly to the Pi. The Pi's PCIe ribbon interface remains available for a future compatible accessory and is not a generic communication cable for this board.

## Revision scope

Rev B establishes the electrical integration and connector contract. The supplied [diagnostic firmware](firmware/README.md) has a successful RP2354A cross-build and documented protocol checks in [firmware/VALIDATION.json](firmware/VALIDATION.json). It implements framed 115200-baud UART, independent PCA9685 initialization, watchdogs, and INA229 raw/converted voltage and die-temperature telemetry. Both PWM output-enable pins remain HIGH throughout this image.

Physical execution on the new PCB is pending. Motion enable, joint calibration, calibrated current/energy/SOC reporting, and USB CDC remain future work. The existing robot control program will be ported separately using the new assignments; see the [firmware roadmap](docs/FIRMWARE.md).

This is a custom Pi add-on board. HAT+ electrical compliance, standby behavior, EEPROM contents, and associated software must be demonstrated before a compliance claim or HAT+ marking is applied.
