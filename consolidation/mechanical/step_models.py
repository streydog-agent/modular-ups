"""Export FreeCAD component envelopes in the KiCad footprint coordinate system."""
from pathlib import Path
import json,sys
from collections import defaultdict
from kit_audit import read_models, App, Part
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'power'))
from models import model_name
out=root/'power/Shapes'
out.mkdir(exist_ok=True)
board=next(b for b in json.loads((root/'review/geometry.json').read_text()) if b['id']=='Power')
solids=defaultdict(list)
for label,body in read_models('Power'):
    ref=label.split()[0].split('.')[0]
    solids[ref].append((label,body))
V=App.Vector


def local(body,p):
    # FreeCAD global XY to KiCad model XY. Positive Z is out of the mounting face.
    u,v=p['origin']
    back=p['face']=='B.Cu'
    shape=body.copy()
    shape.translate(V(u-77,-107-v,-88.9 if back else -90.5))
    shape.rotate(V(),V(0,0,1),180-p['angle'])
    if back:shape.rotate(V(),V(1,0,0),180)
    return shape


def export(board=board, solids=solids, model_name=model_name, local=local, out=out):
    import FreeCADGui as Gui
    Gui.showMainWindow()
    import ImportGui
    seen={}
    for p in board['parts']:
        ref=p['ref']
        name=model_name(ref,p['package'])
        if not name:continue
        collection=[(label,local(body,p)) for label,body in solids[ref]]
        assert collection,ref
        shape=Part.Compound([s for _,s in collection])
        box=shape.BoundBox
        sig=(box.XMin,box.YMin,box.ZMin,box.XMax,box.YMax,box.ZMax,shape.Volume)
        if name in seen:
            assert max(abs(i-j) for i,j in zip(sig,seen[name]))<1e-4,(ref,name,sig,seen[name])
            continue
        seen[name]=sig
        doc=App.newDocument('Package')
        items=[]
        for label,s in collection:
            piece=doc.addObject('Part::Feature','Envelope')
            piece.Label=label.split('   /   ')[-1]
            # The STEP writer can omit the root transform of a single object.
            piece.Shape=Part.Compound([s]) if len(collection)==1 else s
            color='242f40' if ref[0] in 'UQRD' else '148995' if ref=='C502' else 'ca944e'
            if 'vent end' in label or 'rear terminals' in label or 'lead' in label or 'wing' in label or 'exposed' in label:color='bebec1'
            if "seal envelope" in label:color="455e6c"
            if 'pin one' in label or 'positive mark' in label:color='efe4ad'
            piece.ViewObject.ShapeColor=tuple(int(color[i:i+2],16)/255 for i in (0,2,4))
            items.append(piece)
        doc.recompute()
        file=str(out/(name+'.step'))
        ImportGui.export(items,file)
        App.closeDocument(doc.Name)
        check=Part.read(file)
        assert len(check.Solids)==len(shape.Solids) and abs(check.Volume-shape.Volume)<.001,ref
        def center(item):
            return sum((x.CenterOfMass*x.Volume for x in item.Solids),V())/item.Volume
        assert (center(check)-center(shape)).Length<1e-5,ref
    print(len(seen),'package models reloaded')


if __name__=='__main__':export()
