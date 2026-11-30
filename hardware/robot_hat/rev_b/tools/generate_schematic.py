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
NAMESPACE = uuid.UUID('40dd6af1-5493-4132-9545-81ab52f35c8e')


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
    parts.append(f'(instances (project {q(NAME)} (path {q("/"+uid(NAME)+"/"+sheet_id)} (reference {q(ref)}) (unit 1)))))')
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
    contents = f'''(kicad_sch (version 20250114) (generator "robot_hat_source") (generator_version "1.0")
      (uuid {q(page_uuid)}) (paper {q(paper)})
      (title_block (title {q(title)}) (date "2026-11-30") (rev "B.0")
        (company "Quadruped Robot Dog") (comment 1 "See validation/VALIDATION.md before fabrication"))
      (lib_symbols {' '.join(libs)})
      {body}
      (sheet_instances (path "/" (page {q(number)})))
      (embedded_fonts no))'''
    path.write_text(dump(parse(contents)) + '\n')


def main():
    design = json.loads((ROOT / 'source/design.json').read_text())
    groups = defaultdict(list)
    for c in design['components']:
        if c.get('schematic', True):
            groups[c['sheet']].append(c)
    OUT.mkdir(exist_ok=True)
    rootbody = [text('ROBOT HAT / REV B', 20, 20, 4), text('17 PWM signals | external servo power | Raspberry Pi 5', 20, 30, 2),
        text('Editable circuit source and component data: source/design.json', 20, 42),
        text('Power: 3S battery -> 5.1 V buck -> reverse-current barrier -> Pi + local regulators', 20, 50),
        text('Control: 40-pin UART / SPI / I2S. USB-C: self-powered MCU service port.', 20, 58),
        text('PWM connectors contain signals only. Existing servo/battery common ground is required.', 20, 66),
        text('Camera CSI and PCIe cables connect to the Pi directly; HAT cutouts provide access.', 20, 74),
        text('Read the validation report and bring-up instructions before connecting a battery.', 20, 82)]
    manifest = []
    for index, (sheet, components) in enumerate(groups.items()):
        sheet_id = uid('sheet:' + sheet)
        filename = f'{index+1:02d}_{sheet}.kicad_sch'
        sx, sy = 25 + (index % 3) * 125, 99 + (index // 3) * 42
        rootbody.append(f'''(sheet (at {sx} {sy}) (size 110 26) (stroke (width 0.254) (type default))
            (fill (color 0 0 0 0)) (uuid {q(sheet_id)})
            (property "Sheetname" {q(sheet.replace('_',' ').title())} (at {sx} {sy-1.27} 0) {ef(1.5, '(justify left bottom)')})
            (property "Sheetfile" {q(filename)} (at {sx} {sy+27.27} 0) {ef(1, '(justify left top)')})
            (instances (project {q(NAME)} (path {q('/'+uid(NAME))} (page {q(index+2)})))))''')
        symbols = {c['symbol']: read_symbol(c['symbol']) for c in components}
        # Components occupy non-overlapping columns. Large ICs first, then passives.
        body = [text(sheet.replace('_',' ').upper(), 15, 15, 3)]
        col = 0
        cursor_y = 38.1
        positions = []
        for c in components:
            pins = symbol_pins(symbols[c['symbol']])
            miny = min(p['y'] for p in pins)
            maxy = max(p['y'] for p in pins)
            needed = max(25.4, maxy-miny+22.86)
            if cursor_y + needed > 267:
                col += 1
                cursor_y = 38.1
            if col > 3:
                raise ValueError(f'Sheet {sheet} too full; split it ({len(components)} components)')
            x = 58.42 + col * 96.52
            y = cursor_y + maxy + 5.08
            rotation = 90 if c['symbol'] in ['Device:R','Device:C','Device:C_Polarized','Device:L','Device:FerriteBead','Device:Fuse'] else 0
            body.append(component(c, symbols[c['symbol']], x, y, sheet_id, rotation))
            manifest.append({'ref': c['ref'], 'uuid': uid('component:'+c['ref']), 'sheet_uuid': sheet_id,
                             'sheet': sheet, 'sheet_file': filename,
                             'path': '/'+uid(NAME)+'/'+sheet_id+'/'+uid('component:'+c['ref'])})
            cursor_y += needed
        write_page(OUT/filename, 'Robot HAT — '+sheet.replace('_', ' ').title(), '\n'.join(body), symbols, uid('page:'+sheet), str(index+2))
    write_page(OUT/(NAME+'.kicad_sch'), 'Robot HAT — System index', '\n'.join(rootbody), {}, uid(NAME), '1')
    (ROOT/'source/schematic_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(f'Wrote {len(groups)+1} KiCad schematic sheets; {len(manifest)} components')


if __name__ == '__main__':
    main()
