"""Capture KiCad's native STEP body palette for a single compact FreeCAD feature."""
from collections import defaultdict
from datums import HERE,PHYSICAL
from solid import *
import hashlib
import itertools
import io
import sys


def key(s):
    return tuple(round(x,4) for x in (*s.CenterOfMass,s.Volume,s.Area))


def colour(v):
    return ''.join(f'{max(0,min(255,round(255*c))):02X}' for c in v[:3])


def import_palette(name):
    import FreeCADGui as Gui
    Gui.showMainWindow()
    import ImportGui
    Gui.getMainWindow().hide()
    path=PHYSICAL/name/(name+'.step')
    colors=defaultdict(list)
    doc=App.newDocument('BoardColors')
    ImportGui.insert(str(path),doc.Name)
    doc.recompute()
    for p in doc.Objects:
        if p.TypeId!='Part::Feature':
            continue
        shape=p.Shape.copy()
        shape.Placement=p.getGlobalPlacement()
        swatch=colour(p.ViewObject.DiffuseColor[0] if p.ViewObject.DiffuseColor else p.ViewObject.ShapeColor)
        colors[key(shape.Solids[0])].append(swatch)
    print(name,'solids',sum(len(x) for x in colors.values()),flush=True)
    App.closeDocument(doc.Name)
    original=Part.read(str(path))
    sequence=[]
    for s in original.Solids:
        values=colors.get(key(s))
        if not values:
            # Component centroids and areas sometimes fall on a rounding boundary.
            target=key(s)
            nearest=[k for k,v in colors.items() if v and max(abs(x-y) for x,y in zip(k,target))<.001]
            assert len(nearest)==1,(name,target,len(nearest))
            values=colors[nearest[0]]
        sequence.append(values.pop())
    assert all(not q for q in colors.values())
    return sequence


def table(name):
    result=io.StringIO()
    w=csv.writer(result,lineterminator='\n')
    path=PHYSICAL/name/(name+'.step')
    w.writerow(('Source','SHA256'))
    w.writerow((path.name,hashlib.sha256(path.read_bytes()).hexdigest()))
    w.writerow(('FirstSolid','LastSolid','RGB'))
    i=1
    for rgb,group in itertools.groupby(import_palette(name)):
        n=len(list(group))
        w.writerow((i,i+n-1,rgb))
        i+=n
    return result.getvalue()


def palette(name):
    source=PHYSICAL/name/(name+'.step')
    with (HERE/(name+'Colours.csv')).open() as f:
        rows=list(csv.reader(f))
    assert rows[1][1]==hashlib.sha256(source.read_bytes()).hexdigest()
    out=[]
    for i,j,swatch in rows[3:]:
        assert int(i)==len(out)+1
        out.extend([swatch]*(int(j)-int(i)+1))
    return out


if __name__=='__main__':
    for board in sys.argv[1:]:
        path=HERE/(board+'Colours.csv')
        path.write_text(table(board))
        print(board,len(palette(board)),'solid colors',flush=True)
