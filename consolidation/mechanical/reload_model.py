"""Reopen the saved files in a separate headless FreeCAD process."""
from math import cos
from pathlib import Path
from zipfile import ZipFile
import sys,xml.etree.ElementTree as ET
import FreeCAD as App
import Part

def reload(name,count,step_info):
    filename=Path(name+'.FCStd')
    with ZipFile(filename) as archive:
        assert archive.testzip() is None
        settings=ET.fromstring(archive.read('GuiDocument.xml')).find('.//Camera').get('settings').splitlines()
        # Check the actual saved camera, not the requested GUI animation.
        if name in ('Power','Control'):
            orientation=next((line for line in settings if 'orientation' in line),'orientation 0 0 1 0')
            a,b,c,angle=map(float,orientation.split()[-4:])
            z=cos(angle)+c*c*(1-cos(angle))
            assert (1 if name=='Control' else -1)*z>.9999,(name,z)
    doc=App.openDocument(str(filename.resolve()))
    doc.recompute()
    shapes=[o.Shape for o in doc.Objects if o.TypeId=='Part::Feature']
    assert len(shapes)==count
    assert all('Invalid' not in o.State for o in doc.Objects)
    assert all(s.isValid() and s.Solids for s in shapes)
    if step_info:
        expected=int(step_info[0])
        volume=float(step_info[1])
        assert sum(len(s.Solids) for s in shapes)==expected
        assert abs(sum(s.Volume for s in shapes)-volume)<1e-5*volume
        final=Part.read(str(filename.with_suffix('.step')))
        assert len(final.Solids)==expected,(expected,len(final.Solids))
        assert abs(final.Volume-volume)<1e-5*volume,(volume,final.Volume)
    App.closeDocument(doc.Name)
    print('Reloaded',name,count,'features',flush=True)

if __name__=='__main__':reload(sys.argv[1],int(sys.argv[2]),sys.argv[3:])
