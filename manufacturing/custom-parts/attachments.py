"""C01 forming inserts, loose receiving gauge and thermal body fit against K01."""
from magnetic import D,ROOT,App,Part,rows,bb,box,V,X,Y,Z
import sys,math,csv
def bundle(name,shapes):
    import FreeCADGui as Gui,Import
    Gui.showMainWindow()
    pref=App.ParamGet('User parameter:BaseApp/Preferences/Document')
    pref.SetInt('CountBackupFiles',0);pref.SetBool('CreateBackupFiles',False);pref.SetBool('SaveThumbnail',False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
    d=App.newDocument(name)
    for k,s,c in shapes:
        assert s.isValid()
        o=d.addObject('Part::Feature','Item');o.Label=k
        o.Shape=s;o.ViewObject.ShapeColor=tuple(v/255 for v in bytes.fromhex(c))
        o.ViewObject.DisplayMode='Flat Lines';o.ViewObject.LineWidth=1
    d.recompute();view=Gui.activeDocument().activeView();view.viewAxonometric();view.fitAll()
    d.saveAs(str(D/(name+'.FCStd')))
    Import.export(d.Objects,str(D/(name+'.step')))
    App.closeDocument(d.Name)
def tools():
    items=[]
    for x,name,t,gauge in ((0,'Q',.47,1.11),(28,'D',.70,1.22)):
        mandrel=box(x-7,t/2,-5.5-t/2,14,2.20-t/2,5.5)
        fillet=[e for e in mandrel.Edges if e.Length>13 and abs(e.CenterOfMass.y-t/2)<1e-5 and abs(e.CenterOfMass.z+t/2)<1e-5]
        assert len(fillet)==1
        mandrel=mandrel.makeFillet(1.6-t/2,fillet)
        jaw=box(x-7,1.65,t/2,14,.55,2)
        plate=box(x-10,8,-1.6,20,12,1.6)
        for dx in (2.54,0,-2.54):
            plate=plate.cut(Part.makeCylinder(gauge/2,2,V(x+dx,14,-1.8)))
        assert len(plate.Faces)==9
        items.extend([(name+' / anvil',mandrel,'375467'),(name+' / follower',jaw,'EB9C39'),(name+' / gauge',plate,'80B7B4')])
    return items
def probes():
    # Keep the long end at point +10 axis. No implied wire route.
    tips=[('RT1401',V(37,162,95.30),X,'MECH_Cooler'),('RT1402',V(24.05,143.1,45),Y,'I2'),
          ('RT1403',V(33.4,79,61.8),Y,'MECH_Interfaces008'),('RT1404',V(34,133.30,82),X,'MECH_Boards010'),
          ('RT1405',V(24.5,37.5,110.85),X,'MECH_Cooler019')]
    items=[];data=[];targets={}
    for name in ('Deployed','L501'):
        path=ROOT/'compact-kit/Deployed.FCStd' if name=='Deployed' else D/'L501.FCStd'
        d=App.openDocument(str(path))
        for o in d.Objects:
            if name=='L501':
                targets[o.Label.split()[0]]=o.Shape
            elif hasattr(o,'Members') and o.Label.startswith('Source1 '):
                for n,s in zip(o.Members.split(),o.Shape.childShapes(),strict=True):
                    if n!='MECH_Interfaces':targets[n]=s
        App.closeDocument(d.Name)
    for k,pt,axis,seat in tips:
        tip=Part.makeCylinder(1.5,10,pt,axis)
        a=bb(tip)
        candidates=[]
        for n,s in targets.items():
            b=s.BoundBox
            if not any([a[0]-b.XMax>1,a[1]-b.YMax>1,a[2]-b.ZMax>1,b.XMin-a[3]>1,b.YMin-a[4]>1,b.ZMin-a[5]>1]):
                gap=s.distToShape(tip)[0]
                v=s.common(tip).Volume if gap<1e-6 else 0
                candidates.append((n,gap,v))
        assert any(n==seat for n,g,v in candidates),(k,seat,candidates)
        hit=sum(t[-1] for t in candidates)
        print(k,seat,candidates,flush=True)
        if hit<1e-5:
            items.append((k+' / reference probe, no leads',tip,'127878'))
        for n,gap,v in candidates:
            data.append([k,*pt,'X' if axis.x else 'Y',seat,n,gap,v,'reject' if hit>1e-5 else 'tip only'])
    assert len(items)==4
    rows('ProbeFit','ref X Y Z axis target near gap_mm overlap_mm3 result',data)
    return items
def test(tips):
    out=[]
    for n in ['FormTools','ProbeTips']:
        d=App.openDocument(str(D/(n+'.FCStd')));d.recompute()
        for o,(name,shape,_) in zip(d.Objects,tips if n=='ProbeTips' else tools(),strict=True):
            assert o.Label==name
            assert abs(o.Shape.Volume-shape.Volume)<1.e-5
            assert max(abs(v-w) for v,w in zip(bb(o.Shape),bb(shape)))<1.e-5
        a=Part.makeCompound([o.Shape for o in d.Objects])
        App.closeDocument(d.Name)
        b=Part.read(str(D/(n+'.step')))
        assert len(a.Solids)==len(b.Solids) and a.isValid() and b.isValid()
        assert abs(a.Volume-b.Volume)<1.e-4
        out.append([n,len(a.Solids),a.Volume,b.Volume])
    rows('AuxReopen','model solids FCStd_mm3 STEP_mm3',out)
if __name__=='__main__':
    p=probes()
    if '--build' in sys.argv:
        bundle('FormTools',tools())
        bundle('ProbeTips',p)
    if '--trial' not in sys.argv:test(p)
