# Manufacturing with JLCPCB

[Hardware overview](../README.md) · [Validation](../validation/VALIDATION.md)

This document defines the intended prototype order and the checks required to turn the design outputs into an assembly order. The release state is recorded in [Validation](../validation/VALIDATION.md). Do not interpret an exported Gerber archive as evidence that electrical, mechanical, or assembly review is complete.

## Prototype order profile

| Setting | Intended selection |
| --- | --- |
| Fabrication quantity | 5 PCBs |
| Assembly quantity | 2 PCBAs |
| Material | FR-4 |
| Copper layers | 4 |
| Finished board thickness | 1.6 mm nominal |
| Finished outline | 75 × 56.5 mm, including the supplied cutouts |
| Outer copper | 1 oz |
| Inner copper | 0.5 oz, subject to the selected approved stackup |
| Finish | ENIG |
| Via treatment | Epoxy filled, planarized, and copper capped for all 0.25 mm / 0.30 mm plated through-vias, including the nine MCU exposed-pad thermal holes |
| Solder mask / silkscreen | Green / white |
| SMT side | Top; use the assembly BOM/CPL to identify the exact populated parts |
| Through-hole header and other manual parts | Separate manual-parts list; do not silently omit required parts |
| Assembly service | Standard PCBA when required by selected component availability or process; compare Economic only after matching the complete BOM |
| Rails / tooling / fiducials | Manufacturer-added, reviewed before release |

Five fabricated boards with two assembled boards is a supported order pattern described in [JLCPCB's assembly terms](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service). Those terms note that unused boards in an Economic PCBA order may also pass through reflow and have solder on their pads.

The nominal board is shorter than the published 70 mm minimum dimension for Standard PCBA. Manufacturer panelization or process rails must bring the handling size into the accepted range. Two 5 mm rails on the short dimension would produce only 66.5 mm, so minimum-width rails alone do not resolve this constraint. Use the manufacturer's reviewed panel proposal rather than assuming the final outline is the assembly panel. See [PCBA capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) and [rails/fiducials guidance](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order).

## Stackup and layout rules

The CAD file and fabrication selection must agree on layer order. The intended functional arrangement is:

| Layer | Role |
| --- | --- |
| F.Cu | Components, short signal routes, and local power loops |
| In1.Cu | Ground reference plane |
| In2.Cu | Power distribution and any explicitly reviewed secondary routing |
| B.Cu | Remaining routing and ground copper |

JLC04161H-7628 is a 1.6 mm four-layer reference option with nominal 35 µm outer copper, approximately 15.2 µm inner copper, and approximately 0.2104 mm outer prepreg. Use the actual stackup selected in the quote when calculating controlled-impedance widths; these values are not a substitute for the manufacturer's current stackup confirmation. [JLCPCB stackups](https://jlcpcb.com/impedance)

Review the project's configured constraints against [JLCPCB's current rigid PCB capabilities](https://jlcpcb.com/capabilities/pcb-capabilities). The routed board uses plated through-vias; it does not require blind or buried vias. Do not reduce power-trace width to resolve a routing error; high-current paths need their own electrical and thermal assessment.

### Required filled-and-capped via process

**All 0.25 mm and 0.30 mm plated through-vias must be epoxy filled, planarized, and copper capped.** This includes the nine 0.25 mm thermal holes in the RP2354A exposed pad and the additional via-in-pad sites used by the routed design. Specify the process in the fabrication order and retain JLCPCB's approved CAM/fabrication note. Simple tenting, solder-mask plugging, and open vias do not meet this requirement.

The [final CAD audit](../validation/final_board_audit.json) records 313 routing vias plus nine MCU thermal vias: **322 holes require fill and cap**. The other 52 component/mechanical drill or slot features remain open. Confirm this allocation against the exported drill files and the manufacturer's CAM report. The assembly review must check the capped pad surfaces and paste apertures, including the MCU exposed pad.

USB D+/D− must be reviewed as a differential pair over a continuous ground reference. The absence of USB 3.x lanes simplifies routing, but does not remove USB signal-integrity requirements. Ensure any USB ESD protection and series termination match the selected controller reference design.

## Required output files

| File type | Contents |
| --- | --- |
| Gerber archive | Four copper layers, both solder masks, the intended silkscreens, board outline, and drill data |
| Excellon drills | Plated and non-plated holes clearly identified; all use the same origin as the Gerbers |
| Assembly BOM | Exact parts selected for automated assembly |
| CPL / pick-and-place CSV | Exact designators, coordinates, side, and rotation for those same assembly parts |
| Manual-parts BOM | Required header, off-board items, and components intentionally excluded from automated assembly |
| Assembly drawing | Reference designators, pin 1, polarities, connector orientation, and hand-assembly notes |
| Validation report | ERC/DRC results and unresolved release conditions for the exported revision |

### BOM

Use the columns `Comment`, `Designator`, `Footprint`, and `LCSC Part #`; retain manufacturer and manufacturer part number in the master BOM. JLCPCB's [BOM guide](https://jlcpcb.com/help/article/bill-of-materials-for-pcb-assembly) explains the required content, and its [KiCad export guide](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad) describes the assembly-library identifier.

Group identical parts only when their value, tolerance, voltage/current rating, package, and procurement identity match. A capacitor with the right capacitance but insufficient effective capacitance under DC bias is not an interchangeable match. A resistor's tolerance or power rating must not disappear when rows are grouped.

An empty or unresolved LCSC identifier is a sourcing task. It does not mean “use any similar part.” Confirm the manufacturer part number and package, then select the exact orderable JLCPCB item or arrange procurement/consignment. Do not use a fabricated C-number to make the CSV appear complete.

### CPL

Use `Designator`, `Mid X`, `Mid Y`, `Layer`, and `Rotation`. Coordinates are in millimetres; `Top` and `Bottom` identify the assembly side; positive rotation is counter-clockwise in JLCPCB's convention. See the [CPL format guide](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly).

The export applies the reviewed geometric body-centre offsets in [`source/cpl_offsets.json`](../source/cpl_offsets.json) to eight JST footprints. Raw KiCad positions are retained separately for comparison. J7 has an explicit zero correction, and all 170 SMT footprint body bounds were checked.

The KiCad footprint's zero-angle convention is not guaranteed to match the manufacturer's package library. Inspect every IC pin-1 marker, diode/LED polarity, the marked winding orientation of L10, USB connector, and keyed JST connector in the online assembly preview. Correct a rotation in the source/export workflow and regenerate the file so that the repository matches the approved order. Do not repair an incorrect package with an arbitrary rotation.

### Assembly population

The populated designator set must match between the assembly BOM and CPL. Exclude DNP components, fiducials, mounting holes, test pads, and separately hand-assembled components from both assembly lists as appropriate. A required connector excluded from PCBA must still appear in the manual-parts list with its orientation and purchasing details.

The 40-pin female socket, J1, is SparkFun PRT-16764 and is installed manually on the Pi-facing side. Its verified socket-body height is 13.50 ± 0.25 mm, solder-tail length is 9.80 ± 0.25 mm, and contact rating is 3 A per contact. The prototype target is an actual 17.0 mm gap from the Pi top surface to the HAT underside. The 75 mm board overlaps the rear of the USB shells: the official STEP geometry leaves only 0.51 mm nominal clearance at a 16 mm gap, and 1.51 mm at 17 mm. Verify socket engagement at the selected gap before tightening; the nominal insertion at 17 mm is 5.04 mm. See [Mechanical interface](MECHANICAL.md). Use spacers/washers no larger than 5.5 mm outside diameter; the CAD reserves a 6.2 mm diameter copper exclusion around each mounting hole. Trim J1 conductive tails to at most 1.0 mm above the HAT. Trim J10 tails and solder fillets to at most 1.0 mm below it, because both battery pins sit over the RJ45 shell. Check pin numbering from the top of the PCB before soldering, and keep J1 out of the SMT CPL. [SparkFun product and drawing link](https://www.sparkfun.com/extended-gpio-header-female-pth-0-1in-2x20-pin-13-5mm-9-80mm.html)

The regulator's headline current rating does not establish the qualified Pi supply rating. Review both 5 V header contacts, their copper paths, contact resistance, and temperature under the actual Pi load.

## Review before submitting an order

1. Use one revision of the schematic, PCB, BOM, CPL, and drawings. Record the repository commit and export date.
2. Refill copper zones and run the project validation commands. Examine every unconnected item and every remaining exception.
3. Open the exported Gerbers and drill files independently. Check the four copper layers, cutouts, drill alignment, solder mask, pin-1 marks, and copper-to-edge clearances. Confirm the filled-and-capped via process against the final drill/via audit.
4. Match all assembly parts by exact package and manufacturer part number. Resolve blank sourcing entries and preserve the match results.
5. Inspect the manufacturer's placement preview, especially IC orientation, BNO08x pin 1, USB-C, connector keys, and polarized parts.
6. Review the added rails, tabs, tooling holes, fiducials, and any panel edits. Tabs must not obstruct connector insertion or the camera/PCIe openings after removal.
7. Check the quantity split, unassembled parts, shipping, tax, and any procurement or inspection fees in the live quotation.

No paid order or live supplier quotation is included in this repository. A prototype cost depends on exact matched parts, assembly service, feeder charges, procurement, panelization, freight, and destination taxes; a previous rough budget is not a current quote.
