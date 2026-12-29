"""Construct review envelopes in KiCad's front-footprint STEP coordinates.

Run with CadQuery 2.7. The heights are integration budgets. Datum Z=0 is
the component face of the board. X follows the native footprint. In STEP
Y runs up so every pad position uses the negative of its KiCad Y.
"""
from pathlib import Path
from math import copysign, isclose
import argparse
import json
import re

import cadquery as cq


POLYMER=(.145,.17,.20)
LIGHT=(.88,.9,.9)
METAL=(.68,.71,.72)
PLATE=(.43,.48,.53)
NICKEL=(.57,.48,.35)
CERAMIC=(.65,.49,.30)
BLUE=(.09,.25,.32)
RED=(.65,.14,.08)


def solid(x,y,dx,dy,lo,hi,radius=0):
    shape = cq.Workplane('XY').center(x,y).box(dx,dy,hi-lo,centered=(True,True,False))
    if radius:
        shape = shape.edges('|Z').fillet(radius)
    return shape.translate((0,0,lo))


def disc(x,y,r,lo,hi):
    return cq.Workplane('XY').center(x,y).circle(r).extrude(hi-lo).translate((0,0,lo))


class Part:
    def __init__(self,row):
        self.key = row['model']
        self.part = row['package']
        self.height = row['height']
        self.pads = [(n,x,-y,w,h,d) for n,x,y,w,h,d in row['pads']]
        a,b,c,e=row['fab']
        stroke=.12 if self.part in {
            'DWZ0008A','DDF0008A','DRV0006A','CQB50W8','G9EJH_1_P_E',
            'G2R_1A_E','CP_GYC_10x12.5_W','C_CKG57K_6x5'} else .10
        self.dx,self.dy=round(c-a-stroke,4),round(e-b-stroke,4)
        self.a=cq.Assembly(name=self.key)
        self.shapes=[]

    def add(self,obj,name,color):
        assert obj.val().isValid(), (self.key,name)
        self.a.add(obj,name=f'{len(self.shapes)+1:02}_{name}',color=cq.Color(*color))
        self.shapes.append(obj.val())

    def chip(self):
        x,y,h=self.dx,self.dy,self.height
        length=min(.8,x*.16)
        cap=self.key.startswith('C_')
        fuse=self.key.startswith('Fuse_')
        color=CERAMIC if cap else LIGHT
        z=.045
        self.add(solid(0,0,x-2*length,y,z+.04,h if cap or fuse else h-.16),'Substrate',color)
        if not cap and not fuse:
            self.add(solid(0,0,x-2*length,y,h-.16,h),'Film',POLYMER)
        for i in (-1,1):
            self.add(solid(i*(x-length)/2,0,length,y,z,h),'End',METAL)

    def shunt(self):
        # The WSK sense contacts are on opposite corners.
        self.add(solid(0,0,6.35,3.2,.24,self.height),'Element',PLATE)
        for n,x,y,w,h,d in self.pads:
            end=min(abs(x)+w/2,3.175)
            inner=max(abs(x)-w/2,1.92)
            self.add(solid(copysign((end+inner)/2,x),y,end-inner,min(h,1.95),.05,.24),'Land'+n,METAL)

    def stacked(self):
        self.add(solid(0,0,5.7,4.9,.47,self.height,.08),'Stack',CERAMIC)
        for i in (-1,1):
            self.add(solid(i*3.00,0,.30,4.35,.25,self.height-.30),'Frame',NICKEL)
            self.add(solid(i*2.68,0,.94,4.35,.05,.25),'Toe',METAL)

    def diode(self):
        x,y,h=self.dx,self.dy,self.height
        self.add(solid(0,0,x,y,.25,h-.04,.08),'Case',POLYMER)
        self.add(solid(-.34*x,0,.10*x,.87*y,h-.04,h),'Cathode',LIGHT)
        for n,u,v,w,t,d in self.pads:
            x1=max(abs(u)-.38*w,.18*x)
            x2=abs(u)+.26*w
            self.add(solid(copysign((x1+x2)/2,u),v,x2-x1,min(t*.9,y*.8),.045,.25),'Terminal'+n,METAL)

    def gull(self,x,y,w,edge,seat):
        a=abs(x)
        side=copysign(1,x)
        # Gull-wing simplified to its three straight facets.
        foot=max(a+.17,edge+.35)
        knee=edge+.18*(foot-edge)
        toe=edge+.62*(foot-edge)
        section=[(edge,seat),(knee,seat),(toe,.05),(foot,.05),
                 (foot,.17),(toe+.03,.17),(knee+.03,seat+.12),(edge,seat+.12)]
        return (cq.Workplane('XZ').polyline([(side*i,j) for i,j in section]).close()
                .extrude(w).translate((0,y+w/2,0)))

    def ic(self):
        x,y,h=self.dx,self.dy,self.height
        leadless=self.key=='DRV0006A'
        self.add(solid(0,0,x,y,.16 if leadless else .25,h-.04,.075),'Package',POLYMER)
        self.add(disc(-.30*x,.34*y,min(.30,x*.093),h-.04,h),'Pin_1',LIGHT)
        for n,u,v,w,t,d in self.pads:
            if leadless:
                toe=solid(u*.9,v,min(w,.25) if u else w,t,.045,.16)
            else:
                toe=self.gull(u,v,t*.68,x/2,h*.44)
            self.add(toe,'Lead_'+n,METAL)

    def d2pak(self):
        self.add(solid(1.05,0,8.9,10,.05,1.),'Tab_2',METAL)
        self.add(solid(.05,0,8.9,10,1.,self.height-.04,.22),'Body',POLYMER)
        self.add(disc(-2.7,3,.27,self.height-.04,self.height),'Pin_1',LIGHT)
        for n,x,y,w,t,d in self.pads:
            if n!='2':
                self.add(self.gull(x,y,.91,4.4,2.65),'Lead_'+n,METAL)

    def relay(self):
        high=self.key.startswith('G9')
        tint=POLYMER if high else BLUE
        self.add(solid(0,0,self.dx,self.dy,.20,self.height-.06,.6),'Relay_case',tint)
        for j,(n,x,y,w,t,d) in enumerate(self.pads):
            dx,dy=(.80,1.20) if high else (.30,1.0)
            self.add(solid(x,y,dx,dy,-3.75,.20),'Blade_'+n,METAL)
            if j==0:
                self.add(disc(x,y,1.1,self.height-.06,self.height),'Pin_1',RED if high else LIGHT)

    def module(self):
        # Standard CQB, tapped through inserts. Inner Ø is illustrative.
        # The case above the mounting face is 12.7 mm nominal.
        anchors=[(x,y) for n,x,y,w,t,d in self.pads if not n]
        assert len(anchors)==2
        for lo,hi,color,name in [(0,11.65,BLUE,'Case'),(11.65,12.7,METAL,'Baseplate')]:
            shape=solid(0,0,57.9,36.8,lo,hi,.65)
            for x,y in anchors:
                shape=shape.cut(disc(x,y,2.22,lo-.1,hi+.1))
            self.add(shape,name,color)
        for x,y in anchors:
            self.add(disc(x,y,2.22,0,12.7).cut(disc(x,y,1.5,-.1,12.8)),'Insert_M3',NICKEL)
        for n,x,y,w,t,d in self.pads:
            if n:
                self.add(disc(x,y,.75 if n in {'4','8'} else .50,-4.,0),'Post_'+n,METAL)

    def can(self):
        smt=self.key.startswith('CP_GYC')
        x=0 if smt else 2.5
        bottom=1.20 if smt else .46
        if smt:
            profile=[(-5.15,-3.55),(-3.55,-5.15),(5.15,-5.15),(5.15,5.15),(-3.55,5.15),(-5.15,3.55)]
            self.add(cq.Workplane('XY').polyline(profile).close().extrude(.95).translate((0,0,.25)),
                     'Foot',POLYMER)
            for i in (-1,1):
                self.add(solid(4.25*i,0,4.4,.85,.045,.25),'Terminal',METAL)
                for k in (-1,1):
                    self.add(solid(4.55*i,k*1.50,1.6,.6,.045,.25),'Anchor',METAL)
        else:
            self.add(disc(x,0,4.6,.06,.46),'Base',POLYMER)
            for n,u,v,w,t,d in self.pads:
                self.add(disc(u,v,.30,-3.85,.06),'Lead_'+n,METAL)
        h=self.height
        self.add(disc(x,0,5,bottom,h-.28),'Can',PLATE if smt else BLUE)
        self.add(disc(x,0,4.65,h-.28,h-.04),'Vent',METAL)
        self.add(solid(x+3.35,0,.64,4.,h-.04,h),'Minus',POLYMER)

    def build(self):
        k=self.key
        if k.startswith('C_CKG'):
            self.stacked()
        elif k.startswith(('C_','R_','Fuse_')):
            self.chip()
        elif k.startswith('WSK'):
            self.shunt()
        elif k.startswith(('D_','SOD-')):
            self.diode()
        elif k.startswith('TO-263'):
            self.d2pak()
        elif k.startswith('G'):
            self.relay()
        elif k=='CQB50W8':
            self.module()
        elif k.startswith(('CP_','25SEPF')):
            self.can()
        else:
            self.ic()
        dims=cq.Compound.makeCompound(self.shapes).BoundingBox()
        assert dims.zmax<=self.height+1e-5 and dims.zmin>=-4.60001,self.key
        print(self.key,*[round(t,3) for t in (dims.xmin,dims.ymin,dims.zmin,dims.xmax,dims.ymax,dims.zmax)])

    def write(self,path):
        self.a.export(str(path))
        data=path.read_text()
        data=re.sub(r"'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d'","'2026-12-29T00:00:00'",data)
        path.write_text('\n'.join(t.rstrip() for t in data.splitlines())+'\n')


def generate(source,dest):
    dest.mkdir(parents=True,exist_ok=True)
    for r in json.loads(source.read_text()):
        shape=Part(r)
        shape.build()
        shape.write(dest/(shape.key+'.step'))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path)
    ap.add_argument('dest',type=Path)
    opts=ap.parse_args()
    generate(opts.source,opts.dest)
