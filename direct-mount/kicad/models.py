"""Regenerate DP2 STEP review envelopes with Debian FreeCAD. Local Y points up the PCB drawing."""
from pathlib import Path
import os, sys, tempfile
prefs=tempfile.TemporaryDirectory()
for key in ('HOME','XDG_CONFIG_HOME','XDG_RUNTIME_DIR','XDG_CACHE_HOME','XDG_DATA_HOME','TMPDIR'):
    os.environ[key]=prefs.name
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path[:0]=['/usr/lib/freecad/lib','/usr/share/freecad/Mod/Part','/usr/lib/freecad/Mod/Part']
import FreeCAD as App
import Part

out=Path(__file__).resolve().parent/'Power/Shapes'
V=App.Vector
def write(name,solids):
    s=Part.makeCompound(solids)
    assert s.isValid()
    s.exportStep(str(out/(name+'.step')))

# KEM_A4121_APL90, type A straight leads. W,H,L,L2 maxima, proxy vent/seals.
case=Part.makeBox(8.5,24.5,54.3,V(-4.25,-12.25,4))
vent=Part.makeBox(8.5,10,2.6,V(-4.25,-5,58.3))
mark=Part.makeBox(.05,.55,3,V(-4.25,4.725,6)).fuse(Part.makeBox(.05,3,.55,V(-4.25,3.5,7.225))).removeSplitter()
parts=[case.cut(mark),mark,vent]
for y,r in [(5,2.5),(-5,1.2)]:
    pin=Part.makeCylinder(.5,6.5,V(0,y,-2.5))
    parts.extend([Part.makeCylinder(r,2.5,V(0,y,1.5)).cut(pin),pin])
write('CP_APL90_LH_Straight_P10',parts)
# Coilcraft drawing 932-2. Body nominal W,L, maximum depth. Solid envelope.
parts=[Part.makeBox(26.92,16.97,23.24,V(-13.46,-8.485,.15))]
for x in [-7.95,7.95]:
    for y in [-5.69,5.69]:
        parts.append(Part.makeCylinder(.61,3.30,V(x,y,-3.15)))
for x,y in [(-8.255,2.615),(8.255,-2.615)]:
    parts.append(Part.makeBox(3.81,.76,3.30,V(x-1.905,y-.38,-3.15)))
write('L_Coilcraft_AGP2923',parts)
