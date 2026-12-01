# Decision: distribute the seventeen servo ports

Date: 2026-12-01. Scope: Rev B J2/J3/J4 and the servo-side wiring.

## Problem

Rev B exposes six, four, and seven PWM signals through grouped GH connectors. Servo power is already wired separately. That arrangement requires a custom breakout harness and makes individual joint identification part of assembly. The new interface must accept each servo's complete original three-contact plug and make the PCB, rather than a hand-built cable, assign the joint.

## Options

| Criterion | Seventeen ports on the main HAT | Ten front ports and seven rear ports |
| --- | --- | --- |
| Servo termination | Original three-contact plugs | Original three-contact plugs |
| User crimping | None for intact servo leads | None for intact servo leads **if all three signal links are purchased assemblies** |
| Routing inside the body | All servo leads converge on the Pi location | Servo leads end near their local converter |
| Extra boards and mounting | No separate distributors; substantial main-board redesign | Two additional small boards and mounts |
| Main-board space | Adds 51 contacts, real plug bodies, power entries, and high-current copper | Existing main-board layout retained |
| Simultaneous motor current | Enters the main HAT, close to the Pi/IMU circuits | Runs through local distribution copper and converter returns |
| Converter isolation | Two positive output domains must remain separate on the HAT | Front and rear outputs naturally remain separate |
| Serviceability | Pi-area cable crowding; access to all joints at one location | Front/rear groups can be serviced locally |
| Change to verified Rev B layout | Major relocation and rerouting | No controller PCB change |

**Selected: front and rear distribution.** This directly solves the manual-harness problem without relocating high motor currents to the controller. It adds two boards and associated mounting space; those costs are explicit.

## What fits, and what has not been proven

The existing main board is 75 × 56.5 mm. Its lower connector region ends at the camera opening beginning at x = 47.5 mm. The current J2/J3/J4 footprint bounding boxes occupy x = 7.00–45.62 mm and approximately y = 49.07–55.53 mm.

A reference JR housing drawing has 2.54 mm contact pitch, maximum width 8.15 mm, and maximum thickness 3.00 mm. Using 5.08 mm between adjacent three-pin ports leaves a realistic housing gap. One seventeen-port bank would occupy approximately `16 × 5.08 + 3.00 = 84.28 mm` along its narrow-housing direction. Multiple banks could fit geometrically, so this is **not proof that seventeen ports are impossible**. It explains why they cannot be substituted into the present connector strip.

Ordinary 2.54 mm keyed IDC connectors also consume too much space for a direct replacement: the standard 20-contact and 14-contact footprints have approximately 34.11 mm and 26.49 mm long envelopes, both about 10.99 mm deep. Together they exceed the available edge length and overlap the PCA9685 region. The actual KiCad board, not an illustration, was used for this comparison.

The distributors use one header per servo with visible joint labels and consistent pin orientation. Their native board dimensions and mounting coordinates are recorded in the generated design source and validation report. Enclosure fit and plug-removal access still need a physical check with the robot.

## Why keeping J2/J3/J4 still removes the custom harness

The new cables do not split into individually assigned servo leads. They are fully assembled straight-through board-to-board cables. Copper on the distributor maps each channel to one named servo header.

A concrete supplier listing covers all three needed counts: [Avian Automata GH braided cable](https://www.avianautomata.com/products/gh-braided-cable). The supplier states GH-compatible crimp housings at both ends, pin 1-to-pin 1 wiring, UL1571 28 AWG conductors, and 4P/6P/7P variants. This is a compatible-cable claim, not a guarantee that its components are genuine JST. Select length against the installed cable route and continuity-check the received cable before connection.

Three grouped signal connectors therefore remain in the architecture, but the installer no longer builds or sorts seventeen loose PWM leads. The three different connector sizes also distinguish front legs, head, and rear/tail links.

## Voltage and ground are separate decisions

Each board has independent leg and auxiliary positive inputs. A head or tail servo is not automatically tied to the nearby nominal 6 V leg supply. Local GND is shared on each board and connected through the external power harness to the controller's reference. All servo motor returns use the local power wiring; the GH links contain no return or drive-power conductors.

This does not make the system immune to noise. Supply droop, return impedance, cable inductance, servo input thresholds, and mechanical vibration still matter. The first powered tests must observe PWM relative to the receiving servo's local GND while several servos start and reverse together.

## Sources

- [Frozen Rev B source and pin assignments](../../rev_b/docs/PINOUT.md).
- [Pololu servo electrical interface](https://www.pololu.com/blog/16/electrical-characteristics-of-servos-and-introduction-to-the-servo-control-interface).
- [Pololu JR housing drawing](https://www.pololu.com/product/1924/pictures).
- [Samtec TSW-103-07-G-S header](https://www.samtec.com/products/tsw-103-07-g-s).
- [Servo identification evidence and unresolved items](SERVO_IDENTIFICATION.md).
