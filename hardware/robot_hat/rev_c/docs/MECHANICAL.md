# Distributor mechanical interface

The main HAT's 75 × 56.5 mm outline, camera opening, PCIe opening, connector locations, and Pi mounting interface are unchanged. Rev C adds two independent boards near the existing servo converters; this means **three PCBs in the complete system**, including the main controller.

## Board dimensions and mounting

Coordinates below are millimetres from each board's top-left corner, viewed from the component side. They match the native KiCad project and its `.placement.json`.

| Item | Front | Rear |
| --- | --- | --- |
| Envelope | 64 × 42 mm | 50 × 42 mm |
| Board thickness | 1.6 mm nominal | 1.6 mm nominal |
| Mounting holes | Ø2.75 mm, M2.5 | Ø2.75 mm, M2.5 |
| Hole centres | (3.5,3.5), (60.5,3.5), (3.5,38.5), (60.5,38.5) | (3.5,3.5), (46.5,3.5), (3.5,38.5), (46.5,38.5) |
| Copper keepout around mounting centres | Radius 3.1 mm | Radius 3.1 mm |
| Cable restraint holes | Ø2.2 mm at (3.2,20), (3.2,26) | Same |
| J90 positive input, pin 1 | (15.0,9.0) | (15.0,9.0) |
| J91 auxiliary positive input, pin 1 | (54.3,9.0) | (40.3,9.0) |

Check actual spacer/washer diameter against the copper keepout and nearby connector housings. The holes provide mounting choices; the supplied robot CAD has not been modified to add corresponding brackets or threaded inserts.

## Servo ports

All ports use the same vertical three-pin arrangement. Pin 1 is closest to the lower outside edge:

| Pin | Y coordinate | Electrical connection |
| --- | ---: | --- |
| 3 | 32.92 mm | PWM |
| 2 | 35.46 mm | Rated servo drive V+ |
| 1 | 38.00 mm | GND, square copper pad and triangle |

Port X coordinates start at 9.50 mm and advance by 5.08 mm. The front has ten positions through 55.22 mm; the rear has seven through 39.98 mm. [Pinout](PINOUT.md) gives the joint at each position.

The 2.54 mm contact pitch and 0.635 mm square Samtec posts are compatible with the **reference** JR interface. The checked JR housing drawing has a maximum 8.15 × 3.00 mm footprint and 14.25 mm length. Adjacent reference housings have 2.08 mm clearance at the selected port spacing. The body extends to y39.535 mm, leaving 2.465 mm to the lower edge. These are calculations from a reference housing, not measurement of the installed servo plugs.

A bare header leaves room for a Futaba locating tab but does not enforce polarity. Actual tab shape, housing insertion depth, contact engagement, extraction access, and contact rating must be checked using the real plug. No trimming or new crimping is part of the intended servo interface.

## Height and access

The Phoenix power terminals have approximately 18 mm installed height. A reference vertical servo plug may occupy about 16.8 mm above the board including the male header's insulating body, before its wires bend. Reserve additional space for the actual wire exit radius, screwdriver, insertion/removal, and restraint. A nominal board outline alone is not an installation envelope.

Do not assume the main HAT's 17 mm underside spacing provides room for these distributor connectors. The distributors mount separately near the converters, with their component side accessible. Their physical positions, cable lengths, and new brackets remain enclosure-fit checks.

## Reference drawings

- [Samtec TSW-103-07-G-S](https://www.samtec.com/products/tsw-103-07-g-s).
- [Pololu JR housing dimensions](https://www.pololu.com/product/1924/pictures).
- [Phoenix Contact 1711725](https://www.phoenixcontact.com/en-gb/products/printed-circuit-board-terminal-mkds-3-2-508-1711725).
- [Native-layout overview](images/pcb-overview.svg).
