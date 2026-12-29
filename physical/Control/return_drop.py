"""Stress the local PGND sheet with the same keyed loads as planes.py."""
from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path
import math

import numpy as np

from substrate import k,G1,G2,GND,V3,V5,point,HERE,SOURCE,rows
from layers import mask_zone
from planes import SOURCES,BUCK,portals,loadmap,sheet


def evaluate(pcb,meshes):
    ports=portals(pcb)
    points=list(ports[GND])
    drops=loadmap(pcb,ports)
    role=next(row for row in rows(SOURCE/'Supply.csv') if
              row['Role']=='key' and row['Stage']=='run_trial')
    def contact(pin):
        ref,no=pin.split('.')
        p=pcb.FindFootprintByReference(ref).FindPadByNumber(no)
        assert p.GetNetname()==GND,pin
        xy=point(p.GetPosition())
        nearest=min(points,key=lambda q:math.dist(q,xy))
        assert math.dist(xy,nearest)<3.,(pin,xy,nearest)
        return nearest

    # Approximate each group by the local bypass return. Put assigned export
    # current at the corresponding C1 return. Assume J6816 takes all net input.
    loads={}
    switches={'R2607':'K2602.4','R2611':'Q2601.2','R2612':'Q2601.2',
              'R90070':'Q90059.2','R90071':'Q90059.2'}
    for rail,chip,side in ((V5,'U740','J6802.1'),(V3,'U750','J671.1')):
        for key,(v,amps) in drops[rail].items():
            pin=side if key in ('C781','C782') else switches.get(key,key+'.2')
            loads[key]=contact(pin),amps
        # Buck ground terminal receives Iout - Iin from PGND on average.
        amps=drops[BUCK][chip][1]-sum(c for v,c in drops[rail].values())
        x=12.75 if rail==V5 else 35.25
        assert (x,13.05) in points
        loads[chip]=(x,13.05),amps
    for pin,amps in (('J1402.1',float(role['Fan_W'])/12),('U8401.2',0.),('U505.2',0.),
                     ('U701.27',0.)):
        loads[pin]=contact(pin),amps
    total=sum(amps for pos,amps in loads.values())
    assert abs(total-(float(role['Bucks_W'])+float(role['Fan_W']))/12)<1e-7
    print('Total back to J6816',round(total,5),'A')
    for ref,(site,amps) in sorted(loads.items()):
        print(ref,site,round(amps,6),'A')
    zones={z.GetLayer():z for z in pcb.Zones() if not z.GetIsRuleArea() and z.GetLayer() in (G1,G2)}
    for scale in meshes:
        # Equal sharing is a modelling assumption, conditional on the planes
        # having the same fill. Ignore vias, longitudinal tracks and contacts.
        assert np.array_equal(mask_zone(pcb,zones[G1],scale),mask_zone(pcb,zones[G2],scale))
        volts,loss=sheet(zones[G1],pcb,scale,ports[GND],SOURCES[GND],loads)
        print('Mesh',1/scale,'mm. Total two-sheet PGND loss',round(loss*500,3),'mW')
        heat={pin:float(voltage)*500 for pin,voltage in volts.items()}
        print('Nominal mV', {pin:round(mV,4) for pin,mV in heat.items()})
        print('INA grounds relative to VSSA mV',
              {chip:round(heat[chip]-heat['U701.27'],4) for chip in ('U8401.2','U505.2')})


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--board',type=Path,default=HERE/'Control.kicad_pcb')
    ap.add_argument('--meshes',nargs='*',type=int,default=[5,8])
    args=ap.parse_args()
    evaluate(k.LoadBoard(str(args.board.resolve())),args.meshes)
