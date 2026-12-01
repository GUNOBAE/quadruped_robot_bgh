#!/usr/bin/python3
"""Cross-check independent KiCad XML netlists and native pads against Rev B."""
from pathlib import Path
import hashlib
import json
import math
import xml.etree.ElementTree as ET
import pcbnew as k

ROOT=Path(__file__).resolve().parents[1]
MAIN=ROOT.parent/'rev_b'
BASELINE_SHA256='eeeceb920d5cfa37a9331faa7a6eb1a2f85b8ad674011e4e6a4a34e542653ec3'

def main():
    mainboard=MAIN/'kicad/robot_hat_rev_b.kicad_pcb'
    mainsha=hashlib.sha256(mainboard.read_bytes()).hexdigest()
    assert mainsha==BASELINE_SHA256,'Main PCB differs from the frozen Rev B'
    msrc={c['ref']:c for c in json.loads((MAIN/'source/design.json').read_text())['components']}
    results={};checked=0
    for side,count in [('front',10),('rear',7)]:
        base=ROOT/side;name=f'servo_{side}_rev_c'
        board=k.LoadBoard(str(base/'kicad'/f'{name}.kicad_pcb'))
        src=json.loads((base/'source/design.json').read_text())
        components={c['ref']:c for c in src['components']}
        source_pins={(ref,str(n)):net for ref,c in components.items() for n,net in c['pins'].items()}
        netlist=ET.parse(ROOT/'validation'/f'{side}_netlist.xml').getroot()
        xmlpins={(node.attrib['ref'],node.attrib['pin']):net.attrib['name'] for net in netlist.findall('./nets/net') for node in net.findall('node')}
        assert source_pins==xmlpins, f'{side}: source/XML mismatch'
        fps={fp.GetReference():fp for fp in board.GetFootprints()}
        pcbpins={}
        for ref in components:
            fp=fps[ref]
            for pad in fp.Pads():
                # JST GH hold-down tabs are deliberately unconnected mechanical
                # pads named MP. They have no schematic pin or electrical net.
                if pad.GetNumber()=='MP':
                    assert not pad.GetNetname(),f'{ref}: mechanical tab has a net'
                    continue
                if pad.GetNumber():pcbpins[(ref,pad.GetNumber())]=pad.GetNetname()
        assert source_pins==pcbpins, f'{side}: source/native-pad mismatch'
        ports=[c for c in components.values() if c.get('joint')]
        assert len(ports)==count
        geom=[]
        for i,c in enumerate(ports):
            assert c['pins']['1']=='GND'
            assert c['pins']['2']==('VLEG' if i<6 else 'VAUX')
            upstream=msrc[c['upstream_connector']]['pins'][str(c['upstream_pin'])]
            assert c['pins']['3']==upstream
            assert components[c['upstream_connector']]['pins'][str(c['upstream_pin'])]==upstream
            pads={p.GetNumber():p for p in fps[c['ref']].Pads()}
            xy={n:(k.ToMM(p.GetPosition().x),k.ToMM(p.GetPosition().y)) for n,p in pads.items()}
            for a,b in [('1','2'),('2','3')]:
                assert abs(math.dist(xy[a],xy[b])-2.54)<1e-5
            assert abs(xy['1'][0]-xy['3'][0])<1e-5
            assert xy['1'][1]>xy['2'][1]>xy['3'][1],f'{side}:{c["ref"]} GND not towards bottom edge'
            assert pads['1'].GetShape()==k.PAD_SHAPE_RECT
            geom.append({'ref':c['ref'],'joint':c['joint'],'pads_mm':xy,'upstream':c['upstream_connector']+'.'+str(c['upstream_pin'])})
        for a,b in zip(geom,geom[1:]):
            assert abs(b['pads_mm']['1'][0]-a['pads_mm']['1'][0]-5.08)<1e-5
        for ref,net in [('J90','VLEG'),('J91','VAUX')]:
            assert components[ref]['pins']=={'1':net,'2':'GND'}
        assert board.FindNet('VLEG').GetNetCode()!=board.FindNet('VAUX').GetNetCode()
        for ref in ['J2','J3'] if side=='front' else ['J4']:
            assert all(n.startswith('PWM_') for n in components[ref]['pins'].values())
        checked+=len(source_pins)
        results[side]={'electrical_pins_checked':len(source_pins),'servo_ports':len(ports),
                       'all_source_xml_pcb_pins_match':True,'rev_b_upstream_map_matches':True,
                       'positive_rails_have_distinct_nets':True,'all_ports_gnd_vplus_pwm':True,
                       'all_ports_same_orientation':True,'header_pitch_mm':2.54,'port_spacing_mm':5.08,
                       'native_pcb_sha256':hashlib.sha256((base/'kicad'/f'{name}.kicad_pcb').read_bytes()).hexdigest(),
                       'ports':geom}
    report={'main_rev_b_unchanged':True,'main_pcb_sha256':mainsha,'electrical_pins_checked':checked,
            'servo_ports_checked':17,'boards':results,
            'limits':['Net assignment is not proof of thermal rating.','Read final DRC for geometric connectivity and clearances.',
                      'Factory plug dimensions, polarity, supplied voltage and current limits require actual hardware checks.']}
    (ROOT/'validation/connectivity.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='boards'},indent=2))

if __name__=='__main__':main()
