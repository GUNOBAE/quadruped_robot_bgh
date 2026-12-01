# Servo Distribution Rev C

**One intact servo plug per joint. Front and rear power distribution beside the existing converters.**

Rev C adds two passive distribution boards to the [Rev B controller](../rev_b/README.md): ten servo ports at the front and seven at the rear. Every port has a 2.54 mm male header carrying **GND, servo V+, and PWM**. Three purchased, fully assembled GH cables carry the existing controller signals to these boards. The operator no longer crimps or identifies individual joint wires.

**Status: engineering prototype CAD; fabrication and assembly review remain open.** Native KiCad designs and manufacturing review outputs are included. The four head servo models, actual factory-plug fit/polarity, installed power-supply performance, and loaded thermal/noise measurements remain open. See [Validation](validation/VALIDATION.md) for the checks actually completed.

The main controller is the **unchanged Rev B PCB**, based on commit `ab331a8a52abd1797f6f2230fcfacbaac0573a9f`. This is a system-level revision of the servo connections, not a claim that the main board was rerouted. Its IMU, INA229 battery monitor, speaker amplifier, OLED interfaces, camera/PCIe clearances, MCU, and firmware are preserved.

![Actual KiCad layouts of the front and rear distribution boards](docs/images/pcb-overview.svg)

*Front 64 × 42 mm; rear 50 × 42 mm. Both use four copper layers and the same GND / V+ / PWM pin direction. Red indicates plotted copper, not a selected soldermask colour or a fabricated board.*

## Inspect the design

| Item | Location |
| --- | --- |
| How one servo is connected | [Wiring diagram](docs/images/servo-wiring.svg) |
| Front distribution board, 10 ports | [KiCad project](front/kicad/servo_front_rev_c.kicad_pro) |
| Rear distribution board, 7 ports | [KiCad project](rear/kicad/servo_rear_rev_c.kicad_pro) |
| Connector and joint assignments | [Pinout and assembly](docs/PINOUT.md) |
| Why the ports are distributed | [Design decision](docs/DESIGN_DECISION.md) |
| Model and connector evidence | [Servo identification](docs/SERVO_IDENTIFICATION.md) |
| Voltage domains and current paths | [Power review](docs/POWER_REVIEW.md) |
| JLCPCB preparation and release checks | [Manufacturing](docs/MANUFACTURING.md) |
| Board size, mounting, and plug clearance | [Mechanical interface](docs/MECHANICAL.md) |
| Machine-readable verification | [Validation outputs](validation/) |

![One complete servo connection](docs/images/servo-wiring.svg)

## Connection overview

| Link | What the installer connects | What it carries |
| --- | --- | --- |
| Main J2 → front J2 | Purchased 6P GH female-contact to female-contact, straight 1:1 cable | Six front-leg PWM signals |
| Main J3 → front J3 | Purchased 4P GH female-contact to female-contact, straight 1:1 cable | Four head/ear PWM signals |
| Main J4 → rear J4 | Purchased 7P GH female-contact to female-contact, straight 1:1 cable | Six rear-leg PWM signals and tail PWM |
| Local converter → each distribution board | Appropriately rated supply and return wires | Servo drive power |
| Each servo → its named port | The complete original three-contact servo plug | Pin 1 GND, pin 2 V+, pin 3 PWM |

The GH links contain **3.3 V PWM signals only**. They do not deliver motor current and are not I²C, USB, CSI, or PCIe links. The common electrical reference remains in the existing battery/converter ground wiring. Every servo's original GND conductor is connected at its local three-pin port.

## Voltage policy

- **Legs:** the original photograph identifies SPT5435LV-180. Available supplier information lists 4.8–6.0 V; it is not a verified manufacturer worst-case specification. The existing nominal 6 V converters are candidates, subject to actual output and loaded-regulation checks.
- **Head and ears:** four installed models remain unidentified. Their V+ is a separate input, left unpowered until the installed models and common allowed operating voltage are confirmed.
- **Tail:** the assembly CAD contains one SG90 near the tail location. 4.8 V is the manufacturer's published nominal operating value; the actual installed variant still needs confirmation. Some official SG90 Digital guidance also permits 6 V, so this design does not declare a universal 4.8 V absolute maximum.

The two distribution boards **do not regulate voltage**. Their leg and auxiliary V+ domains are not connected by copper or a default jumper. Use a correctly rated external regulator for an auxiliary rail when its voltage differs from the nearby leg converter. Do not use the Pi's 3.3 V or 5.1 V rail as a servo supply.

## Assembly changes

Normal assembly is now three complete board-link cables plus seventeen named servo plugs. The power feeders still need proper termination and strain relief. If the original servo power contacts were previously removed from their housings, restore those intact contacts to the original housing before using the new port. A cut lead cannot be restored by a PCB change alone.

The servo headers and power terminals are through-hole parts for mechanical retention. Small signal connectors and capacitors are SMT. This is a mixed-assembly design; an SMT-only quote does not include those through-hole operations.

No new MCU or communication firmware is required for the passive distributors. The documented Rev B channel map is preserved. The existing diagnostic firmware still keeps PWM disabled; this revision does not turn it into calibrated motion-control firmware.

## Reproduce and verify

Use KiCad 9.0.2 or later, its standard symbol/footprint libraries, and a Python interpreter that can import `pcbnew`. [Reproduction commands](docs/REPRODUCING.md) rebuild both schematics and native boards, run the recorded checks, and regenerate review exports. No private service or generated image is needed to recreate the geometry.
