# Architecture

[Hardware overview](../README.md) · [Pinout](PINOUT.md) · [Validation](../validation/VALIDATION.md)

Rev B separates Linux-facing sensors and peripherals from time-sensitive actuator housekeeping. The Raspberry Pi remains the main computer. The microcontroller is assigned PWM control and electrical-health reporting. The current [diagnostic firmware](../firmware/README.md) provides UART bring-up and monitor telemetry with every PWM output disabled. Servo supply current remains in the external power harness.

## Control and data paths

```mermaid
flowchart TD
  Pi["Raspberry Pi 5"] -->|"UART through 40-pin header"| MCU["RP2354A"]
  Pi <-->|"Dedicated SPI + interrupt"| IMU["BNO085 IMU"]
  Pi -->|"SPI with separate chip selects"| OLED["Two OLED modules"]
  Pi -->|"I²S"| AMP["MAX98357A"]
  MCU -->|"I²C0"| LEGS["PCA9685: 12 leg channels"]
  MCU -->|"I²C1"| FACE["PCA9685: head, ears, tail"]
  MCU <-->|"SPI"| INA["INA229 battery monitor"]
  USB["Service PC"] <-->|"USB bootloader / future CDC service"| MCU
  AMP --> SPK["Speaker"]
```

The two PCA9685 devices have separate I²C buses, so display or IMU traffic cannot occupy those buses. PCA9685 generates PWM autonomously after its registers are written. An I²C update changes the target pulse; it is not the timing source for each output edge. The chip has no SPI mode. See the [NXP datasheet](https://www.nxp.com/docs/en/data-sheet/PCA9685.pdf).

| Connection | Normal role | What it does not provide |
| --- | --- | --- |
| Pi 40-pin header | UART control, SPI sensors/displays, I²S audio, power, and ground | A single universal protocol called “HAT” |
| Board USB-C | USB Full Speed hardware for ROM-bootloader access and future USB CDC service | The current diagnostic application uses UART only; USB 3.x and USB-powered board operation are not provided |
| Camera FFC | Camera-to-Pi CSI connection | MCU or PWM traffic |
| Pi PCIe FFC | Reserved access for a compatible PCIe accessory | UART/SPI expansion through the existing PCIe connector |

No additional generic FFC connector is required for the stacked board. A Type-C connector describes the connector form, while the RP2354A controller determines the supported USB data rate. Its interface is USB Full Speed, 12 Mbit/s; see the [RP2350 family documentation](https://www.raspberrypi.com/documentation/microcontrollers/silicon.html#rp2350).

## Power paths

```mermaid
flowchart TD
  BAT["3S battery"] --> SH["External high-side shunt"]
  SH --> SPLIT["External power distribution"]
  SPLIT --> FB["Front 6 V buck"]
  SPLIT --> RB["Rear 6 V buck"]
  SPLIT --> HAT["Board input protection + 5.1 V buck"]
  FB --> FS["6 leg + 4 head/ear servos"]
  RB --> RS["6 leg + 1 tail servo"]
  HAT --> SYS["Reverse-blocked 5 V system rail"]
  SYS --> PI["Raspberry Pi 5"]
  SYS --> LOGIC["Local logic and audio supplies"]
  SH -. "Kelvin voltage sensing only" .-> INA["INA229 on board"]
```

“12 V input” denotes the existing battery system, not an exact regulated voltage. A conventional 3S lithium-polymer pack is nominally 11.1 V and reaches 12.6 V when fully charged; operating voltage continues below the nominal value during discharge. The design and tests must cover the actual permitted pack range.

The high-side shunt sits before the three branches if the monitor is to measure total battery draw. A shunt in the board's own input branch would omit servo power. The thin sense leads are Kelvin connections, not a route for load current. Shunt resistance, current rating, pulse energy, temperature coefficient, and wiring protection belong to the external harness specification.

Local 3.3 V powers the always-available MCU, PWM controllers, and battery monitor. It is not shorted to the Pi's 3.3 V rail. The IMU uses the Pi-side power domain; Pi-facing outputs must not drive an unpowered Pi. The UART boundary therefore requires the implemented partial-power protection. The OLED supply follows the Pi-powered state. The USB-C service port is self-powered: battery power or a supported Pi 5 V power path is required; USB VBUS is used for attachment detection rather than powering the controller.

The 5.1 V regulator's IC current rating is not the board's demonstrated continuous output rating. Inductor saturation, capacitor DC-bias derating, copper loss, connector contact ratings, airflow, and switching-loop layout determine the usable system current. [Validation](../validation/VALIDATION.md) must record load and temperature results before the supply rating is advertised.

## Noise and physical placement

The four-layer construction provides reference planes and routing space. It does not remove disturbances coupled through shared battery impedance, shared ground wiring, magnetic fields, or mechanical vibration.

The PCB layout should keep the switching loop and power inductor compact and away from the IMU and shunt inputs. High-current paths need wide copper and a deliberate return path. SPI, UART, and PWM routing should remain referenced to an uninterrupted ground plane. Shunt input routing should be short, balanced, and away from the switching node. Speaker output wires should stay together and clear of the sensor region. These are layout objectives; verification requires the manufactured board and actual robot harness.

Common servo and Pi ground permits PWM-only connectors, but finite cable impedance can still shift the signal reference during current transients. Check PWM at the servo end with the real harness during simultaneous loaded motion. Series resistor footprints and accessible test points permit adjustment without changing the connector contract.

The IMU does not have to lie at the mathematical centre of the PCB. On a rigid body, aligned gyroscopes measure the same angular velocity at different locations. Accelerometer measurements include additional rotational acceleration away from the chosen body origin:

$$
a_P = a_O + \alpha \times r + \omega \times (\omega \times r).
$$

The practical choice is a rigid mounting location close to the robot's body reference point, with the measured position and orientation recorded in software. Motor magnets and high-current wires can disturb magnetometer-based heading. A magnetometer-free orientation mode avoids that input but does not provide drift-free absolute yaw. BNO08x operating modes and protocol details are defined by [Ceva](https://www.ceva-ip.com/product/bno-9-axis-imu/).

## Mechanical interface

The 75 × 56.5 mm board is a custom HAT-style outline, 10 mm wider than the 65 mm [legacy HAT reference](https://github.com/raspberrypi/hats). It retains the Pi header relationship and 58 × 49 mm mounting-hole pattern. Camera/PCIe openings, cable bends, and latch access must be checked against the actual Pi 5 and intended cables.

Raspberry Pi's [HAT+ specification](https://datasheets.raspberrypi.com/hat/hat-plus-specification.pdf) recommends at least 15 mm board-to-board spacing for the Active Cooler, with 16 mm preferred. Bottom-side components may require more space. The official [M.2 HAT+ drawing](https://datasheets.raspberrypi.com/m2-hat-plus/raspberry-pi-m2-hat-plus-product-brief.pdf) is a useful clearance reference, but its dimensions are explicitly approximate rather than production CAD.

The 75 mm outline also overlaps the rear of the Pi USB and RJ45 shells. The [mechanical review](MECHANICAL.md) uses the official STEP solids to confirm XY registration and local heights, recommends a 17 mm actual board gap, and specifies battery-header tail trimming. Use the narrow Revision Two camera ribbon for the intended opening. The enclosure must still accommodate plug removal, bends and latch access.
