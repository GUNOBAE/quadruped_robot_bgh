#!/usr/bin/env python3
"""Combine audited circuit blocks and emit project-local symbols/libraries."""
from pathlib import Path
import json
import re
import shutil
import sys
from generate_schematic import q, ef, read_symbol, symbol_pins

ROOT = Path(__file__).resolve().parents[1]


def custom_symbol(name, definition):
    pins = list(definition['pins'].items())
    half = (len(pins)+1)//2
    rows = max(half, len(pins)-half)
    height = (rows+1)*2.54/2
    width = 15.24 if rows > 8 else 12.7
    body = [f'(symbol {q(name)} (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
            f'(property "Reference" "U" (at 0 {height+2.54} 0) {ef()})',
            f'(property "Value" {q(name)} (at 0 {height+5.08} 0) {ef()})',
            f'(property "Footprint" {q(definition.get("footprint", ""))} (at 0 0 0) {ef(1,"(hide yes)")})',
            f'(symbol {q(name+"_0_1")} (rectangle (start {-width} {height}) (end {width} {-height}) (stroke (width 0.254) (type default)) (fill (type background))))',
            f'(symbol {q(name+"_1_1")}']
    for i, (number, p) in enumerate(pins):
        left = i < half
        idx = i if left else i-half
        y = ((rows-1)/2 - idx)*2.54
        x = -width-5.08 if left else width+5.08
        angle = 0 if left else 180
        body.append(f'(pin {p["type"]} line (at {x} {y} {angle}) (length 5.08) (name {q(p["name"])} {ef(1)}) (number {q(number)} {ef(1)}))')
    return '\n'.join(body)+'))'


def assign_sheet(c):
    r = c['ref']
    if c.get('block') == 'battery': return 'battery_monitor'
    if c.get('block') == 'audio': return 'audio'
    if c.get('block') == 'power':
        if r in ['J10','F1','Q1','R1','D1','D2','C1','C2','C3','C4']: return 'battery_input'
        if r in ['U2','Q2','C11','C12','C13','C14','U3','C15','C16']: return 'power_distribution'
        return 'buck_converter'
    sheet = c['sheet']
    if sheet == 'MCU':
        if r in ['U10','L10','Y1','R100','R101'] or (r.startswith('C') and 100<=int(r[1:])<=115):
            return 'mcu_core'
        return 'mcu_service'
    if sheet == 'Servo':
        if r.startswith('R') and 140<=int(r[1:])<=176:
            n=int(r[1:]); channel=n-140 if n<160 else n-160
            return 'pwm_front_head' if channel<6 or 12<=channel<16 else 'pwm_rear'
        if r in ['J2','J3']: return 'pwm_front_head'
        if r=='J4': return 'pwm_rear'
        return 'servo_drivers'
    return {'IMU':'imu','Host':'pi_interface'}[sheet]


def main():
    source = ROOT/'source'
    logic=json.loads((source/'logic_spec.json').read_text())
    power=json.loads((source/'power_spec.json').read_text())
    procurement=json.loads((source/'power_lcsc_map.json').read_text()).get('mapping',{}) if (source/'power_lcsc_map.json').exists() else {}
    customs={**logic.get('custom_symbols',{}),**power.get('custom_symbols',{})}
    (ROOT/'libraries/RobotHAT.kicad_sym').write_text('(kicad_symbol_lib (version 20231120) (generator "robot_hat_source")\n'+'\n'.join(custom_symbol(name,desc) for name,desc in customs.items())+'\n)\n')
    components=[]
    seen=set()
    for c in power['components']+logic['components']:
        if c['ref'] in seen: raise ValueError('duplicate reference '+c['ref'])
        seen.add(c['ref'])
        c['sheet']=assign_sheet(c)
        c['symbol']=c['symbol'].replace('Custom:','RobotHAT:').replace('Device:Ferrite_Bead','Device:FerriteBead')
        c['notes']=c.get('notes',c.get('note',''))
        if c.get('mpn') in procurement:
            identity=procurement[c['mpn']]
            c['lcsc']=identity['lcsc']
            c['supplier_url']=identity['source_url']
        c['pins']={str(pin):net.replace('PCA_LEG_OE_N','PCA_LEG_OE').replace('PCA_EXPR_OE_N','PCA_EXPR_OE') if net else None for pin,net in c['pins'].items()}
        if c['ref'].startswith('TP'):
            c['assembly']='testpoint'
        elif c['ref'] in ['J1','J10']:
            c['assembly']='hand'
        else:
            c['assembly']='dnp' if c.get('dnp') else 'top_smt'
        if c['ref'] in ['J5','J6']:
            c['footprint']='Connector_JST:JST_GH_BM07B-GHS-TBT_1x07-1MP_P1.25mm_Vertical'
            c['mpn']='BM07B-GHS-TBT(LF)(SN)'
            c['lcsc']='C5305068'
            c['supplier_url']='https://www.lcsc.com/product-detail/C5305068.html'
            c['notes']+=' Top-entry vertical connector chosen to avoid HAT header and cable access conflicts.'
        if c['ref']=='J1':
            c['mpn']='PRT-16764'
            c['manufacturer']='SparkFun / 4UCON'
            c['lcsc']='C3321474'
            c['footprint']='RobotHAT:PinSocket_2x20_P2.54mm_PRT16764'
            c['notes']='13.50mm socket body; 9.80mm tails. Manual underside assembly. Verify engagement with 16mm spacers; trim solder tails. Datasheet drill1.02mm; 3A/contact.'
        # Small complete stock-symbol libraries are also embedded in schematics.
        sym=read_symbol(c['symbol'])
        actual={p['number'] for p in symbol_pins(sym)}
        if actual!=set(c['pins']):
            raise ValueError(f'{c["ref"]}: symbol mismatch {actual ^ set(c["pins"])}')
        components.append(c)
    order=['battery_input','buck_converter','power_distribution','mcu_core','mcu_service',
           'servo_drivers','pwm_front_head','pwm_rear','imu','battery_monitor','audio','pi_interface']
    components.sort(key=lambda c:order.index(c['sheet']))
    # External supplies and rails downstream of passive elements need explicit
    # source assertions for ERC. No electrical pin types or ERC rules are muted.
    power_inputs={}
    power_outputs=set()
    for c in components:
        for p in symbol_pins(read_symbol(c['symbol'])):
            net=c['pins'].get(p['number'])
            if not net: continue
            if p['kind']=='power_in': power_inputs.setdefault(net,c['sheet'])
            if p['kind']=='power_out': power_outputs.add(net)
    for index,(net,sheet) in enumerate(sorted(power_inputs.items())):
        if net not in power_outputs:
            components.append({'ref':f'#FLG{index+1:03d}','value':'PWR_FLAG','symbol':'power:PWR_FLAG',
              'footprint':'','pins':{'1':net},'sheet':sheet,'assembly':'not_fitted','notes':
              'ERC supply-source assertion: external power or rail downstream of a passive element.'})
    design={'revision':'B.0','status':'engineering candidate; consult validation report','date':'2026-11-30',
            'board':{'width_mm':75,'height_mm':56.5,'layers':4,'thickness_mm':1.6},
            'components':components,'sources':power.get('sources',[])+logic.get('sources',[])}
    (source/'design.json').write_text(json.dumps(design,indent=2,ensure_ascii=False)+'\n')
    print('Reviewed component records:',len(components))


if __name__=='__main__':main()
