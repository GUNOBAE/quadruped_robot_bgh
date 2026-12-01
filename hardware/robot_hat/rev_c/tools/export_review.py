#!/usr/bin/env python3
"""Export KiCad fabrication/assembly REVIEW data for both passive distributors.

No purchasing or order submission. Native board coordinates and footprint
orientations are authoritative; the GH body-centre offset is explicit below.
"""
from pathlib import Path
from collections import defaultdict
import csv
import hashlib
import json
import math
import re
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]
PARTS={
    'SM06B-GHS-TB(LF)(SN)':'C133065',
    'SM04B-GHS-TB(LF)(SN)':'C189895',
    'SM07B-GHS-TB(LF)(SN)':'C495552',
    '16SVPK220M':'C542293',
    'CL10B104KA8NNNC':'C1590',
}

def run(args):
    subprocess.run(['kicad-cli']+args,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)

def natural(s): return [int(x) if x.isdigit() else x for x in re.split(r'(\d+)',s)]

def csvout(path,columns,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(columns);w.writerows(rows)

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    reports={}
    for side in ['front','rear']:
        base=ROOT/side;name=f'servo_{side}_rev_c'
        board=base/'kicad'/f'{name}.kicad_pcb';sch=board.with_suffix('.kicad_sch')
        out=base/'manufacturing';gerbers=out/'gerbers';gerbers.mkdir(parents=True,exist_ok=True)
        run(['pcb','export','gerbers','--output',str(gerbers)+'/', '--use-drill-file-origin','--subtract-soldermask',
             '--layers','F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts',str(board)])
        run(['pcb','export','drill','--output',str(gerbers)+'/', '--format','excellon',
             '--excellon-units','mm','--excellon-separate-th','--drill-origin','plot',str(board)])
        run(['pcb','export','pos','--output',str(out/'kicad_positions.csv'),'--format','csv','--units','mm','--use-drill-file-origin',str(board)])
        run(['sch','export','pdf','--output',str(out/'schematic.pdf'),str(sch)])
        run(['pcb','export','pdf','--output',str(out/'assembly_top.pdf'),'--layers','F.Fab,F.Silkscreen,Edge.Cuts',str(board)])
        run(['pcb','export','step','--output',str(out/'board_only.step'),'--force','--board-only','--grid-origin',str(board)])
        data=json.loads((base/'source/design.json').read_text())
        comps=data['components'];smt=[c for c in comps if c['assembly']=='top_smt']
        groups=defaultdict(list)
        for c in smt:
            code=c.get('lcsc') or PARTS.get(c['mpn'])
            if not code:raise ValueError('No verified catalogue identifier for '+c['mpn'])
            groups[(c['value'],c['footprint'],code,c['mpn'])].append(c['ref'])
        bom=[]
        for (v,fp,code,mpn),refs in groups.items():
            bom.append([v,','.join(sorted(refs,key=natural)),fp.split(':')[-1],code])
        bom.sort(key=lambda x:natural(x[1].split(',')[0]))
        csvout(out/'jlcpcb_bom_review.csv',['Comment','Designator','Footprint','LCSC Part #'],bom)
        with (out/'kicad_positions.csv').open() as f:pos={r['Ref']:r for r in csv.DictReader(f)}
        cpl=[];corrections=[]
        for c in sorted(smt,key=lambda c:natural(c['ref'])):
            p=pos[c['ref']];assert p['Side']=='top'
            dy=.425 if c['mpn'].startswith('SM0') and '-GHS-' in c['mpn'] else 0.0
            angle=math.radians(float(p['Rot']))
            x=float(p['PosX'])+dy*math.sin(angle)
            y=float(p['PosY'])-dy*math.cos(angle)
            cpl.append([c['ref'],f'{x:.6f}mm',f'{y:.6f}mm','Top',f'{float(p["Rot"])%360:.3f}'])
            corrections.append({'ref':c['ref'],'local_x_mm':0,'local_y_mm':dy,
                                'reason':'GH housing centre, Y=(-1.60+2.45)/2' if dy else 'Footprint origin at component body centre',
                                'mpn':c['mpn'],'footprint':c['footprint']})
        csvout(out/'jlcpcb_cpl_review.csv',['Designator','Mid X','Mid Y','Layer','Rotation'],cpl)
        cols=['Reference','Value','Manufacturer','MPN','LCSC','Footprint','Assembly','Notes']
        rows=[[c['ref'],c['value'],c.get('manufacturer',''),c.get('mpn',''),c.get('lcsc') or PARTS.get(c['mpn'],''),c['footprint'],c['assembly'],c.get('notes','')] for c in sorted(comps,key=lambda c:natural(c['ref']))]
        csvout(out/'master_bom.csv',cols,rows)
        csvout(out/'through_hole_parts.csv',cols,[r for r in rows if r[6]=='hand'])
        (out/'centroid_corrections.json').write_text(json.dumps(corrections,indent=2)+'\n')
        notes=f'''SERVO DISTRIBUTION REV C / {side.upper()} / ENGINEERING REVIEW ONLY
Native PCB SHA256: {sha(board)}
4 copper layers; FR4 1.6 mm; outer copper 2 oz, inner copper 1 oz.
Use the plotted outline and separate plated/non-plated Excellon files.
No impedance-controlled routing is required for these low-speed passive links.
Confirm finished stackup, copper thickness, soldermask, panelization and stencil.
Servo headers and Phoenix power terminals are THROUGH-HOLE operations.
The included top-SMT BOM/CPL excludes those parts. Purchase/assembly not ordered.
Verify positive capacitor orientation and connector pin 1 in the assembly preview.
Do not apply battery voltage. External protected/regulated SERVO supplies only.
VLEG and VAUX remain separate. Head servo models and supply ratings are unresolved.
Inspect actual factory plugs, cable polarity, enclosure fit and current capacity.
CAD checks do not certify thermal or simultaneous-servo performance.
See ../../docs/MANUFACTURING.md and ../../validation/VALIDATION.md.
'''
        (gerbers/'FABRICATION_REVIEW_NOTES.txt').write_text(notes)
        zipfile_path=out/f'{name}_gerbers_REVIEW.zip'
        with zipfile.ZipFile(zipfile_path,'w',zipfile.ZIP_DEFLATED) as z:
            for p in sorted(gerbers.iterdir()):
                if p.is_file():z.write(p,p.name)
        assert {c['ref'] for c in smt}=={r[0] for r in cpl}=={ref for row in bom for ref in row[1].split(',')}
        report={'variant':side,'status':'engineering_review_not_released',
                'native_pcb_sha256':sha(board),'native_schematic_sha256':sha(sch),
                'electrical_components':len(comps),'top_smt_components':len(smt),
                'through_hole_components':len(comps)-len(smt),'bom_cpl_designators_match':True,
                'stock_and_assembly_availability_confirmed':False,'assembly_preview_reviewed':False,
                'order_submitted':False,'files':{str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='export_manifest.json'}}
        (out/'export_manifest.json').write_text(json.dumps(report,indent=2)+'\n')
        reports[side]={k:v for k,v in report.items() if k!='files'}
    print(json.dumps(reports,indent=2))

if __name__=='__main__':main()
