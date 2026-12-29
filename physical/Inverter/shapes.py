"""Build local package solids using FreeCAD. Dimensions are in mm."""
import os
from pathlib import Path
import re
import sys

sys.path.insert(0,os.getenv("FREECAD_LIB","/usr/lib/freecad/lib"))
sys.path.extend(["/usr/share/freecad/Mod/Part","/usr/lib/freecad/Mod/Part"])
import FreeCAD as App
import Part
import FreeCADGui  # load compound serializers for standalone Debian FreeCAD
V = App.Vector
OUT = Path(__file__).resolve().parent/"Shapes"


def block(x,y,z,a,b,c):
    return Part.makeBox(a,b,c,V(x,y,z))


def chip(length,width,height,termination):
    # Ceramic centre, resistive coat and wraparound end caps.
    t=termination
    l0=length/2
    w0=width/2
    leaves=[block(x,-w0,0,t,width,height) for x in (-l0,l0-t)]
    leaves+= [block(t-l0,-w0,.045,length-2*t,width,height-.1),
              block(t-l0,-w0+.03,height-.055,length-2*t,width-.06,.055)]
    return Part.makeCompound(leaves)


def photomos():
    body=block(-3.2,-2.39,.2,6.4,4.78,2.7)
    body=body.makeFillet(.12,body.Edges)
    body=body.cut(Part.makeCylinder(.43,.16,V(-2.1,1.42,2.78)))
    parts=[body]
    for side in (-1,1):
        for cy in (-1.27,1.27):
            # Straight flats and two bends, conservative square bend profile.
            section=[(3.20,1.65),(3.91,1.65),(3.91,.20),(4.81,.20),
                     (4.81,0),(3.71,0),(3.71,1.45),(3.20,1.45)]
            outline=[V(side*x,cy-.235,z) for x,z in section]
            leg=Part.Face(Part.makePolygon(outline+[outline[0]])).extrude(V(0,.47,0))
            parts.append(leg)
    return Part.makeCompound(parts)


def main():
    OUT.mkdir(exist_ok=True)
    for name,body in {"AQY412EHAX":photomos(),
                      "R_2512_6332Metric":chip(6.35,3.2,.6,.55),
                      "R_0603_1608Metric":chip(1.6,.8,.45,.28)}.items():
        assert body.isValid() and body.Volume > 0
        path=OUT/(name+'.step')
        if sys.argv[1:] == ["--write"]:
            body.exportStep(str(path))
            text=path.read_text(encoding="latin-1")
            text=re.sub(r"'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d'","'2026-01-01T00:00:00'",text)
            text=re.sub(r"FILE_NAME\('[^']*'",f"FILE_NAME('{path.name}'",text)
            path.write_text(text,encoding="latin-1")
        actual=Part.read(str(path))
        assert actual.isValid()
        assert math_close(actual.Volume,body.Volume)
        print(name,len(actual.Solids),actual.BoundBox)


    assembly=Part.read(str(OUT.parent/"Inverter.step"))
    assert assembly.isValid() and len(assembly.Solids)>=25
    box=assembly.BoundBox
    assert all(abs(a-b)<.01 for a,b in zip(
        (box.XMin,box.XMax,box.YMin,box.YMax,box.ZMin,box.ZMax),
        (0,73,-28,0,-.04,4.495)))
    print("Assembled carrier",len(assembly.Solids),"solids",box)


def math_close(a,b):
    return abs(a-b) < .0001


if __name__=="__main__":
    main()
