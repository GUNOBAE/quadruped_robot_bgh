# Servo ports and assembly

All views and pin directions refer to the **component side, looking down at the male mating pins**. Left and right are the robot's own left and right when facing forward. They are not the observer's left and right.

## Every servo port

| Physical pin | Printed mark | Connection | Meaning |
| --- | --- | --- | --- |
| 1, square pad and triangle | G / GND | Local converter return | Servo power return and signal reference |
| 2, centre contact | + / V+ | Named leg or auxiliary supply domain | Servo drive power, selected for the installed model |
| 3 | S / PWM | Corresponding Rev B PWM output | 3.3 V logic signal; not a power output |

The header has 2.54 mm contact pitch. Adjacent servo ports are spaced to clear complete JR-style housings, not merely three bare contacts. Bare male headers do not mechanically prevent reversal. Read G/+ /S at every port and verify the actual factory plug before applying power. A Futaba-style locating tab must have clearance; this design does not require cutting it off.

Common colour examples are brown/red/orange and black/red/white, but colour alone is not proof of the installed lead order. The required electrical order is GND / V+ / PWM, with V+ in the middle.

## Front board

| Port reference | Joint marking | Joint | Main cable pin | PWM controller | V+ domain |
| --- | --- | --- | --- | --- | --- |
| J101 | FL_C | Front-left coxa | J2.1 | U11 CH0 | Front legs |
| J102 | FL_F | Front-left femur | J2.2 | U11 CH1 | Front legs |
| J103 | FL_T | Front-left tibia | J2.3 | U11 CH2 | Front legs |
| J104 | FR_C | Front-right coxa | J2.4 | U11 CH3 | Front legs |
| J105 | FR_F | Front-right femur | J2.5 | U11 CH4 | Front legs |
| J106 | FR_T | Front-right tibia | J2.6 | U11 CH5 | Front legs |
| J107 | EAR_L | Left ear | J3.1 | U12 CH0 | Head/ears, separate input |
| J108 | EAR_R | Right ear | J3.2 | U12 CH1 | Head/ears, separate input |
| J109 | HEAD | Head | J3.3 | U12 CH2 | Head/ears, separate input |
| J110 | NECK | Neck | J3.4 | U12 CH3 | Head/ears, separate input |

## Rear board

| Port reference | Joint marking | Joint | Main cable pin | PWM controller | V+ domain |
| --- | --- | --- | --- | --- | --- |
| J201 | RL_C | Rear-left coxa | J4.1 | U11 CH6 | Rear legs |
| J202 | RL_F | Rear-left femur | J4.2 | U11 CH7 | Rear legs |
| J203 | RL_T | Rear-left tibia | J4.3 | U11 CH8 | Rear legs |
| J204 | RR_C | Rear-right coxa | J4.4 | U11 CH9 | Rear legs |
| J205 | RR_F | Rear-right femur | J4.5 | U11 CH10 | Rear legs |
| J206 | RR_T | Rear-right tibia | J4.6 | U11 CH11 | Rear legs |
| J207 | TAIL | Tail | J4.7 | U12 CH4 | Tail, separate input |

This map preserves the documented Rev B interface. The historical hardcoded control program has not been supplied, so its physical joint assignment and calibration must be checked before enabling motion.

## One real connection: front-left coxa

1. Connect the front leg converter's correctly set output and negative return to the front board's **LEG** power input.
2. Plug a complete straight-through 6P GH cable into main J2 and front-board J2.
3. Insert the intact FL coxa servo plug into J101: GND to pin 1, V+ to pin 2, PWM to pin 3.
4. The signal path is `U11 CH0 → existing 100 Ω source resistor → main J2.1 → complete cable → front J2.1 → J101.3`.
5. The motor-current loop is `front converter OUT+ → local VLEG copper → J101.2 → servo → J101.1 → local GND copper → converter OUT−`.

The converter's drive voltage never joins the PWM net. All four head/ear ports remain on the auxiliary input, even though they are on the same front PCB.

## Cable purchase and inspection

Use fully assembled **GH 1.25 mm, female-contact housing at both ends, straight-through 1:1** cables: one 6P, one 4P, one 7P. Do not substitute an extension with a male inline receptacle, a reversed pinout, SH 1.0 mm, or a nominally similar unkeyed connector. Supplier examples and the main-board space comparison are in [Design decision](DESIGN_DECISION.md).

Label the two ends `FRONT LEGS`, `HEAD`, or `REAR + TAIL`. Match the route length, preserve slack for movement and removal, and secure the cable to the structure rather than loading the PCB connector.

## Migration from the split-power prototype

The new board accepts a **complete three-contact factory plug**. If its V+ and GND contacts were previously unlatched from the housing, return the original intact contacts to their correct positions and confirm they latch. If the original lead was cut or the contacts discarded, repair or replace that lead before it can function as an intact plug. Do not put a PWM-only old housing on the new port and assume the other two pins power the servo.

Remove the superseded direct servo-power taps when moving a servo to its full-power port. Do not leave that servo connected to another supply through the old wiring, and do not parallel the two converter positive outputs.

Check power-off continuity first, then rail voltages with the servos unplugged. Verify actual contact order, received cable continuity, and current-limited operation with one mechanically unloaded servo before connecting the other joints. Diagnostic firmware does not enable PWM automatically.
