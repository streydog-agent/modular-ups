"""Check thermal insulator footprints and new drill edges against all KiCad conductors."""
from collections import defaultdict
from functools import lru_cache
from math import sqrt
from board import P,fp,iu,mm,pcb,layers,F,B
from common import table,rows,CAD

Poly = pcb.SHAPE_POLY_SET
def rect(u,v,w,h):
    q = Poly()
    q.NewOutline()
    pts = [(u,v),(u+w,v),(u+w,v+h),(u,v+h)]
    for x,y in pts:
        q.Append(iu(x),iu(y))
    sides = [pcb.SEG(*map(iu,(*a,*b))) for a,b in zip(pts,pts[1:]+pts[:1])]
    return q,sides


def overlap(q,p):
    common = Poly()
    common.BooleanIntersection(q,p)
    return common.Area()/1e12


def distance(p,lines):
    return sqrt(max(0,min(p.SquaredDistanceToSeg(s) for s in lines)))/1e6


@lru_cache(None)
def artwork(layer):
    p = Poly()
    P.ConvertBrdLayerToPolygonalContours(layer,p)
    return p


@lru_cache(None)
def copper(layer):
    output = defaultdict(Poly)
    for z in P.Zones():
        if not z.GetIsRuleArea() and z.IsOnLayer(layer):
            output[z.GetNetname()].BooleanAdd(z.GetFilledPolysList(layer))
    for x in [*P.GetPads(),*P.GetTracks()]:
        if x.GetNetname() and x.IsOnLayer(layer):
            # Direction-independent union via Clipper. All vias count as capped
            # footprints here, only the projected outer copper edge is probed.
            q = Poly()
            x.TransformShapeToPolygon(q,layer,0,500,pcb.ERROR_INSIDE)
            output[x.GetNetname()].BooleanAdd(q)
    for q in output.values():
        q.Simplify()
    return dict(output)


def faces():
    for row in rows(CAD/'Source.csv'):
        key = row['key']
        if key in {'MP_SW1_Copper','MP_SW2_Copper','MP_LEG1_Copper','MP_LEG2_Copper'}:
            layer,silk,mask = F,pcb.F_SilkS,pcb.F_Mask
            target = '/LEG_H' if 'LEG' in key else '/'+key.split('_')[1]
        elif key in {'MP_Q502_Lower','MP_Q602_Lower','MP_L501_Seat','MP_L502_Seat'}:
            layer,silk,mask = B,pcb.B_SilkS,pcb.B_Mask
            target = ('/SW1' if '502' in key else '/SW2') if 'Lower' in key else ''
        else:
            continue
        u,v,w,h = (77-float(row['x1']),float(row['y0'])-107,
                   float(row['x1'])-float(row['x0']),float(row['y1'])-float(row['y0']))
        q,lines = rect(u,v,w,h)
        nets = copper(layer)
        covered = overlap(q,nets[target]) if target else ''
        others = [(distance(p,lines),n,overlap(q,p)) for n,p in nets.items() if n!=target]
        near = min(others)
        cross = sum(a for d,n,a in others)
        if layer==F:
            assert abs(covered-w*h)<1.e-6,(key,w*h,covered)
        m,s = artwork(mask),artwork(silk)
        assert overlap(q,m)==0 and overlap(q,s)==0,(key,overlap(q,m),overlap(q,s))
        yield [key,target,w*h,covered,cross,near[1],near[0],distance(m,lines),distance(s,lines)]


def holes():
    drills = {(r['ref'],float(r['u']),float(r['v'])):r for r in rows(CAD/'Drills.csv')}
    for ref in ['L501','L502','C502']:
        f = fp[ref]
        winding = ref[0]=='L'
        assert f.GetLayer()==B
        cx,cy = mm(f.GetPosition())
        remaining = {(round(cx-y,6),round(cy-x,6)) for x in (-7.95,7.95) for y in (-5.69,5.69)} if winding else set()
        for p in f.Pads():
            u,v = mm(p.GetPosition())
            key = p.GetNumber()
            net = p.GetNetname()
            row = drills[ref,u,v]
            w,h = mm(p.GetDrillSize())
            if winding:
                w,h = h,w
            assert (w,h)==(float(row['drill']),float(row['depth']))
            if key:
                assert p.GetAttribute()==pcb.PAD_ATTRIB_PTH and row['plating']=='PTH'
                side = 1 if key=='1' else -1
                if winding:
                    assert (w,h)==(1.54,4.83) and p.GetOrientationDegrees()==90
                    assert (u,v)==(round(cx+side*2.615,6),round(cy+side*8.255,6))
                else:
                    assert (w,h)==(1.40,1.40) and (u,v)==(17,40.5+side*5)
            else:
                assert not net and p.GetAttribute()==pcb.PAD_ATTRIB_NPTH
                assert (w,h)==(2.24,2.24) and row['plating']=='NPTH'
                remaining.remove((u,v))
            if h>w:
                s = pcb.SEG(*map(iu,(u,v-(h-w)/2,u,v+(h-w)/2)))
                def gap(q):
                    return distance(q,[s])-w/2
            else:
                def gap(q):
                    return sqrt(q.SquaredDistance(p.GetPosition()))/1e6-w/2
            foreign = [(gap(q),P.GetLayerName(l),n) for l in layers for n,q in copper(l).items() if n!=net]
            d,layer,other = min(foreign)
            assert d>=.449,(ref,key,d,layer,other)
            yield [ref,key,u,v,w,h,row['plating'],net,other,layer,d]
        assert not remaining


def pickup():
    # Intersect the contact footprint, ignoring the larger stepped flange.
    for name in ('MP_Q502_Lower','MP_Q602_Lower'):
        row,=[r for r in rows(CAD/'Source.csv') if r['key']==name]
        x,y=77-float(row['x1']),float(row['y0'])-107
        w,h=float(row['x1'])-float(row['x0']),float(row['y1'])-float(row['y0'])
        q,_=rect(x,y,w,h)
        for n,p in sorted(copper(B).items()):
            area=overlap(q,p)
            if area<=1.e-6:
                continue
            # Parallel-plate sensitivity, uniform field, 100 V in 10 ns,
            # illustrative effective relative permittivity 4. No qualification.
            for t in (.45,.25):
                pf=8.8541878e-3*4*area/t
                yield [name,n,area,t,100/t,pf,10*pf]


if __name__=='__main__':
    table('Pickup','interface net area_mm2 gap_mm field_V_mm C_pF pulse_mA',pickup())
    table('Dielectric','interface net area_mm2 net_mm2 other_mm2 nearest_other other_mm mask_opening_mm silk_mm',faces())
    table('Bores','ref pin u_mm v_mm width_mm length_mm finish net nearest_other layer bore_to_other_mm',holes())
