"""Cold independent readback of the native document. Never save a changed copy."""
from assembly import *
from collections import defaultdict
import zipfile

HEADER='Assembly Items Solids Volume_mm3 Xmin Ymin Zmin Xmax Ymax Zmax State'

def change(d,**kw):
    for key,value in kw.items():d.Review.set(ROW[key],str(value))
    d.recompute()
    validate(d)

def visibility(d,shown,hidden):
    for request,group in ((True,shown),(False,hidden)):
        for name in group:
            o=getattr(d,'Group_'+name)
            assert o.Visibility==request,(name,request,o.Visibility)

def inspection(d):
    records=defaultdict(dict)
    for obj in d.Objects:
        if 'ReleaseState' not in obj.PropertiesList:continue
        k=obj.AssemblyID
        name=obj.InstanceID
        assert obj.ReleaseState==HOLD and name not in records[k],name
        assert obj.Shape.isValid(),name
        records[k][name]=obj
    assert set(records)==set(CHARTS)
    card=records['Inverter']['PCB']
    assert card.SourceSHA256==digest(PCB)
    assert len(card.Shape.Solids)==66 and vec(bounds(card.Shape))==vec(bounds(carrier.board()))
    assert abs(card.Shape.Volume-carrier.board().Volume)<.001
    # Check the local coordinate geometry before testing the assembly toggles.
    for k,pieces in records.items():
        a=combine(*(p.Shape for p in pieces.values()))
        print(k,len(pieces),len(a.Solids),flush=True)
        yield (k,len(pieces),len(a.Solids),round(a.Volume,4),*vec(bounds(a)),HOLD)
    cold=('LoadStored','Guard','LoadParking')
    active=('LoadExpanded','Mated')
    visibility(d,(*cold,'Inverter'),(*active,'Braces'))
    for k in ('LoadOEM','LoadBranch'):
        assert getattr(d,'Group_'+k).Placement.isIdentity()
    change(d,Active=1,Closed=0,PCB=0,ShowTools=1)
    visibility(d,(*active,'Braces'),(*cold,'Inverter'))
    for k,position in OFFSETS.items():
        assert (getattr(d,'Group_'+k).Placement.Base-position).Length<.00001
    change(d,Closed=1,Lift='15 mm',Cords=0)
    visibility(d,('Mated',),('LoadStored','LoadExpanded'))
    plate=records['LoadBranch']['QLid']
    base=plate.getGlobalPlacement().Base
    assert (base-plate.Placement.Base-BRANCH_MOVE-15.*Z).Length<1.e-5
    change(d,Active=0,PCB=1,Lift='0 mm',ShowTools=0,Cords=1)
    visibility(d,(*cold,'Inverter'),(*active,'Braces'))
    assert (plate.getGlobalPlacement().Base-plate.Placement.Base).Length<1.e-5
    # Exercise a live gauge expression. Regenerate blanks externally after
    # a real stock change. This perturbation is discarded, never serialized.
    knob=d.Stock.getCellFromAlias('Gauge10')
    sample=records['LoadAdapter']['Web1']
    v=sample.Shape.Volume
    d.Stock.set(knob,'1.01 mm')
    d.recompute()
    validate(d)
    assert abs(sample.Shape.Volume-v*1.01)<.001
    d.Stock.set(knob,'1.00 mm')
    d.recompute()
    validate(d)
    assert abs(sample.Shape.Volume-v)<.001
    if '--exchange' in sys.argv:
        rows=read(FOLDER/'LoadParts.csv')
        expected={(r['Assembly'],r['Instance']):r for r in rows}
        for k in CORE_LIST:
            for name,obj in records[k].items():
                r=expected.pop((k,name))
                a=obj.Shape
                assert r['Part']==obj.StockCode and r['Motion']==obj.MotionRole,(k,name)
                assert len(a.Solids)==int(r['Solids']),name
                assert abs(a.Volume-float(r['Volume_mm3']))<max(.001,.00001*a.Volume),name
                v=[float(r[c+n+'_mm']) for n in '01' for c in 'XYZ']
                assert max(abs(x-y) for x,y in zip(bounds(a),v))<.001,name
        assert not expected,tuple(expected)[:6]
    print('Visibility, frame shifts, cover lift, gauge expression and PCB passed')

if __name__=='__main__':
    with zipfile.ZipFile(TARGET) as z:
        assert z.testzip() is None
        assert 'GuiDocument.xml' in z.namelist()
    d=App.openDocument(str(TARGET))
    d.recompute()
    validate(d)
    result=list(inspection(d))
    schedule(REOPEN,HEADER,result,'--write' in sys.argv)
    App.closeDocument(d.Name)
