"""K01 custom prototypes. Parametric box, fillet, cylinder and cut features."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'compact-kit'))
from model import *
def create(doc,rule,w,d,h,ops):
    def block(x,y,z,a,b,c,rad=0,axis='A'):
        base=doc.addObject('Part::Box','Stock')
        base.Length=a;base.Width=b;base.Height=c;base.Placement=App.Placement(V(x,y,z),App.Rotation())
        doc.recompute()
        ops.append(['box',x,y,z,a,b,c,axis,rad])
        if not rad:return base
        items=[(i+1,rad,rad) for i,e in enumerate(base.Shape.Edges) if axis=='A' or getattr(e.BoundBox,axis+'Length')>1e-6]
        f=doc.addObject('Part::Fillet','Round')
        f.Base=base;f.Edges=items;base.Visibility=False
        doc.recompute()
        return f
    def cyl(x,y,z,r,t):
        a=doc.addObject('Part::Cylinder','Bore')
        a.Height=t;a.Radius=r;a.Placement=App.Placement(V(x,y,z),App.Rotation())
        ops.append(['cylinder',x,y,z,'','',t,'Z',r]);doc.recompute()
        return a
    def cut(a,b):
        f=doc.addObject('Part::Cut','Cut')
        f.Base=a;f.Tool=b;a.Visibility=b.Visibility=False
        doc.recompute()
        return f
    if rule in ['tap','spine']:
        s=block(0,0,0,w,d,h,.3 if rule=='tap' else 1.2)
        holes=[(w/2,d/2)] if rule=='tap' else itertools.product([109,229],[7,126])
        for u,v in holes:s=cut(s,cyl(u,v,-1,2 if rule=='tap' else 2.35,h+2))
        return s
    if rule=='cyl':return cyl(w/2,d/2,0,w/2,h)
    if rule=='ring':return cut(cyl(12,12,0,12,h),cyl(12,12,-1,9.25,h+2))
    if rule=='shell':
        return cut(block(0,0,0,w,d,h,6,'X'),block(2,3,3,19,154,90,4,'X'))
    if rule in ('case','rim','pocket'):
        dx,dy,r,rr={'case':(3,2,11,8),'rim':(2,2,7,5),'pocket':(2.7,2.7,6,3.3)}[rule]
        return cut(block(0,0,0,w,d,h,r,'Z'),block(dx,dy,-1,w-2*dx,d-2*dy,h+2,rr,'Z'))
    if rule=='B':return block(0,0,0,w,d,h)
    return block(0,0,0,w,d,h,float(rule[1:]),rule[0])
def compare(s,t,key):
    assert s.isValid() and t.isValid() and len(s.Solids)==len(t.Solids)
    assert max(abs(a-b) for a,b in zip(bounds(s),bounds(t)))<.0001,key
    assert abs(s.Volume-t.Volume)<1e-6*max(1,s.Volume),(key,s.Volume,t.Volume)
    center=lambda a:sum((q.CenterOfMass*q.Volume for q in a.Solids),V())/a.Volume
    assert (center(s)-center(t)).Length<1e-4,key
def normalized(s):return s.translated(-V(*bounds(s)[:3]))
def main():
    parts=hardware([])
    import FreeCADGui as Gui
    Gui.showMainWindow()
    pref=App.ParamGet('User parameter:BaseApp/Preferences/Document')
    pref.SetInt('CountBackupFiles',0);pref.SetBool('CreateBackupFiles',False);pref.SetBool('SaveThumbnail',False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
    folder=M/'parts';folder.mkdir(exist_ok=True)
    table=[];recipe=[];places=[];audit=[]
    for k,sp in spec.catalog.items():
        group=[p for p in parts if p.part==k]
        s=normalized(group[0].shape)
        w,d,h=bounds(s)[3:]
        stock='BUY' if sp.recipe=='RFQ' else 'MAKE'
        table.append([k,'K01',sp.title,stock,sp.material,sp.method,len(group),sp.price,w,d,h,sp.requirement,'HOLD'])
        for p in group:
            compare(s,normalized(p.shape),p.uid)
            places.append([k,p.unit,p.key,*bounds(p.shape),sp.title,'HOLD'])
        if stock=='BUY':continue
        doc=App.newDocument('K01_'+k)
        ops=[]
        obj=create(doc,sp.recipe,w,d,h,ops)
        compare(s,obj.Shape,k)
        for i,a in enumerate(ops):recipe.append([k,i+1,'remove' if i else 'keep',*a])
        obj.Label=k+' / '+sp.title
        for name,text in [('ID',k),('Revision','K01'),('StockType',sp.material),('Inspect',sp.requirement),('Approval','HOLD')]:
            obj.addProperty('App::PropertyString',name,'Review')
            setattr(obj,name,text)
        obj.ViewObject.ShapeColor=rgb(group[0].color)
        doc.recompute();view=Gui.activeDocument().activeView();view.viewAxonometric();view.fitAll()
        f=folder/(k+'.FCStd');t=folder/(k+'.step')
        doc.saveAs(str(f));App.closeDocument(doc.Name)
        test=App.openDocument(str(f));test.recompute()
        native=next(x for x in test.Objects if hasattr(x,'Approval'))
        compare(native.Shape,s,k);native.Shape.exportStep(str(t))
        export=Part.read(str(t));compare(export,s,k)
        audit.append([k,len(group),round(s.Volume,6),round(native.Shape.Volume,6),round(export.Volume,6),'PASS','HOLD'])
        App.closeDocument(test.Name)
        print(k,w,d,h,flush=True)
    write(M/'Parts.csv','id rev title type material process quantity estimate_USD width depth height instruction status',table)
    write(M/'Operations.csv','id step action form x y z width depth height axis radius',recipe)
    write(M/'Instances.csv','id unit key x0 y0 z0 x1 y1 z1 title status',places)
    write(M/'Reopen.csv','id quantity assembly_mm3 native_mm3 STEP_mm3 result status',audit)
if __name__=='__main__':main()
