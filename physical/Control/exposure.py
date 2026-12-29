"""Decoupling and geometric exposure near the measured current channels."""
from __future__ import annotations

from argparse import ArgumentParser
import csv
import io
from itertools import combinations,product
import math
from pathlib import Path

from substrate import F,B,I,GND,HERE,CIRCUIT,k,point,box
from artwork import geometry
from dfm import distance,projection
from paths import Geometry,shortest
from returns import FAST


KELVIN=set('SNS_HI SNS_LO MAIN_P MAIN_N OUT_KP OUT_KN BR_IN_P BR_IN_N'.split())
SENSE=set('POST_I POST_ADC BR_I BR_ADC'.split())
SWITCH={'B5_SW','B33_SW'}
LOGIC=FAST|set('CMD_FRESH PWM_GATE CMD_PWM PWM_AND SYNC_GATE FAST_TRIP TEST_FIRE'.split())


def bypasses(copper):
    buffer=io.StringIO()
    out=csv.writer(buffer,lineterminator='\n')
    out.writerow('Cap,Package,Net,Closest_pin,Centres_mm,Direct_pin,Direct_track_mm,Ground_via_mm'.split(','))
    graphs={}
    total=direct=0
    limits=[]
    for ref,row in sorted(CIRCUIT.items()):
        chip=row['Bypass']
        if not chip:continue
        total+=1
        name=ref+'.1'
        net,=[n for n,group in copper.pads.items() if name in group]
        pos=point(copper.pads[net][name].GetPosition())
        ret=point(copper.pads[GND][ref+'.2'].GetPosition())
        ground=min(math.dist(ret,p) for p in copper.holes[GND])
        if net not in graphs:
            graphs[net]=copper.graph(net)
        graph,pins=graphs[net]
        dest={pins[r]:r for r in pins if r.startswith(chip+'.')}
        nearest,which=min((math.dist(pos,p[1:]),s) for p,s in dest.items())
        best=link=''
        try:
            spans,_,path=shortest(graph,pins[name],set(dest))
            if not spans['Barrel']:
                link=dest[path[-1]]
                direct+=1
                best=round(sum(spans.values()),6)
        except ValueError:
            pass
        limits.append((round(nearest,5),ref,which))
        out.writerow([ref,chip,net,which,round(nearest,6),link,best,round(ground,6)])
    print('Bypass register',total,'direct trace connections',direct,
          'largest pin-to-pad centres',sorted(limits,reverse=True)[:5])
    assert total==47
    return buffer.getvalue()


def gap(a,b,c,d):
    if a==b and c==d:return math.dist(a,c)
    if a==b:return projection(a,c,d)
    if c==d:return projection(c,a,b)
    return distance(a,b,c,d)


def rect_segment(l,t,r,b,u,v):
    if any(l<=x<=r and t<=y<=b for x,y in (u,v)):return 0.
    return min(gap(a,c,u,v) for a,c in [((l,t),(l,b)),((l,b),(r,b)),((r,b),(r,t)),((r,t),(l,t))])


def groups(copper,keys,side):
    for net in sorted(keys):
        if side==F:
            for label,pad in copper.pads[net].items():
                u,v,w,h,r=geometry(pad)
                yield net,label,(u-w/2+r,v-h/2+r),(u+w/2-r,v+h/2-r),r
        for hole,r in copper.holes[net].items():
            yield net,'hole',hole,hole,r
        for layer,a,b,w in copper.traces[net]:
            if layer==side:
                yield net,'trace',a,b,w/2


def proximity(left,right):
    gaps=[]
    lengths=[]
    for a,b in product(left,right):
        k,label,p,q,r=a
        n,kind,u,v,s=b
        if label not in ('trace','hole'):
            if kind not in ('trace','hole'):
                dist=math.hypot(max(0,p[0]-v[0],u[0]-q[0]),max(0,p[1]-v[1],u[1]-q[1]))
            else:
                dist=rect_segment(*p,*q,u,v)
        elif kind not in ('trace','hole'):
            dist=rect_segment(*u,*v,p,q)
        else:
            dist=gap(p,q,u,v)
        edge=round(dist-r-s,5)
        gaps.append((edge,k,label,p,n,kind,u))
        if label==kind=='trace' and edge<=1.:
            dx,dy=q[0]-p[0],q[1]-p[1]
            if abs(dx*(v[1]-u[1])-dy*(v[0]-u[0]))<1.e-6:
                along=lambda t:((t[0]-p[0])*dx+(t[1]-p[1])*dy)/math.hypot(dx,dy)
                start,end=sorted([along(u),along(v)])
                span=min(math.hypot(dx,dy),end)-max(start,0)
                if span>0:lengths.append((round(span,5),edge,k,p,n,u))
    if gaps:
        print('Nearest same-face',min(gaps))
        print('Longest parallel overlap with <=1 mm edge gap',max(lengths,default=None))


def screen(board,copper):
    for name,signals in (('Kelvin',KELVIN),('amplified',SENSE)):
        print(name)
        for side in (F,B,I):
            proximity(groups(copper,signals,side),groups(copper,LOGIC,side))
    x0=min(min(a[0],b[0])-r for net,label,a,b,r in groups(copper,KELVIN,F))
    for n in sorted(SWITCH):
        zone,=[z for z in board.Zones() if z.GetNetname().rsplit('/',1)[-1]==n]
        east=max([max(a[0],b[0])+r for net,label,a,b,r in groups(copper,{n},F)]
                 +[box(zone.GetFilledPolysList(F).BBox())[2]])
        print(n,'to raw Kelvin, minimum x projection gap',round(x0-east,4),'mm')
        assert x0-east>50.
    print('Filled local copper mm2')
    for z in board.Zones():
        if not z.GetIsRuleArea() and z.GetLayer()==F:
            print(z.GetZoneName(),round(z.GetFilledArea()/1e12,3))
    for net,source,dest in [('V12_LOCAL','J6815.1','R810.1'),('FAN12','F1401.2','J1401.1'),
                            ('V5','U781.6','J6801.1'),('V3V3','U782.6','J6809.1')]:
        print('Feed',copper.measure(net,source,dest))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--board',type=Path,default=HERE/'Control.kicad_pcb')
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    pcb=k.LoadBoard(str(args.board.resolve()))
    geometry_data=Geometry(pcb)
    table=bypasses(geometry_data)
    path=HERE/'Review'/'Bypass.csv'
    if args.write:
        path.write_text(table)
    assert path.read_text()==table
    screen(pcb,geometry_data)
