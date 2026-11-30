#!/usr/bin/env python3
"""Package checked fabrication data and mandatory via-treatment instructions."""
from pathlib import Path
import hashlib
import json
import shutil
import zipfile

ROOT=Path(__file__).resolve().parents[1]
NAME='robot_hat_rev_b'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    out=ROOT/'manufacturing';checkdir=ROOT/'validation/manufacturing_readback'
    report=json.loads((checkdir/'manufacturing_readback.json').read_text())
    board=ROOT/'kicad'/f'{NAME}.kicad_pcb'
    if report['status']!='PASS' or report['board_sha256']!=sha(board):
        raise SystemExit('Run the complete manufacturing readback on this exact board first.')
    for name,digest in report['input_hashes'].items():
        path=Path(name)
        if not path.is_absolute():path=ROOT/path
        if sha(path)!=digest:
            raise SystemExit('Readback input changed: '+name)
    fill=report['drills']['all_fill_cap_count'];vip=report['drills']['via_in_pad_subset_count']
    keep=report['drills']['do_not_fill_count'];smt=report['assembly']['smt_instances_per_board']
    bom_rows=report['assembly']['bom_rows']
    for entry in report['gerber_layers']+report['drills']['files']:
        if sha(out/'gerbers'/entry['file'])!=entry['sha256']:
            raise SystemExit('Fabrication data changed after readback: '+entry['file'])
    for name in ['ALL_FILL_CAP.csv','VIP_SUBSET.csv','DO_NOT_FILL.csv']:
        shutil.copyfile(checkdir/name,out/name)
    notes=f'''QUADRUPED ROBOT CONTROLLER - REV B.0
FABRICATION AND ASSEMBLY INSTRUCTIONS

ORDER TARGET: fabricate 5 PCBs; assemble 2 PCBs, TOP SMT only.
BOARD: 75.000 x 56.500 mm finished outline with the supplied cutouts.
4 copper layers: F.Cu / In1.Cu / In2.Cu / B.Cu.
FR-4, 1.6 mm nominal; outer copper 1 oz, inner copper 0.5 oz.
Green solder mask, white silkscreen, ENIG finish.
Reference stackup: JLC04161H-7628; confirm the actual stackup in the quote.

REQUIRED VIA PROCESS: epoxy fill, planarize, and copper-cap ALL electrical
through-via holes listed in ALL_FILL_CAP.csv ({fill} holes for this revision).
Ordinary solder-mask tenting is NOT an equivalent process.
The {vip} holes intersecting SMT lands/paste are identified in VIP_SUBSET.csv.
Nine U10 exposed-pad thermal holes are PTH footprint pads and carry
ComponentDrill metadata in Excellon. They MUST ALSO be filled and capped.
Keep every hole/slot in DO_NOT_FILL.csv OPEN ({keep} features):
40 J1 contacts, 2 J10 contacts, 4 plated USB shell slots, and 6 NPTH holes.
Do not fill connector holes or mechanical holes.
Use the enumerated coordinates, not the ViaDrill/ComponentDrill label alone.

Coordinate origin: lower-left of the 75 x 56.5 mm board envelope.
Gerber, drill, and assembly coordinates share this origin. Units: mm.
The CSV lists include both native PCB and exported plot coordinates.

SMT POPULATION: use jlcpcb_bom.csv and jlcpcb_cpl.csv together.
{smt} fitted SMT parts per assembled board, grouped into {bom_rows} BOM rows.
Verify exact MPN/package matches and package-model rotations in the
assembly preview. Pay attention to all IC pin-1 marks, L10 orientation,
diodes/LED, USB-C and keyed JST connectors.
J1 and J10 are MANUAL parts; do not add them to top SMT placement.
J1 is the Pi-facing underside socket. Test pads and mounting holes are
PCB features, not fitted components.

PANEL/HANDLING: the finished board's 56.5 mm dimension is below the
published 70 mm Standard PCBA handling minimum. Add manufacturer-reviewed
rails/panelization. Two 5 mm rails give only 66.5 mm and are insufficient.
Two 8 mm rails would give 72.5 mm, subject to manufacturer panel review.
Keep breakaway tabs clear of connector access and camera/PCIe cutouts.
Manufacturer-added tooling and fiducials require placement review.

RELEASE STATE: native CAD and independent export checks passed.
Supplier DFM, assembly preview, process acceptance and live quote remain
to be reviewed. No order has been submitted by generation of these files.
See validation/VALIDATION.md and docs/MANUFACTURING.md in the repository.
'''
    (out/'FABRICATION_NOTES.txt').write_text(notes)
    with zipfile.ZipFile(out/f'{NAME}_gerbers.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for file in sorted((out/'gerbers').iterdir()):
            if file.is_file():archive.write(file,file.name)
        for name in ['FABRICATION_NOTES.txt','ALL_FILL_CAP.csv','VIP_SUBSET.csv','DO_NOT_FILL.csv']:
            archive.write(out/name,name)
    manifest=json.loads((out/'export_manifest.json').read_text())
    manifest.update({'board_sha256':sha(board),'fabrication_notes_in_archive':True,
                     'via_fill_cap_holes':fill,'via_in_pad_subset':vip,'keep_open_holes_slots':keep,
                     'manufacturing_readback':'../validation/manufacturing_readback/manufacturing_readback.json'})
    manifest['files']={p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='export_manifest.json'}
    (out/'export_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'archive':str(out/f'{NAME}_gerbers.zip'),'process_lists_included':True,'board_sha256':sha(board)},indent=2))

if __name__=='__main__':main()
