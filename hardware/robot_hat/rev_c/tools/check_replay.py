#!/usr/bin/python3
"""Compare a rebuilt board set with the native CAD, ignoring generated UUIDs."""
from pathlib import Path
import argparse
import hashlib
import json
import pcbnew as k

ROOT=Path(__file__).resolve().parents[1]
def xy(p):return [p.x,p.y]
def polygon(poly):
    result=[]
    for i in range(poly.OutlineCount()):
        chain=poly.COutline(i)
        points=[xy(chain.CPoint(j)) for j in range(chain.PointCount())]
        holes=[]
        for h in range(poly.HoleCount(i)):
            c=poly.CHole(i,h);holes.append([xy(c.CPoint(j)) for j in range(c.PointCount())])
        result.append([points,holes])
    return result

def signature(path):
    b=k.LoadBoard(str(path));out={}
    out['footprints']=sorted([(f.GetReference(),str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName()),xy(f.GetPosition()),f.GetOrientationDegrees(),sorted([(p.GetNumber(),p.GetNetname(),xy(p.GetPosition()),xy(p.GetSize()),xy(p.GetDrillSize()),p.GetShape(),p.GetAttribute()) for p in f.Pads()])) for f in b.GetFootprints()])
    out['tracks']=sorted([(t.GetClass(),t.GetNetname(),t.GetLayer(),xy(t.GetStart()),xy(t.GetEnd()),t.GetWidth(k.F_Cu) if isinstance(t,k.PCB_VIA) else t.GetWidth(),t.GetDrill() if isinstance(t,k.PCB_VIA) else 0) for t in b.GetTracks()])
    out['zones']=sorted([json.dumps([z.GetNetname(),list(z.GetLayerSet().Seq()),z.GetIsRuleArea(),polygon(z.Outline()),[(l,polygon(z.GetFilledPolysList(l))) for l in list(z.GetLayerSet().Seq()) if not z.GetIsRuleArea()]],sort_keys=True) for z in b.Zones()])
    out['drawings']=sorted([json.dumps([d.GetClass(),d.GetLayer(),xy(d.GetPosition()),d.GetText(),d.GetTextAngle().AsDegrees(),xy(d.GetTextSize())]) if isinstance(d,k.PCB_TEXT) else json.dumps([d.GetClass(),d.GetLayer(),xy(d.GetStart()),xy(d.GetEnd()),d.GetWidth(),d.GetShape()]) for d in b.GetDrawings()])
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('replay_root',type=Path);args=p.parse_args()
    report={}
    for side in ['front','rear']:
        n=f'servo_{side}_rev_c.kicad_pcb'
        a=signature(ROOT/side/'kicad'/n);b=signature(args.replay_root/side/'kicad'/n)
        checks={key:a[key]==b[key] for key in a}
        assert all(checks.values()),(side,checks)
        report[side]={'geometrically_identical':True,'checks':checks,'counts':{key:len(a[key]) for key in a},
                      'source_geometry_sha256':hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest()}
    (ROOT/'validation/replay.json').write_text(json.dumps({'status':'pass',
        'compared':'Footprints/pads/nets; tracks/vias; zone outlines and filled polygons; texts/outline; UUIDs excluded',
        'boards':report},indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
