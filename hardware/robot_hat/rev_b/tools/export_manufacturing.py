#!/usr/bin/env python3
"""Export reviewable JLCPCB manufacturing files from one KiCad revision.

KiCad is the authority for plotted copper and placement coordinates. Assembly
selection and exact sourcing are taken from the reviewed source/design.json.
The export does not submit an order or certify the prototype electrically.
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
NAME='robot_hat_rev_b'


def run(args):
    subprocess.run(['kicad-cli']+args,check=True)


def natural(s):return [int(x) if x.isdigit() else x for x in re.split(r'(\d+)',s)]


def write_csv(path,columns,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(columns);w.writerows(rows)


def main():
    out=ROOT/'manufacturing';out.mkdir(exist_ok=True)
    gerbers=out/'gerbers';gerbers.mkdir(exist_ok=True)
    board=ROOT/'kicad'/f'{NAME}.kicad_pcb';schematic=board.with_suffix('.kicad_sch')
    run(['pcb','export','gerbers','--output',str(gerbers)+'/', '--use-drill-file-origin', '--subtract-soldermask', '--layers',
         'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts',str(board)])
    run(['pcb','export','drill','--output',str(gerbers)+'/', '--format','excellon',
         '--excellon-units','mm','--excellon-separate-th','--drill-origin','plot',str(board)])
    run(['pcb','export','pos','--output',str(out/'kicad_positions.csv'),'--format','csv','--units','mm','--use-drill-file-origin',str(board)])
    run(['sch','export','pdf','--output',str(out/'schematic.pdf'),str(schematic)])
    run(['pcb','export','pdf','--output',str(out/'assembly_top.pdf'),'--layers','F.Fab,Edge.Cuts',str(board)])
    run(['pcb','export','step','--output',str(out/'board_only.step'),'--force','--board-only','--grid-origin',str(board)])
    data=json.loads((ROOT/'source/design.json').read_text())
    physical=[c for c in data['components'] if c.get('footprint')]
    selected=[c for c in physical if c['assembly']=='top_smt' and not c.get('dnp')]
    missing=[c['ref'] for c in selected if not c.get('mpn') or not c.get('lcsc')]
    if missing:raise ValueError('Unsourced populated components: '+str(missing))
    grouping=defaultdict(list)
    for c in selected:grouping[(c['value'],c['footprint'],c['lcsc'],c['mpn'])].append(c['ref'])
    bom=[]
    for (v,fp,lcsc,mpn),refs in grouping.items():
        bom.append([v,','.join(sorted(refs,key=natural)),fp.split(':')[-1],lcsc])
    bom.sort(key=lambda row:natural(row[1].split(',')[0]))
    write_csv(out/'jlcpcb_bom.csv',['Comment','Designator','Footprint','LCSC Part #'],bom)
    with (out/'kicad_positions.csv').open() as f:positions={row['Ref']:row for row in csv.DictReader(f)}
    offsets=json.loads((ROOT/'source/cpl_offsets.json').read_text())
    cpl=[]
    for c in sorted(selected,key=lambda c:natural(c['ref'])):
        p=positions[c['ref']]
        if p['Side']!='top':raise ValueError('Unexpected assembly side: '+c['ref'])
        offset=offsets.get(c['ref'],{})
        if offset and (offset['mpn']!=c['mpn'] or offset['footprint']!=c['footprint']):
            raise ValueError('Centroid correction belongs to a different part: '+c['ref'])
        dx,dy=offset.get('local_x',0),offset.get('local_y',0)
        angle=math.radians(float(p['Rot']))
        # KiCad local Y points down; exported CPL Y points up from the aux origin.
        x=float(p['PosX'])+dx*math.cos(angle)+dy*math.sin(angle)
        y=float(p['PosY'])+dx*math.sin(angle)-dy*math.cos(angle)
        cpl.append([c['ref'],f'{x:.4f}mm',f'{y:.4f}mm','Top',f'{float(p["Rot"])%360:.3f}'])
    write_csv(out/'jlcpcb_cpl.csv',['Designator','Mid X','Mid Y','Layer','Rotation'],cpl)
    detailed=[];manual=[]
    for c in sorted(physical,key=lambda c:natural(c['ref'])):
        row=[c['ref'],c['value'],c.get('manufacturer',''),c.get('mpn',''),c.get('lcsc',''),c['footprint'],c['assembly'],c.get('notes','')]
        detailed.append(row)
        if c['assembly']=='hand':manual.append(row)
    columns=['Reference','Value','Manufacturer','MPN','LCSC','Footprint','Assembly','Notes']
    write_csv(out/'master_bom.csv',columns,detailed)
    write_csv(out/'manual_parts.csv',columns,manual)
    with zipfile.ZipFile(out/f'{NAME}_gerbers.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(gerbers.iterdir()):
            if file.is_file():archive.write(file,file.name)
    report={'revision':'B.0','fabrication_quantity':5,'assembly_quantity':2,
            'physical_components':len(physical),'smt_components_per_board':len(selected),
            'smt_bom_rows':len(bom),'manual_components':[c['ref'] for c in physical if c['assembly']=='hand'],
            'bom_cpl_designators_match':set(p[0] for p in cpl)=={r for row in bom for r in row[1].split(',')},
            'order_submitted':False,'validation_report':'../validation/VALIDATION.md',
            'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file() and p.name!='export_manifest.json'}}
    (out/'export_manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='files'},indent=2))


if __name__=='__main__':main()
