#!/usr/bin/python3
"""Independently compare reviewed circuit data, KiCad netlist and PCB pads.

This check caught a symbol-rotation defect during generation. ERC by itself
cannot determine that a common power net has the intended topology.
"""
from pathlib import Path
import json
import hashlib
import sys
import xml.etree.ElementTree as ET
import pcbnew

ROOT=Path(__file__).resolve().parents[1]


def main():
    data=json.loads((ROOT/'source/design.json').read_text())
    circuit=[c for c in data['components'] if c.get('footprint')]
    tree=ET.parse(ROOT/'validation/netlist.xml');nets={}
    for net in tree.findall('.//nets/net'):
        for pin in net.findall('node'):nets[(pin.attrib['ref'],pin.attrib['pin'])]=net.attrib['name']
    board=pcbnew.LoadBoard(str(ROOT/'kicad/robot_hat_rev_b.kicad_pcb'))
    footprints={f.GetReference():f for f in board.GetFootprints()}
    failures=[];checks=0
    for c in circuit:
        fp=footprints.get(c['ref'])
        if fp is None:failures.append({'reference':c['ref'],'issue':'missing PCB footprint'});continue
        fp_id=fp.GetFPID();actual_id=str(fp_id.GetLibNickname())+':'+str(fp_id.GetLibItemName())
        if actual_id!=c['footprint']:
            failures.append({'reference':c['ref'],'issue':'footprint identity mismatch','actual':actual_id,'expected':c['footprint']})
        pads={}
        for pad in fp.Pads():pads.setdefault(pad.GetNumber(),[]).append(pad.GetNetname())
        for pin,expected in c['pins'].items():
            checks+=1
            schematic=nets.get((c['ref'],pin))
            if schematic and schematic.startswith('unconnected-'):schematic=None
            actual=pads.get(pin,[])
            if expected!=schematic or not actual or any((n or None)!=expected for n in actual):
                failures.append({'reference':c['ref'],'pin':pin,'expected':expected,'schematic':schematic,'pcb':actual})
    expected_corners={'1':(108.37,105.27),'2':(108.37,102.73),'39':(156.63,105.27),'40':(156.63,102.73)}
    for pad in footprints['J1'].Pads():
        if pad.GetNumber() in expected_corners:
            target=expected_corners[pad.GetNumber()];p=pad.GetPosition()
            if abs(pcbnew.ToMM(p.x)-target[0])>.001 or abs(pcbnew.ToMM(p.y)-target[1])>.001:
                failures.append({'reference':'J1','pin':pad.GetNumber(),'issue':'header handedness/position mismatch'})
    declared={c['ref'] for c in circuit}
    for ref,fp in footprints.items():
        if ref not in declared and not fp.IsBoardOnly():failures.append({'reference':ref,'issue':'undeclared PCB component'})
    result={'physical_components':len(circuit),'physical_pin_checks':checks,
            'header_corner_check':'pass' if not any(x['reference']=='J1' for x in failures) else 'fail',
            'files_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'source/design.json',ROOT/'validation/netlist.xml',ROOT/'kicad/robot_hat_rev_b.kicad_pcb']},
            'failures':failures,'passed':not failures}
    (ROOT/'validation/connectivity.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    return bool(failures)


if __name__=='__main__':sys.exit(main())
