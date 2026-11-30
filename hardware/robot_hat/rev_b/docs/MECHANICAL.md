# Mechanical interface and assembly

[Hardware overview](../README.md) · [Manufacturing](MANUFACTURING.md)

## Decision

Keep the current XY registration and camera notch. The 10 mm notch dimension is across the two ribbon planes, while each ribbon's width runs along the notch's 16.5 mm direction. Select the **Revision Two, 11.5 mm-wide official camera cable** for this intended path.

The 75 mm board overlaps the rear of both Pi USB stacks and the RJ45. Exact solid intersection of the official Pi 5 STEP model with the board's x ≤ 75 mm footprint found **15.490 mm maximum local USB height** and **13.300 mm RJ45 height**, relative to the Pi component seating plane. A 16 mm actual gap has only 0.510 mm nominal USB margin. It is not a hard interference, but the margin is small for tolerance and deflection.

Recommend an actual **17.0 mm Pi top-to-HAT underside gap** for the prototype, retaining a physical contact-engagement check for the selected J1 socket. If 18 mm spacers are chosen, note that nominal pin insertion falls to 4.040 mm; the socket drawing does not specify a minimum insertion depth, so this configuration cannot be certified from that drawing alone.

## Exact XY registration

The current CAD is consistent with the official Pi geometry. In official STEP coordinates:

- Pi PCB x is 0..85 mm and y is 0..56 mm, with the GPIO along its high-y edge.
- Transform to the HAT's top-left drawing convention using **HAT x = STEP x; HAT y = 56.5 − STEP y**.
- This puts the HAT top edge 0.5 mm beyond the Pi top edge; it is the same rigid registration for holes and header.

| Feature | HAT coordinates, mm |
|---|---|
| Mounting holes | (3.5,4), (61.5,4), (3.5,53), (61.5,53) |
| Pin 1 / pin 2 | (8.37,5.27) / (8.37,2.73) |
| Pin 39 / pin 40 | (56.63,5.27) / (56.63,2.73) |

All 40 post centers were extracted from the official STEP solids and agree with the current 2.54 mm-pitch coordinates. No header/hole shift is indicated.

## Camera opening

The M.2 HAT+ reference has a notch x47.5..57.5 mm, y40..56.5 mm in this HAT convention. The official Pi 5 model gives these MIPI connector body bounds:

| Pi port | HAT x bounds | HAT y bounds | Interpretation |
|---|---:|---:|---|
| CAM/DISP 0, next to HDMI | 47.855..50.155 | 40.000..56.000 | Ribbon plane near x49 mm |
| CAM/DISP 1, next to PoE header | 54.055..56.355 | 40.000..56.000 | Ribbon plane near x55 mm |

The connectors' long axes run along HAT y, as do the widths of their inserted ribbons. The 10 mm x width therefore does not need to exceed an 11.5 mm ribbon width. Both rising ribbon planes lie inside the cutout. This is consistent with the official HAT opening.

Raspberry Pi PCN36 moved the camera cable's narrow transition to the 15-pin camera end: the earlier cable body was 16 mm wide, while Revision Two is 11.5 mm for most of its length. A 16 mm body centered on the connector would reach the y40 roof with essentially no nominal margin. Specify the narrow revision; do not force an old wide ribbon or make a sharp fold to fit. The actual selected ribbon bend, latch access and edge abrasion remain a physical assembly check.

If a different cable must pass with its width across HAT x instead, a 10 mm opening would indeed be insufficient. For an 11.5 mm cable, **12.5 mm is a practical nominal width with 0.5 mm per-side margin**; 13 mm provides more installation allowance. These are design allowances, not a manufacturer-specified minimum. That alternate orientation is not the current straight-up Pi 5 path.

## Local USB/RJ45 clearance

The official STEP file has component seating plane z1.336 mm. Full USB envelopes reach 16.190 mm and 16.025 mm above that plane, but their highest portions are outside x75 mm and therefore outside this HAT. Using the whole-component bounding box would incorrectly report a collision.

The port solids were transformed through their STEP assembly matrices and intersected with x0..75 mm, y0..56 mm. These are the resulting local heights:

| Port / obstacle | HAT XY region of relevant body | Local height above Pi top |
|---|---|---:|
| Middle USB stack | x70.47..75; y20.61..34.39 | 15.490 mm |
| Top USB stack | x70.33..75; y2.60..16.40 | 15.450 mm |
| RJ45 shell | x66.45..75; y38.285..54.215 | 13.300 mm |

Both J10 battery pins, (67.30,50.50) and (71.26,50.50), lie directly above the RJ45 shell.

| Actual Pi-top-to-HAT-bottom gap | USB nominal minimum clearance | RJ45 clearance with 1 mm J10 projection |
|---|---:|---:|
| 16.0 mm | 0.510 mm | 1.700 mm |
| 17.0 mm | 1.510 mm | 2.700 mm |
| 17.5 mm | 2.010 mm | 3.200 mm |
| 18.0 mm | 2.510 mm | 3.700 mm |

These are nominal geometric results. They do not include component, spacer, PCB flatness, solder or vibration tolerances. The source STEP is explicitly supplied as guidance rather than guaranteed dimensional inspection data.

## J1 engagement and manual assembly requirements

The Pi GPIO model has a 2.540 mm plastic base, 6.000 mm exposed male posts, and post tops at 8.540 mm above the Pi seating plane. The selected SparkFun/4UCON PRT-16764 socket has a 13.50 ± 0.25 mm body and 9.80 ± 0.25 mm solder tails.

Nominal pin insertion for a socket seated against the HAT underside is:

`insertion = 13.50 + 8.540 − actual_board_gap`, capped by the male's 6 mm exposed length.

| Actual board gap | Nominal pin insertion |
|---|---:|
| 16.0 mm | Approximately full mating; theoretical 6.040 mm |
| 17.0 mm | 5.040 mm |
| 17.5 mm | 4.540 mm |
| 18.0 mm | 4.040 mm |

The published PRT-16764 drawing illustrates the contact cavity but gives **no numerical minimum insertion specification**. Do not assert a guaranteed 18 mm mating configuration from appearance alone.

Manual assembly requirements:

1. Install J1 on the underside, preserving the verified pin numbering. Use the selected spacer height consistently at all four mounting holes; never use screw tightening to pull the boards into incompatible header spacing.
2. Trim J10 tails and control its solder fillets so that **all conductive projection is at most 1.0 mm below the HAT underside**. This is a measurable assembly limit, because the battery pin is directly above the RJ45 metal shell.
3. Trim J1's long solder tails to **at most 1.0 mm above the HAT top**, with a sound visible joint. They otherwise project roughly 8.2 mm beyond a 1.6 mm PCB and can interfere with wiring or a cover.
4. Verify the actual gap and the minimum separation above each USB shell with the board mounted. Verify J1 seating, retention and all 40 contacts at the selected gap. Include the Pi 5V/GND contacts in the loaded voltage-drop check.
5. Verify camera cable insertion and bend with the actual narrow cable. Protect it from rubbing against the routed board edge.

**Mechanical release condition:** the measured assembly must retain positive port/tail clearance under anticipated deflection, while J1 has demonstrated reliable engagement at the chosen spacer height. The 17 mm recommendation gives more geometric margin than 16 mm without the larger insertion reduction of 18 mm; it does not substitute for this check.

## Evidence

- [Official Pi 5 product information portal](https://pip.raspberrypi.com/categories/892-raspberry-pi-5), including the 11 June 2026 STEP release.
- [Official Pi 5 mechanical drawing](https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-mechanical-drawing.pdf).
- [Official M.2 HAT+ mechanical reference](https://datasheets.raspberrypi.com/m2-hat-plus/raspberry-pi-m2-hat-plus-product-brief.pdf).
- [Raspberry Pi camera cable PCN36](https://pip-assets.raspberrypi.com/categories/1267-pcn/documents/RP-009201-PC/15-to-22-pin-camera-cables-Rev-2).
- [Official Pi port description](https://www.raspberrypi.com/documentation/computers/sbcs.html#raspberry-pi-5-ports).
- [Selected socket product and drawing](https://www.sparkfun.com/extended-gpio-header-female-pth-0-1in-2x20-pin-13-5mm-9-80mm.html).
- Machine-readable calculation results: [STEP solid bounds](../validation/mechanical/pi5_solid_bounds.json), [port transforms](../validation/mechanical/pi5_port_transforms.json), and [local port intersections](../validation/mechanical/pi5_port_intersection.json).

The supplied board outline retains this registration. The board-only STEP export represents the PCB shape and holes; it is not a full assembled-component fit model.
