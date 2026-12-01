# Rev C validation

Date: 2026-12-01. KiCad version: **9.0.2**.

**Result: routed prototype CAD and manufacturing review exports pass the recorded checks.** No physical prototype has been fabricated, assembled, powered, or loaded as part of this work. There is no validated continuous-current rating or completed robot-fit test.

## Exact native files

| PCB | SHA-256 |
| --- | --- |
| Front, 64 × 42 mm | `cc47eb65c86021eb4bcd320324611ef94db54ee8c023b302c10bea842c0e87c8` |
| Rear, 50 × 42 mm | `6d045be4f9fcbb37df0bd62a0e0fb50d6ba41e9e8d6d8467b4ee5a6639f574e4` |
| Unchanged Rev B main PCB | `eeeceb920d5cfa37a9331faa7a6eb1a2f85b8ad674011e4e6a4a34e542653ec3` |

The exported schematic and fabrication-file hashes are in each board's `manufacturing/export_manifest.json`. The independent review also records the source and schematic hashes it examined.

## CAD checks

| Check | Front | Rear | Evidence |
| --- | ---: | ---: | --- |
| Electrical components | 20 | 16 | Native board + design source |
| Servo ports | 10 | 7 | [Connectivity](connectivity.json) |
| Source ↔ exported schematic ↔ PCB electrical pins | 56 matched | 44 matched | [Connectivity](connectivity.json) |
| ERC errors / warnings | 0 / 0 | 0 / 0 | [Front ERC](front_erc.json), [Rear ERC](rear_erc.json) |
| PCB DRC violations | 0 | 0 | [Front DRC](front_pcb_drc.json), [Rear DRC](rear_pcb_drc.json) |
| Unconnected items | 0 | 0 | Same DRC reports |
| Independent schematic parity issues | 0 | 0 | [Independent review](INDEPENDENT_REVIEW.md) |
| PWM assignments preserved from Rev B | 10 / 10 | 7 / 7 | Connectivity + independent review |
| Servo pin order | 1 GND / 2 V+ / 3 PWM | Same | Native pads, schematic and silk |
| Pin / port pitch | 2.54 / 5.08 mm | Same | Native pad coordinates |
| Positive-rail separation | 6 VLEG + 4 VAUX ports | 6 VLEG + 1 VAUX ports | Source, native pads, DRC and filled copper review |

Every port uses the same orientation: GND is the square pad closest to the lower board edge. The GH hold-down tabs are explicitly unconnected mechanical pads; they are not omitted electrical pins. Standard KiCad libraries and the project-local polymer-capacitor footprint resolve without ERC library warnings.

The independent review reran KiCad with all track errors, all severities, and schematic parity enabled. There are **no retained DRC exclusions** for these distributor boards. Rev B's historical nine warnings belong to that unchanged main board, not these Rev C boards.

## Manufacturing-output readback

| Check | Front | Rear |
| --- | ---: | ---: |
| Top-copper electrical-pad flashes matched to native coordinates and nets | 56 | 44 |
| Plated drill positions and diameters matched | 77 | 62 |
| Non-plated drill positions and diameters matched | 6 | 6 |
| SMT BOM/CPL designators matched | 8 | 7 |
| CPL physical body centres matched independently to F.Fab geometry | 8 | 7 |
| Through-hole parts listed separately | 12 | 9 |
| Export file hashes matched | Pass | Pass |

The readback covers **100 electrical pad flashes, 151 round holes, and 15 SMT placements**. [Machine-readable results](export_readback.json) identify the exact native files. The checker is deliberately scoped to KiCad's generated Gerber/Excellon dialect; it is not a full commercial Gerber DFM engine or a certification of every fabrication process.

The GH CPL centres account for the +0.425 mm local housing offset. The independent check derives the body centre from actual F.Fab geometry, rather than reusing that exporter constant. Physical supplier orientation conventions still need review in the assembler's preview.

## Rebuild check

A separate output directory was rebuilt from the committed source and generator. [Replay results](replay.json) show identical:

- Footprint identities, positions, orientations, pads, drills, and nets.
- Tracks and vias.
- Zone boundaries and filled copper polygons.
- Board outline and board text geometry.

Only generated UUIDs are excluded from comparison. Counts are 26 footprints / 79 track-or-via items for the front, and 22 / 68 for the rear. These footprint totals include six mechanical hole footprints on each board. Each board has 18 zone objects, including six mechanical rule areas.

## Mechanical and electrical review

Actual KiCad layer exports were visually inspected. Joint aliases, pin-direction marks, power-input polarity, mounting holes and capacitor markings agree with the electrical assignments. The reference JR housing envelopes clear one another by 2.08 mm and remain 2.465 mm inside the bottom edge. This is a **reference-housing CAD test**, not measurement or insertion of the user's factory plugs.

The [power review](../docs/POWER_REVIEW.md) inspected filled polygons, solid power-pad connections, rail separation, and current-return topology. No specific copper-topology defect was found. It explicitly does not turn the 24 A terminal component rating or a sampled copper width into a 20 A board certification.

## Remaining prototype and operational work

Before a prototype order, settle actual plug/mechanical compatibility, head/tail identity and voltage plan, sourcing, panel/tooling acceptance, and assembly polarity. The four head ports share one VAUX rail; their permitted voltage ranges must overlap or that bank must change. An initial leg-only prototype can leave unresolved auxiliary devices disconnected and their PWM disabled.

After assembly, verify current-limited first power, external protection, rail regulation, PWM thresholds and local ground movement, connector temperature, supply/return voltage drop, and simultaneous starts/reversals. Also check whether the new low-ESR capacitors affect the existing converter's stability or load-release overshoot. These hardware measurements precede a normal-operation or continuous-current claim, not the fabrication needed to perform the measurements.

Factory servo leads previously de-pinned or cut must be restored before they behave as complete three-contact plugs. Remove the replaced direct-power taps. No new firmware functionality, completed motion calibration, HAT+ compliance, enclosure modification, purchase, or assembly approval is implied by this revision.
