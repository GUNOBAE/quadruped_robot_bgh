# Manufacturing readback

**Status: PASS**

Board: `robot_hat_rev_b.kicad_pcb`; SHA-256 `eeeceb920d5cfa37a9331faa7a6eb1a2f85b8ad674011e4e6a4a34e542653ec3`.

Physical outline: **75.000 × 56.500 mm** from profile centerlines. Grid origin: [100.0, 100.0]; drill/place origin: [100.0, 156.5].

| Copper layer | Plotted bounds, mm | Extent X × Y, mm |
|---|---|---|
| Copper / L1 / Top | ((2.6500000000000004, 1.198), (74.60000000000001, 54.620000000000005)) | [71.95, 53.422000000000004] |
| Copper / L2 / Inr | ((0.3005, 0.3005), (74.6995, 56.1995)) | [74.399, 55.899] |
| Copper / L3 / Inr | ((0.4, 4.264), (74.6, 56.1)) | [74.19999999999999, 51.836] |
| Copper / L4 / Bot | ((2.6500000000000004, 4.2817), (74.3, 55.3378)) | [71.64999999999999, 51.0561] |

Matched physical holes/slots: **374 / 374**; maximum coordinate error 0.000583 mm. NPTH: 6; plated slots: 4.

**Epoxy-fill and copper-cap all 322 enumerated electrical through holes** in `ALL_FILL_CAP.csv`, including **9 thermal holes modeled as footprint PTH pads**. The latter carry Excellon `ComponentDrill` metadata: that label must not exclude them from filling. `VIP_SUBSET.csv` identifies the 40 holes intersecting SMT lands/paste; the other 282 electrical vias are also filled/capped by the project process decision.

**Keep 52 holes/slots open** in `DO_NOT_FILL.csv`: connector lead holes, connector shell slots and NPTH mounting/locator holes. Do not fill these component or mechanical holes.

SMT footprints selected from the PCB: 170. Full BOM/CPL gate performed: True.

## Checks

| Check | Result |
|---|---|
| four_layer_pcb | PASS |
| board_outline_75_by_56_5_mm | PASS |
| copper_bounds_within_outline_bbox_robot_hat_rev_b-B_Cu.gbl | PASS |
| copper_bounds_within_outline_bbox_robot_hat_rev_b-F_Cu.gtl | PASS |
| copper_bounds_within_outline_bbox_robot_hat_rev_b-In1_Cu.g1 | PASS |
| copper_bounds_within_outline_bbox_robot_hat_rev_b-In2_Cu.g2 | PASS |
| exactly_four_copper_gerbers | PASS |
| exactly_one_profile_gerber | PASS |
| profile_centerlines_exactly_match_pcb | PASS |
| separate_plated_and_nonplated_drill_files | PASS |
| every_pcb_hole_matches_excellon | PASS |
| npth_count | PASS |
| plated_slot_count | PASS |
| thermal_holes_modeled_as_pads_count | PASS |
| do_not_fill_hole_count | PASS |
| connector_contact_holes_remain_open | PASS |
| filled_via_drills_are_025_or_030_mm | PASS |
| no_component_lead_hole_misidentified_as_fillable | PASS |
| pcb_smt_component_count | PASS |
| bom_cpl_pcb_design_designator_parity | PASS |
| no_duplicate_bom_or_cpl_designators | PASS |
| bom_footprints_and_lcsc_match_reviewed_design | PASS |
| pcb_footprints_match_reviewed_assembly_design | PASS |
| cpl_coordinates_rotation_and_side_match_pcb | PASS |

## Limits

- Readback verifies exported geometry, coordinates, drills and assembly data; it does not certify power, EMI, firmware or physical mating.
- JLCPCB part-model zero rotation and pickup choice still require assembly-preview review.
- Fill/cap is a fabrication operation, not encoded by the unchanged drill coordinates. Send the explicit hole list; do not fill component lead or shell holes.
- Gerber copper extents are the parser bounds of plotted objects. They are reported per layer and are not substituted for the routed outline size.
