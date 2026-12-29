"""Read the finished native artwork and check the Control fabrication geometry."""
from __future__ import annotations

from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
import math
import re

from substrate import k,F,B,I,cli,HERE,CIRCUIT,point,pt,box,as_mm
from geometry import mask_gaps,shapes
from artwork import geometry


def transverse(p,a,b):
    x,y=p
    u,v=a
    s,t=b
    return (x-u)*(t-v)-(y-v)*(s-u)


def projection(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    q=((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)
    if q<=0:return math.dist(p,a)
    if q>=1:return math.dist(p,b)
    return abs(transverse(p,a,b))/math.hypot(dx,dy)


def distance(a,b,c,d):
    if transverse(a,c,d)*transverse(b,c,d)<0 and transverse(c,a,b)*transverse(d,a,b)<0:
        return 0.
    return min(projection(a,c,d),projection(b,c,d),projection(c,a,b),projection(d,a,b))


def track_space(pcb):
    """Independent traces. Omit intersecting centre lines and joined corners."""
    groups=defaultdict(list)
    counted=0
    for t in pcb.GetTracks():
        if isinstance(t,k.PCB_VIA):
            continue
        a,b=point(t.GetStart()),point(t.GetEnd())
        assert t.GetLayer() in (F,I,B) and a!=b
        assert t.GetWidth()>=k.FromMM(.16)
        groups[t.GetNetname(),t.GetLayer()].append((a,b,t.GetWidth()/2e6))
    nearest=(math.inf,)
    for (net,layer),segments in groups.items():
        connected={frozenset((a,b)) for a,b,w in segments}
        for (a,b,r),(c,d,s) in combinations(segments,2):
            if a in (c,d) or b in (c,d):continue
            if any(frozenset((x,y)) in connected for x in (a,b) for y in (c,d)):
                continue
            gap=distance(a,b,c,d)
            if gap<=1.e-6:continue
            counted+=1
            nearest=min(nearest,(round(gap-r-s,6),net,pcb.GetLayerName(layer),a,b,c,d))
    print(counted,'same-net segment pairs, least clearance',nearest)
    assert nearest[0]>=.25


def clearances(pcb):
    pads=[]
    nets={}
    counts=Counter()
    vias=[]
    for f in pcb.GetFootprints():
        for p in f.Pads():
            if not p.GetNumber():continue
            name=f.GetReference()+'.'+p.GetNumber()
            x,y,w,h,r=geometry(p)
            assert min(w,h)>=.25
            assert p.GetAttribute()==k.PAD_ATTRIB_SMD
            pads.append((name,x,y,w/2-r,h/2-r,r))
            nets[name]=p.GetNetname()
    assert len(pads)==1069
    def nearest(shapes,separate):
        return min((round(math.hypot(max(0,abs(x-u)-a-h),max(0,abs(y-v)-b-w))-r-s,6),p,q)
                   for (p,x,y,a,b,r),(q,u,v,h,w,s) in combinations(shapes,2)
                   if not separate or nets[p]!=nets[q])
    pad_gap=nearest(pads,True)
    web=nearest([p for p in shapes(pcb) if p[0] in nets],False)
    assert pad_gap[0]>=.15 and web[0]>=.10,(pad_gap,web)
    for t in pcb.GetTracks():
        if not isinstance(t,k.PCB_VIA):continue
        assert t.GetViaType()==k.VIATYPE_THROUGH and (t.TopLayer(),t.BottomLayer())==(F,B)
        dia,hole=t.GetWidth(F)/1e6,t.GetDrillValue()/1e6
        assert dia>=.50 and hole>=.25 and dia-hole>=.25
        counts[dia,hole]+=1
        vias.append((point(t.GetPosition()),hole/2))
    via_gap=min((round(math.dist(a,b)-r-s,6),a,b) for (a,r),(b,s) in combinations(vias,2))
    gaps=mask_gaps(pcb)
    assert via_gap[0]>=.25 and gaps[0][0]>=.20,(via_gap,gaps[0])
    print('Pad gap',pad_gap,'mask web',web,'hole to hole',via_gap)
    print('Via lands / drill',dict(sorted(counts.items())),'least annulus to aperture',gaps[0])
    return vias


def ink(pcb,vias):
    """Additional clearance from even tented bores to actual stroke polygons."""
    front,back=k.F_SilkS,k.B_SilkS
    total=Counter()
    nearest=defaultdict(lambda:(math.inf,))
    def inspect(side,poly,label):
        l,t,r,b=box(poly.BBox())
        for (x,y),radius in vias:
            if not (l-.6<=x<=r+.6 and t-.6<=y<=b+.6):continue
            gap=round(poly.Distance(pt(x,y))/1e6-radius,6)
            nearest[side]=min(nearest[side],(gap,label,x,y))
        total[side]+=1
    def lettering(o,message):
        poly=k.SHAPE_POLY_SET()
        o.TransformTextToPolySet(poly,0,1000,k.ERROR_OUTSIDE)
        assert o.GetTextThickness()>=150000 and o.GetTextSize().y>=1000000
        inspect(o.GetLayer(),poly,message)
    for f in pcb.GetFootprints():
        field=f.Reference()
        assert field.IsVisible() and field.IsMirrored() and field.GetLayer()==back
        lettering(field,f.GetReference())
    marks=set()
    for o in pcb.GetDrawings():
        side=o.GetLayer()
        if side not in (front,back):continue
        if isinstance(o,k.PCB_TEXT):
            lettering(o,o.GetText())
            if side==front:marks.add(o.GetText())
        else:
            assert o.GetWidth()>=150000
            q=k.SHAPE_POLY_SET()
            o.TransformShapeToPolygon(q,side,0,1000,k.ERROR_OUTSIDE)
            inspect(side,q,'graphic')
    for ref in CIRCUIT:
        if ref[0] in 'UXKQ' or re.fullmatch('[FL][0-9]+',ref):
            assert any(ref in s.split() for s in marks),ref
    for side in (front,back):
        print(pcb.GetLayerName(side),total[side],'items, minimum stroke to tented bore',nearest[side])
        assert nearest[side][0]>=.10


def stencil(pcb,work):
    """Parse temporary X2 paste plots. No manufacturing files are installed."""
    plot=Path(work)/'stencil'
    cli('pcb','export','gerbers','--layers','F.Paste,B.Paste','--precision','6',
        '--use-drill-file-origin','--no-protel-ext','-o',plot,work/'Control.kicad_pcb')
    front=(plot/'Control-F_Paste.gbr').read_text()
    rear=(plot/'Control-B_Paste.gbr').read_text()
    assert '%FSLAX46Y46*%' in front and '%MOMM*%' in front
    assert 'D03*' not in rear and 'D01*' not in rear and 'D01*' not in front
    expected=Counter()
    for f in pcb.GetFootprints():
        ref=f.GetReference()
        if ref not in CIRCUIT or CIRCUIT[ref]['Population']!='FIT':continue
        for p in f.Pads():
            if p.IsOnLayer(k.F_Paste):
                u,v,w,h,r=geometry(p)
                expected[ref,u,v,w,h,round(r,6)]+=1
    apertures={}
    found=Counter()
    ref=tool=None
    for line in front.splitlines():
        if m:=re.fullmatch(r'%ADD(\d+)(R|RoundRect),([^*]+)\*%',line):
            token,kind,args=m.groups()
            numbers=list(map(float,args.split('X')))
            if kind=='R':
                width,height=numbers
                radius=0.
            else:
                radius=numbers[0]
                assert len(numbers)==10 and numbers[-1]==0.
                width=2*(radius+max(numbers[1:-1:2]))
                height=2*(radius+max(numbers[2:-1:2]))
            apertures[token]=round(width,6),round(height,6),radius
        elif m:=re.fullmatch(r'D(\d+)\*',line):tool=m[1]
        elif m:=re.fullmatch(r'%TO.C,([^*]+)\*%',line):ref=m[1]
        elif line=='%TD*%':ref=None
        elif line.endswith('D03*'):
            m=re.fullmatch(r'X(-?\d+)Y(-?\d+)D03\*',line)
            assert m and ref and tool in apertures,line
            found[ref,int(m[1])/1e6,-int(m[2])/1e6,*apertures[tool]]+=1
    assert found==expected and found.total()==880,((found-expected).most_common(3),(expected-found).most_common(3))
    for chip in ('U740','U750'):
        assert sum(v for (ref,x,y,w,h,r),v in found.items() if ref==chip and (w,h,r)==(.25,.66,0))==9
    print('F.Paste 880 apertures on 267 FIT sites. No rear, DNP or LAND paste.')
