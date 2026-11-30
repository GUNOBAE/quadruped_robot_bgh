# Rev B.0 validation record

[Hardware overview](../README.md) · [Manufacturing](../docs/MANUFACTURING.md) · [Bring-up](../docs/BRINGUP.md)

**State: routed prototype design with manufacturing exports and compiled diagnostic firmware.** The CAD and export checks below passed. A physical Rev B board has not been manufactured or exercised, and a JLCPCB order has not been submitted.

Reviewed on 2026-11-30 using KiCad 9.0.2. The authoritative native board is [`robot_hat_rev_b.kicad_pcb`](../kicad/robot_hat_rev_b.kicad_pcb).

Board SHA-256: `eeeceb920d5cfa37a9331faa7a6eb1a2f85b8ad674011e4e6a4a34e542653ec3`.

## Completed checks

| Area | Result | Evidence |
| --- | --- | --- |
| Schematic ERC | **0 errors, 0 warnings** across 13 sheets | [ERC report](erc.json) |
| Schematic readability | All 13 A3 pages visually reviewed; title-block clipping and property/power-label overlaps corrected | [Visual review and source hashes](schematic_visual_review.json), [PDF](../manufacturing/schematic.pdf) |
| Electrical-source parity | **636 physical pin checks passed**; 190 netlist nets; no source/netlist/PCB pad mismatch | [Connectivity report](connectivity.json), [netlist](netlist.xml) |
| PCB DRC | **0 errors, 0 unconnected items; 9 warnings reviewed below** | [Final DRC](drc.json) |
| Component placement | 174 electrical component/test-pad footprints, plus four mounting footprints; no unintended placement changes | [Independent board audit](final_board_audit.json) |
| Preserved reference geometry | All 75 RP2354 reference tracks retained; original zone boundaries retained; one reviewed 5 V feeder adjustment among 398 protected items | [Independent board audit](final_board_audit.json) |
| Ground-reference layer | No non-GND signal tracks on In1.Cu | [Independent board audit](final_board_audit.json) |
| Gerber / drill readback | **24/24 checks passed**; four copper layers; exact 75.000 × 56.500 mm profile; **374/374 holes and slots matched** | [Readback report](manufacturing_readback/MANUFACTURING_READBACK.md), [machine report](manufacturing_readback/manufacturing_readback.json) |
| Assembly data | **170 SMT parts per board**, 75 grouped BOM rows; BOM/CPL/design/PCB references, package identities, placement coordinates, side and rotations agree | [Readback report](manufacturing_readback/MANUFACTURING_READBACK.md), [BOM](../manufacturing/jlcpcb_bom.csv), [CPL](../manufacturing/jlcpcb_cpl.csv) |
| Manual assembly | J1 underside Pi socket and J10 battery connector explicitly excluded from SMT and listed separately | [Manual-parts BOM](../manufacturing/manual_parts.csv) |
| Mechanical registration | Header and mounting pattern registered to official Pi 5 STEP geometry; port heights and cable opening directions checked | [Mechanical review](../docs/MECHANICAL.md), [intersection data](mechanical/pi5_port_intersection.json) |
| Firmware cross-build | RP2354A / 2 MiB flash build passed with `-Wall -Wextra -Werror` | [Firmware validation](../firmware/VALIDATION.json) |
| Firmware host checks | Protocol, CRC, sequence handling and unit-conversion vectors passed; ASan and UBSan runs passed within the recorded environment limits | [Firmware validation](../firmware/VALIDATION.json) |

The final board contains **2,342 track segments and 313 PCB vias**. The nine exposed-pad thermal holes in U10 are represented by footprint pads and are counted separately from PCB vias.

The 174 electrical component/test-pad footprints comprise **170 SMT parts, two manual parts and two PCB test pads**. This is not a claim that 174 purchased components will be placed by the assembly service.

## The nine DRC warnings

These warnings remain visible in the native DRC report; none is hidden by an exclusion.

| Warning | Count | Review |
| --- | ---: | --- |
| `track_dangling` | 4 | Three 3V3_LOGIC copper extensions and one BAT_PROT stub have an unused end. All required pad connections are complete; the DRC reports zero unconnected items. These copper features remain in the reviewed board. |
| `silk_over_copper` | 3 | BNO085 footprint outline strokes encounter solder-mask openings. The Gerber export subtracts mask from silkscreen; the IC orientation remains available in Fab/assembly data. |
| `silk_edge_clearance` | 2 | J10's stock body-outline strokes extend beyond the board edge with its connector housing. The electrical pads and drill holes remain on the board. Check the housing and enclosure in the physical fit review. |

The normal net-class clearance is 0.15 mm, with a 0.12 mm hard floor. One explicitly scoped 0.12 mm rule preserves the audited RP2354 reference escape between C100's 3.3 V pad and the neighbouring 1.1 V track; it is not a global clearance waiver. New small signal vias use 0.50 mm copper / 0.25 mm drill. Existing reviewed power/core vias retain their specified larger geometry.

The audio input escape required one intentional adjustment of a protected 5V_SYS feeder. Its 0.60 mm width, endpoints and branch connection were retained; four replacement segments move the feeder away from the amplifier input via sites. The independent audit identifies and checks that exact exception.

## Fabrication process contract

**Epoxy-fill, planarize and copper-cap all 322 enumerated electrical via holes.** This includes all 313 PCB vias and all nine U10 exposed-pad thermal holes. Forty of these holes intersect SMT lands or paste and are listed separately for assembly review.

| List | Count | Required treatment |
| --- | ---: | --- |
| [ALL_FILL_CAP.csv](manufacturing_readback/ALL_FILL_CAP.csv) | 322 | Epoxy fill, planarization and copper cap |
| [VIP_SUBSET.csv](manufacturing_readback/VIP_SUBSET.csv) | 40 | Subset of the 322; pay particular attention to the solderable land surface |
| [DO_NOT_FILL.csv](manufacturing_readback/DO_NOT_FILL.csv) | 52 | Keep open: 40 Pi-header contacts, two battery-connector contacts, four plated USB shell slots and six NPTH mounting/locator holes |

The nine U10 thermal holes carry `ComponentDrill` metadata in Excellon because they are footprint PTH pads. They still require filling and capping. A normal tented-via choice does not implement this contract. The manufacturing package includes the process lists and [fabrication notes](../manufacturing/FABRICATION_NOTES.txt).

Gerber, drill and CPL coordinates use the same auxiliary origin. On the PCB this is (100.0, 156.5) mm, so export coordinates are `X = PCB_X − 100.0` and `Y = 156.5 − PCB_Y`. The board grid origin is separately (100.0, 100.0) mm. The independent readback checks the actual transform and each drill/slot position, rather than only comparing file bounds.

## Firmware delivered in this revision

The included image is a **permanently PWM-disabled diagnostic image**. It implements framed UART diagnostics, two independent PCA9685 I²C initializations, communication/watchdog handling, and INA229 bus-voltage, shunt-voltage and die-temperature measurements. Both PCA9685 OE signals remain HIGH; the program contains no output-enable path.

The diagnostic application uses UART. USB CDC, motion enable, actual joint calibration and calibrated battery current/power/energy/SOC are not implemented. ELF, BIN and HEX artifacts are supplied with hashes and build provenance. Physical execution on the new board is marked `NOT_RUN` in the [firmware record](../firmware/VALIDATION.json).

The original robot was previously controlled using a separate working program. This record concerns the new board and its diagnostic firmware; the original motion program is to be ported when supplied.

## Remaining integration and order checks

| Item | What must be established |
| --- | --- |
| Supplier review | Exact component matches and live stock, package-model rotation/pickup preview, filled-and-capped process acceptance, panel rails/tooling/fiducials and final quote |
| Pi / enclosure fit | Actual 17 mm Pi-top-to-HAT-underside gap, socket retention, maximum 1 mm J10 tail/fillet projection, 5.5 mm maximum washer OD, cooler clearance and narrow Revision Two camera FFC access |
| Power performance | Startup, ripple/load steps, rail voltage at Pi header, reverse-current blocking and temperatures with the intended battery, cooler and enclosure |
| Harness and peripherals | Servo 3.3 V PWM input compatibility and loaded common-ground behaviour; actual OLED module compatibility with switched 3.3 V; speaker and audio operation |
| Sensor performance | IMU noise/vibration/magnetic effects under loaded servo movement; INA229 external-shunt placement, polarity and calibration |
| Firmware integration | Physical diagnostic execution, validated pulse limits/directions and motion-enable policy, original robot control port, USB application support if required |

The design has not been presented as a qualified HAT+ product, a USB-compliance-tested device, or a demonstrated continuous-current supply rating. These claims require their corresponding physical evidence. No paid order, manufacturer placement approval or live quotation is included.

## Reproduce or inspect

Open the native KiCad project to inspect or edit the full design. See [Reproducing the outputs](../docs/REPRODUCING.md) for the source-generation and export commands. The manufacturing [export manifest](../manufacturing/export_manifest.json) records file hashes and the intended quantity split of five bare boards and two top-side assemblies.
