# Manufacturing review: JLCPCB and mixed assembly

**This is a prototype review package, not an approved order.** No PCB purchase, assembly order, payment, or supplier message has been submitted.

## Board set

The system uses the frozen [Rev B main controller](../../rev_b/README.md), plus the front and rear Rev C distributors. The distributors are separate designs. A request for five bare boards with two assembled boards therefore applies **to each distributor design**, unless a reviewed panel arrangement is agreed with the assembler. That would yield five front and five rear PCBs, with two of each assembled. It is not one five-board order covering both designs automatically.

The controller's fabrication process and any via-in-pad requirements remain those of Rev B. They do not automatically apply to the much simpler distribution boards.

## Distributor fabrication target

| Setting | Target / interpretation |
| --- | --- |
| Copper layers | 4 |
| Material / thickness | FR-4, nominal 1.6 mm |
| Copper | Outer 2 oz; inner 1 oz; confirm the finished fabrication stackup |
| Outline | Use each native KiCad outline and corresponding Gerber package |
| Signal / power separation | PWM signal traces are distinct from VLEG, VAUX, and GND copper |
| Surface | ENIG candidate; confirm quotation and assembly compatibility |
| Mask / legend | Green mask, white legend; confirm printed port labels remain legible |
| Plated / non-plated holes | Separate Excellon files; do not plate mounting or strain-relief holes |
| Impedance control | Not required for these passive PWM links |
| Assembly sides | SMT on top; servo headers and power terminals through-hole |

Four layers are a design choice for the current/return layout, not a universal requirement for passive servo distribution. A two-layer version could be designed separately. Do not fabricate these four-layer Gerbers as a two-layer board.

JLCPCB's [copper guide](https://jlcpcb.com/help/article/jlcpcb-copper-weight) lists 0.16 mm minimum trace/space for 2 oz FR-4. Actual design minima and any exceptions are recorded in the native project/DRC report. Supplier capabilities can change; the quote and DFM review must agree with the exact copper and stackup.

The [current PCBA capability page](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) specifies a 70 × 70 mm minimum for Standard PCBA. These individual distributors are smaller, so panel/tooling-rail acceptance is unresolved. A nominal 5 mm rail on each side does not necessarily make the short dimension large enough. Ask the quoting system to confirm the panel arrangement, tooling holes, fiducials, breakaway method, and depanelization clearance before accepting assembly. No panel has been fabricated or represented as approved in this package.

## Files per board

`front/manufacturing/` and `rear/manufacturing/` contain:

- `*_gerbers_REVIEW.zip`: copper, mask, legend, paste, outline, separate drill files, and explicit review notes.
- `schematic.pdf`: native KiCad schematic export.
- `assembly_top.pdf`: fabrication/legend reference for top-side placement.
- `master_bom.csv`: all electrical components, including through-hole parts.
- `jlcpcb_bom_review.csv` and `jlcpcb_cpl_review.csv`: top-SMT selection only.
- `through_hole_parts.csv`: servo headers and power terminals, excluded from the SMT CPL.
- `centroid_corrections.json`: explicit connector body-centre corrections.
- `export_manifest.json`: native-source and export hashes plus assembly counts.
- `board_only.step`: substrate outline/holes for mechanical checking; it is **not** a complete populated assembly or proof of enclosure clearance.

The GH footprint origin is not at the exact housing centre. The CPL uses local Y = +0.425 mm for the selected horizontal GH parts, transformed by each footprint's rotation. Capacitor origins are at their body centres. Rotation and capacitor polarity still require inspection in the assembler's placement preview; no preview has been approved.

## Component sourcing

| Component | Exact candidate | Catalogue reference | Assembly |
| --- | --- | --- | --- |
| Servo header | Samtec TSW-103-07-G-S | Manufacturer MPN | THT |
| Power terminal | Phoenix Contact 1711725 / MKDS 3/2-5.08 | Manufacturer MPN | THT |
| Front leg signal input | JST SM06B-GHS-TB(LF)(SN) | C133065 | Top SMT |
| Head signal input | JST SM04B-GHS-TB(LF)(SN) | C189895 | Top SMT |
| Rear signal input | JST SM07B-GHS-TB(LF)(SN) | C495552 | Top SMT |
| Polymer capacitor | Panasonic 16SVPK220M, 220 µF / 16 V | [C542293](https://www.lcsc.com/product-detail/C542293.html) | Top SMT |
| Ceramic capacitor | Samsung CL10B104KA8NNNC, 100 nF / 25 V | [C1590](https://jlcpcb.com/partdetail/CL10B104KA8NNNC/C1590) | Top SMT |

Catalogue identity does not establish in-stock quantity, reel availability, or eligibility for the selected assembly service. Those remain quote-time checks. Do not substitute a differently sized capacitor or connector without updating its verified footprint and placement data.

The through-hole parts need a separately quoted THT/manual operation or subsequent soldering. They are not silently included in an SMT-only order. THT was selected for repeated servo insertion and structural retention; cable restraint is still required.

## Before ordering a prototype

1. Identify all four head servo models and confirm a common permitted auxiliary voltage, or redesign the front auxiliary bank if their ranges do not overlap.
2. Confirm actual tail identity/variant and its supply setting. Confirm the leg supply against installed SPT units and converter documentation.
3. Measure at least one actual plug of each installed family: pitch, contact order, housing/tab dimensions, and full engagement with the chosen male post.
4. Select external branch protection and supply/return wire sizes. Establish converter continuous and transient capability; the existing “20 A” label is not a test result.
5. Confirm mechanical mounting, wire bend/removal clearance, and power-terminal access in the robot.
6. Review final ERC/DRC, footprint lands, Gerber/drill readback, BOM/CPL, panelization, and assembly polarity.

## After prototype assembly, before operational release

Measure voltage drop, connector/copper temperature, power sequencing, and PWM relative to local GND during simultaneous starts and reversals. These measurements require a fabricated prototype; they are not circular prerequisites for making the first test board. They are prerequisites for a validated operating-current claim and integration into normal robot operation.

Do not energize unresolved auxiliary rails. Neither the input terminals nor this passive PCB provide reverse-polarity, overvoltage, or autonomous servo-power shutdown protection. The external supply arrangement must provide the protection appropriate to the selected wires and loads.
