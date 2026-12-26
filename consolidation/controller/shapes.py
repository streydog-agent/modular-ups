#!/usr/bin/python3
"""Local component body and terminal envelopes. Reopen the neutral board against M01."""
import sys,os,csv
from design import *
sys.path.append('/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part
V=App.Vector
os.chdir(ROOT)
def bodies():
    sizes={'0603':(1.6,.8),'0805':(2,1.25),'1206':(3.2,1.6),'LQFP':(10,10),'SOIC-16W':(7.5,10.3),
           'SOIC-8':(7.5,5.85),'SOIC-14':(3.9,8.7),'SOT-23':(1.65,3.05),'VSSOP-8_2.3':(2.3,2),
           'VSSOP-8_3x':(3,3),'Oscillator':(3.2,2.5)}
    out=ROOT/'Models';out.mkdir(exist_ok=True)
    dimensions=[]
    for p in {p.land:p for p in parts.values()}.values():
        key=p.land.split(':')[1];h=p.height
        if p.ref[0]=='H':continue
        if p.ref[0]=='J':
            count=len(p.pins)
            shape=Part.makeCompound([Part.makeCylinder(.45,h,V(1.8*(i-(count-1)/2),0,0)) for i in range(count)])
        else:
            w,d=next(v for k,v in sizes.items() if k in key)
            shape=Part.makeBox(w,d,h,V(-w/2,-d/2,0))
            if p.ref[0] in 'UX':
                shape=shape.cut(Part.makeCylinder(.18,.2,V(-w/2+.38,d/2-.38,h-.08)))
        assert shape.isValid()
        shape.exportStep(str(out/(key+'.step')))
        d=shape.BoundBox
        dimensions.append([key,d.XLength,d.YLength,d.ZLength,len(shape.Solids),'Envelope only'])
    write('ModelIndex.csv','model width depth height solids level',dimensions)
if __name__=='__main__':bodies()
