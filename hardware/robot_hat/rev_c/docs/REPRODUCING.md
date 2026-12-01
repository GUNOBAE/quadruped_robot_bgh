# Reproducing Rev C

Use KiCad 9.0.2 or later, the standard KiCad symbol/footprint libraries, Python with the `pcbnew` module, and Inkscape only for PNG documentation previews. On the checked Linux installation, `/usr/bin/python3` provides `pcbnew`. Adjust the interpreter for your KiCad installation.

Run the following commands from `hardware/robot_hat/rev_c` in a checkout of this repository.

## Schematics and native PCB

```bash
python3 tools/generate_schematic.py
/usr/bin/python3 tools/build_distribution.py
```

The first command builds the two editable schematics and stable symbol/footprint association paths. The second rebuilds the project-local capacitor footprint, the two routed boards, zone fills, placement metadata, and project settings. A normal rebuild writes the native Rev C files. It never changes Rev B.

To compare in a separate directory without replacing the native boards:

```bash
/usr/bin/python3 tools/build_distribution.py --output-root /tmp/servo-revc-replay
/usr/bin/python3 tools/check_replay.py /tmp/servo-revc-replay
```

Generated UUIDs may differ. The replay checker compares pad/net geometry, track/via geometry, outlines, labels, and filled copper. The builder also regenerates the shared custom footprint from its source definition.

## ERC, DRC, and netlist checks

```bash
kicad-cli sch erc --format json --severity-all --exit-code-violations --output validation/front_erc.json front/kicad/servo_front_rev_c.kicad_sch
kicad-cli sch erc --format json --severity-all --exit-code-violations --output validation/rear_erc.json rear/kicad/servo_rear_rev_c.kicad_sch
kicad-cli pcb drc --format json --all-track-errors --schematic-parity --severity-all --exit-code-violations --output validation/front_pcb_drc.json front/kicad/servo_front_rev_c.kicad_pcb
kicad-cli pcb drc --format json --all-track-errors --schematic-parity --severity-all --exit-code-violations --output validation/rear_pcb_drc.json rear/kicad/servo_rear_rev_c.kicad_pcb
kicad-cli sch export netlist --format kicadxml --output validation/front_netlist.xml front/kicad/servo_front_rev_c.kicad_sch
kicad-cli sch export netlist --format kicadxml --output validation/rear_netlist.xml rear/kicad/servo_rear_rev_c.kicad_sch
/usr/bin/python3 tools/validate_connectivity.py
```

The connectivity checker also reads the frozen Rev B source and PCB in `../rev_b`, verifies its baseline hash, and checks all seventeen original channel assignments. It intentionally ignores only the explicitly no-net GH mechanical hold-down tabs.

## Manufacturing review files and diagrams

```bash
python3 tools/export_review.py
/usr/bin/python3 tools/verify_exports.py
python3 tools/make_board_overview.py
python3 tools/draw_wiring.py
```

The manufacturing exporter uses native KiCad exports and creates top-SMT-only BOM/CPL files, a complete BOM, a separate through-hole list, and explicit centroid corrections. It creates **review** Gerber ZIPs; it does not place an order. Readback verifies pad coordinates/nets, all round drills, SMT designators/body centres, and exported hashes.

`board_only.step` intentionally contains the substrate/holes only. A full populated 3D assembly requires the exact component models and a mechanical verification step. Neither the documentation wiring diagram nor a component-free STEP file is a manufacturing substitute for the native PCB/Gerbers.

Changing a connector, capacitor package, rail partition, mounting position, or source assignment requires regenerating and reviewing the affected schematic, PCB, placement, and manufacturing files. Do not reuse an old passing report with new native-file hashes.
