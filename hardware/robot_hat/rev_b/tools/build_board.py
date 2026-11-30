#!/usr/bin/python3
"""Build the four-layer KiCad board and preserve audited RP2354 core geometry.

Run with the Python interpreter supplied with KiCad (`import pcbnew`). When
source/final_routing.json is present, replay its finished tracks, vias, lock
states and board labels after constructing the reviewed placements and zones.
The default destination is build/, separate from the authoritative native PCB.
Placements are in millimetres from the top-left of the 75 x 56.5 mm envelope.
"""
from pathlib import Path
import argparse
import json
import math
import os
import shutil
import sys
import pcbnew as k

ROOT=Path(__file__).resolve().parents[1]
NAME='robot_hat_rev_b'
ORIGIN=(100.0,100.0)


def mm(v):return k.FromMM(float(v))
def vec(x,y):return k.VECTOR2I(mm(x),mm(y))
def rel(x,y):return vec(x+ORIGIN[0],y+ORIGIN[1])
def routed_rel(x,y):
    # final_routing coordinates retain the native integer-nanometre geometry.
    # FromMM truncates binary floating-point results by a nanometre at some
    # positions; round explicitly when replaying the saved routed coordinates.
    return k.VECTOR2I(round((float(x)+ORIGIN[0])*1000000),round((float(y)+ORIGIN[1])*1000000))
def pos(item):return (k.ToMM(item.GetPosition().x)-ORIGIN[0],k.ToMM(item.GetPosition().y)-ORIGIN[1])


def add_zone(board,net,layer,points,priority=0,clearance=.2,solid=True):
    z=k.ZONE(board);z.SetLayer(layer);z.SetNet(board.FindNet(net));z.SetLocalClearance(mm(clearance))
    z.SetMinThickness(mm(.15));z.SetThermalReliefGap(mm(.25));z.SetThermalReliefSpokeWidth(mm(.3))
    z.SetPadConnection(k.ZONE_CONNECTION_FULL if solid else k.ZONE_CONNECTION_THERMAL)
    z.SetAssignedPriority(priority);z.SetIslandRemovalMode(0)
    z.Outline().NewOutline()
    for x,y in points:z.Outline().Append(mm(x+ORIGIN[0]),mm(y+ORIGIN[1]))
    board.Add(z);return z


def add_track(board,net,start,end,width=.15,layer=k.F_Cu,locked=True):
    t=k.PCB_TRACK(board);t.SetStart(rel(*start));t.SetEnd(rel(*end));t.SetWidth(mm(width));t.SetLayer(layer)
    t.SetNet(board.FindNet(net));t.SetLocked(locked);board.Add(t);return t


def add_via(board,net,xy,diam=.50,drill=.25,locked=True):
    v=k.PCB_VIA(board);v.SetPosition(rel(*xy));v.SetWidth(k.F_Cu,mm(diam));v.SetDrill(mm(drill));v.SetViaType(k.VIATYPE_THROUGH)
    v.SetLayerPair(k.F_Cu,k.B_Cu);v.SetNet(board.FindNet(net));v.SetLocked(locked);board.Add(v);return v


def write_project_sidecars(output):
    """Carry the reviewed DRC profile into a separate replay project."""
    native=ROOT/'kicad'/NAME
    project=json.loads(native.with_suffix('.kicad_pro').read_text())
    rules=project['board']['design_settings']['rules']
    rules['min_via_diameter']=.50
    rules['min_track_width']=.15
    for netclass in project['net_settings']['classes']:
        if netclass['name']=='Default':
            netclass.update(track_width=.15,via_diameter=.50,via_drill=.25,clearance=.15)
    project.setdefault('meta',{})['filename']=output.with_suffix('.kicad_pro').name
    output.with_suffix('.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
    rules_path=output.with_suffix('.kicad_dru')
    if rules_path.resolve()!=native.with_suffix('.kicad_dru').resolve():
        shutil.copyfile(native.with_suffix('.kicad_dru'),rules_path)
    # Custom footprints must still resolve when --output points outside the repo.
    table=(ROOT/'kicad/fp-lib-table').read_text()
    library_rel=os.path.relpath(ROOT/'libraries',output.parent).replace(os.sep,'/')
    table=table.replace('${KIPRJMOD}/../libraries/', '${KIPRJMOD}/'+library_rel+'/')
    (output.parent/'fp-lib-table').write_text(table)


def bbox(fp):
    fp.BuildCourtyardCaches()
    cy=fp.GetCourtyard(k.B_CrtYd if fp.GetLayer()==k.B_Cu else k.F_CrtYd)
    b=cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False,False)
    return (k.ToMM(b.GetX())-ORIGIN[0],k.ToMM(b.GetY())-ORIGIN[1],k.ToMM(b.GetRight())-ORIGIN[0],k.ToMM(b.GetBottom())-ORIGIN[1])


def overlap(a,b,margin=.05):
    return a[0]<b[2]+margin and a[2]>b[0]-margin and a[1]<b[3]+margin and a[3]>b[1]-margin


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'build'/f'{NAME}.kicad_pcb',
                        help='Destination PCB; defaults to build/ without changing the native board.')
    args=parser.parse_args()
    output=args.output.expanduser().resolve()
    if output.suffix!='.kicad_pcb':parser.error('--output must end in .kicad_pcb')
    output.parent.mkdir(parents=True,exist_ok=True)
    route_path=ROOT/'source/final_routing.json'
    final_routing=json.loads(route_path.read_text()) if route_path.exists() else None
    if final_routing and tuple(final_routing.get('origin_mm',ORIGIN))!=ORIGIN:
        raise ValueError('final_routing.json origin differs from the placement coordinate system')
    if not final_routing and output==(ROOT/'kicad'/f'{NAME}.kicad_pcb').resolve() and output.exists():
        parser.error('No final_routing.json: use a separate --output for a pre-routed exploration.')
    data=json.loads((ROOT/'source/design.json').read_text())
    manifest={m['ref']:m for m in json.loads((ROOT/'source/schematic_manifest.json').read_text())}
    components={c['ref']:c for c in data['components'] if c.get('footprint')}
    core=json.loads((ROOT/'source/core_layout.json').read_text())
    b=k.BOARD();b.SetCopperLayerCount(4)
    netclass=b.GetAllNetClasses()['Default']
    netclass.SetClearance(mm(.15));netclass.SetTrackWidth(mm(.15))
    netclass.SetViaDiameter(mm(.50));netclass.SetViaDrill(mm(.25))
    settings=b.GetDesignSettings();settings.m_MinClearance=mm(.12);settings.m_TrackMinWidth=mm(.15)
    settings.m_CopperEdgeClearance=mm(.3);settings.m_ViasMinSize=mm(.50);settings.m_MinThroughDrill=mm(.25)
    settings.m_ViasMinAnnularWidth=mm(.1);settings.m_SolderMaskExpansion=mm(.03)
    settings.m_TentViasBack=True;settings.m_TentViasFront=True
    settings.SetAuxOrigin(rel(0,56.5));settings.SetGridOrigin(rel(0,0))
    title=b.GetTitleBlock()
    title.SetTitle('Quadruped Robot Controller');title.SetRevision(data['revision']);title.SetDate(data['date'])
    allnets=sorted({n for c in components.values() for n in c['pins'].values() if n})
    for net in allnets:b.Add(k.NETINFO_ITEM(b,net))
    # Pi 5 M.2 HAT+ reference envelope. Cutouts are mechanical candidates that
    # must be checked with the actual ribbon cables/cooler/case before release.
    outline=[(3,0),(72,0),(75,3),(75,53.5),(72,56.5),(57.5,56.5),(57.5,40),
             (47.5,40),(47.5,56.5),(3,56.5),(0,53.5),(0,35.5),(5,35.5),(5,18),(0,18),(0,3)]
    for a,c in zip(outline,outline[1:]+outline[:1]):
        s=k.PCB_SHAPE(b);s.SetShape(k.SHAPE_T_SEGMENT);s.SetStart(rel(*a));s.SetEnd(rel(*c));s.SetLayer(k.Edge_Cuts);s.SetWidth(mm(.05));b.Add(s)
    footprints={}
    for ref,c in components.items():
        lib,name=c['footprint'].split(':',1)
        base=ROOT/'libraries'/f'{lib}.pretty' if lib=='RobotHAT' else Path('/usr/share/kicad/footprints')/f'{lib}.pretty'
        fp=k.FootprintLoad(str(base),name)
        if not fp:raise RuntimeError('Cannot load '+c['footprint'])
        fp.SetReference(ref);fp.SetValue(c['value']);fp.SetFPID(k.LIB_ID(lib,name))
        if ref in manifest:
            fp.SetPath(k.KIID_PATH(manifest[ref]['path']));fp.SetSheetname(c['sheet']);fp.SetSheetfile(manifest[ref]['sheet_file'])
        fp.Value().SetVisible(False);fp.Reference().SetTextSize(vec(.8,.8));fp.Reference().SetTextThickness(mm(.12))
        fp.SetAttributes((k.FP_THROUGH_HOLE if c['assembly']=='hand' else (0 if c['assembly']=='testpoint' else k.FP_SMD)) | (k.FP_EXCLUDE_FROM_POS_FILES if c['assembly'] in ['hand','testpoint'] else 0) | (k.FP_EXCLUDE_FROM_BOM if c['assembly']=='testpoint' else 0) | (k.FP_DNP if c.get('dnp') else 0))
        for p in fp.Pads():
            pn=p.GetNumber();n=c['pins'].get(pn)
            if n:p.SetNet(b.FindNet(n))
        b.Add(fp);footprints[ref]=fp
    # Keep Pi through-hole pin locations fixed, including the 10 mm extension.
    holes=[(3.5,4),(61.5,4),(3.5,53),(61.5,53)]
    reserved=[]
    for i,(x,y) in enumerate(holes):
        fp=k.FootprintLoad(str(ROOT/'libraries/RobotHAT.pretty'),'MountingHole_2.75mm_M2.5_6.2mm_Keepout')
        fp.SetReference('H'+str(i+1));fp.SetValue('M2.5 / NPTH 2.75');fp.SetPosition(rel(x,y));fp.Value().SetVisible(False);fp.Reference().SetVisible(False)
        fp.SetAttributes(k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES|k.FP_BOARD_ONLY)
        for p in fp.Pads():p.SetDrillSize(vec(2.75,2.75));p.SetSize(vec(2.75,2.75))
        b.Add(fp);reserved.append((x-3.1,y-3.1,x+3.1,y+3.1))
    placements=json.loads((ROOT/'source/placements.json').read_text())
    for override in ['power_placement_override.json','logic_placement_override.json']:
        if (ROOT/'source'/override).exists():placements.update(json.loads((ROOT/'source'/override).read_text()))
    core_center=placements['U10'][:2]
    for ref,p in core['placements'].items():
        placements[ref]=[core_center[0]+p['dx'],core_center[1]+p['dy'],p['rotation']]
    occupied={}
    for ref,p in placements.items():
        if ref not in footprints:continue
        fp=footprints[ref]
        if ref=='J1':fp.Flip(vec(0,0),False)
        fp.SetOrientationDegrees(p[2] if len(p)>2 else 0);fp.SetPosition(rel(*p[:2]));fp.SetLocked(True)
        occupied[ref]=bbox(fp)
    # Auto-place only support passives. Critical ICs, RF/clock and power parts
    # must have explicit placements. Search minimizes distance to same-block nets.
    groups={
      'battery_input':(65,34),'buck_converter':(57,21),'power_distribution':(52,11),
      'mcu_core':tuple(core_center),'mcu_service':(13,17),'servo_drivers':(24,43),
      'pwm_front_head':(21,48),'pwm_rear':(37,48),'imu':(38,20),
      'battery_monitor':(43,31),'audio':(67,42),'pi_interface':(40,11)}
    critical=set(core['placements'])
    blockers=reserved+[(0,17.7,5.3,35.8),(47.2,39.7,57.8,56.5)]
    # Prevent support passives from landing on already reviewed copper or vias.
    # These conservative boxes affect placement only; they are not DRC waivers.
    pre_routes=[]
    for routesname in ['power_routes.json','logic_routes.json']:
        routefile=ROOT/'source'/routesname
        if routefile.exists():pre_routes.append(json.loads(routefile.read_text()))
    for route in pre_routes:
        for t in route.get('segments',[]):
            if t.get('layer','F.Cu')!='F.Cu':continue
            pad=t['width']/2+.15
            a,c=t['start'],t['end']
            blockers.append((min(a[0],c[0])-pad,min(a[1],c[1])-pad,max(a[0],c[0])+pad,max(a[1],c[1])+pad))
        for v in route.get('vias',[]):
            x,y=v['at'];pad=v.get('size',.6)/2+.15
            blockers.append((x-pad,y-pad,x+pad,y+pad))
    # Reserve the entire RP reference core, including its pre-routed loops.
    core_rect=(core_center[0]-8,core_center[1]-8.5,core_center[0]+8,core_center[1]+14.5)
    ignore_nets={'GND','3V3_LOGIC','3V3_PI','5V_SYS','5V_RAW','BAT_PROT','AGND_BUCK','IMU_3V3','1V1_MCU'}
    remaining=[r for r in footprints if r not in occupied]
    remaining.sort(key=lambda r: (not r.startswith(('U','Q','J','F','L','SW')), -((bbox(footprints[r])[2]-bbox(footprints[r])[0])*(bbox(footprints[r])[3]-bbox(footprints[r])[1]))))
    for ref in remaining:
        fp=footprints[ref];c=components[ref];target=groups[c['sheet']]
        anchors=[]
        ownnets=set(n for n in c['pins'].values() if n and n not in ignore_nets)
        for other in occupied:
            if set(components[other]['pins'].values()) & ownnets:
                for pad in footprints[other].Pads():
                    if pad.GetNetname() in ownnets:anchors.append(pos(pad))
        if not anchors:anchors=[target]
        xs=[p[0] for p in anchors];ys=[p[1] for p in anchors]
        tx=(sum(xs)/len(xs)*.7+target[0]*.3);ty=(sum(ys)/len(ys)*.7+target[1]*.3)
        best=None
        for rotation in [0,90,180,270]:
            fp.SetOrientationDegrees(rotation);fp.SetPosition(rel(0,0));rbox=bbox(fp)
            for xi in range(2,149):
                x=xi*.5
                for yi in range(17,110):
                    y=yi*.5
                    box=(x+rbox[0],y+rbox[1],x+rbox[2],y+rbox[3])
                    if box[0]<.35 or box[1]<.35 or box[2]>74.65 or box[3]>56.15:continue
                    score=(x-tx)**2+(y-ty)**2 + .2*((x-target[0])**2+(y-target[1])**2)
                    if best and score>=best[0]:continue
                    if any(overlap(box,z) for z in blockers):continue
                    if ref not in critical and overlap(box,core_rect):continue
                    if any(overlap(box,z) for z in occupied.values()):continue
                    best=(score,x,y,rotation,box)
        if not best:raise RuntimeError('No placement found for '+ref)
        _,x,y,rot,box=best;fp.SetOrientationDegrees(rot);fp.SetPosition(rel(x,y));occupied[ref]=box
        placements[ref]=[x,y,rot]
    # Keep package values out of manufacturing silkscreen, with all identities on
    # assembly drawings. Reference text may be moved after DRC without net edits.
    for ref,fp in footprints.items():
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
    # Reference regulator and oscillator connections are copied with MIT notice.
    for s in core['segments']:
        add_track(b,s['net'],[s['start'][0]+core_center[0],s['start'][1]+core_center[1]],
                  [s['end'][0]+core_center[0],s['end'][1]+core_center[1]],s['width'],b.GetLayerID(s['layer']))
    for v in core['vias']:
        add_via(b,v['net'],[v['at'][0]+core_center[0],v['at'][1]+core_center[1]],v['size'],v['drill'])
    for z in core['zones']:
        add_zone(b,z['net'],b.GetLayerID(z['layer']),[[x+core_center[0],y+core_center[1]] for x,y in z['points']],z['priority'],.15)
    # Inner1 remains a continuous ground reference. Inner2 top strip distributes
    # 5V_SYS to the two Pi5V contacts; the rest is available for low-speed signals.
    add_zone(b,'GND',k.In1_Cu,outline,0,.2)
    add_zone(b,'5V_SYS',k.In2_Cu,[(.4,.4),(74.6,.4),(74.6,14),(5.4,14),(.4,14)],0,.2)
    # Hand-reviewed high-current and local regulator routing is stored separately.
    for routesname in ['power_routes.json','logic_routes.json']:
        routefile=ROOT/'source'/routesname
        if routefile.exists():
            routedata=json.loads(routefile.read_text())
            for t in routedata.get('segments',[]):
                add_track(b,t['net'],t['start'],t['end'],t['width'],b.GetLayerID(t.get('layer','F.Cu')))
            for z in routedata.get('zones',[]):
                add_zone(b,z['net'],b.GetLayerID(z['layer']),z['points'],z.get('priority',10),z.get('clearance',.15))
            for v in routedata.get('vias',[]):
                add_via(b,v['net'],v['at'],v.get('size',.6),v.get('drill',.3))
    # Isolated mounting lands protect copper from metal spacers and washers.
    for x,y in holes:
        z=k.ZONE(b);z.SetIsRuleArea(True);layers=k.LSET()
        for layer in [k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu]:layers.AddLayer(layer)
        z.SetLayerSet(layers);z.SetDoNotAllowCopperPour(True);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True)
        # The NPTH mounting pad itself is inside this copper/track keepout.
        z.SetDoNotAllowPads(False);z.SetDoNotAllowFootprints(False)
        z.Outline().NewOutline()
        for i in range(48):
            a=2*math.pi*i/48;v=rel(x+3.1*math.cos(a),y+3.1*math.sin(a));z.Outline().Append(v.x,v.y)
        b.Add(z)
    # Keep the final routed artifact safe from a placed-only regeneration.
    # Hold removed SWIG objects alive until this function exits.
    removed_copper=[]
    if final_routing is not None:
        for item in list(b.GetTracks()):
            removed_copper.append(item);b.Remove(item)
        for t in final_routing['segments']:
            item=add_track(b,t['net'],t['start'],t['end'],t['width'],b.GetLayerID(t['layer']),t['locked'])
            item.SetStart(routed_rel(*t['start']));item.SetEnd(routed_rel(*t['end']))
        for v in final_routing['vias']:
            item=add_via(b,v['net'],v['at'],v['size'],v['drill'],v['locked'])
            item.SetPosition(routed_rel(*v['at']))
        for item in final_routing.get('board_text',[]):
            text=k.PCB_TEXT(b);text.SetText(item['text']);text.SetPosition(rel(*item['at']))
            text.SetTextSize(vec(item['size'],item['size']));text.SetTextThickness(mm(item['thickness']))
            text.SetLayer(b.GetLayerID(item['layer']));text.SetMirrored(item.get('mirrored',False));b.Add(text)
    b.BuildConnectivity()
    # Fill with the matching reviewed project rules available at the destination.
    write_project_sidecars(output)
    k.SaveBoard(str(output),b,True)
    # Loading the saved board associates its .kicad_pro/.kicad_dru before filling.
    filled=k.LoadBoard(str(output));k.ZONE_FILLER(filled).Fill(filled.Zones());k.SaveBoard(str(output),filled,True)
    output.with_suffix('.placed_components.json').write_text(json.dumps({r:{'x':p[0],'y':p[1],'rotation':p[2], 'courtyard':occupied[r]} for r,p in placements.items() if r in occupied},indent=2)+'\n')
    print('Board:',output)
    print('Mode:', 'final routing replay' if final_routing is not None else 'placed / pre-routed only')
    print('Board footprints:',len(footprints),'nets:',len(allnets),'tracks/vias:',len(list(b.GetTracks())))
    print('Pi header pin locations:',[(p.GetNumber(),pos(p)) for p in footprints['J1'].Pads() if p.GetNumber() in ['1','2','39','40']])
    collisions=[]
    items=list(occupied.items())
    for i,(r,a) in enumerate(items):
        for r2,bb in items[i+1:]:
            if overlap(a,bb,0):collisions.append([r,r2])
    output.with_suffix('.placement_bbox_advisories.json').write_text(json.dumps({'method':'Axis-aligned courtyard bounds, including line width; advisory only. KiCad DRC uses actual courtyard geometry and layers.','overlapping_bounds':collisions},indent=2)+'\n')
    print('Bounding-box courtyard overlaps:',collisions)


if __name__=='__main__':main()
