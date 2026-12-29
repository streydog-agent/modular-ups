"""Independent check against the occupied, indexed wire and support exchange.

No harness generator or fixture substitution is used. The same loader supplies
the one harness instance in the native review document. Input lengths are mm.
"""
from collections import Counter
import hashlib
import sys
from tempfile import TemporaryDirectory
from datums import PHYSICAL, HERE, read
from dispatch import read_step, unzip
from boards import board_budget, filters, critical
from solid import *
from ledgers import checkfile

HARNESS = PHYSICAL / 'Harness'
EX = HARNESS / 'Exchange'


def installed():
    receipt, = read(EX/'Envelopes.csv')
    file = EX/receipt['Path']
    assert receipt['SHA256'] == hashlib.sha256(file.read_bytes()).hexdigest()
    rows = read(EX/'Parts.csv')
    assert len(rows) == int(receipt['Entries']) == int(receipt['Solids']) == 635
    m = Model('Harness','Installed loom')
    with TemporaryDirectory() as d:
        tmp = Path(d)/'Harness.step'
        unzip(file,tmp)
        occupied = read_step(tmp,rows)
    for p,s in zip(rows,occupied.childShapes(),strict=True):
        assert p['Assembly']==m.name and len(s.Solids)==1
        m.add(p['Instance'],p['Description'],s,p['RGB'],p['Material'],p['Process'],
              p['Part'],group=p['Group'],note=p['Note'],family=p['Family'])
    return m


def trials(m,loom):
    out=[['Instance','Target_mm3','Installed_mm3','ShoulderGap_mm','Contact','State']]
    for r in read(HARNESS/'Trial.csv'):
        name=r['Instance']
        body=m.items[name].shape
        target=float(r['After_mm3'])
        expected=[float(r[c+k+'_mm']) for k in '01' for c in 'XYZ']
        assert max(abs(a-b) for a,b in zip(bounds(body),expected))<.0001,name
        assert abs(body.Volume-target)<.00001,name
        out.append([name,target,round(body.Volume,6),'','Jacket fixture',HOLD])
    assert len(out)==15 and len(set(r[0] for r in out))==15
    for r in read(HARNESS/'Shoulders.csv'):
        h=m.items[r['Host']].shape
        w=loom.items[r['Lead']].shape
        gap=h.distToShape(w)[0]
        target=float(r['Trial_mm3'])
        # STEP seam order changes the reported volume at curved junctions.
        assert len(h.Solids)==1 and gap<.00001 and abs(h.Volume-target)<.0002
        assert abs(h.common(w).Volume)<.00001
        out.append([r['Host'],target,round(h.Volume,6),round(gap,6),r['Lead'],HOLD])
    assert len(out)==17
    return out


def skin(host,a,b,d):
    """Probe 10 µm of material across the full mating patch."""
    window=block(*a,*(b+d*.01))
    contact=abs(host.common(window).Volume)
    assert contact >= window.Volume*.99999,(a,b,d,host.Volume,window.Volume,contact)
    return round(contact*100.,5)


def patches(m,loom,pcbs):
    out=[['Site','Host','X0','Y0','Z0','X1','Y1','Z1','IntoHost',
          'Host_mm2','Bed_mm2','Load_N','State']]
    for row in read(HARNESS/'Transfer.csv'):
        d=row['Direction']
        i='XYZ'.index(d[-1])
        step=(X,Y,Z)[i]*(1. if d[0]=='+' else -1.)
        a,b=(V([float(row[c+n]) for c in 'XYZ']) for n in '01')
        assert a[i]==b[i]
        owner,key=row['Host'].split('/')
        obj=(m if owner=='Station' else pcbs).items[key].shape
        bed=loom.items[row['Anchor']].shape
        area=skin(obj,a,b,step)
        back=skin(bed,a,b,-step)
        assert abs(area-back)<.0001
        out.append([row['Anchor'],key,*a,*b,d,area,back,'',HOLD])
    assert len(out)==7
    # Case bearing patches are wholly on the unchanged shell. Each has three
    # instances. Verify both local and packed station frames independently.
    lands=[r for r in read(PHYSICAL/'Case'/'Lands.csv') if r['Owner']=='Station']
    assert len(lands)==24
    for row in lands:
        k=int(row['Ref'][2])-1
        p=V([float(row['Local'+c]) for c in 'XYZ'])
        assert (p+V(16.30+126.*k,3.7,1.9)-V([float(row['Case'+c]) for c in 'XYZ'])).Length<.00001
        rad=V(float(row['SizeX'])/2,float(row['SizeY'])/2,0.)
        item=row['Feature']
        d=-Z if item=='Lid' else Z
        area=skin(m.items[item].shape,p-rad,p+rad,d)
        assert abs(area-84.)<.0001
        out.append([row['Ref'],item,*(p-rad),*(p+rad),'-Z' if item=='Lid' else '+Z',
                    area,'',float(row['Proof_N']),HOLD])
    for x,d in ((1.,X),(125.,-X)):
        for y in (26.3,163.3):
            a,b=V(x,y,4.),V(x,y+20.,12.35)
            out.append(['Side'+str(len(out)),'Tray',*a,*b,'+X' if d.x>0 else '-X',
                        skin(m.items['Tray'].shape,a,b,d),'','',HOLD])
    for k,y,d in (('Front',.7,Y),('Rear',203.3,-Y)):
        for x in (2.15,119.85):
            a,b=V(x,y,13.1),V(x+4.,y,22.1)
            out.append([k+str(len(out)),k,*a,*b,'+Y' if d.y>0 else '-Y',
                        skin(m.items[k].shape,a,b,d),'','',HOLD])
    return out


def close(a,b):
    """No nearest-distance shortcut. Intersect all positive candidate volumes."""
    abox={k:bounds(p.shape) for k,p in a.items.items()}
    bbox={k:filters(p) for k,p in b.items.items()}
    seen=Counter()
    touch=set()
    for ka,pa in a.items.items():
        for kb,pb in b.items.items():
            if not any(positive_overlap(abox[ka],box,-.00002) for box in bbox[kb]):
                continue
            seen['tested']+=1
            h,w=pb.shape,pa.shape
            if any(positive_overlap(abox[ka],box) for box in bbox[kb]):
                seen['common']+=1
                v=abs(h.common(w).Volume)
                assert v<=.00001,(ka,kb,v)
            if h.distToShape(w)[0] < .00001:
                touch.add((ka,kb))
    print(b.name,seen['tested'],'candidates',seen['common'],'common-volume tests',
          len(touch),'contacts',flush=True)
    return touch,seen


def check(parts,save=False):
    import boot
    s=parts['Station']
    harness=installed()
    assert not harness.strict()
    pcbs=Model('Budget').merge(board_budget('Power')).merge(board_budget('Control')).merge(critical())
    checkfile('TrialFit.csv',trials(s,harness),save)
    checkfile('BearingFit.csv',patches(s,harness,pcbs),save)
    print('Trial volumes, RT1401 and loaded patches pass',flush=True)
    expected={(r['Loom'],r['Owner'],r['Target']) for r in read(HARNESS/'Static.csv')
              if r['Owner'] in ('Station','Budget') and float(r['SurfaceGap_mm'])<.00001}
    expected.update((r['Lead'],'Station',r['Host']) for r in read(HARNESS/'Shoulders.csv'))
    assert len(expected)==295,len(expected)
    # One identical mechanical station, plus the union of alternatives at
    # either end. These alternatives are never placed over one another.
    outside=Model('Alternatives')
    for key in ('Member','Pilot','Engaged','Disengaged','EndRole','VacantRole','InletGuard'):
        outside.merge(parts[key],prefix=key+'_')
    for key in ('Cap','Keylock','stationlock'):
        outside.merge(parts[key],v=126.*X,prefix=key+'_')
    outside.merge(parts['stationlock'],prefix='Left_')
    boot.deploy(outside,parts['Plug'])
    from rail import Rail,locks
    for name in ('INV','Aguard'):
        outside.merge(Rail(name).build(),prefix=name+'_')
        outside.merge(locks(name),prefix=name+'_')
    for ref,item in s.items.items():
        x,y,z,xx,yy,zz=bounds(item.shape)
        if x<0. or xx>126.:
            outside.items['Adjacent_'+ref]=item.at((126. if x<0. else -126.)*X)
    touches=set()
    out=[['Stationary','LoomBodies','Candidates','PositiveBoxTests','Contacts','Unexpected','State']]
    for target in (s,pcbs,outside):
        near,count=close(harness,target)
        out.append([target.name,len(harness.items),count['tested'],count['common'],len(near),0,HOLD])
        touches.update((a,target.name,b) for a,b in near)
    assert touches==expected,sorted(touches^expected)
    checkfile('LoomFit.csv',out,save)
    print('Harness on its own datum. All',len(touches),'contact pairs retained.')


if __name__=='__main__':
    from station import inventory
    check(inventory(),'--write' in sys.argv)
