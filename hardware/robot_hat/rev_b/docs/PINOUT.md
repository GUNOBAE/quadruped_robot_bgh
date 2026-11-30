# Pinout and cable contract

[Hardware overview](../README.md) · [Architecture](ARCHITECTURE.md)

**Numbering:** Raspberry Pi GPIO numbers below use BCM names. “Physical pin” refers to the 1–40 header contact number. MCU `GP` numbers are logical GPIO names, not QFN package-pad numbers. Cable pin numbers follow the KiCad symbol and PCB pin-1 mark; a view into the mating cable is mirrored relative to a view into the board connector.

The following assignments define Rev B. They must not be inferred from the channel order in the old calibration example.

## Raspberry Pi 40-pin header — J1

J1 is a **manually installed, underside-facing** SparkFun PRT-16764 female socket, with a 13.5 mm body and 9.8 mm solder tails. Its 2 × 20 contacts use 2.54 mm pitch. The intended Pi-to-HAT spacing is approximately 16 mm; verify mating engagement and spacer fit on the actual Pi before tightening the mounting screws. Trim protruding tails after soldering as needed. J1 belongs in the manual-parts list, not the SMT placement file. [Socket specification](https://www.sparkfun.com/extended-gpio-header-female-pth-0-1in-2x20-pin-13-5mm-9-80mm.html)

| Function | BCM GPIO | Physical pin | Direction relative to Pi |
| --- | --- | --- | --- |
| UART2 TX → MCU RX | 4 | 7 | Output |
| UART2 RX ← MCU TX | 5 | 29 | Input |
| OLED SPI0 MOSI | 10 | 19 | Output |
| OLED SPI0 SCLK | 11 | 23 | Output |
| Face OLED chip select | 8 | 24 | Output |
| Status OLED chip select | 7 | 26 | Output |
| Face OLED D/C | 22 | 15 | Output |
| Face OLED reset | 23 | 16 | Output |
| Status OLED D/C | 24 | 18 | Output |
| Status OLED reset | 25 | 22 | Output |
| IMU SPI5 MOSI | 14 | 8 | Output |
| IMU SPI5 MISO | 13 | 33 | Input |
| IMU SPI5 SCLK | 15 | 10 | Output |
| IMU SPI5 chip select | 12 | 32 | Output |
| IMU interrupt, active low | 6 | 31 | Input |
| IMU reset, active low | 16 | 36 | Output |
| IMU PS0 / wake | 17 | 11 | Output after boot |
| I²S BCLK | 18 | 12 | Output |
| I²S LRCLK | 19 | 35 | Output |
| I²S audio data | 21 | 40 | Output |
| Audio shutdown / mode | 26 | 37 | Output |
| ID EEPROM SDA | 0 | 27 | Bidirectional |
| ID EEPROM SCL | 1 | 28 | Output |

| Power or reserved contacts | Physical pins | Notes |
| --- | --- | --- |
| 5 V system rail | 2, 4 | Board supply to Pi through the reviewed power path |
| Pi 3.3 V | 1, 17 | Pi-side logic domain; not directly tied to local 3.3 V |
| Ground | 6, 9, 14, 20, 25, 30, 34, 39 | Connected system ground |
| Unassigned GPIO2, GPIO3, GPIO27, GPIO9, GPIO20 | 3, 5, 13, 21, 38 | Unconnected in this revision; not additional powered expansion ports |

### Device-tree configuration

The official Raspberry Pi [overlay documentation](https://github.com/raspberrypi/firmware/blob/master/boot/overlays/README) defines `uart2-pi5` on GPIO4/5 and the `spi5-1cs` assignment used above. The configuration below is a starting point, not an OS-validated installation script:

```ini
dtparam=spi=on
dtoverlay=spi5-1cs
dtoverlay=uart2-pi5
dtoverlay=max98357a,sdmode-pin=26
```

The explicit `sdmode-pin=26` is required: the MAX98357A overlay's default shutdown GPIO4 would conflict with UART2 TX. Confirm the overlays are available in the installed Pi 5 kernel/firmware and inspect the actual device nodes instead of assuming a fixed `/dev/tty...` name. Raspberry Pi OS and Ubuntu installations may differ.

The BNO085 requires SPI mode 3 and a clock no higher than its documented limit of 3 MHz. PS0 must be high during reset/boot selection before the pin is used for wake handling. Its host driver must implement the SHTP protocol and interrupt sequencing; enabling `spidev` alone is not an IMU driver. See the [Ceva documentation](https://www.ceva-ip.com/product/bno-9-axis-imu/).

The BNO085 host interface can time out and retry after an interrupt remains unserviced for approximately 10 ms. Ceva recommends typically servicing the interrupt within one tenth of the fastest sensor period. The host must service and drain the IMU independently of long vision or audio tasks; an independent SPI bus does not by itself guarantee response latency. The sensor's unused environmental-sensor pins have local pull-ups required by its boot behaviour. They do not introduce an additional host I²C connection. [BNO080/085 datasheet, §1.2.4](https://www.ceva-ip.com/wp-content/uploads/BNO080_085-Datasheet.pdf)

## MCU peripheral allocation

| RP2354A GPIO | Connection | Purpose |
| --- | --- | --- |
| GP0 | UART0 TX → Pi RX | Status and command responses |
| GP1 | UART0 RX ← Pi TX | Host commands |
| GP4 / GP5 | I²C0 SDA / SCL | Leg PCA9685, U11, address `0x40` |
| GP6 / GP7 | I²C1 SDA / SCL | Expression PCA9685, U12, address `0x41` |
| GP8 | Leg PCA9685 OE | High disables outputs |
| GP9 | Expression PCA9685 OE | High disables outputs |
| GP16 | SPI0 MISO | INA229 responses |
| GP17 | SPI0 chip select | INA229 selection |
| GP18 | SPI0 SCLK | INA229 clock |
| GP19 | SPI0 MOSI | INA229 commands |
| GP20 | INA229 alert | Active-low monitor alert |
| GP21 | Status LED | Firmware-defined status |
| GP24 | USB VBUS-present sense | Active-low, transistor-isolated detection |
| Dedicated USB pins | USB D+/D− | USB Full Speed service port |
| Dedicated SWD pins | J8 | Debug and programming |

The two PCA9685 addresses are distinct for clarity even though they are on separate buses. The reserved ID EEPROM on Pi GPIO0/1 uses address `0x50`; it does not share either MCU servo bus.

## Servo connectors — PWM only

All three connectors are JST GH, 1.25 mm pitch. These ports carry 3.3 V logic PWM through series-resistor footprints. The actual servos' input-high requirement must be compatible. **There is no 6 V supply and no GND contact on J2, J3, or J4.** Their ground reference comes from the established external power harness.

| Connector | Pin | Signal | PWM controller / channel |
| --- | --- | --- | --- |
| J2 — Front, 6P | 1 | Front-left coxa | U11 / 0 |
| J2 | 2 | Front-left femur | U11 / 1 |
| J2 | 3 | Front-left tibia | U11 / 2 |
| J2 | 4 | Front-right coxa | U11 / 3 |
| J2 | 5 | Front-right femur | U11 / 4 |
| J2 | 6 | Front-right tibia | U11 / 5 |
| J3 — Head, 4P | 1 | Left ear | U12 / 0 |
| J3 | 2 | Right ear | U12 / 1 |
| J3 | 3 | Head | U12 / 2 |
| J3 | 4 | Neck | U12 / 3 |
| J4 — Rear, 7P | 1 | Rear-left coxa | U11 / 6 |
| J4 | 2 | Rear-left femur | U11 / 7 |
| J4 | 3 | Rear-left tibia | U11 / 8 |
| J4 | 4 | Rear-right coxa | U11 / 9 |
| J4 | 5 | Rear-right femur | U11 / 10 |
| J4 | 6 | Rear-right tibia | U11 / 11 |
| J4 | 7 | Tail | U12 / 4 |

The external front converter powers ten servos; the rear converter powers seven. These connector groups describe cable routing, while the two PWM chips are grouped by function. Consequently, J4 includes signals from both PWM chips.

## Display connectors

J5 is the face display and J6 is the status display. Both use JST GH 7P top-entry connectors, BM07B-GHS-TBT(LF)(SN). The selected connector power is **switched 3.3 V**; this is not a 5 V output. Verify the exact OLED module's supply requirements, input voltage tolerance, and cable order before making its harness.

| Pin | J5 — Face OLED | J6 — Status OLED |
| --- | --- | --- |
| 1 | GND | GND |
| 2 | Switched 3.3 V | Switched 3.3 V |
| 3 | SPI SCLK | SPI SCLK |
| 4 | SPI MOSI | SPI MOSI |
| 5 | Face reset, active low | Status reset, active low |
| 6 | Face D/C | Status D/C |
| 7 | Face chip select, active low | Status chip select, active low |

SCLK and MOSI are shared; chip-select, D/C, and reset are separate. No MISO wire is provided.

## Power, sensing, audio, and service

| Connector | Family | Pin assignments |
| --- | --- | --- |
| J10 — Battery input | JST VH 2P, through-hole | 1: battery positive to this board's input branch; 2: GND |
| J11 — External shunt sensing | JST GH 3P | 1: battery-side Kelvin positive; 2: load-side Kelvin negative; 3: battery-voltage sense |
| J12 — Speaker | JST PH 2P, SMT | 1: SPK+; 2: SPK− |
| J8 — SWD | JST GH 3P | 1: SWCLK; 2: GND; 3: SWDIO |
| J7 — USB-C | USB 2.0 receptacle | D+/D− to MCU; CC1/CC2 device terminations; VBUS sensing only |

J11 is a measurement input. No motor or board supply current should pass through it. The ground reference is already provided by J10 and the common system ground.

Both speaker terminals are driven by the bridge amplifier. **SPK− is not ground.** Neither speaker terminal should be tied to GND. The amplifier hardware selects the left I²S channel; mix stereo audio to mono in host software if both channels should be heard. [MAX98357A documentation](https://www.analog.com/en/products/max98357a.html)

The SWD connector does not include a target-voltage pin. Confirm the board's 3.3 V logic voltage at its test point and configure the probe accordingly. Do not use the service USB connector as a power input or connect a debug probe that drives unpowered target pins.

## Harness parts and orientation

JST GH board connectors require matching GH housings and terminals; “JST” by itself does not identify a compatible connector. GH, PH, and VH are different families. The exact board-side part number is listed in the BOM. Select crimp contacts for the actual wire gauge and use the manufacturer's housing pin numbering. [JST GH specification](https://www.jst-mfg.com/product/pdf/eng/eGH.pdf)

The existing servo plugs may remain at the servo end of each harness, with only their PWM contact connected to these grouped board connectors. The power harness and common ground must remain intact when the signal harness is attached or removed.
