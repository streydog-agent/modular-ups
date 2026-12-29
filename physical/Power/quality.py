"""Quantify route geometry directly on a saved, filled Power PCB."""
from board import *
from math import atan2, degrees, hypot, isclose
from collections import Counter
from itertools import combinations
import argparse


def rnd(x):
    return round(x, 5)


def apertures(b):
    """Mask size and radius in mm. The project uses 1:1 SMD mask."""
    for f in b.GetFootprints():
        for p in f.Pads():
            sides = [l for l in (pcb.F_Mask, pcb.B_Mask) if p.IsOnLayer(l)]
            if not sides:
                continue
            delta = max(p.GetSolderMaskExpansion(l) for l in sides)/1e6
            x, y = xy(p.GetPosition())
            w, h = xy(p.GetSize())
            angle = p.GetOrientationDegrees()/90
            assert isclose(angle, round(angle), abs_tol=1e-5)
            if round(angle) % 2:
                w,h = h,w
            radius = 0
            if p.GetShape() in (pcb.PAD_SHAPE_CIRCLE, pcb.PAD_SHAPE_OVAL):
                radius = min(w,h)/2
            elif p.GetShape()==pcb.PAD_SHAPE_ROUNDRECT:
                radius = p.GetRoundRectCornerRadius()/1e6
            yield f.GetReference()+'.'+p.GetNumber(),x,y,w/2+delta,h/2+delta,radius+delta


def mask_clearance(b, *, detail=False):
    """Distance from outer via annulus to the mask opening, all nets."""
    windows = list(apertures(b))
    masking,rectangular = [],[]
    for via in b.GetTracks():
        if via.Type()!=pcb.PCB_VIA_T:
            continue
        x,y = xy(via.GetPosition())
        radius = via.GetWidth(F)/2e6
        m,box=100.,100.
        closest = ''
        for label,u,v,w,h,r in windows:
            dx,dy = abs(u-x)-w, abs(v-y)-h
            if max(dx,dy) > max(m,box)+radius:
                continue
            mask = hypot(max(dx+r,0),max(dy+r,0))-r-radius
            bbox = hypot(max(dx,0),max(dy,0))-radius
            if mask<m:
                m,closest = mask,label
            box=min(box,bbox)
        masking.append(rnd(m))
        rectangular.append(rnd(box))
        if detail and (m<.199999 or box<.199999):
            print('Mask',via.GetNetname(),(x,y),closest,rnd(m),rnd(box))
    return dict(ring_to_mask_min_mm=min(masking),ring_to_mask_below_020=sum(v<.2 for v in masking),
                ring_to_mask_below_025=sum(v<.25 for v in masking),
                ring_to_box_min_mm=min(rectangular),ring_to_box_below_020=sum(v<.2 for v in rectangular))


def traces(b, *, detail=False):
    stats = Counter()
    lengths = defaultdict(float)
    layers = defaultdict(float)
    joints = defaultdict(list)
    vias = defaultdict(set)
    items = []
    for t in b.GetTracks():
        name = t.GetNetname().split('/')[-1]
        if t.Type()==pcb.PCB_VIA_T:
            stats['PTH_vias'] += 1
            vias[name].add(xy(t.GetPosition()))
            continue
        assert t.Type()==pcb.PCB_TRACE_T
        start,end = xy(t.GetStart()),xy(t.GetEnd())
        x,y = start
        dx,dy = rnd(end[0]-x),rnd(end[1]-y)
        length = hypot(dx,dy)
        assert length>0
        layers[b.GetLayerName(t.GetLayer())] += length
        lengths[name] += length
        stats['segments']+=1
        if dx and dy and abs(dx)!=abs(dy):
            stats['non_octilinear']+=1
            if detail:
                print('Skew',name,start,end,rnd(length))
        for threshold in (.25,.4,.6):
            stats[f'shorter_than_{threshold:.2f}_mm']+=length<threshold
        key = name,b.GetLayerName(t.GetLayer())
        joints[key,start].append(end)
        joints[key,end].append(start)
        items.append((key,length,start,end))
    def angle(a,b,c):
        u,v = b[0]-a[0],b[1]-a[1]
        x,y = c[0]-b[0],c[1]-b[1]
        return rnd(degrees(atan2(u*y-v*x,u*x+v*y)))
    for (key,p),neighbours in joints.items():
        net,layer = key
        if len(neighbours)==1 and p not in vias[net]:
            for u in vias[net]:
                v=hypot(p[0]-u[0],p[1]-u[1])
                if v<.26:
                    stats['offset_via_endpoints']+=1
                    if detail:
                        print('Via offset',net,layer,p,u,rnd(v))
        for a,c in combinations(neighbours,2):
            bend=abs(angle(a,p,c))
            if bend==0:
                stats['collinear_joints']+=1
            elif bend<=45:
                stats['shallow_turns']+=1
            elif bend<90:
                stats['oblique_turns']+=1
            else:
                label='right_angle_turns' if bend==90 else 'acute_copper_angles'
                stats[label]+=1
                if detail:
                    print('Turn',net,layer,p,bend,len(neighbours))
    # Count a short offset only between two real, unbranched joints.
    # Four successive legs with alternating +/- angles indicate a W shape.
    for key,length,start,end in items:
        left,right = joints[key,start],joints[key,end]
        if len(left)!=2 or len(right)!=2:
            continue
        a = next((u for u in left if u!=end),None)
        c = next((u for u in right if u!=start),None)
        if not a or not c:
            continue
        t1,t2=angle(a,start,end),angle(start,end,c)
        if t1*t2>=0:
            continue
        if length<.8:
            stats['short_opposite_turns']+=1
            if detail:
                print('Offset',*key,start,end,rnd(length))
        for prev,head,tail,sign in [(start,end,c,t2),(end,start,a,-t1)]:
            links=joints[key,tail]
            if len(links)!=2 or prev>=tail:
                continue
            for dest in links:
                if dest==head:
                    continue
                if prev==start:
                    first=a
                else:
                    first=c
                if sign*angle(head,tail,dest)<0:
                    stats['alternating_three_turns']+=1
                    if detail:
                        print('Zigzag',*key,first,prev,head,tail,dest)
    stats['tracked_length_mm'] = rnd(sum(lengths.values()))
    return dict(sorted(stats.items())),{k:rnd(v) for k,v in sorted(layers.items())},lengths


def measure(b, *, detail=False):
    m, layers, nets = traces(b,detail=detail)
    m.update(mask_clearance(b,detail=detail))
    return dict(overall=m,layer_mm=layers,
                net_mm={k:rnd(v) for k,v in sorted(nets.items())})


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pcb',type=Path)
    ap.add_argument('--detail',action='store_true')
    ap.add_argument('--json',type=Path)
    args=ap.parse_args()
    results=measure(pcb.LoadBoard(str(args.pcb)),detail=args.detail)
    if args.json:
        args.json.write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results['overall'],indent=2))
