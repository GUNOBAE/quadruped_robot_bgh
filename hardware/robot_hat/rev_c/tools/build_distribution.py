#!/usr/bin/python3
"""Rebuild Rev C passive servo distributors with KiCad 9 pcbnew.

The source design.json and schematic_manifest.json are authoritative for nets
and schematic association. No Rev B file is modified. Coordinates are mm from
the top-left board corner. A normal run writes both native routed PCBs; use
--output-root for a disposable reproducibility check.
"""
from pathlib import Path
import argparse
import json
import math
import os
import re
import pcbnew as k

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = (100.0, 100.0)


def mm(v):
    return round(float(v) * 1_000_000)


def vec(x, y):
    return k.VECTOR2I(mm(x), mm(y))


def at(x, y):
    return vec(x + ORIGIN[0], y + ORIGIN[1])


def xy(item):
    p = item.GetPosition()
    return (k.ToMM(p.x) - ORIGIN[0], k.ToMM(p.y) - ORIGIN[1])


def line(board, a, b, layer, width=.15):
    s = k.PCB_SHAPE(board)
    s.SetShape(k.SHAPE_T_SEGMENT)
    s.SetStart(at(*a)); s.SetEnd(at(*b))
    s.SetWidth(mm(width)); s.SetLayer(layer)
    board.Add(s)
    return s


def text(board, value, p, size=.8, layer=k.F_SilkS, angle=0):
    t = k.PCB_TEXT(board)
    size=max(1.0,size)
    t.SetText(value); t.SetPosition(at(*p)); t.SetTextSize(vec(size, size))
    t.SetTextThickness(mm(.15))
    t.SetLayer(layer); t.SetTextAngle(k.EDA_ANGLE(angle, k.DEGREES_T))
    t.SetMirrored(layer == k.B_SilkS)
    board.Add(t)
    return t


def track(board, net, a, b, width=.25, layer=k.In2_Cu):
    t = k.PCB_TRACK(board)
    t.SetStart(at(*a)); t.SetEnd(at(*b)); t.SetWidth(mm(width))
    t.SetLayer(layer); t.SetNet(board.FindNet(net)); t.SetLocked(True)
    board.Add(t)
    return t


def via(board, net, p, size=.8, drill=.4):
    v = k.PCB_VIA(board)
    v.SetPosition(at(*p)); v.SetWidth(k.F_Cu, mm(size)); v.SetDrill(mm(drill))
    v.SetViaType(k.VIATYPE_THROUGH); v.SetLayerPair(k.F_Cu, k.B_Cu)
    v.SetNet(board.FindNet(net)); v.SetLocked(True)
    board.Add(v)
    return v


def zone(board, net, layer, points, priority=0):
    z = k.ZONE(board)
    z.SetLayer(layer); z.SetNet(board.FindNet(net)); z.SetLocalClearance(mm(.25))
    z.SetMinThickness(mm(.20)); z.SetPadConnection(k.ZONE_CONNECTION_FULL)
    z.SetAssignedPriority(priority); z.SetIslandRemovalMode(0)
    z.SetThermalReliefGap(mm(.25)); z.SetThermalReliefSpokeWidth(mm(.5))
    z.Outline().NewOutline()
    for p in points:
        q = at(*p); z.Outline().Append(q.x, q.y)
    board.Add(z)
    return z


def box_zone(board, net, layer, box, priority=0):
    a,b,c,d = box
    return zone(board, net, layer, [(a,b),(c,b),(c,d),(a,d)], priority)


def clearance_circle(board, p, radius):
    z = k.ZONE(board); z.SetIsRuleArea(True)
    layers = k.LSET()
    for l in (k.F_Cu, k.In1_Cu, k.In2_Cu, k.B_Cu): layers.AddLayer(l)
    z.SetLayerSet(layers)
    z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False); z.Outline().NewOutline()
    for n in range(64):
        theta = n*2*math.pi/64
        q = at(p[0]+radius*math.cos(theta), p[1]+radius*math.sin(theta))
        z.Outline().Append(q.x,q.y)
    board.Add(z)


def footprint_bounds(fp):
    fp.BuildCourtyardCaches()
    cy = fp.GetCourtyard(k.F_CrtYd)
    b = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False,False)
    return [round(k.ToMM(v)-100,5) for v in (b.GetLeft(),b.GetTop(),b.GetRight(),b.GetBottom())]


def segment_distance(p, a, b):
    dx,dy = b[0]-a[0],b[1]-a[1]
    den = dx*dx+dy*dy
    t = max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den)) if den else 0
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)


def make_cap_library():
    """Panasonic C6 recommended lands: a2.1/b9.1/c1.6 mm, + at left."""
    lib = ROOT/'libraries'/'ServoDistribution.pretty'
    lib.mkdir(parents=True,exist_ok=True)
    name = 'CP_Panasonic_OSCON_C6_6.3x5.9'
    f = k.FOOTPRINT(None); f.SetFPID(k.LIB_ID('ServoDistribution',name))
    f.SetLibDescription('Panasonic OS-CON C6,16SVPK220M;D6.3,H5.9,base6.6;recommended lands a2.1,b9.1,c1.6. Source AAB8000COL10.pdf.')
    f.SetAttributes(k.FP_SMD)
    f.Reference().SetText('REF**'); f.Reference().SetPosition(vec(0,-4.2))
    f.Value().SetText(name); f.Value().SetPosition(vec(0,4.2))
    for number,x in [('1',-2.8),('2',2.8)]:
        p = k.PAD(f); p.SetNumber(number); p.SetAttribute(k.PAD_ATTRIB_SMD)
        p.SetShape(k.PAD_SHAPE_RECT); p.SetPosition(vec(x,0)); p.SetSize(vec(3.5,1.6))
        layers=k.LSET()
        for layer in (k.F_Cu,k.F_Paste,k.F_Mask):layers.AddLayer(layer)
        p.SetLayerSet(layers); f.Add(p)
    for layer,width,bounds in [(k.F_CrtYd,.05,(-4.85,-3.6,4.85,3.6)),(k.F_Fab,.1,(-3.3,-3.3,3.3,3.3))]:
        x1,y1,x2,y2=bounds
        for a,b in [((x1,y1),(x2,y1)),((x2,y1),(x2,y2)),((x2,y2),(x1,y2)),((x1,y2),(x1,y1))]:
            s=k.PCB_SHAPE(f);s.SetShape(k.SHAPE_T_SEGMENT);s.SetStart(vec(*a));s.SetEnd(vec(*b));s.SetLayer(layer);s.SetWidth(mm(width));f.Add(s)
    for a,b in [((-3.42,-1.1),(-3.42,-3.42)),((-3.42,-3.42),(3.42,-3.42)),((3.42,-3.42),(3.42,-1.1)),((-3.42,1.1),(-3.42,3.42)),((-3.42,3.42),(3.42,3.42)),((3.42,3.42),(3.42,1.1)),((-4.5,-2.1),(-3.8,-2.1)),((-4.15,-2.45),(-4.15,-1.75))]:
        s=k.PCB_SHAPE(f);s.SetShape(k.SHAPE_T_SEGMENT);s.SetStart(vec(*a));s.SetEnd(vec(*b));s.SetLayer(k.F_SilkS);s.SetWidth(mm(.12));f.Add(s)
    k.PCB_IO_MGR.PluginFind(k.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(lib),f)


def write_project(output):
    project = {
      'meta':{'filename':output.with_suffix('.kicad_pro').name,'version':1},
      'board':{'design_settings':{'rules':{
        'min_clearance':.20,'min_track_width':.25,'min_via_diameter':.8,
        'min_through_hole_diameter':.4,'min_via_annular_width':.15,
        'min_copper_edge_clearance':.4,'min_hole_clearance':.25,
        'min_hole_to_hole':.25,'min_silk_clearance':.15,
        'min_silk_text_height':1.0,'min_silk_text_thickness':.15},
        'drc_exclusions':[],'rule_severities':{}}},
      'net_settings':{'classes':[{'name':'Default','description':'Prototype 2oz outer copper; current capability requires load testing','clearance':.20,'track_width':.25,'via_diameter':.8,'via_drill':.4,'microvia_diameter':.3,'microvia_drill':.1,'diff_pair_width':.25,'diff_pair_gap':.25,'diff_pair_via_gap':.25}],'meta':{'version':3}},
      'text_variables':{}
    }
    output.with_suffix('.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
    rel = os.path.relpath(ROOT/'libraries/ServoDistribution.pretty',output.parent).replace(os.sep,'/')
    (output.parent/'fp-lib-table').write_text('(fp_lib_table\n  (version 7)\n  (lib (name "ServoDistribution")(type "KiCad")(uri "${KIPRJMOD}/'+rel+'")(options "")(descr "Verified distributor footprints"))\n)\n')


def add_stackup(path):
    """State the requested build explicitly. Final fabricator stack must match."""
    s=path.read_text()
    stack='''
		(stackup
			(layer "F.SilkS" (type "Top Silk Screen"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.07))
			(layer "dielectric 1" (type "prepreg") (thickness 0.20) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "In1.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 2" (type "core") (thickness 0.97) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "In2.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 3" (type "prepreg") (thickness 0.20) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.07))
			(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen"))
			(copper_finish "ENIG")
			(dielectric_constraints no)
		)
'''
    if '(stackup' not in s:
        s=s.replace('(setup\n','(setup\n'+stack,1)
    path.write_text(s)


def build(which, output_root):
    source=ROOT/which/'source';data=json.loads((source/'design.json').read_text())
    manifest=json.loads((source/'schematic_manifest.json').read_text())
    if isinstance(manifest,list):manifest={c['ref']:c for c in manifest}
    name='servo_'+which+'_rev_c'
    output=output_root/which/'kicad'/(name+'.kicad_pcb')
    output.parent.mkdir(parents=True,exist_ok=True)
    width=64.0 if which=='front' else 50.0;height=42.0
    b=k.BOARD();b.SetCopperLayerCount(4)
    s=b.GetDesignSettings();s.SetBoardThickness(mm(1.6));s.m_MinClearance=mm(.20)
    s.m_TrackMinWidth=mm(.25);s.m_CopperEdgeClearance=mm(.40);s.m_ViasMinSize=mm(.8)
    s.m_MinThroughDrill=mm(.4);s.m_ViasMinAnnularWidth=mm(.15);s.m_SolderMaskExpansion=mm(.03)
    s.m_TentViasFront=True;s.m_TentViasBack=True;s.SetGridOrigin(at(0,0));s.SetAuxOrigin(at(0,height))
    nc=b.GetAllNetClasses()['Default'];nc.SetClearance(mm(.20));nc.SetTrackWidth(mm(.25));nc.SetViaDiameter(mm(.8));nc.SetViaDrill(mm(.4))
    title=b.GetTitleBlock();title.SetTitle('Quadruped '+which+' passive servo distributor')
    title.SetRevision('C');title.SetDate('2026-12-01')
    title.SetComment(0,'Separate VLEG and VAUX; 3.3V PWM is signal only')
    title.SetComment(1,'Prototype: verify servo voltage, factory plug fit and current temperature rise')
    comps={c['ref']:c for c in data['components']}
    for n in sorted({n for c in comps.values() for n in c['pins'].values()}):b.Add(k.NETINFO_ITEM(b,n))
    outline=[(1,0),(width-1,0),(width,1),(width,height-1),(width-1,height),(1,height),(0,height-1),(0,1)]
    for a,c in zip(outline,outline[1:]+outline[:1]):line(b,a,c,k.Edge_Cuts,.05)
    footprints={};placements={}
    for c in comps.values():
        lib,part=c['footprint'].split(':',1)
        base=ROOT/'libraries'/f'{lib}.pretty' if lib=='ServoDistribution' else Path('/usr/share/kicad/footprints')/f'{lib}.pretty'
        f=k.FootprintLoad(str(base),part)
        if not f:raise RuntimeError('Missing footprint '+c['footprint'])
        f.SetFPID(k.LIB_ID(lib,part));f.SetReference(c['ref']);f.SetValue(c['value'])
        f.Reference().SetVisible(False);f.Value().SetVisible(False);f.SetLocked(True)
        f.SetAttributes((k.FP_THROUGH_HOLE|k.FP_EXCLUDE_FROM_POS_FILES) if c['assembly']=='hand' else k.FP_SMD)
        if c['ref'] in manifest:
            m=manifest[c['ref']];f.SetPath(k.KIID_PATH(m['path']))
            f.SetSheetname(m.get('sheet','/'));f.SetSheetfile(m.get('sheet_file',name+'.kicad_sch'))
        for p in f.Pads():
            if p.GetNumber() in c['pins']:p.SetNet(b.FindNet(c['pins'][p.GetNumber()]))
        b.Add(f);footprints[c['ref']]=f
    servos=[c for c in comps.values() if c.get('joint')]
    for i,c in enumerate(servos):placements[c['ref']]=(9.5+5.08*i,38.0,180)
    placements.update(J90=(15.0,9.0,180),J91=(width-9.7,9.0,180))
    if which=='front':
        placements.update(J2=(26,5.0,0),J3=(39.5,5.0,0),C1=(14,22,0),C2=(26,22,0),C3=(42,22,0),C4=(54,22,0),C5=(26,14.5,0),C6=(42,14.5,0))
    else:
        placements.update(J4=(25,5.0,0),C1=(16,19.2,0),C2=(27,19.2,0),C3=(42,19.2,0),C4=(42,27.2,0),C5=(22,26,0),C6=(46.5,14.8,0))
    for ref,p in placements.items():
        footprints[ref].SetOrientationDegrees(p[2]);footprints[ref].SetPosition(at(*p[:2]))
    pads={(ref,p.GetNumber()):p for ref,f in footprints.items() for p in f.Pads() if p.GetNumber().isdigit()}
    holes=[(3.5,3.5),(width-3.5,3.5),(3.5,height-3.5),(width-3.5,height-3.5)]
    for i,p in enumerate(holes):
        f=k.FootprintLoad('/usr/share/kicad/footprints/MountingHole.pretty','MountingHole_2.7mm_M2.5')
        f.SetReference('H'+str(i+1));f.SetValue('M2.5 NPTH2.75');f.SetPosition(at(*p))
        f.Reference().SetVisible(False);f.Value().SetVisible(False)
        f.SetAttributes(k.FP_BOARD_ONLY|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES)
        for pd in f.Pads():pd.SetSize(vec(2.75,2.75));pd.SetDrillSize(vec(2.75,2.75))
        b.Add(f);clearance_circle(b,p,3.1)
    for i,p in enumerate([(3.2,20),(3.2,26)],5):
        f=k.FootprintLoad('/usr/share/kicad/footprints/MountingHole.pretty','MountingHole_2.2mm_M2')
        f.SetReference('H'+str(i));f.SetValue('Cable tie NPTH2.2');f.SetPosition(at(*p))
        f.Reference().SetVisible(False);f.Value().SetVisible(False)
        f.SetAttributes(k.FP_BOARD_ONLY|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES)
        b.Add(f);clearance_circle(b,p,1.5)
    # Signals have only short top-layer escapes at the GH top edge. The long
    # fan-outs are on In2, above the uninterrupted inner GND reference. No long
    # signal cut crosses the outer high-current supply or return plane.
    signal_segments=[];signal_vias=[]
    for c in servos:
        net=c['pins']['3'];start=xy(pads[(c['upstream_connector'],str(c['upstream_pin']))])
        escape=(start[0],1.35);end=xy(pads[(c['ref'],'3')])
        track(b,net,start,escape,.25,k.F_Cu);via(b,net,escape)
        track(b,net,escape,end,.25,k.In2_Cu)
        signal_segments.append((escape,end));signal_vias.append(escape)
    # Global planes. VLEG and VAUX are always separate even when externally
    # set to the same voltage. All supply/ground THT connections are solid.
    for layer in (k.F_Cu,k.In2_Cu):
        box_zone(b,'VLEG',layer,(.6,.6,37.15,height-.6))
        box_zone(b,'VAUX',layer,(37.75,.6,width-.6,height-.6))
    for layer in (k.In1_Cu,k.B_Cu):box_zone(b,'GND',layer,(.6,.6,width-.6,height-.6))
    # Grounded SMT capacitor lands get local top-layer copper connected to
    # multiple ordinary, tented vias outside the solder land (no via-in-pad).
    cap_vias={}
    for ref in ['C1','C2','C3','C4','C5','C6']:
        p=xy(pads[(ref,'2')]);poly=ref in ['C1','C2','C3','C4']
        candidates=[(p[0]+dx,p[1]+dy) for dy in (-1.8,1.8,-2.65,2.65) for dx in (-1.0,1.0)] if poly else [(p[0],p[1]+dy) for dy in (1.45,-1.45,2.4,-2.4)]
        chosen=[]
        for q in candidates:
            if not(.9<q[0]<width-.9 and .9<q[1]<height-.9):continue
            if any(segment_distance(q,a,z)<.78 for a,z in signal_segments):continue
            if any(math.hypot(q[0]-h[0],q[1]-h[1])<3.55 for h in holes):continue
            if any(math.hypot(q[0]-u[0],q[1]-u[1])<1.02 for u in chosen):continue
            chosen.append(q)
            if len(chosen)==(4 if poly else 2):break
        if len(chosen)<(2 if poly else 1):raise RuntimeError('Insufficient ground-via clearance at '+ref)
        extx=2.0 if poly else .6; exty=max(abs(q[1]-p[1]) for q in chosen)+.5
        box_zone(b,'GND',k.F_Cu,(p[0]-extx,p[1]-exty,p[0]+extx,p[1]+exty),20)
        for q in chosen:
            via(b,'GND',q);track(b,'GND',p,q,.65 if poly else .4,k.F_Cu)
        cap_vias[ref]=chosen
    # Conservative copper stitching: skip every signal route, component pad,
    # mechanical keepout and existing via. THT power pins already bond layers.
    stitching=[]
    occupied_vias=signal_vias+[p for group in cap_vias.values() for p in group]
    for rail,xs in [('VLEG',[8,20,32]),('VAUX',[40,48,58] if which=='front' else [40,47])]:
        for x in xs:
            if x>width-1:continue
            for y in [11,17,28,34.5]:
                p=(x,y)
                if any(segment_distance(p,a,z)<.82 for a,z in signal_segments):continue
                if any(math.hypot(x-u[0],y-u[1])<1.1 for u in occupied_vias):continue
                if any(math.hypot(x-h[0],y-h[1])<3.55 for h in holes):continue
                bad=False
                for pd in pads.values():
                    if pd.GetNetname()==rail:continue
                    q=xy(pd);sx=k.ToMM(pd.GetSize().x)/2+.68;sy=k.ToMM(pd.GetSize().y)/2+.68
                    if abs(x-q[0])<sx and abs(y-q[1])<sy:bad=True;break
                if bad:continue
                # Do not enter the capacitor ground islands on the top layer.
                if any(abs(x-xy(pads[(r,'2')])[0])<2.7 and abs(y-xy(pads[(r,'2')])[1])<3.7 for r in cap_vias):continue
                via(b,rail,p);occupied_vias.append(p);stitching.append({'net':rail,'at':p})
    # Assembly markings: actual electrical direction on every port, plus aliases.
    for c in servos:
        f=footprints[c['ref']];x,y=xy(f)
        text(b,c['alias'],(x,40.65),.72)
        for pin,label in [('1','G'),('2','+'),('3','S')]:
            px,py=xy(pads[(c['ref'],pin)]);text(b,label,(px-2.30,py),.65)
        # Pin1 uses the existing square copper pad and an extra visible triangle.
        line(b,(x-1.25,y+.95),(x-1.6,y+1.50),k.F_SilkS,.12)
        line(b,(x-1.6,y+1.50),(x-.90,y+1.50),k.F_SilkS,.12)
        line(b,(x-.90,y+1.50),(x-1.25,y+.95),k.F_SilkS,.12)
    text(b,which.upper()+' SERVO RevC',(width/2,11.2),1.0)
    text(b,'LEG',(4.7,10),1.0,angle=90);text(b,'AUX',(width-3.0,10),1.0,angle=90)
    for ref in ['J90','J91']:
        for pin,label in [('1','+'),('2','G')]:
            px,py=xy(pads[(ref,pin)]);text(b,label,(px,2.0),.9)
    for ref in (['J2','J3'] if which=='front' else ['J4']):
        px,py=xy(footprints[ref]);text(b,ref+' PWM',(px,9.3),.75)
    text(b,'3.3V PWM SIGNAL ONLY',(width/2,29.9),.8)
    text(b,'G=GND  +=DRIVE  S=PWM',(width/2,24.8),.75,k.B_SilkS)
    text(b,'VLEG / VAUX NEVER LINK',(width/2,18),.85,k.B_SilkS)
    text(b,'2oz outer / 1oz inner',(width/2,21),.8,k.B_SilkS)
    text(b,'VOLTAGE + LOAD TEST BEFORE USE',(width/2,27),.75,k.B_SilkS)
    text(b,'REV C '+which.upper(),(width/2,30),1.2,k.B_SilkS)
    text(b,'LEG ____V  AUX ____V',(width/2,11.8),1.0,k.B_SilkS)
    text(b,'REGULATED SERVO ONLY / NO BATTERY',(width/2,14.7),1.0,k.B_SilkS)
    # Fabrication-only plug envelope: reference max dimensions, not a claim that
    # an unidentified factory connector has already been physically fit-tested.
    for c in servos:
        x,y=xy(pads[(c['ref'],'2')])
        for a,z in [((x-1.5,y-4.075),(x+1.5,y-4.075)),((x+1.5,y-4.075),(x+1.5,y+4.075)),((x+1.5,y+4.075),(x-1.5,y+4.075)),((x-1.5,y+4.075),(x-1.5,y-4.075))]:line(b,a,z,k.Dwgs_User,.1)
    text(b,'JR REF MAX 8.15 x 3.00 x 14.25mm; actual plug acceptance required',(width/2,height+3),.8,k.Dwgs_User)
    b.BuildConnectivity();write_project(output);k.SaveBoard(str(output),b,True)
    add_stackup(output)
    filled=k.LoadBoard(str(output));k.ZONE_FILLER(filled).Fill(filled.Zones());k.SaveBoard(str(output),filled,True)
    # The exact generated placement/copper structure is reviewable as data.
    result={'variant':which,'width_mm':width,'height_mm':height,'layers':{'F.Cu':'2oz VLEG/VAUX + short signal escapes/local capacitor grounds','In1.Cu':'1oz GND','In2.Cu':'1oz VLEG/VAUX + PWM fanout','B.Cu':'2oz GND'},'placements':{r:{'at':p,'courtyard':footprint_bounds(footprints[r])} for r,p in placements.items()},'ground_cap_vias':cap_vias,'power_stitch_vias':stitching,'servo_port_pitch_mm':5.08,'mounting_holes_mm':holes,'status':'No current capability claimed until prototype electrical and thermal testing'}
    (output.parent/(name+'.placement.json')).write_text(json.dumps(result,indent=2)+'\n')
    if output_root.resolve()==ROOT.resolve():
        data['board']['height_mm']=height;data['board']['width_mm']=width
        (source/'design.json').write_text(json.dumps(data,indent=2)+'\n')
    print(output)
    print('footprints',len(list(filled.GetFootprints())),'tracks/vias',len(list(filled.GetTracks())),'zones',len(list(filled.Zones())))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--side',choices=['front','rear','both'],default='both')
    p.add_argument('--output-root',type=Path,default=ROOT)
    args=p.parse_args();make_cap_library()
    for side in ['front','rear'] if args.side=='both' else [args.side]:build(side,args.output_root.resolve())


if __name__=='__main__':main()
