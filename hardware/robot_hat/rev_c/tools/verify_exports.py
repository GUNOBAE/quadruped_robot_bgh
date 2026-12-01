#!/usr/bin/python3
"""Read generated Gerber pad flashes and Excellon holes back against KiCad.

This intentionally accepts only the KiCad output dialect used by this project.
It is a coordinate/polarity/drill/CPL check, not a general Gerber DFM engine.
"""
from pathlib import Path
from collections import Counter
import csv
import hashlib
import json
import math
import re
import pcbnew as k

ROOT=Path(__file__).resolve().parents[1]

def flashes(path):
    data=path.read_text()
    assert '%FSLAX46Y46*%' in data and '%MOMM*%' in data
    refpin=None;net='';out={}
    for line in data.splitlines():
        if line.startswith('%TO.P,'):
            refpin=tuple(line[6:-2].split(',')[:2])
        elif line.startswith('%TO.N,'):net=line[6:-2]
        elif line=='%TD*%':refpin=None;net=''
        m=re.fullmatch(r'X(-?\d+)Y(-?\d+)D03\*',line)
        if m and refpin and refpin[1]!='MP':
            value=(round(int(m[1])/1e6,6),round(int(m[2])/1e6,6),net)
            if refpin in out:assert out[refpin]==value,f'Duplicate electrical pad flash: {refpin}'
            out[refpin]=value
    return out

def drills(path):
    tools={};selected=None;out=[]
    for line in path.read_text().splitlines():
        m=re.fullmatch(r'T(\d+)C([0-9.]+)',line)
        if m:tools[m[1]]=float(m[2]);continue
        m=re.fullmatch(r'T(\d+)',line)
        if m:selected=tools[m[1]];continue
        if 'G85' in line:raise ValueError('Unexpected slot: extend the explicit readback')
        m=re.fullmatch(r'X(-?[0-9.]+)Y(-?[0-9.]+)',line)
        if m:out.append((round(float(m[1]),3),round(float(m[2]),3),round(selected,3)))
    return Counter(out)

def main():
    reports={}
    for side in ['front','rear']:
        base=ROOT/side;name=f'servo_{side}_rev_c';out=base/'manufacturing'
        boardpath=base/'kicad'/f'{name}.kicad_pcb';board=k.LoadBoard(str(boardpath))
        origin=board.GetDesignSettings().GetAuxOrigin()
        def coord(p):return (k.ToMM(p.x-origin.x),k.ToMM(origin.y-p.y))
        source=json.loads((base/'source/design.json').read_text())
        comps={c['ref']:c for c in source['components']}
        fps={f.GetReference():f for f in board.GetFootprints()}
        expected={}
        pth=[];npth=[]
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                x,y=coord(pad.GetPosition())
                if fp.GetReference() in comps and pad.GetNumber() in comps[fp.GetReference()]['pins']:
                    expected[(fp.GetReference(),pad.GetNumber())]=(round(x,6),round(y,6),pad.GetNetname())
                dx,dy=pad.GetDrillSize().x,pad.GetDrillSize().y
                if dx:
                    assert dx==dy,'Non-round hole needs explicit handling'
                    row=(round(x,3),round(y,3),round(k.ToMM(dx),3))
                    (npth if pad.GetAttribute()==k.PAD_ATTRIB_NPTH else pth).append(row)
        for t in board.GetTracks():
            if isinstance(t,k.PCB_VIA):
                x,y=coord(t.GetPosition());pth.append((round(x,3),round(y,3),round(k.ToMM(t.GetDrill()),3)))
        actual=flashes(out/'gerbers'/f'{name}-F_Cu.gtl')
        actual={p:v for p,v in actual.items() if p in expected}
        assert actual==expected,(side,'top-copper pad-coordinate/net mismatch',set(expected)-set(actual))
        assert drills(out/'gerbers'/f'{name}-PTH.drl')==Counter(pth),side+' plated hole mismatch'
        assert drills(out/'gerbers'/f'{name}-NPTH.drl')==Counter(npth),side+' nonplated hole mismatch'
        with (out/'jlcpcb_cpl_review.csv').open() as f:cpl={row['Designator']:row for row in csv.DictReader(f)}
        with (out/'jlcpcb_bom_review.csv').open() as f:bom=list(csv.DictReader(f))
        wanted={ref for ref,c in comps.items() if c['assembly']=='top_smt'}
        assert wanted==set(cpl)=={r for row in bom for r in row['Designator'].split(',')}
        centres={}
        for ref in sorted(wanted):
            fp=fps[ref];xs=[];ys=[]
            # Derive physical body centre from F.Fab line endpoints, independently
            # of the CPL exporter and its hard-coded local connector correction.
            for item in fp.GraphicalItems():
                if isinstance(item,k.PCB_SHAPE) and item.GetLayer()==k.F_Fab:
                    for p in [item.GetStart(),item.GetEnd()]:
                        x,y=coord(p);xs.append(x);ys.append(y)
            assert xs and ys
            centre=((min(xs)+max(xs))/2,(min(ys)+max(ys))/2)
            c=cpl[ref];given=(float(c['Mid X'].removesuffix('mm')),float(c['Mid Y'].removesuffix('mm')))
            assert math.dist(centre,given)<1e-5,(side,ref,centre,given)
            assert c['Layer']=='Top' and abs(float(c['Rotation'])-fp.GetOrientationDegrees()%360)<1e-6
            centres[ref]={'fabrication_body_centre_mm':centre,'cpl_mm':given}
        manifest=json.loads((out/'export_manifest.json').read_text())
        assert manifest['native_pcb_sha256']==hashlib.sha256(boardpath.read_bytes()).hexdigest()
        for rel,want in manifest['files'].items():
            assert hashlib.sha256((out/rel).read_bytes()).hexdigest()==want,rel+' changed after export'
        reports[side]={'top_copper_electrical_pad_flashes_matched':len(expected),
                       'plated_holes_matched':len(pth),'nonplated_holes_matched':len(npth),
                       'bom_cpl_designators_matched':len(wanted),'cpl_body_centres_matched':centres,
                       'export_manifest_hashes_match':True,'native_pcb_sha256':manifest['native_pcb_sha256']}
    result={'status':'pass','boards':reports,'limits':['Not a general Gerber geometry/DFM parser.',
            'Checks exported electrical pad coordinates/nets, every round drill, SMT designators/body centres and file hashes.',
            'Supplier stackup, panelization, stock and assembly-preview approval remain open.']}
    (ROOT/'validation/export_readback.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({side:{k:v for k,v in report.items() if k!='cpl_body_centres_matched'} for side,report in reports.items()},indent=2))

if __name__=='__main__':main()
