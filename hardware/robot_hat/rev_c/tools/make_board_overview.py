#!/usr/bin/env python3
"""Plot the actual KiCad boards and combine them at the same display scale."""
from pathlib import Path
from xml.etree import ElementTree as ET
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/images';OUT.mkdir(parents=True,exist_ok=True)
NS='http://www.w3.org/2000/svg';ET.register_namespace('',NS)

def tag(name):return '{'+NS+'}'+name
def elem(parent,name,attrib,txt=None):
    e=ET.SubElement(parent,tag(name),{k:str(v) for k,v in attrib.items()})
    if txt is not None:e.text=txt
    return e

def main():
    svg=ET.Element(tag('svg'),{'width':'1600','height':'850','viewBox':'0 0 1600 850'})
    elem(svg,'rect',{'width':1600,'height':850,'fill':'#f4f7fb'})
    group=elem(svg,'g',{'font-family':'DejaVu Sans,Noto Sans CJK KR,sans-serif'})
    elem(group,'text',{'x':48,'y':54,'font-size':20,'fill':'#52667c','font-weight':600},'REV C / ACTUAL KICAD PCB LAYOUTS')
    elem(group,'text',{'x':48,'y':101,'font-size':32,'fill':'#152435','font-weight':700},'Front 10 ports + rear 7 ports. Same pin direction everywhere.')
    hashes={}
    for side,x,width,count in [('front',48,64,10),('rear',892,50,7)]:
        board=ROOT/side/'kicad'/f'servo_{side}_rev_c.kicad_pcb'
        plot=ROOT/'validation'/f'{side}_mechanical_view.svg'
        subprocess.run(['kicad-cli','pcb','export','svg','--output',str(plot),'--layers','F.Cu,F.Silkscreen,F.Fab,Edge.Cuts',
                        '--page-size-mode','2','--exclude-drawing-sheet','--mode-single',str(board)],check=True,stdout=subprocess.DEVNULL)
        src=ET.parse(plot).getroot();vb=[float(v) for v in src.attrib['viewBox'].split()]
        panel=elem(group,'svg',{'x':x,'y':193,'width':vb[2]*11.8,'height':vb[3]*11.8,'viewBox':src.attrib['viewBox']})
        for child in src:panel.append(child)
        elem(group,'text',{'x':x,'y':161,'font-size':26,'fill':'#152435','font-weight':700},f'{side.upper()}  /  {width} × 42 mm  /  {count} ports')
        hashes[side]=hashlib.sha256(board.read_bytes()).hexdigest()
    elem(group,'text',{'x':48,'y':779,'font-size':23,'fill':'#152435','font-weight':600},'Each port: G = GND (square pad, outer edge)   + = drive V+   S = 3.3 V PWM')
    elem(group,'text',{'x':48,'y':814,'font-size':19,'fill':'#52667c'},'Red: top copper. Cream: printed marks. Grey: part outlines. CAD layer plot, not a fabricated-board photograph.')
    output=OUT/'pcb-overview.svg';ET.ElementTree(svg).write(output,encoding='utf-8',xml_declaration=True)
    subprocess.run(['inkscape',str(output),'--export-type=png',f'--export-filename={OUT/"pcb-overview.png"}','--export-width=1600'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    (ROOT/'validation/preview_sources.json').write_text(json.dumps({'native_pcb_sha256':hashes,'source':'KiCad native layer export; same scale for both boards'},indent=2)+'\n')

if __name__=='__main__':main()
