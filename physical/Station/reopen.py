"""Open the saved document in a clean process. No changes are saved."""
from datums import HERE,PHYSICAL,read
from native import TARGET,READBACK,validate,ROWS
from boards import native as boardshape,DEFAULT
from solid import *
from io import StringIO
from collections import defaultdict
import boot,service
import hashlib,sys,zipfile


def metric(row,s):
    ref=row['Instance']
    assert s.isValid(),ref
    assert len(s.Solids)==int(row['Solids']),ref
    assert abs(s.Volume-float(row['Volume_mm3']))<max(.001,.00001*s.Volume),(ref,s.Volume)
    limits=[float(row[x+end+'_mm']) for end in '01' for x in 'XYZ']
    assert max(abs(a-b) for a,b in zip(bounds(s),limits))<.001,(ref,bounds(s),limits)


def compare(doc):
    ledger={}
    harness=PHYSICAL/'Harness'/'Exchange'
    assert doc.Part_Harness.SourceSHA256==hashlib.sha256((harness/'Harness.step.gz').read_bytes()).hexdigest()
    assert doc.Part_Harness.getGlobalPlacement().isIdentity()
    for file in (HERE/'Exchange'/'StationParts.csv',HERE/'Exchange'/'Parts.csv',harness/'Parts.csv'):
        for r in read(file):
            k=r['Assembly'],r['Instance']
            assert k not in ledger
            ledger[k]=r
    stats=defaultdict(list)
    locations={}
    cards={}
    for o in doc.Objects:
        if 'ReleaseState' not in o.PropertiesList:
            continue
        assert o.ReleaseState==HOLD,o.Name
        if 'CardRef' in o.PropertiesList:
            cards[o.CardRef]=o
            continue
        k=o.AssemblyID,o.InstanceID
        assert k not in locations,k
        locations[k]=o
        s=o.Shape
        row=ledger.pop(k)
        metric(row,s)
        assert o.StockCode==row['Part'] and o.MotionRole==row.get('Motion','')
        stats[k[0]].append(s)
    assert not ledger,list(ledger)[:10]
    assert len(stats['Harness'])==635
    assert set(cards)==set(DEFAULT)
    for name,feature in cards.items():
        print('Readback',name,flush=True)
        source=PHYSICAL/name/(name+'.step')
        assert feature.SourceSHA256==hashlib.sha256(source.read_bytes()).hexdigest()
        a=feature.Shape
        assert a.isValid() and len(a.Solids)==DEFAULT[name][2]
        b=boardshape(name,valid=False)
        assert max(abs(x-y) for x,y in zip(bounds(a),bounds(b)))<.001
        assert abs(a.Volume-b.Volume)<.001,(a.Volume,b.Volume)
        assert len(a.Faces)==len(b.Faces)
        stats[name].append(a)
    result=StringIO()
    w=csv.writer(result,lineterminator='\n')
    w.writerow(('Assembly','Objects','Solids','Volume_mm3','X0','Y0','Z0','X1','Y1','Z1','Kind','State'))
    for name,shapes in sorted(stats.items()):
        shape=combine(*shapes)
        kind='installed loom' if name=='Harness' else 'PCB' if name in cards else 'solid'
        w.writerow((name,len(shapes),len(shape.Solids),round(shape.Volume,3),
                    *[round(x,4)+0. for x in bounds(shape)],kind,HOLD))
    return locations,result.getvalue()


def review(doc,items):
    def change(**fields):
        for key,val in fields.items():
            doc.Review.set(ROWS[key],str(val))
        doc.recompute()
        validate(doc)
    def same(a,b):
        assert (a-b).Length<1.e-5,(a,b)
    def visible(shown,hidden):
        for group,state in [(g,True) for g in shown]+[(g,False) for g in hidden]:
            o=doc.getObject(group)
            assert o is not None,group
            assert o.Visibility==state,(group,o.Visibility,state)
    # Serialized, cold, guarded single station. Switch in both directions.
    cold=('Part_InletGuard','Part_Aguard','Part_Member','Part_Keylock','Part_Cap','Part_Disengaged','Boards','Roof','Part_Harness')
    warm=('BatteryLead','Part_INV','Part_Pilot','Part_stationlock','Part_Engaged')
    visible(cold,warm)
    change(BootSeated=1,Docked=1,PilotFitted=1,KeyFitted=0,ShowWires=0,ShowHood=0,ShowPCB=0)
    visible(warm,cold)
    home=doc.BatteryLead.Placement
    same(home.Base,boot.BASIS[0])
    same(home.Rotation.multVec(X),boot.U)
    same(home.Rotation.multVec(Z),boot.W)
    change(BootSeated=0,ShowParked=1)
    visible(('BatteryLead','Part_LeadGuard','Part_InletGuard'),('Part_Engaged',))
    same(doc.BatteryLead.Placement.Base,V(206.,0.,27.))
    change(BootSeated=0,Docked=0,PilotFitted=0,KeyFitted=1,ShowParked=0,ShowWires=1,
           ShowHood=1,ShowPCB=1,DoorAngle='162.50 deg',LeftDraw='102 mm',RightDraw='37 mm')
    visible(cold,warm)
    p=service.HINGE
    q=App.Rotation(X,service.OPEN_ANGLE)
    axis=doc.ColdCover.getGlobalPlacement()
    same(axis.multVec(p),p)
    same(axis.multVec(p+Z),p+q.multVec(Z))
    same(doc.ScrewTravel.getGlobalPlacement().multVec(p),p+q.multVec(-3.85*Y))
    same(doc.Carrier501.Placement.Base,-102.*Y)
    same(doc.Carrier1101.Placement.Base,-37.*Y)
    assert any(o.MotionRole=='pull501' for o in doc.Carrier501.Group)
    assert any(o.MotionRole=='pull1101' for o in doc.Carrier1101.Group)
    change(DoorAngle='0 deg',LeftDraw='0 mm',RightDraw='0 mm',Expand='12 mm')
    same(doc.ColdCover.getGlobalPlacement().multVec(O),-13.2*Y)
    same(doc.Roof.Placement.Base,36.*Z)
    same(doc.CardControl.Placement.Base,6.*Z)
    same(doc.Part_Cap.Placement.Base,174.*X)
    print('Visibility, service hinge, carriers, boot and overview passed',flush=True)
    change(Expand='0 mm')
    # A small change to bend radius must rebuild both skins in this document.
    # Perturbation is an editability test only. It is never written to disk.
    panels=[items['Station',k] for k in ('Tray','Lid','C502Band')]
    before=[o.Shape.Volume for o in panels]
    doc.Stock.set('B5','1.55 mm')
    doc.Stock.set('B7','0.85 mm')
    doc.recompute()
    validate(doc)
    for o,initial in zip(panels,before):
        assert o.Shape.isValid() and abs(o.Shape.Volume-initial)>.01,(o.Name,initial,o.Shape.Volume)
    print('Both folded skins and the capacitor clip recomputed from changed radii',flush=True)


def run(save=False):
    with zipfile.ZipFile(TARGET) as z:
        assert z.testzip() is None
    doc=App.openDocument(str(TARGET))
    doc.recompute()
    validate(doc)
    print('Reopened',len(doc.Objects),'native objects',flush=True)
    items,table=compare(doc)
    review(doc,items)
    App.closeDocument(doc.Name)
    if save:
        READBACK.write_text(table)
    assert READBACK.read_text()==table
    print('Confirmed',len(items),'indexed mechanical and loom objects, plus both exact PCBs',flush=True)


if __name__=='__main__':
    run('--write' in sys.argv)
