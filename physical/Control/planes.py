"""Screen the filled inner-layer copper. The resistive model is a sensitivity."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter, defaultdict
import math
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt, label
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

from substrate import k,F,G1,P,I,G2,B,point,V5,V3,GND,HERE,SOURCE,rows
from layers import mask_zone


BUCK='BUCK_12'
# Grid screen at nominal inner foil 17.5 um and 85 C copper bulk. Copper
# resistivity at 20 C 1.724e-8 ohm m, linear coefficient 0.00393 per kelvin.
HOT_SHEET=1.724e-8*(1+.00393*(85-20))/17.5e-6
SOURCES={
    V5: [(15.9,13.4),(17.05,13.4),(20.1,13.4)],
    V3: [(38.4,13.4),(39.55,13.4),(42.6,13.4)],
    GND:[(87.65,5.35),(88.75,5.35)],
    BUCK:[(x,y) for x in (82.05,83.15) for y in (6.45,9.55)],
}


def portals(pcb):
    store=defaultdict(dict)
    for via in pcb.GetTracks():
        if isinstance(via,k.PCB_VIA):
            net=via.GetNetname().rsplit('/',1)[-1]
            store[net][point(via.GetPosition())]=via.GetDrillValue()/2e6
    return store


def loadmap(pcb,ports):
    """Concentrate the keyed stress totals at representative droppers."""
    # Active loads from Allowances.csv plus excess stress in Supply.csv
    # assigned to C1. The nominal feed has much less export current.
    run=next(r for r in rows(SOURCE/'Supply.csv') if (r['Role'],r['Stage'])==('key','run_trial'))
    current5=float(run['V5_A'])
    current3=float(run['V3V3_A'])
    dist={V5:{'C781':current5-.20,'C1850':.040,'C8707':.110,'R2607':.011,
              'R2611':.00975,'R2612':.00975,'R90070':.00975,'R90071':.00975},
          V3:{'C782':current3-1.198,'C704':.175,'C8303':.500,'C1801':.162,
              'C711':.040,'C8530':.055,'C31003':.091,'C1880':.175}}
    loads=defaultdict(dict)
    for net,drops in dist.items():
        for ref,amps in drops.items():
            p=pcb.FindFootprintByReference(ref).FindPadByNumber('1')
            assert p.GetNetname()==net,ref
            xy=point(p.GetPosition())
            nearest=min(ports[net],key=lambda v:math.dist(v,xy))
            assert math.dist(nearest,xy)<3.0,(net,ref,nearest)
            loads[net][ref]=(nearest,amps)
    for net in (V5,V3):
        assert abs(sum(dist[net].values())-float(run['V5_A' if net==V5 else 'V3V3_A']))<1e-6
    # Split total converter input in proportion to rail load at nominal bias.
    total=float(run['Bucks_W'])/12.
    for x,ref,power in ((7.50,'U740',5*current5),(30.,'U750',3.3*current3)):
        loads[BUCK][ref]=((x,13.42),total*power/(5*current5+3.3*current3))
    return loads


def index(xy,scale):
    return round(xy[1]*scale),round(xy[0]*scale)


def throats(mask,scale,sites,source):
    """Path existence after erosion, through the actual zone to each via.

    Values are full widths of trial corridors through polygons, in mm.
    The centre of the terminal is the end of the screen. Same-net bores
    are omitted only for this projection to include the annular contacts.
    """
    edt=distance_transform_edt(mask)
    widths={}
    for width in (3.,2.,1.5,1.2,1.,.8,.6,.5,.4,.3,.25,.20,.15,.10,0.):
        # Include a two-pixel radial allowance for raster rounding.
        lab,_=label(edt>=width*scale/2+(2 if width else 1))
        roots={lab[index(p,scale)] for p in source}-{0}
        for xy in sites:
            if xy not in widths and lab[index(xy,scale)] in roots:
                widths[xy]=width
    assert set(sites)==set(widths),set(sites)-set(widths)
    return widths


def sheet(zone,pcb,scale,ports,source,loads):
    """Four-neighbour sheet conductance. Contact nodes are not via barrels."""
    copper=np.asarray(mask_zone(pcb,zone,scale)).copy()
    sinks={index(v,scale) for v,i in loads.values()}
    feeders={index(v,scale) for v in source}
    for p,r in ports.items():
        i,j=index(p,scale)
        if (i,j) in feeders|sinks:
            continue
        for u in range(i-1,i+2):
            for v in range(j-1,j+2):
                if math.hypot(u/scale-p[1],v/scale-p[0])<r:
                    copper[u,v]=False
    # Only retain regions reached by the output array.
    lab,_=label(copper)
    connected={lab[p] for p in feeders}-{0}
    assert all(lab[p] in connected for p in sinks|feeders),(zone.GetZoneName(),scale)
    copper=np.isin(lab,list(connected))
    n=int(copper.sum())
    ids=np.zeros_like(copper,dtype=np.int32)
    ids[copper]=np.arange(n)
    horiz=copper[:,1:] & copper[:,:-1]
    vert=copper[1:,:] & copper[:-1,:]
    x=np.concatenate((ids[:,1:][horiz],ids[1:,:][vert]))
    y=np.concatenate((ids[:,:-1][horiz],ids[:-1,:][vert]))
    row=np.concatenate((x,y))
    col=np.concatenate((y,x))
    A=coo_matrix((-np.ones(len(row)),(row,col)),shape=(n,n)).tocsr()
    A.setdiag(np.bincount(row,minlength=n))
    active=np.ones(n,dtype=bool)
    for p in feeders:
        active[ids[p]]=False
    amps=np.zeros(n)
    for xy,current in loads.values():
        amps[ids[index(xy,scale)]]+=current
    volts=np.zeros(n)
    volts[active]=spsolve(A[active][:,active],amps[active]*HOT_SHEET)
    assert np.isfinite(volts).all()
    return {ref:volts[ids[index(site,scale)]] for ref,(site,c) in loads.items()},float(volts@amps)


def screen(pcb,*,scale=20,meshes=()):
    ports=portals(pcb)
    loads=loadmap(pcb,ports)
    results={}
    for zone in pcb.Zones():
        if zone.GetIsRuleArea() or zone.GetLayer() in (F,B):
            continue
        net=zone.GetNetname().rsplit('/',1)[-1]
        source=SOURCES[net]
        assert set(source)<=ports[net].keys()
        mask=np.asarray(mask_zone(pcb,zone,scale))
        widths=throats(mask,scale,ports[net],source)
        relevant=loads.get(net,{})
        group=zone.GetZoneName()
        summary=dict(area=zone.GetFilledPolysList(zone.GetLayer()).Area()/1e12,
                     contacts=len(widths),minimum=min(widths.values()),widths=widths,
                     loads={ref:widths[xy] for ref,(xy,_) in relevant.items()},sheets={})
        if relevant:
            for pitch in meshes:
                summary['sheets'][pitch]=sheet(zone,pcb,pitch,ports[net],source,relevant)
        results[group]=summary
    return results


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('board',type=Path)
    ap.add_argument('--scale',type=int,default=20)
    ap.add_argument('--sheet',action='store_true')
    a=ap.parse_args()
    pcb=k.LoadBoard(str(a.board.resolve()))
    for name,data in screen(pcb,scale=a.scale,meshes=(5,8) if a.sheet else ()).items():
        print(name,round(data['area'],1),'mm2',data['contacts'],'sites',data['minimum'],'minimum')
        print('  ',data['loads'])
        print('  ',sorted((w,k) for k,w in data['widths'].items())[:4])
        for grid,(drops,watts) in data['sheets'].items():
            print('  ',1/grid,'mm,',round(watts*1000,2),'mW', {r:round(float(v)*1e3,2) for r,v in drops.items()},'mV')
