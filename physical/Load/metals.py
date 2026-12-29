"""Oriented sheet sections and reference gauges shared with Station."""
from loadkit import *
from sheet import Plate,Channel,Metal,Axis,Hole

A12=Metal(CASE,1.2,1.5,.4,10)
A15=Metal(CASE,1.5,1.8,.4,12)
S08=Metal(SS,.8,1.6,.4,8)
S10=Metal(SS,1.,1.6,.4,8)
S15=Metal(SS,1.5,2.4,.4,12)

def plane(stock,point,u,v,x0,y0,x1,y1,r=0.):
    profile=(lever_plate(x0,y0,0,x1-x0,y1-y0,stock.thickness,r)
             if r else block(x0,y0,0,x1,y1,stock.thickness))
    return Plate(stock,V(point),u,v,u.cross(v),profile)

def ready(m,id,doc,part,label,col=AL,frame=None,origin='',note=''):
    spec=doc.finish(m,id,label,col)
    spec.part=part
    spec.origin=origin
    spec.note=note
    if frame:
        spec.shape=orient(spec.shape,*frame)
        doc.basis=frame
    return spec

def counterfast(m,name,point,normal,*,d=2.,length=6.,head=3.8,hexsize=1.3):
    return m.add(name,'Flush head M'+mm(d),screw(d,point+.075*normal,normal*length,
             flat=True,head=head,hexsize=hexsize),STEEL,SS,PURCHASE,
             'DIN 7991 M'+mm(d)+' x '+mm(length))
