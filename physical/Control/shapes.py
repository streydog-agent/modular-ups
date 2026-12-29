"""Conservative local component solids. Run with CadQuery 2.7."""
from __future__ import annotations

from argparse import ArgumentParser
import json
import math
from pathlib import Path
import re
import subprocess

import cadquery as cq


HERE=Path(__file__).resolve().parent
SILVER='#adb3b9'
LEAD='#a5acb0'
EPOXY='#272930'
MARK='#94958d'
CERAMIC='#bb8c58'


def specifications():
    output=subprocess.check_output(['/usr/bin/python3','-B',str(HERE/'packages.py'),'--measure'])
    return json.loads(output)


def rgb(code):
    return cq.Color(*(int(code[i:i+2],16)/255 for i in (1,3,5)))


def block(dx,dy,z0,z1,x=0,y=0,fillet=0):
    a=cq.Workplane('XY').box(dx,dy,z1-z0,centered=(True,True,False))
    if fillet:
        a=a.edges('|Z').fillet(fillet)
    return a.translate((x,y,z0)).val()


def add(a,shape,name,color,x=0,y=0,turn=0):
    assert shape.isValid() and shape.Volume()>0,name
    loc=cq.Location((x,y,0),(0,0,turn))
    a.add(shape,name=name,color=rgb(color),loc=loc)


def index(a,x,y,z,r=.22,dark=False):
    dot=cq.Workplane('XY').circle(r).extrude(.012).translate((x,y,z))
    add(a,dot.val(),'pin1','#444857' if dark else MARK)


def chip(a,p):
    name=p['name']
    if name.startswith('L_Coil'):
        add(a,block(5.48,5.68,.12,3.00,fillet=.46),'molding','#54585b')
        for pin,x,y,w,h in p['pins']:
            add(a,block(w*.92,h*.92,0,.12,x,y),str(pin),SILVER)
        index(a,-1.75,1.9,3,.24)
        return
    x,y,u,v=p['fab']
    dx,dy=round(u-x-.10,2),round(v-y-.1,2)
    if p['lib']=='Resistor_SMD':
        material,dy,z,t='#242834',.80 if dx<2 else 1.6,.52,.24 if dx<2 else .50
    elif p['lib']=='Capacitor_SMD':
        material,z,t=CERAMIC, {1.6:.9,2.0:1.30,3.2:2.65}[dx],dx*.171
    elif p['lib']=='Fuse':
        material,z,t='#e4e1d0',1.12,.60
    else:
        material,z,t='#454955',.86,.32
    cap=block(t,dy,0,z)
    for n,sign in enumerate((-1,1),1):
        add(a,cap,'cap'+str(n),SILVER,sign*(dx-t)/2)
    if p['lib']=='Resistor_SMD':
        add(a,block(dx-2*t,dy,.05,z-.09),'alumina','#d8d9d5')
        add(a,block(dx-2*t,dy-.05,z-.09,z-.012),'coat',material)
    else:
        add(a,block(dx-2*t,dy-.02,.04,z-.02),'body',material)


def oscillator(a,p):
    for pin,x,y,w,h in p['pins']:
        add(a,block(.97,.82,0,.075,x,y,fillet=.075),str(pin),'#bd9254')
    add(a,block(3.2,2.5,.075,.64,fillet=.12),'base','#585b59')
    add(a,block(3.10,2.40,.64,.76,fillet=.17),'seal','#88898e')
    add(a,block(2.85,2.15,.76,1.20,fillet=.23),'lid','#c4c8c9')
    index(a,-1,-.68,1.2,.14,True)


def qfn(a,p):
    add(a,block(2,3,.06,1,fillet=.06),'body',EPOXY)
    for pin,x,y,w,h in p['pins']:
        if pin<4:
            term=block(2,.25,0,.06,x,y)
        else:
            term=block(.25,.40,0,.06,x,math.copysign(1.30,y))
        add(a,term,str(pin),LEAD)
    index(a,-.7,.55,1,.15)


def gull(start,toe,span,z):
    """One lead in the positive x direction. Quarter-circle formed bends."""
    t=min(.15,span*.48,(toe-start)*.22)
    r=(toe-start)*.11
    p=start+(toe-start)*.37
    assert toe>p+r+t and p-r-t>start
    L=cq.Workplane('XZ').moveTo(start,z).lineTo(p-r,z)
    L=L.radiusArc((p,z-r),r).lineTo(p,t+r)
    L=L.radiusArc((p+r+t,0),-r-t).lineTo(toe,0).lineTo(toe,t)
    L=L.lineTo(p+r+t,t).radiusArc((p+t,t+r),r)
    L=L.lineTo(p+t,z-r).radiusArc((p-r,z+t),-r-t).lineTo(start,z+t)
    return L.close().extrude(span).translate((0,span/2,0)).val()


def leads(a,p):
    name=p['name']
    x,y,u,v=p['fab']
    dx,dy=round(u-x-.10,3),round(v-y-.1,3)
    dx=max(1.24,dx)
    tone='#292b31'
    z0=.12
    if name=='VO14642AABTR':
        dx,dy,z0,z,toe,span=6.65,7.25,.45,4.25,4.90,.48
        tone='#282c31'
    elif name=='DCU0008':
        z,toe,span=.95,1.83,.23
    elif p['lib']=='Package_QFP':
        z,toe,span=1.60,dx/2+1.,.22
    elif name.startswith('SOIC'):
        z,toe,span=1.80,3.0,.41
    elif name.startswith('TSSOP'):
        z,toe,span=1.20,3.20,.25
    elif name.startswith(('SOT-32','SOT-35','SOT-36')):
        z,toe,span=1.,1.175,.25
    elif name.startswith('Texas_DDF'):
        z,toe,span=1.10,1.60,.26
    else:
        z,toe,span=1.30,1.50,.38
    body=block(dx,dy,z0,z,fillet=min(dx*.05,.16))
    add(a,body,'body',tone)
    d=min(dx*.2,.68)
    index(a,-dx/2+d,dy/2-d,z,d*.52)
    one=gull(dx/2,toe,span,(z+z0)/2)
    for pin,x,y,w,h in p['pins']:
        if p['lib']=='Package_QFP' and abs(y)>abs(x):
            add(a,one,str(pin),LEAD,x=x,turn=90 if y>0 else -90)
        else:
            add(a,one,str(pin),LEAD,y=y,turn=0 if x>0 else 180)


def package(p):
    a=cq.Assembly(name=p['name'])
    if p['name']=='RGX0011A':
        qfn(a,p)
    elif p['lib']=='Oscillator':
        oscillator(a,p)
    elif len(p['pins'])==2:
        chip(a,p)
    else:
        leads(a,p)
    return a


def normalize(path):
    data=path.read_text(encoding='latin1')
    data=re.sub(r"'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d'","'2026-12-29T00:00:00'",data)
    data=re.sub(r"FILE_NAME\('[^']*'",f"FILE_NAME('{path.name}'",data)
    path.write_text('\n'.join(line.rstrip() for line in data.splitlines())+'\n',encoding='latin1')


def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--write',action='store_true')
    ap.add_argument('--out',type=Path,default=HERE/'Shapes')
    ap.add_argument('--source',type=Path)
    args=ap.parse_args()
    pins=json.loads(args.source.read_text()) if args.source else specifications()
    args.out.mkdir(exist_ok=True,parents=True)
    for p in pins:
        a=package(p)
        path=args.out/(p['name']+'.step')
        if args.write:
            a.export(str(path))
            normalize(path)
        model=cq.importers.importStep(str(path))
        actual=cq.Compound.makeCompound(model.vals())
        assert actual.isValid() and actual.Volume()>0,p['name']
        assert abs(actual.Volume()-a.toCompound().Volume())<.001,p['name']
        bb=actual.BoundingBox()
        assert abs(bb.zmin)<.0001 and bb.zmax+.04<p['allow'],p['name']
        print(p['name'],len(actual.Solids()),*(round(q,3) for q in (bb.xlen,bb.ylen,bb.zlen)))


if __name__=='__main__':
    main()
