# Sources and design provenance

[Hardware overview](../README.md)

References were checked on 2026-11-30. Manufacturer specifications take precedence over conceptual diagrams. Component stocking, service limits, and pricing can change after this date.

## Raspberry Pi

| Source | Used for |
| --- | --- |
| [HAT+ specification](https://datasheets.raspberrypi.com/hat/hat-plus-specification.pdf) | Power states, GPIO interface, EEPROM requirements, supply behavior, and mechanical clearance guidance |
| [Legacy HAT design repository](https://github.com/raspberrypi/hats) | Original header and mounting-hole mechanical reference; not a Pi 5 camera-cutout template |
| [Pi 5 product portal and official STEP model](https://pip.raspberrypi.com/categories/892-raspberry-pi-5) | Exact header registration and local USB/RJ45 height calculations in the mechanical review |
| [Pi 5 mechanical drawing](https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-mechanical-drawing.pdf) | Reference positions and clearance context; the drawing requires physical-board verification |
| [M.2 HAT+ product brief](https://datasheets.raspberrypi.com/m2-hat-plus/raspberry-pi-m2-hat-plus-product-brief.pdf) | Example camera and PCIe openings; approximate reference dimensions |
| [RP2350 family documentation](https://www.raspberrypi.com/documentation/microcontrollers/silicon.html#rp2350) | MCU electrical, USB, boot, and power requirements |
| [RP2350A Minimal R4-S1 reference design](https://pip-assets.raspberrypi.com/categories/1214-rp2350/documents/RP-010328-CA-1-RP2350A%20Minimal%20KiCAD.zip) | Preserved local regulator/clock geometry and six footprints; MIT notice retained |
| [RP2354 announcement](https://www.raspberrypi.com/news/rp2350-a4-rp2354-and-a-new-hacking-challenge/) | In-package flash variant identification |
| [Official overlay README](https://github.com/raspberrypi/firmware/blob/master/boot/overlays/README) | Pi 5 UART/SPI overlays and MAX98357A shutdown-pin parameter |

## Components

| Source | Used for |
| --- | --- |
| [NXP PCA9685 datasheet](https://www.nxp.com/docs/en/data-sheet/PCA9685.pdf) | I²C interface, addresses, PWM operation, and OE behavior |
| [Ceva BNO08x product and documentation](https://www.ceva-ip.com/product/bno-9-axis-imu/) | IMU interfaces, reports, and sensor-hub documentation |
| [Ceva BNO080/085 datasheet](https://www.ceva-ip.com/wp-content/uploads/BNO080_085-Datasheet.pdf) | SPI boot selection, local environmental-bus pull-ups, and host-interrupt latency |
| [TI INA229](https://www.ti.com/product/INA229) | SPI battery monitoring, calibration, Kelvin sensing, charge and energy accumulation |
| [TI TPS56838](https://www.ti.com/product/TPS56838) | 5 V switching-regulator design reference |
| [TI LM74700-Q1](https://www.ti.com/product/LM74700-Q1) | Reverse-current blocking design reference |
| [Analog Devices MAX98357A](https://www.analog.com/en/products/max98357a.html) | I²S input, audio supply, and bridge speaker output |
| [JST GH specification](https://www.jst-mfg.com/product/pdf/eng/eGH.pdf) | Keyed cable connector family, mechanical dimensions, and contact ratings |
| [SparkFun PRT-16764](https://www.sparkfun.com/extended-gpio-header-female-pth-0-1in-2x20-pin-13-5mm-9-80mm.html) | J1 manual socket, 13.5 mm body, 9.8 mm solder tails, 2.54 mm pitch, and linked manufacturer drawing |

The master BOM and schematic identify the selected part numbers and package variants. A product-family link is not permission to substitute another package or pinout.

## Manufacturing

| Source | Used for |
| --- | --- |
| [JLCPCB rigid PCB capabilities](https://jlcpcb.com/capabilities/pcb-capabilities) | Fabrication geometry, drills, copper, and mask limits |
| [JLCPCB assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) | Assembly process, size, package, and service constraints |
| [JLCPCB stackups](https://jlcpcb.com/impedance) | Four-layer dielectric and copper reference values |
| [BOM format](https://jlcpcb.com/help/article/bill-of-materials-for-pcb-assembly) | Part-list content and supported formats |
| [CPL format](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly) | Placement columns, metric units, and rotation convention |
| [KiCad BOM/CPL guide](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad) | Export and assembly-library matching workflow |
| [Rails and fiducials](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) | Standard-assembly handling features |
| [Assembly terms](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service) | Quantity split, panel handling, and process conditions |

## Existing project material

The original robot photographs, calibration reference, and wiring illustrations predate this PCB. They describe the prototype's physical arrangement and are not manufacturing drawings for Rev B. The previous project overview is retained in the repository's `docs/archive/` directory.

The original hardcoded control program is a separate artifact that has not yet been incorporated. No claim about the limits of the real robot's control performance is inferred from the small calibration example currently in the repository.
