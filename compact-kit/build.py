"""Build or independently re-open K01 poses. No physical operations."""
from model import *
import hashlib,struct
def outline(boxes):
    return [round(max(b[k+3] for b in boxes)-min(b[k] for b in boxes),5) for k in (0,1,2)]
def records(name,parts):
    cards=defaultdict(list)
    for p in parts:cards[(p.unit,p.family)].append(p)
    return cards
def export(name,parts):
    cards=records(name,parts)
    # Make all source occurrences refer to one identical part definition in STEP.
    import Import
    d=App.newDocument(name+'K01')
    reference={}
    for (unit,family),items in cards.items():
        obj=d.addObject('Part::Feature','Section')
        obj.Label=unit+' / '+family
        if unit in ('Source2','Source3'):
            s=reference[family].translated(V(86*(int(unit[-1])-1),0,0))
        else:
            s=Part.makeCompound([p.shape for p in items])
            if unit=='Source1':reference[family]=s
        obj.Shape=s
    d.recompute()
    Import.export(d.Objects,str(D/(name+'.step')))
    App.closeDocument(d.Name)
    print('STEP',name,len(cards),'groups',flush=True)
    import FreeCADGui as Gui
    Gui.showMainWindow()
    pref=App.ParamGet('User parameter:BaseApp/Preferences/Document')
    pref.SetInt('CountBackupFiles',0);pref.SetBool('CreateBackupFiles',False);pref.SetBool('SaveThumbnail',False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
    d=App.newDocument(name);d.Label='K01   /   '+name+'   /   partial physical scope   /   HOLD'
    groups={}
    for (unit,family),items in cards.items():
        if unit not in groups:
            groups[unit]=d.addObject('App::Part','Unit')
            groups[unit].Label=unit
        obj=d.addObject('Part::Feature','Deck')
        groups[unit].addObject(obj)
        obj.Label=unit+'  /  '+family
        obj.Shape=Part.makeCompound([p.shape for p in items])
        for key,val in [('Members',' '.join(p.key for p in items)),('Revision','K01'),('Status','HOLD')]:
            obj.addProperty('App::PropertyString',key,'Kit')
            setattr(obj,key,val)
        obj.ViewObject.DisplayMode='Shaded';obj.ViewObject.LineWidth=1
        obj.ViewObject.DiffuseColor=[rgb(p.color) for p in items for face in p.shape.Faces]
        if name=='Packed' and unit in ('Lid','Clips'):obj.Visibility=False
    d.recompute();view=Gui.activeDocument().activeView();view.viewAxonometric();view.fitAll()
    d.saveAs(str(D/(name+'.FCStd')));App.closeDocument(d.Name)
    print('FCStd',name,len(cards),'cards',flush=True)

def verify(name):
    path=D/(name+'.FCStd')
    with zipfile.ZipFile(path) as a:assert a.testzip() is None
    doc=App.openDocument(str(path));doc.recompute()
    pieces=[o for o in doc.Objects if o.TypeId=='Part::Feature']
    assert all('Invalid' not in o.State for o in doc.Objects)
    assert all(o.Shape.isValid() and o.Status=='HOLD' for o in pieces)
    s=Part.makeCompound([o.Shape for o in pieces])
    m=rows(D/(name+'.csv'))
    assert len(s.Solids)==sum(int(r['solids']) for r in m)
    assert sum(len(o.Members.split()) for o in pieces)==len(m)
    for obj in pieces:
        unit,deck=obj.Label.split('  /  ')
        entries=[r for r in m if r['unit']==unit and r['deck']==deck]
        assert obj.Members.split()==[r['key'] for r in entries]
        assert len(obj.Shape.Solids)==sum(int(r['solids']) for r in entries)
        aa=sum(float(r['volume_mm3']) for r in entries)
        assert abs(obj.Shape.Volume-aa)<max(.001*len(entries),aa*1e-5),(unit,deck,aa,obj.Shape.Volume)
    size=bounds(s);v=s.Volume
    App.closeDocument(doc.Name)
    t=Part.read(str(D/(name+'.step')))
    print(name,len(pieces),len(s.Solids),len(t.Solids),v,t.Volume,size,bounds(t),flush=True)
    assert len(s.Solids)==len(t.Solids) and abs(v-t.Volume)<v*1e-5
    assert max(abs(x-y) for x,y in zip(size,bounds(t)))<1e-4
    assert t.isValid()
    write(D/(name+'Reopen.csv'),'pose objects groups FCStd_solids STEP_solids FCStd_mm3 STEP_mm3 x0 y0 z0 x1 y1 z1 valid release',
          [[name,len(m),len(pieces),len(s.Solids),len(t.Solids),round(v,4),round(t.Volume,4),*size,'PASS','HOLD']])
def mesh(name,parts,path):
    # Intermediate triangles for the illustrations. Preserve unit and deck names.
    with open(path/(name+'.tri'),'wb') as f:
        for p in parts:
            v,tri=p.shape.tessellate(.08)
            f.write((json.dumps([p.unit,p.family,p.key,p.title,p.color,len(v),len(tri)])+'\n').encode())
            f.write(b''.join(struct.pack('fff',*xyz) for xyz in v))
            f.write(b''.join(struct.pack('III',*ix) for ix in tri))
def run():
    name,task=sys.argv[1:3]
    assert name in ['Packed','Deployed']
    if task=='verify':return verify(name)
    packed=name=='Packed'
    base=core();kit=hardware(base)
    parts=assemble(base,kit,packed)
    print(name,len(parts),flush=True)
    if task=='export':export(name,parts)
    elif task=='mesh':mesh(name,parts,Path(sys.argv[3]))
    elif task=='checks':
        from checks import inspect
        inspect(name,parts,base,kit)
    else:raise ValueError(task)
if __name__=='__main__':run()
