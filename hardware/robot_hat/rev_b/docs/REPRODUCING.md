# Replaying the board sources

The editable and fabrication authority is [`../kicad/robot_hat_rev_b.kicad_pcb`](../kicad/robot_hat_rev_b.kicad_pcb). The source builder can replay the completed routing into a separate project for inspection and development. It does not run the autorouter again.

## Run a separate replay

The recorded replay used KiCad 9.0.2 on Linux, its `pcbnew` Python bindings, the standard footprints under `/usr/share/kicad/footprints`, and the custom footprints committed in `libraries/`. Run these commands from `hardware/robot_hat/rev_b`:

```bash
/usr/bin/python3 tools/build_board.py \
  --output /tmp/robot_hat_replay/robot_hat_rev_b.kicad_pcb

kicad-cli pcb drc --format json \
  -o /tmp/robot_hat_replay/drc.json \
  /tmp/robot_hat_replay/robot_hat_rev_b.kicad_pcb
```

Without `--output`, the builder writes to `build/`, which is ignored by Git. The authoritative `kicad/` board, the frozen placement source, and the existing final validation reports are not changed by this default.

The output directory receives the PCB, matching project/rule files, a footprint-library table, and separate placement and courtyard-advisory JSON files. The generated library table points back to the repository's custom footprints. The saved board is reloaded with its project rules before its copper zones are filled.

## What the builder restores

The builder creates the component placement, reference MCU geometry, board outline and reviewed zones from the committed design sources. When [`../source/final_routing.json`](../source/final_routing.json) exists, it replaces the preliminary tracks and vias with the saved **2,342 final tracks and 313 vias**, preserving each saved lock state. It also restores the ten back-side labels and the title, revision and date.

The default signal profile is **0.15 mm track width, 0.15 mm clearance and 0.50/0.25 mm via pad/drill**. Saved power, USB and reference-core widths and via dimensions remain as recorded. The scoped 0.12 mm reference-core clearance rule remains in the project rules.

If `final_routing.json` is absent, the output is a placed, partially routed development board. The builder identifies that mode and refuses to overwrite an existing authoritative PCB with it. An explicit `--output` selects the destination; use a separate directory for development.

## Recorded verification

[`replay_report.json`](replay_report.json) records the commands' source hashes and the resulting comparisons. The private replay matched the native board at integer-nanometre resolution for:

- All track and via positions, dimensions, layers, nets and lock states.
- All 178 footprint placements, pad geometry, pad nets and footprint lock states.
- All 25 copper-zone/rule-area boundaries and the compared zone clearance and connection settings.
- The board edge, all ten board labels and the title block.

The independent logical check passed all **636 physical pin mappings** against the source and schematic netlist, and all **75 reference-core tracks** were preserved. A fresh KiCad DRC reported **zero errors and zero unconnected items**, with nine warnings: four dangling-track advisories and five silkscreen advisories. These warnings are recorded; they are not hidden by DRC exclusions.

The authoritative PCB's SHA-256 before and after the replay was:

```text
eeeceb920d5cfa37a9331faa7a6eb1a2f85b8ad674011e4e6a4a34e542653ec3
```

This is a verified geometry and connectivity replay, not a promise of byte-identical files. KiCad creates new item UUIDs and can serialize zone-fill caches differently; external KiCad library versions can also change footprint details. Retain the native board for editing and fabrication, and rerun the relevant checks after changing sources or libraries.

## Export and check the manufacturing package

From the revision directory, export the authoritative native project, read its fabrication files independently, and add the mandatory via-treatment instructions to the archive:

```bash
/usr/bin/python3 tools/export_manufacturing.py

python tools/verify_manufacturing_readback.py \
  --board kicad/robot_hat_rev_b.kicad_pcb \
  --gerbers manufacturing/gerbers \
  --drills manufacturing/gerbers \
  --bom manufacturing/jlcpcb_bom.csv \
  --cpl manufacturing/jlcpcb_cpl.csv \
  --design source/design.json \
  --offsets source/cpl_offsets.json \
  --out validation/manufacturing_readback

python tools/package_manufacturing.py
```

The readback requires `gerbonara` (version 1.6.3 was used) and a Python interpreter with KiCad's `pcbnew` bindings; use `--pcb-python` if the latter is not `/usr/bin/python3`. The final packaging step checks the readback result and hashes, then includes `FABRICATION_NOTES.txt`, `ALL_FILL_CAP.csv`, `VIP_SUBSET.csv`, and `DO_NOT_FILL.csv` in the Gerber ZIP. Exporting copper alone does not include the complete fabrication-process contract.

`make_preview.py` creates the labelled placement illustration from native KiCad geometry. `render_gerber_readback.py` creates the separate fabrication previews from parsed Gerber and Excellon data. These are different views of the same revision; neither is a photograph of an assembled board.
