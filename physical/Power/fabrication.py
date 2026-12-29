"""Additional geometric and plotted checks for Power at 1 oz outer copper."""
from board import *
from collections import Counter
from itertools import combinations
from math import hypot
from dataclasses import dataclass
import argparse


def distance(a,b,c,d):
    """Minimum distance between two nonzero closed line segments."""
    def directed(u,v,p,q):
        first=(p-u)/(v-u)
        last=(q-u)/(v-u)
        cross=(first.imag*last.imag<0)
        def closest(t):
            return abs(t-max(0.,min(1.,t.real)))
        return cross,abs(v-u)*min(closest(first),closest(last))
    ca,x=directed(a,b,c,d)
    cb,y=directed(c,d,a,b)
    return 0. if ca and cb else min(x,y)


def slots(b):
    group=defaultdict(list)
    for s in b.GetTracks():
        if s.Type()==pcb.PCB_VIA_T:
            continue
        a=complex(*xy(s.GetStart()))
        t=complex(*xy(s.GetEnd()))
        assert s.GetWidth()>=200000 and a!=t
        group[s.GetNetname(),b.GetLayerName(s.GetLayer())].append((a,t,s.GetWidth()/2.e6))
    measured=[]
    united=[]
    pads=defaultdict(list)
    for p in b.GetPads():
        for z in CU:
            if p.GetNumber() and p.IsOnLayer(z):
                pads[p.GetNetname(),b.GetLayerName(z)].append(land(p,z))
    for (net,layer),items in group.items():
        adjacent={frozenset((u,v)) for u,v,w in items}
        for (a,t,w),(c,d,r) in combinations(items,2):
            # Common endpoint or one segment joining the two pieces.
            if {a,t}&{c,d} or any(frozenset((u,v)) in adjacent for u in (a,t) for v in (c,d)):
                continue
            centers=distance(a,t,c,d)
            if centers<=1e-6:
                continue
            gap=round(centers-w-r,6)
            record=(gap,net,layer,(a,t),(c,d))
            if gap<.25:
                if gap<=0:
                    united.append(('continuous',record))
                    continue
                # Direct T contact can hit the middle of a third stroke.
                if any(distance(a,t,u,v)<1e-6 and distance(c,d,u,v)<1e-6
                       for u,v,h in items):
                    united.append(('T',record))
                    continue
                # Both centre-line endpoints on the same convex landing
                # count as joined even when the stroke stops off centre.
                def inside(m,z):
                    return m.gap(Land('','',z.real,z.imag,0.,0.,0.))<=0.
                shared=[p.ref for p in pads[net,layer] if any(inside(p,z) for z in (a,t))
                        and any(inside(p,z) for z in (c,d))]
                if shared:
                    united.append((shared[0],record))
                    continue
            measured.append(record)
    print('Merged approaches below .25 mm',dict(Counter(a for a,r in united)))
    return sorted(measured,key=lambda r:r[0])


@dataclass(frozen=True)
class Land:
    ref:str
    net:str
    x:float
    y:float
    width:float
    height:float
    radius:float

    def gap(self,p):
        r=p.radius+self.radius
        u=max(0.,abs(self.x-p.x)+r-.5*(self.width+p.width))
        v=max(0.,abs(self.y-p.y)+r-.5*(self.height+p.height))
        return round(hypot(u,v)-r,6)


def size(p,drill=False):
    u,v=xy(p.GetDrillSize() if drill else p.GetSize())
    r=p.GetOrientationDegrees()/90
    assert abs(r-round(r))<1e-6
    return (v,u) if round(r)%2 else (u,v)


def land(p,layer,*,mask=False,paste=False,drill=False):
    f=p.GetParentAsString()
    u,v=size(p,drill)
    r=0.
    if drill or p.GetShape() in (pcb.PAD_SHAPE_CIRCLE,pcb.PAD_SHAPE_OVAL):
        r=min(u,v)/2
    elif p.GetShape()==pcb.PAD_SHAPE_ROUNDRECT:
        r=p.GetRoundRectCornerRadius()/1e6
    else:
        assert p.GetShape()==pcb.PAD_SHAPE_RECT,p.GetShape()
    if mask:
        margin=p.GetSolderMaskExpansion(layer)/1.e6
        assert margin==0,(f,margin)
    elif paste:
        margin=xy(p.GetSolderPasteMargin(layer))
        assert margin==(0,0),(f,margin)
    return Land(f+'.'+p.GetNumber(),p.GetNetname(),*xy(p.GetPosition()),u,v,r)


def survey(b):
    masks={k:[] for k in (pcb.F_Mask,pcb.B_Mask)}
    pads={k:[] for k in (F,B)}
    bores=[]
    npth=[]
    pth=[]
    rings=[]
    vias=Counter()
    for p in b.GetPads():
        for z,images in masks.items():
            if p.IsOnLayer(z):
                images.append(land(p,z,mask=True))
        if p.GetAttribute()!=pcb.PAD_ATTRIB_NPTH:
            for z,images in pads.items():
                if p.IsOnLayer(z):
                    images.append(land(p,z))
        if not p.GetDrillSizeX():
            continue
        drill=land(p,F,drill=True)
        if p.GetAttribute()==pcb.PAD_ATTRIB_NPTH:
            npth.append(drill)
            continue
        pth.append(drill)
        u,v=size(p)
        rings.append((round(min(u-drill.width,v-drill.height)/2,6),drill.ref))
    for t in b.GetTracks():
        if t.Type()!=pcb.PCB_VIA_T:
            continue
        x,y=xy(t.GetPosition())
        w=t.GetDrillValue()/1e6
        size_mm=t.GetWidth(F)/1e6
        assert t.GetViaType()==pcb.VIATYPE_THROUGH
        assert .30<=w<=.55 and round((size_mm-w)/2,6)>=.15
        vias[size_mm,w]+=1
        bores.append(Land(f'V({x},{y})',t.GetNetname(),x,y,w,w,w*.5))
    def closest(items):
        return min((a.gap(p),a.ref,p.ref) for a,p in combinations(items,2))
    for g in (masks,pads):
        for z,items in g.items():
            gaps=[]
            independent=[]
            merged=set()
            for a,p in combinations(items,2):
                if abs(a.x-p.x)+abs(a.y-p.y)>a.width+a.height+p.width+p.height+2:
                    continue
                v=a.gap(p)
                if v<=0:
                    assert a.net==p.net and a.ref==p.ref,(z,a,p)
                    merged.add(a.ref)
                    continue
                gaps.append((v,a.ref,p.ref))
                if a.net!=p.net:
                    independent.append((v,a.ref,p.ref))
            print(b.GetLayerName(z),len(items),'separate',min(gaps),'foreign',min(independent),
                  'merged parts of common land',sorted(merged))
            assert min(gaps)[0]>=.10 and min(independent)[0]>=.20
    print('NPTH',len(npth),closest(npth),'PTH',len(pth),closest(pth),'PTH ring',min(rings))
    assert min(rings)[0]>=.20 and closest(npth+pth)[0]>=.45
    mixed=min((a.gap(p),a.ref,p.ref) for a in bores for p in npth+pth)
    print('Through via OD / drill',dict(sorted(vias.items())))
    print('Vias',len(bores),closest(bores),'via to other hole',mixed)
    assert closest(bores)[0]>=.20 and mixed[0]>=.45
    return bores


def marks(b,bores):
    measured=[]
    for f in b.GetDrawings():
        z=f.GetLayer()
        if z not in (pcb.F_SilkS,pcb.B_SilkS):
            continue
        p=pcb.SHAPE_POLY_SET()
        if isinstance(f,pcb.PCB_TEXT):
            f.TransformTextToPolySet(p,0,1000,pcb.ERROR_OUTSIDE)
            label=f.GetText()
            assert f.GetTextThickness()>=150000 and f.GetTextSize().y>=1000000
        else:
            assert f.GetWidth()>=150000
            f.TransformShapeToPolygon(p,z,0,1000,pcb.ERROR_OUTSIDE)
            label='graphic'
        left,top,right,bottom=bounds(p.BBox())
        for h in bores:
            if left-.8<h.x<right+.8 and top-.8<h.y<bottom+.8:
                gap=p.Distance(pt(h.x,h.y))/1.e6-h.radius
                measured.append((round(gap,5),b.GetLayerName(z),label,(h.x,h.y)))
    return sorted(measured)


def rounded_shape(name,values):
    """KiCad 9 rectangular, round, oblong or rounded rectangle flashes."""
    if name=='C':
        return values[0],values[0],values[0]/2
    if name in ('R','O'):
        return (*values,0. if name=='R' else min(values)/2)
    assert name=='RoundRect' and len(values)==10 and values[-1]==0
    corners={(x,y) for x,y in zip(values[1:9:2],values[2:9:2])}
    x,y=next(iter(corners))
    assert corners=={(a,b) for a in (x,-x) for b in (y,-y)}
    return 2*(abs(x)+values[0]),2*(abs(y)+values[0]),values[0]


def aperture_key(ref,x,y,w,h,r):
    return (ref,*(round(z*1.e6) for z in (x,y,w,h,r)))


def gerber(image):
    source=image.read_text()
    assert '%FSLAX46Y46*%' in source and '%MOMM*%' in source
    assert not any(cmd in source for cmd in ('G36*','D01*','D02*'))
    shapes={}
    active=None
    reference=None
    count=0
    for row in source.splitlines():
        if row.startswith('%ADD'):
            d=re.fullmatch(r'%ADD(\d+)(\w+),([-0-9X.]+)\*%',row)
            assert d,row
            shapes[d[1]]=rounded_shape(d[2],list(map(float,d[3].split('X'))))
        elif row.startswith('D'):
            active=shapes[row[1:-1]]
        elif row.startswith('%TO.C,'):
            reference=row[6:-2]
        elif row.startswith('%TD'):
            reference=None
        elif row.endswith('D03*'):
            item=re.fullmatch(r'X(-?\d+)Y(-?\d+)D03\*',row)
            assert item and active and reference,row
            count+=1
            yield aperture_key(reference,int(item[1])/1e6,-int(item[2])/1e6,*active)
    assert count==source.count('D03*')


def cam(b,work,*,plot=True):
    """Temporary X2 phototools. Compare actual openings with every native pad."""
    work=work.resolve()
    assert not work.is_relative_to(ROOT)
    layers=(pcb.F_Mask,pcb.B_Mask,pcb.F_Paste,pcb.B_Paste)
    if plot:
        work.mkdir(parents=True,exist_ok=True)
        subprocess.run(['kicad-cli','pcb','export','gerbers','--layers',
                        'F.Mask,B.Mask,F.Paste,B.Paste','--precision','6',
                        '--no-protel-ext','--use-drill-file-origin','-o',str(work)+'/',
                        str(HERE/'Power.kicad_pcb')],check=True,stdout=subprocess.DEVNULL)
    for z in layers:
        paste=z in (pcb.F_Paste,pcb.B_Paste)
        name=b.GetLayerName(z).replace('.','_')
        wanted=Counter()
        for p in b.GetPads():
            if not p.IsOnLayer(z):
                continue
            ref=p.GetParentAsString()
            if paste and ref in DNP:
                continue
            if paste:
                assert POP[ref]['Population']=='FIT',ref
            a=land(p,z,mask=not paste,paste=paste)
            wanted[aperture_key(ref,a.x,a.y,a.width,a.height,a.radius)]+=1
        image=next(work.glob(f'Power-{name}.*'))
        actual=Counter(gerber(image))
        print(name,sum(wanted.values()),sum(actual.values()))
        assert actual==wanted,(list((actual-wanted).items())[:2],list((wanted-actual).items())[:2])
        if paste:
            assert not DNP & {k[0] for k in actual}


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('work',type=Path)
    args=ap.parse_args()
    b=pcb.LoadBoard(str(HERE/'Power.kicad_pcb'))
    assert '(tenting front back)' in (HERE/'Power.kicad_pcb').read_text()
    bores=survey(b)
    spaces=slots(b)
    print('Separated same-net segment pairs',len(spaces),'least',spaces[0])
    assert spaces[0][0]>=.25
    from quality import mask_clearance
    clearance=mask_clearance(b)
    print('Via annuli',clearance)
    assert min(clearance['ring_to_mask_min_mm'],clearance['ring_to_box_min_mm'])>=.2
    ink=marks(b,bores)
    for face in ('F.Silkscreen','B.Silkscreen'):
        print('Stroke to tented bore',next(m for m in ink if m[1]==face))
    assert ink[0][0]>=.10
    cam(b,args.work)
