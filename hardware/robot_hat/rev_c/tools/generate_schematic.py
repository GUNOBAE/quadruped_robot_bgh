#!/usr/bin/env python3
"""Generate editable hierarchical KiCad 9 schematics from reviewed pin tables.

The circuit source is source/design.json. Every pin is assigned a net or an
explicit no-connect. Each sheet uses global net labels; pin tables and exported
netlists can therefore be audited independently of the drawing layout.
"""
from pathlib import Path
from collections import defaultdict
import copy
import json
import math
import re
import uuid
from sexpr import parse, dump, child, children, value, Quoted as Q

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'kicad'
LIB = ROOT / 'libraries'
NAME = 'robot_hat_rev_b'
NAMESPACE = uuid.UUID('d91cb43a-d465-42ec-9a73-10935d2d846c')


def uid(s):
    return str(uuid.uuid5(NAMESPACE, s))


def q(s):
    return json.dumps(str(s), ensure_ascii=False)


def ef(size=1.0, extra=''):
    return f'(effects (font (size {size} {size})) {extra})'


def prop(name, val, x, y, hide=False, angle=0, justify_left=False):
    extra = "(hide yes)" if hide else ("(justify left)" if justify_left else "")
    return f'(property {q(name)} {q(val)} (at {x} {y} {angle}) {ef(1.1, extra)})'


_libs = {}


def read_symbol(lib_id):
    libname, symname = lib_id.split(':', 1)
    if libname not in _libs:
        path = (LIB / (libname + '.kicad_sym'))
        if not path.exists():
            path = Path('/usr/share/kicad/symbols') / (libname + '.kicad_sym')
        _libs[libname] = {str(s[1]): s for s in children(parse(path.read_text()), 'symbol')}
    symbol = copy.deepcopy(_libs[libname][symname])
    extends = value(symbol, 'extends')
    if extends:
        base = read_symbol(libname + ':' + extends)
        base_name = base[1]
        for sub in children(base, 'symbol'):
            sub[1] = Q(str(sub[1]).replace(str(base_name) + '_', symname + '_', 1))
        override_props = {str(p[1]): p for p in children(symbol, 'property')}
        base = [n for n in base if not (isinstance(n, list) and n[0] == 'property' and str(n[1]) in override_props)]
        base.extend(override_props.values())
        base[1] = Q(symname)
        symbol = base
    return symbol


def symbol_pins(symbol):
    result = []
    for sub in children(symbol, 'symbol'):
        for pin in children(sub, 'pin'):
            at = child(pin, 'at')
            result.append(dict(number=str(value(pin, 'number')), name=str(value(pin, 'name')),
                               kind=pin[1], x=float(at[1]), y=float(at[2]), angle=int(at[3])))
    return result


def text(txt, x, y, size=1.5):
    return f'(text {q(txt)} (at {x} {y} 0) {ef(size, "(justify left top)")} (uuid {q(uid(f"text:{txt}:{x}:{y}"))}))'


def component(c, symbol, x, y, sheet_id, rotation=0):
    ref = c['ref']
    sym_uuid = uid('component:' + ref)
    parts = [f'(symbol (lib_id {q(c["symbol"])}) (at {x} {y} {rotation}) (unit 1) (exclude_from_sim no) (in_bom {"no" if ref.startswith("#") else "yes"}) (on_board {"no" if ref.startswith("#") else "yes"}) (dnp {"yes" if c.get("dnp") else "no"}) (uuid {q(sym_uuid)})']
    pins = symbol_pins(symbol)
    a = math.radians(rotation)
    bounds = [-p['x']*math.sin(a)-p['y']*math.cos(a) for p in pins] or [0]
    top = y + min(bounds) - 7.62
    vertical_pins = any((p['angle'] + rotation) % 180 == 90 for p in pins)
    pxprop = x + 15.24 if vertical_pins else x
    parts += [prop('Reference', ref, pxprop, top, angle=rotation%180, justify_left=vertical_pins), prop('Value', c['value'], pxprop, top + 2.54, angle=rotation%180, justify_left=vertical_pins)]
    parts += [prop('Footprint', c.get('footprint', ''), x, y, True), prop('Datasheet', c.get('datasheet', ''), x, y, True)]
    for key, src in [('MPN', 'mpn'), ('Manufacturer', 'manufacturer'), ('LCSC', 'lcsc'), ('Assembly', 'assembly')]:
        parts.append(prop(key, c.get(src, ''), x, y, True))
    for pin in pins:
        parts.append(f'(pin {q(pin["number"])} (uuid {q(uid(ref+":"+pin["number"]))}))')
    parts.append(f'(instances (project {q(NAME)} (path {q("/"+uid(NAME))} (reference {q(ref)}) (unit 1)))))')
    output = ['\n'.join(parts)]
    provided = set(c['pins'])
    actual = set(p['number'] for p in pins)
    if provided - actual:
        raise ValueError(f'{ref}: unknown symbol pins {provided - actual}')
    if actual - provided:
        raise ValueError(f'{ref}: unspecified pins {actual - provided}')
    for p in pins:
        # KiCad library y-axis is opposite to the schematic page y-axis.
        a = math.radians(rotation)
        px = round(x + p['x'] * math.cos(a) - p['y'] * math.sin(a), 5)
        py = round(y + p['x'] * -math.sin(a) - p['y'] * math.cos(a), 5)
        net = c['pins'].get(p['number'])
        if net is None:
            output.append(f'(no_connect (at {px} {py}) (uuid {q(uid(ref+":nc:"+p["number"]))}))')
            continue
        angle = (p['angle'] + rotation) % 360
        # Pin angle points from electrical endpoint into its body.
        ext = 5.08
        ex = round(px - math.cos(math.radians(angle)) * ext, 5)
        ey = round(py + math.sin(math.radians(angle)) * ext, 5)
        output.append(f'(wire (pts (xy {px} {py}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid {q(uid(ref+":wire:"+p["number"]))}))')
        # A local label is sufficient within a sheet; global names must cross sheets.
        labelangle = 90 if angle in (90, 270) else 0
        justify = '(justify right)' if angle in (0, 90) else '(justify left)'
        output.append(f'(global_label {q(net)} (shape passive) (at {ex} {ey} {labelangle}) {ef(0.9, justify)} (uuid {q(uid(ref+":label:"+p["number"]))}) (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {ex} {ey} {labelangle}) {ef(0.8,"(hide yes)")}))')
    return '\n'.join(output)


def write_page(path, title, body, symbols, page_uuid, number, paper='A3'):
    libs = []
    for lib_id in sorted(symbols):
        sym = copy.deepcopy(symbols[lib_id])
        sym[1] = Q(lib_id)
        libs.append(dump(sym))
    contents = f'''(kicad_sch (version 20250114) (generator "servo_distribution_source") (generator_version "1.0")
      (uuid {q(page_uuid)}) (paper {q(paper)})
      (title_block (title {q(title)}) (date "2026-12-01") (rev "C.0")
        (company "Quadruped Robot Dog") (comment 1 "PROTOTYPE - see ../../validation/VALIDATION.md"))
      (lib_symbols {' '.join(libs)})
      {body}
      (sheet_instances (path "/" (page {q(number)})))
      (embedded_fonts no))'''
    path.write_text(dump(parse(contents)) + '\n')



def main():
    global NAME
    for side in ['front','rear']:
        NAME=f'servo_{side}_rev_c'
        base=ROOT/side
        out=base/'kicad';out.mkdir(parents=True,exist_ok=True)
        data=json.loads((base/'source/design.json').read_text())
        components=data['components']
        # Power and signal inputs occupy the left half; named servo ports the right.
        inputs=[c for c in components if not c.get('joint')]
        outputs=[c for c in components if c.get('joint')]
        symbols={c['symbol']:read_symbol(c['symbol']) for c in components}
        body=[text(f'SERVO DISTRIBUTION / {side.upper()} / REV C',15,13,3),
              text('Passive distribution: drive V+ and 3.3 V PWM are separate nets.',15,23,1.5),
              text('GND reference comes through the external power wiring. GH links contain PWM only.',15,30,1.5),
              text('VLEG and VAUX are independent external inputs; no regulator or rail-joining jumper.',15,37,1.5)]
        manifest=[]
        for group,cols in [(inputs,[58.42,154.94]),(outputs,[251.46,347.98])]:
            for index,c in enumerate(group):
                col=index//5;row=index%5
                if col>=len(cols):raise ValueError('Too many components in column group')
                x,y=cols[col],71.12+row*40.64
                rotation=90 if c['symbol'] in ['Device:R','Device:C','Device:C_Polarized'] else 0
                body.append(component(c,symbols[c['symbol']],x,y,uid(NAME),rotation))
                manifest.append({'ref':c['ref'],'uuid':uid('component:'+c['ref']),
                                 'path':'/'+uid(NAME)+'/'+uid('component:'+c['ref']),
                                 'sheet_file':NAME+'.kicad_sch'})
        body.extend([text('PORT: pin 1 GND | pin 2 rated servo V+ | pin 3 PWM. Check the actual factory plug.',15,270,1.3),
                     text('Fusing, rail settings, connector polarity, temperature rise and simultaneous-load tests are required.',15,277,1.3)])
        write_page(out/(NAME+'.kicad_sch'),f'Servo distribution - {side}','\n'.join(body),symbols,uid(NAME),'1')
        (base/'source/schematic_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
        print(side,len(components),'components',sum(len(c['pins']) for c in components),'pins')

if __name__=='__main__':main()
