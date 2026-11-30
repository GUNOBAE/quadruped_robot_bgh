#!/usr/bin/env python3
"""Read back KiCad Gerber/Excellon/BOM/CPL exports independently.

Run with the Python environment containing gerbonara. KiCad geometry is read by
an isolated subprocess, normally /usr/bin/python3, because pcbnew may be built
for a different Python minor version. No board or export file is modified.

Example:
  python verify_manufacturing_readback.py --board path/board.kicad_pcb \
    --gerbers path/manufacturing/gerbers --drills path/manufacturing/gerbers \
    --bom path/manufacturing/jlcpcb_bom.csv --cpl path/manufacturing/jlcpcb_cpl.csv \
    --design path/source/design.json --offsets path/source/cpl_offsets.json \
    --out path/validation/manufacturing_readback

The report is a data/geometry readback gate, not an electrical or process
qualification. Filled-and-capped fabrication must be explicitly ordered using
the emitted hole list. Do not fill connector lead holes or plated shell slots.
"""
from __future__ import annotations
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import warnings


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def natural(value):
    return [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', value)]


def pcb_extract(board_path, output_path):
    """Use pcbnew's exact rounded/custom shapes, not pad bounding boxes."""
    import pcbnew as k
    board = k.LoadBoard(str(board_path))
    def mm(x): return round(k.ToMM(x), 9)
    def point(p): return [mm(p.x), mm(p.y)]
    aux = point(board.GetDesignSettings().GetAuxOrigin())
    grid = point(board.GetDesignSettings().GetGridOrigin())
    def plot(p): return [round(p[0] - aux[0], 9), round(aux[1] - p[1], 9)]
    def circle_shape(center, diameter):
        return k.SHAPE_CIRCLE(k.VECTOR2I(k.FromMM(center[0]), k.FromMM(center[1])), k.FromMM(diameter / 2))
    result = {'board': str(Path(board_path).resolve()), 'board_sha256': sha256(board_path),
              'pcbnew_version': k.GetBuildVersion(), 'aux_origin_mm': aux,
              'grid_origin_mm': grid, 'copper_layers': board.GetCopperLayerCount(),
              'footprints': [], 'edge_items': [], 'holes': [], 'smd_pad_shape_count': 0}
    pad_shapes = []
    # Keep native pad/shape objects alive until collision checks complete.
    for footprint in board.GetFootprints():
        ref = footprint.GetReference()
        result['footprints'].append({'ref': ref, 'footprint': footprint.GetFPIDAsString(),
            'at_pcb_mm': point(footprint.GetPosition()), 'angle_deg': footprint.GetOrientationDegrees(),
            'side': 'Bottom' if footprint.IsFlipped() else 'Top',
            'smt_assembly': bool(footprint.GetAttributes() & k.FP_SMD) and not bool(
                footprint.GetAttributes() & (k.FP_DNP | k.FP_EXCLUDE_FROM_BOM | k.FP_EXCLUDE_FROM_POS_FILES))})
        for pad in footprint.Pads():
            if pad.GetAttribute() == k.PAD_ATTRIB_SMD:
                for layer_id, layer_name, kind in [(k.F_Cu,'F.Cu','land'), (k.B_Cu,'B.Cu','land'),
                                                   (k.F_Paste,'F.Paste','paste'), (k.B_Paste,'B.Paste','paste')]:
                    if not pad.IsOnLayer(layer_id): continue
                    shape = pad.GetEffectiveShape(layer_id)
                    bbox = shape.BBox()
                    pad_shapes.append({'ref': ref, 'pad': pad.GetNumber(), 'net': pad.GetNetname(),
                        'layer': layer_name, 'kind': kind, 'shape': shape, 'pad_object': pad,
                        'bbox': [mm(bbox.GetLeft()), mm(bbox.GetTop()), mm(bbox.GetRight()), mm(bbox.GetBottom())]})
            drill = pad.GetDrillSize()
            if drill.x <= 0 or drill.y <= 0: continue
            dx, dy = mm(drill.x), mm(drill.y)
            center = point(pad.GetPosition())
            hole = {'id': pad.m_Uuid.AsString(), 'source': 'footprint_pad', 'ref': ref,
                    'pad': pad.GetNumber(), 'net': pad.GetNetname(), 'at_pcb_mm': center,
                    'at_plot_mm': plot(center), 'diameter_mm': min(dx,dy),
                    'plated': pad.GetAttribute() != k.PAD_ATTRIB_NPTH,
                    'shape': 'round' if abs(dx-dy) < 1e-8 else 'slot'}
            if hole['shape'] == 'slot':
                angle = math.radians(pad.GetOrientationDegrees())
                axis = [math.cos(angle), -math.sin(angle)] if dx > dy else [math.sin(angle), math.cos(angle)]
                half = (max(dx,dy)-min(dx,dy))/2
                ends = [[center[0]+sgn*half*axis[0],center[1]+sgn*half*axis[1]] for sgn in [-1,1]]
                hole['ends_pcb_mm'] = ends
                hole['ends_plot_mm'] = [plot(x) for x in ends]
                hole['overall_slot_length_mm'] = max(dx,dy)
            result['holes'].append(hole)
    for via in board.GetTracks():
        if not isinstance(via, k.PCB_VIA): continue
        center = point(via.GetPosition())
        if via.GetViaType() != k.VIATYPE_THROUGH:
            raise ValueError('This checker requires separate handling of blind/buried/microvias: '+via.m_Uuid.AsString())
        result['holes'].append({'id': via.m_Uuid.AsString(), 'source': 'pcb_via', 'ref': '', 'pad': '',
            'net': via.GetNetname(), 'at_pcb_mm': center, 'at_plot_mm': plot(center),
            'diameter_mm': mm(via.GetDrillValue()), 'annulus_outer_diameter_mm': mm(via.GetWidth(k.F_Cu)),
            'plated': True, 'shape': 'round'})
    result['smd_pad_shape_count'] = len(pad_shapes)
    for hole in result['holes']:
        hole['land_intersections'] = []
        hole['paste_intersections'] = []
        hole['annulus_only_intersections'] = []
        # Component slots and large lead holes are explicitly kept open. All
        # circular drilled vias, including thermal holes modeled as PTH pads,
        # receive exact drill-circle versus SMT-land collision checks.
        if hole['shape'] == 'round':
            center = hole['at_pcb_mm']; radius = hole['diameter_mm']/2
            annulus_r = hole.get('annulus_outer_diameter_mm', hole['diameter_mm'])/2
            hole_shape = circle_shape(center, hole['diameter_mm'])
            annulus_shape = circle_shape(center, 2*annulus_r)
            native_center = k.VECTOR2I(k.FromMM(center[0]), k.FromMM(center[1]))
            for entry in pad_shapes:
                left, top, right, bottom = entry['bbox']
                if center[0]+annulus_r < left or center[0]-annulus_r > right or center[1]+annulus_r < top or center[1]-annulus_r > bottom:
                    continue
                hit = {key:entry[key] for key in ['ref','pad','net','layer']}
                hit['center_inside'] = bool(k.SHAPE.Collide(entry['shape'], native_center, 0))
                if k.SHAPE.Collide(entry['shape'], hole_shape, 0):
                    hole['land_intersections' if entry['kind']=='land' else 'paste_intersections'].append(hit)
                elif entry['kind']=='land' and k.SHAPE.Collide(entry['shape'], annulus_shape, 0):
                    hole['annulus_only_intersections'].append(hit)
        thermal = hole['source']=='footprint_pad' and hole['plated'] and hole['diameter_mm'] <= .35 and any(
            entry['ref']==hole['ref'] and entry['pad']==hole['pad'] and entry['net']==hole['net']
            for entry in hole['land_intersections'])
        if not hole['plated']:
            hole['category'] = 'nonplated_mechanical_hole'; hole['operation'] = 'DO_NOT_FILL'
        elif thermal:
            hole['category'] = 'thermal_via_modeled_as_pth_pad'; hole['operation'] = 'FILL_AND_CAP'
        elif hole['source']=='footprint_pad':
            hole['category'] = 'component_lead_or_shell_hole'; hole['operation'] = 'DO_NOT_FILL'
        elif hole['land_intersections'] or hole['paste_intersections']:
            hole['category'] = 'pcb_via_in_smt_land'; hole['operation'] = 'FILL_AND_CAP'
        else:
            hole['category'] = 'ordinary_through_via'; hole['operation'] = 'FILL_AND_CAP'
        hole['assembly_via_in_pad_risk'] = hole['category'] in ['thermal_via_modeled_as_pth_pad', 'pcb_via_in_smt_land']
    for drawing in board.GetDrawings():
        if drawing.GetLayer() != k.Edge_Cuts: continue
        if drawing.GetShape() != k.SHAPE_T_SEGMENT:
            raise ValueError('Profile has a non-line primitive; add explicit support before accepting: '+drawing.GetShapeStr())
        result['edge_items'].append({'kind':'line','start_plot_mm':plot(point(drawing.GetStart())),
            'end_plot_mm':plot(point(drawing.GetEnd())), 'stroke_width_mm':mm(drawing.GetWidth())})
    Path(output_path).write_text(json.dumps(result,indent=2)+'\n')


def csv_rows(path):
    with Path(path).open(newline='', encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))


def save_csv(path, fields, rows):
    with Path(path).open('w',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--board',required=True,type=Path)
    parser.add_argument('--gerbers',required=True,type=Path)
    parser.add_argument('--drills',type=Path)
    parser.add_argument('--bom',type=Path)
    parser.add_argument('--cpl',type=Path)
    parser.add_argument('--design',type=Path)
    parser.add_argument('--offsets',type=Path)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--pcb-python',default='/usr/bin/python3')
    parser.add_argument('--expected-smt',type=int,default=170)
    parser.add_argument('--expected-npth',type=int,default=6)
    parser.add_argument('--expected-plated-slots',type=int,default=4)
    parser.add_argument('--expected-thermal-holes',type=int,default=9)
    parser.add_argument('--drill-tolerance-mm',type=float,default=.001)
    args=parser.parse_args()
    from gerbonara import GerberFile, ExcellonFile
    from gerbonara.graphic_objects import Flash, Line
    from gerbonara.utils import MM
    args.out.mkdir(parents=True,exist_ok=True)
    pcb_json=args.out/'pcb_geometry.json'
    proc=subprocess.run([args.pcb_python,str(Path(__file__).resolve()),'--extract-pcb',str(args.board),str(pcb_json)],capture_output=True,text=True)
    (args.out/'pcb_extract.log').write_text(proc.stdout+proc.stderr)
    if proc.returncode: raise RuntimeError('pcbnew extraction failed; see '+str(args.out/'pcb_extract.log'))
    pcb=json.loads(pcb_json.read_text())
    checks=[]
    def check(name,passed,detail):checks.append({'name':name,'pass':bool(passed),'detail':detail})
    report={'schema_version':1,'board':str(args.board.resolve()),'board_sha256':sha256(args.board),
        'coordinate_transform':{'grid_origin_mm':pcb['grid_origin_mm'],'aux_origin_mm':pcb['aux_origin_mm'],
            'equations':['Gerber_X = PCB_X - aux_origin_X','Gerber_Y = aux_origin_Y - PCB_Y'],
            'note':'--use-drill-file-origin / --drill-origin plot uses AUX, not the grid origin.'},
        'checks':checks,'input_hashes':{str(args.board):sha256(args.board)},'limits':[
            'Readback verifies exported geometry, coordinates, drills and assembly data; it does not certify power, EMI, firmware or physical mating.',
            'JLCPCB part-model zero rotation and pickup choice still require assembly-preview review.',
            'Fill/cap is a fabrication operation, not encoded by the unchanged drill coordinates. Send the explicit hole list; do not fill component lead or shell holes.',
            'Gerber copper extents are the parser bounds of plotted objects. They are reported per layer and are not substituted for the routed outline size.']}
    check('four_layer_pcb',pcb['copper_layers']==4,{'actual':pcb['copper_layers'],'expected':4})
    points=[entry[key] for entry in pcb['edge_items'] for key in ['start_plot_mm','end_plot_mm']]
    outline_bbox=[[min(x[0] for x in points),min(x[1] for x in points)],[max(x[0] for x in points),max(x[1] for x in points)]]
    dimensions=[outline_bbox[1][i]-outline_bbox[0][i] for i in range(2)]
    check('board_outline_75_by_56_5_mm',max(abs(a-b) for a,b in zip(dimensions,[75,56.5]))<1e-6,dimensions)
    report['gerber_layers']=[];copper=[];profile=[];parser_warnings=[]
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        for path in sorted(args.gerbers.iterdir()):
            if not path.is_file() or path.suffix.lower() not in ['.gbr','.gtl','.gbl','.g1','.g2','.gts','.gbs','.gto','.gbo','.gtp','.gbp','.gm1','.gko']:
                continue
            layer=GerberFile.open(path)
            function=list(layer.file_attrs.get('.FileFunction',()))
            bbox=layer.bounding_box(MM)
            entry={'file':path.name,'sha256':sha256(path),'file_function':function,'object_count':len(layer.objects),'plotted_object_bbox_mm':bbox,
                'plotted_object_extent_mm':None if bbox is None else [bbox[1][i]-bbox[0][i] for i in range(2)]}
            report['input_hashes'][str(path)]=entry['sha256'];report['gerber_layers'].append(entry)
            if function and function[0]=='Copper':
                copper.append(entry)
                inside=bbox is not None and all(bbox[0][i]>=outline_bbox[0][i]-.001 and bbox[1][i]<=outline_bbox[1][i]+.001 for i in range(2))
                check('copper_bounds_within_outline_bbox_'+path.name,inside,bbox)
            if function and function[0]=='Profile':profile.append((entry,layer))
        parser_warnings.extend(str(x.message) for x in caught)
    check('exactly_four_copper_gerbers',sorted(tuple(x['file_function'][1:3]) for x in copper)==[('L1','Top'),('L2','Inr'),('L3','Inr'),('L4','Bot')],[x['file_function'] for x in copper])
    check('exactly_one_profile_gerber',len(profile)==1,[x[0]['file'] for x in profile])
    def line_key(a,b):return tuple(sorted(tuple(round(v,6) for v in p) for p in [a,b]))
    if len(profile)==1:
        entry,layer=profile[0];actual=[];unsupported=[]
        for obj in layer.objects:
            obj=obj.converted(MM)
            if not isinstance(obj,Line) or not obj.polarity_dark:
                unsupported.append(type(obj).__name__);continue
            actual.append(line_key([obj.x1,obj.y1],[obj.x2,obj.y2]))
        expected=[line_key(x['start_plot_mm'],x['end_plot_mm']) for x in pcb['edge_items']]
        check('profile_centerlines_exactly_match_pcb',not unsupported and Counter(actual)==Counter(expected),{'actual_segments':len(actual),'expected_segments':len(expected),'unsupported':unsupported})
        report['profile']={'centerline_bbox_mm':outline_bbox,'board_width_mm':dimensions[0],'board_height_mm':dimensions[1],
            'stroke_inclusive_bbox_mm':entry['plotted_object_bbox_mm'],'note':'Physical outline dimensions use line centerlines; 0.05 mm plotted stroke enlarges ink bounds by 0.025 mm on each side.'}
    # Parse physical holes from actual Excellon, retaining plating from its
    # authoritative FileFunction header. Some gerbonara versions leave tool.plated unset.
    drill_dir=args.drills or args.gerbers;actual_holes=[];drill_files=[]
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        for path in sorted(drill_dir.iterdir()):
            if path.suffix.lower() not in ['.drl','.xln']:continue
            raw=path.read_text();match=re.search(r'TF\.FileFunction,(NonPlated|Plated),',raw)
            if not match:raise ValueError('Drill plating header missing: '+str(path))
            plated=match.group(1)=='Plated';parsed=ExcellonFile.open(path,plated=plated)
            drill_files.append({'file':path.name,'plated':plated,'object_count':len(parsed.objects),'sha256':sha256(path)})
            report['input_hashes'][str(path)]=sha256(path)
            for index,obj in enumerate(parsed.objects):
                obj=obj.converted(MM);diameter=obj.tool.equivalent_width(MM)
                if isinstance(obj,Flash):
                    item={'shape':'round','at_plot_mm':[obj.x,obj.y]}
                elif isinstance(obj,Line):
                    item={'shape':'slot','ends_plot_mm':[[obj.x1,obj.y1],[obj.x2,obj.y2]],'at_plot_mm':[(obj.x1+obj.x2)/2,(obj.y1+obj.y2)/2]}
                else:raise ValueError('Unsupported Excellon primitive '+type(obj).__name__+' in '+str(path))
                item.update({'plated':plated,'diameter_mm':diameter,'file':path.name,'object_index':index});actual_holes.append(item)
        parser_warnings.extend(str(x.message) for x in caught)
    check('separate_plated_and_nonplated_drill_files',Counter(x['plated'] for x in drill_files)==Counter({True:1,False:1}),drill_files)
    # Aggregate identical CAD holes into one physical drilling operation, while
    # retaining all owners. This also makes any overlap explicit in the report.
    def hole_key(hole):
        return (hole['plated'],hole['shape'],round(hole['diameter_mm'],6),tuple(round(x,6) for x in hole['at_plot_mm']),
                line_key(*hole['ends_plot_mm']) if hole['shape']=='slot' else ())
    unique={}
    for hole in pcb['holes']:
        key=hole_key(hole)
        if key not in unique:unique[key]=dict(hole,owners=[])
        unique[key]['owners'].append(hole['id'])
    expected_holes=list(unique.values());unmatched=set(range(len(actual_holes)));missing=[];matches=[]
    def geometry_distance(expected,actual):
        if expected['shape']!=actual['shape'] or expected['plated']!=actual['plated'] or abs(expected['diameter_mm']-actual['diameter_mm'])>args.drill_tolerance_mm:return math.inf
        if expected['shape']=='round':return math.dist(expected['at_plot_mm'],actual['at_plot_mm'])
        a,b=expected['ends_plot_mm'];c,d=actual['ends_plot_mm']
        return min(max(math.dist(a,c),math.dist(b,d)),max(math.dist(a,d),math.dist(b,c)))
    for expected in expected_holes:
        near=[(geometry_distance(expected,actual_holes[i]),i) for i in unmatched]
        distance,index=min(near,default=(math.inf,None))
        if distance<=args.drill_tolerance_mm:
            unmatched.remove(index);actual=actual_holes[index]
            matches.append({'pcb_id':expected['id'],'file':actual['file'],'object_index':actual['object_index'],'center_or_slot_endpoint_error_mm':distance})
            expected['matched_drill_file']=actual['file'];expected['matched_drill_object_index']=actual['object_index']
        else:missing.append(expected)
    extras=[actual_holes[i] for i in sorted(unmatched)]
    check('every_pcb_hole_matches_excellon',not missing and not extras,{'pcb_raw_holes':len(pcb['holes']),'pcb_unique_holes':len(expected_holes),'excellon_holes':len(actual_holes),'missing':missing,'extra':extras,'tolerance_mm':args.drill_tolerance_mm})
    npth=sum(not x['plated'] for x in expected_holes);slots=sum(x['plated'] and x['shape']=='slot' for x in expected_holes)
    thermal=sum(x['category']=='thermal_via_modeled_as_pth_pad' for x in expected_holes)
    check('npth_count',npth==args.expected_npth,{'actual':npth,'expected':args.expected_npth})
    check('plated_slot_count',slots==args.expected_plated_slots,{'actual':slots,'expected':args.expected_plated_slots})
    check('thermal_holes_modeled_as_pads_count',thermal==args.expected_thermal_holes,{'actual':thermal,'expected':args.expected_thermal_holes})
    fill=[x for x in expected_holes if x['operation']=='FILL_AND_CAP']
    open_holes=[x for x in expected_holes if x['operation']=='DO_NOT_FILL']
    vip=[x for x in fill if x['assembly_via_in_pad_risk']]
    ordinary=[x for x in fill if not x['assembly_via_in_pad_risk']]
    check('do_not_fill_hole_count',len(open_holes)==52,{'actual':len(open_holes),'expected':52})
    contact_counts=Counter(x['ref'] for x in open_holes if x['plated'] and x['shape']=='round')
    check('connector_contact_holes_remain_open',contact_counts==Counter({'J1':40,'J10':2}),dict(contact_counts))
    check('filled_via_drills_are_025_or_030_mm',all(any(abs(x['diameter_mm']-v)<1e-6 for v in [.25,.3]) for x in fill),dict(Counter(f"{x['diameter_mm']:.3f}" for x in fill)))
    component_intersections=[x for x in open_holes if x['category']=='component_lead_or_shell_hole' and (x['land_intersections'] or x['paste_intersections'])]
    check('no_component_lead_hole_misidentified_as_fillable',not component_intersections,component_intersections)
    report['drills']={'files':drill_files,'counts_by_category':dict(Counter(x['category'] for x in expected_holes)),
        'counts_by_plating_shape':dict(Counter(('PTH' if x['plated'] else 'NPTH')+'_'+x['shape'] for x in expected_holes)),
        'max_coordinate_error_mm':max((x['center_or_slot_endpoint_error_mm'] for x in matches),default=0),
        'matched_count':len(matches),'raw_duplicate_cad_holes':[x for x in expected_holes if len(x['owners'])>1],
        'all_fill_cap_count':len(fill),'via_in_pad_subset_count':len(vip),'do_not_fill_count':len(open_holes),'filled_vias_outside_smt_lands_count':len(ordinary)}
    fields=['Operation','Category','Assembly VIP risk','PCB source','Reference','Pad','Net','PCB X mm','PCB Y mm','Plot X mm','Plot Y mm','Drill mm','Shape','Excellon file','Excellon object index','Overlapped SMT lands','Overlapped paste apertures','PCB UUID']
    def csv_hole(hole):
        return {'Operation':hole['operation'],'Category':hole['category'],'Assembly VIP risk':'YES' if hole['assembly_via_in_pad_risk'] else 'NO','PCB source':hole['source'],'Reference':hole['ref'],'Pad':hole['pad'],'Net':hole['net'],
            'PCB X mm':f"{hole['at_pcb_mm'][0]:.6f}",'PCB Y mm':f"{hole['at_pcb_mm'][1]:.6f}",
            'Plot X mm':f"{hole['at_plot_mm'][0]:.6f}",'Plot Y mm':f"{hole['at_plot_mm'][1]:.6f}",
            'Drill mm':f"{hole['diameter_mm']:.3f}",'Shape':hole['shape'],'Excellon file':hole.get('matched_drill_file','UNMATCHED'),
            'Excellon object index':hole.get('matched_drill_object_index',''),
            'Overlapped SMT lands':';'.join(f"{x['ref']}.{x['pad']}:{x['layer']}" for x in hole['land_intersections']),
            'Overlapped paste apertures':';'.join(f"{x['ref']}.{x['pad']}:{x['layer']}" for x in hole['paste_intersections']),
            'PCB UUID':hole['id']}
    save_csv(args.out/'ALL_FILL_CAP.csv',fields,[csv_hole(x) for x in fill])
    save_csv(args.out/'VIP_SUBSET.csv',fields,[csv_hole(x) for x in vip])
    save_csv(args.out/'DO_NOT_FILL.csv',fields,[csv_hole(x) for x in open_holes])
    (args.out/'hole_inventory.json').write_text(json.dumps(expected_holes,indent=2)+'\n')
    # Assembly parity is independently derived from PCB attributes, design data,
    # grouped BOM entries and each individual placement record.
    selected={x['ref']:x for x in pcb['footprints'] if x['smt_assembly']}
    check('pcb_smt_component_count',len(selected)==args.expected_smt,{'actual':len(selected),'expected':args.expected_smt})
    assembly_complete=all([args.bom,args.cpl,args.design,args.offsets])
    if assembly_complete:
        design=json.loads(args.design.read_text());parts={x['ref']:x for x in design['components'] if x.get('footprint') and x.get('assembly')=='top_smt' and not x.get('dnp')}
        offsets=json.loads(args.offsets.read_text());bom=csv_rows(args.bom);cpl=csv_rows(args.cpl)
        for path in [args.bom,args.cpl,args.design,args.offsets]:report['input_hashes'][str(path)]=sha256(path)
        bom_refs=[];bad_bom=[]
        for row in bom:
            refs=[x.strip() for x in row['Designator'].split(',') if x.strip()];bom_refs.extend(refs)
            for ref in refs:
                part=parts.get(ref)
                if part is None or row['LCSC Part #'].strip()!=part.get('lcsc','') or row['Footprint'].strip()!=part['footprint'].split(':')[-1]:bad_bom.append({'ref':ref,'row':row})
        cpl_refs=[x['Designator'].strip() for x in cpl]
        check('bom_cpl_pcb_design_designator_parity',set(bom_refs)==set(cpl_refs)==set(selected)==set(parts),
            {'bom_count':len(bom_refs),'cpl_count':len(cpl_refs),'pcb_count':len(selected),'design_count':len(parts),
             'bom_missing':sorted(set(selected)-set(bom_refs),key=natural),'bom_extra':sorted(set(bom_refs)-set(selected),key=natural),
             'cpl_missing':sorted(set(selected)-set(cpl_refs),key=natural),'cpl_extra':sorted(set(cpl_refs)-set(selected),key=natural)})
        check('no_duplicate_bom_or_cpl_designators',len(bom_refs)==len(set(bom_refs)) and len(cpl_refs)==len(set(cpl_refs)),
            {'bom_duplicates':[x for x,n in Counter(bom_refs).items() if n>1],'cpl_duplicates':[x for x,n in Counter(cpl_refs).items() if n>1]})
        check('bom_footprints_and_lcsc_match_reviewed_design',not bad_bom,bad_bom)
        wrong_footprints=[{'ref':ref,'pcb':fp['footprint'],'design':parts[ref]['footprint']} for ref,fp in selected.items() if ref in parts and fp['footprint']!=parts[ref]['footprint']]
        check('pcb_footprints_match_reviewed_assembly_design',not wrong_footprints,wrong_footprints)
        mismatches=[];max_error=0.0
        def number(text):return float(re.sub(r'\s*mm\s*$','',text.strip(),flags=re.IGNORECASE))
        for row in cpl:
            ref=row['Designator'].strip()
            if ref not in selected or ref not in parts:continue
            footprint=selected[ref];part=parts[ref];offset=offsets.get(ref,{})
            if offset and (offset['mpn']!=part.get('mpn') or offset['footprint']!=part.get('footprint')):
                mismatches.append({'ref':ref,'reason':'offset belongs to a different component'});continue
            angle=math.radians(footprint['angle_deg']);dx=offset.get('local_x',0);dy=offset.get('local_y',0)
            abs_x=footprint['at_pcb_mm'][0]+dx*math.cos(angle)+dy*math.sin(angle)
            abs_y=footprint['at_pcb_mm'][1]-dx*math.sin(angle)+dy*math.cos(angle)
            expected_xy=[abs_x-pcb['aux_origin_mm'][0],pcb['aux_origin_mm'][1]-abs_y]
            actual_xy=[number(row['Mid X']),number(row['Mid Y'])]
            err=math.dist(expected_xy,actual_xy);max_error=max(max_error,err)
            rot_err=abs((float(row['Rotation'])-footprint['angle_deg']+180)%360-180)
            if err>.00015 or rot_err>.001 or row['Layer'].strip().lower()!=footprint['side'].lower():
                mismatches.append({'ref':ref,'expected_xy_mm':expected_xy,'actual_xy_mm':actual_xy,'position_error_mm':err,'rotation_error_deg':rot_err,'side':row['Layer']})
        check('cpl_coordinates_rotation_and_side_match_pcb',not mismatches,{'max_position_error_mm':max_error,'mismatches':mismatches})
        report['assembly']={'complete':True,'smt_instances_per_board':len(selected),'bom_rows':len(bom),'cpl_rows':len(cpl),'max_position_error_mm':max_error,
            'offset_corrected_references':sorted([ref for ref,offset in offsets.items() if offset.get('local_x') or offset.get('local_y')],key=natural)}
    else:
        report['assembly']={'complete':False,'reason':'Supply --bom, --cpl, --design and --offsets for the complete assembly gate.'}
    report['parser_warnings']=parser_warnings
    report['status']='FAIL' if any(not x['pass'] for x in checks) else ('PASS' if assembly_complete else 'PARTIAL_ASSEMBLY_NOT_CHECKED')
    (args.out/'manufacturing_readback.json').write_text(json.dumps(report,indent=2)+'\n')
    lines=['# Manufacturing readback', '', '**Status: '+report['status']+'**', '',
        f"Board: `{args.board.name}`; SHA-256 `{report['board_sha256']}`.", '',
        f"Physical outline: **{dimensions[0]:.3f} × {dimensions[1]:.3f} mm** from profile centerlines. Grid origin: {pcb['grid_origin_mm']}; drill/place origin: {pcb['aux_origin_mm']}.", '',
        '| Copper layer | Plotted bounds, mm | Extent X × Y, mm |','|---|---|---|']
    for entry in sorted(copper,key=lambda x:x['file_function'][1]):lines.append(f"| {' / '.join(entry['file_function'])} | {entry['plotted_object_bbox_mm']} | {entry['plotted_object_extent_mm']} |")
    lines+=['',f"Matched physical holes/slots: **{len(matches)} / {len(expected_holes)}**; maximum coordinate error {report['drills']['max_coordinate_error_mm']:.6f} mm. NPTH: {npth}; plated slots: {slots}.",'',
        f"**Epoxy-fill and copper-cap all {len(fill)} enumerated electrical through holes** in `ALL_FILL_CAP.csv`, including **{thermal} thermal holes modeled as footprint PTH pads**. The latter carry Excellon `ComponentDrill` metadata: that label must not exclude them from filling. `VIP_SUBSET.csv` identifies the {len(vip)} holes intersecting SMT lands/paste; the other {len(ordinary)} electrical vias are also filled/capped by the project process decision.",'',
        f"**Keep {len(open_holes)} holes/slots open** in `DO_NOT_FILL.csv`: connector lead holes, connector shell slots and NPTH mounting/locator holes. Do not fill these component or mechanical holes.",'',
        f"SMT footprints selected from the PCB: {len(selected)}. Full BOM/CPL gate performed: {assembly_complete}.",'','## Checks','','| Check | Result |','|---|---|']
    lines += [f"| {x['name']} | {'PASS' if x['pass'] else 'FAIL'} |" for x in checks]
    lines+=['','## Limits','']+[f'- {x}' for x in report['limits']]
    (args.out/'MANUFACTURING_READBACK.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'status':report['status'],'checks_passed':sum(x['pass'] for x in checks),'checks_total':len(checks),
        'drill_matches':len(matches),'all_fill_cap_holes':len(fill),'via_in_pad_subset':len(vip),'do_not_fill_holes':len(open_holes),'report':str(args.out/'manufacturing_readback.json')},indent=2))
    return 1 if report['status']=='FAIL' else (0 if assembly_complete else 3)


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--extract-pcb':
        pcb_extract(sys.argv[2],sys.argv[3])
    else:
        raise SystemExit(main())
