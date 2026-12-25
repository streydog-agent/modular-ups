"""L3.1 interface sensitivities. Run from mechanical/ with FreeCAD Python.
Scope excludes the removable rear pod. No assumptions confer component ratings.
"""
import csv, math
from pathlib import Path
from collections import Counter
from itertools import product
from base import Assembly, V, Part
import dock, inverter

OUT=Path(__file__).resolve().parents[1]/'interfaces'
OUT.mkdir(exist_ok=True)
BASE=OUT.parents[2]
EPS=1e-5

def save(name,header,data):
    with (OUT/(name+'.csv')).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split('|'))
        w.writerows([[round(v,7) if isinstance(v,float) else v for v in row] for row in data])
    print(name,len(data),'rows',flush=True)

def overlap(a,b):
    q,r=a.BoundBox,b.BoundBox
    for axis in 'XYZ':
        if min(getattr(q,axis+'Max'),getattr(r,axis+'Max'))-max(getattr(q,axis+'Min'),getattr(r,axis+'Min'))<1e-6:
            return 0.
    return abs(a.common(b).Volume)

def challenge():
    # Repeat the TDR rigid offsets. A positive control deliberately prevents
    # correction by the pilot. Only the pilot may touch on a forced approach.
    a,b=Assembly(),Assembly()
    dock.right(a,'Head')
    dock._upstream(b,'Source','J105A')
    results=[]
    def measure(mode,opening,y0,z0,y,z):
        vols={'latch':0.,'nose':0.,'pilot':0.,'other':0.}
        for _,_,_,obj in b.items:
            moved=obj.copy()
            moved.translate(V(opening,y,z))
            for _,label,_,shape in a.items:
                v=overlap(moved,shape)
                kind='latch' if 'Drawbar' in label else 'nose' if 'shroud' in label else 'pilot' if 'taper' in label else 'other'
                vols[kind]+=v
        results.append([mode,opening,y0,z0,y,z,*vols.values()])
        assert max(vols['latch'],vols['nose'],vols['other'])<EPS,results[-1]
        if mode=='forced' and opening==1.49:assert vols['pilot']>EPS
        else:assert vols['pilot']<EPS,results[-1]
    for y in (-1.10,1.10):
        for opening in (3.4,1.49):
            measure('forced',opening,y,0,y,0)
    # This is a required insertion envelope, not a prediction of sliding
    # under force. Entry offsets are radial sqrt(2)*1.10 mm at the corners.
    for y0,z0 in product((-1.1,0.,1.1),repeat=2):
        if not y0 and not z0:continue
        for opening in (3.4,3.25,3.,2.5,2.,1.75,1.49,1.,.5,0.):
            blend=min(1,max(0,(opening-1.75)/1.5))
            shrink=(.12+.98*blend)/1.10
            measure('guided',opening,y0,z0,y0*shrink,z0*shrink)
    save('Capture','Path|Opening mm|Initial Y mm|Initial Z mm|Y mm|Z mm|Drawbar mm3|Shroud mm3|Pilot mm3|Other mm3',results)

def service():
    a=Assembly()
    dock.source(a,1)
    assert not a.check()[1]
    sensors=[n.split(' ')[0] for _,n,_,s in a.items if n.startswith('RT11')]
    assert sorted(sensors)==['RT1101','RT1102','RT1103','RT1104']
    data=[]
    for side,x,rear in [('J105A',4,6),('J105B',80,58)]:
        block=next(s for _,n,_,s in a.items if n.startswith(side+' | ') and 'termination keepout' in n.lower())
        wall=next(s for _,n,_,s in a.items if 'service aperture' in n and abs(s.BoundBox.XMin-x)<.01)
        for dy,dz in [(0,0),*product((-.3,.3),repeat=2)]:
            step=block.copy()
            step.translate(V(x-10-rear,dy,dz))
            distance=step.distToShape(wall)[0]
            assert distance>.57 and overlap(step,wall)<EPS
            data.append([side,dy,dz,distance,distance-.4])
    save('Service','Face|Y offset mm|Z offset mm|Rear to wall mm|After two 0.2 mm radial losses mm',data)

def ac_access():
    fast=[];air=[];term=[]
    for large in [False,True]:
        W,D,H,bay,L,B,h=inverter.SIZES[large]
        power=1500 if large else 450
        a=Assembly()
        inverter.build(a,large)
        assert not a.check()[1]
        for _,n,_,s in a.items:
            b=s.optimalBoundingBox(False,False)
            if n=='Edge nut / thread reserve':
                x,y=b.Center.x,b.Center.y
                front=y<D/2
                # Rectangular conservative swept volume from outside the side
                # wall. Do this before inserting the matching underside screw.
                entry=Part.makeBox(11,y+3.5 if front else D-y+3.5,4,V(x-5.5,0 if front else y-3.5,9.5))
                driver=Part.makeCylinder(6,31.8,V(x,y,-30))
                for _,k,_,o in a.items:
                    if k not in (n,'Underside M4 stud allocation'):
                        assert overlap(entry,o)<EPS,(power,k,'nut')
                    assert overlap(driver,o)<EPS,(power,k,'driver')
                fast.append([power,'front' if front else 'rear',x,y,11,7,4,12,0,0])
            if n.startswith('Vertical DC termination chase'):
                # Excludes unrelated rigid lugs in the face closing direction.
                # Confirm the reserved chase opens upward at its full diameter.
                shaft=Part.makeCylinder(b.XLength/2,H-b.ZMax+10,V(b.Center.x,b.Center.y,b.ZMax))
                support=next(q for _,k,_,q in a.items if k=='Cold-interface support')
                assert all(overlap(shaft,o)<EPS for _,_,_,o in a.items)
                term.append([power,n.split()[-1],b.XLength,b.Center.x,b.Center.y,b.ZMax,s.distToShape(support)[0]])
        cheeks=sorted([s.optimalBoundingBox(False,False) for _,n,_,s in a.items if n=='Exhaust chimney cheek'],key=lambda b:b.YMin)
        width=cheeks[1].YMin-cheeks[0].YMax
        depth=cheeks[0].XLength
        fan=next(s.optimalBoundingBox(False,False) for _,n,_,s in a.items if n=='Exhaust fan face')
        assert fan.YMin>cheeks[0].YMax and fan.YMax<cheeks[1].YMin
        chimney=Part.makeBox(depth,width,H+10-fan.ZMax,V(-bay,cheeks[0].YMax,fan.ZMax))
        assert all(overlap(chimney,o)<EPS for _,_,_,o in a.items)
        area=width*depth
        disc=math.pi*(fan.YLength/2)**2
        assert area>disc
        for eff in (.91,.80):
            loss=power*(1/eff-1)
            litres=loss/(1.2*15)
            air.append([power,eff,loss,litres,width,depth,area,disc,area/disc,1000*litres/area])
    assert len(fast)==12 and len(term)==4
    save('Fasteners','Class W|Edge|X mm|Y mm|Nut X mm|Nut Y mm|Nut Z mm|Driver diameter mm|Nut clash mm3|Tool clash mm3',fast)
    save('DC_entry','Class W|Guard|OD mm|X mm|Y mm|Top Z mm|Support gap mm',term)
    save('Air','Class W|Efficiency|Heat W|Q at 15 K L per s|Throat Y mm|Throat X mm|Throat mm2|Fan disc mm2|Area ratio|Mean speed m per s',air)


def logical_map():
    # Use the integrated schedule when available, and compare against D.01.
    path=BASE/'electrical/fixtures/connector_schedule.csv'
    with path.open() as f:
        raw=[r for r in csv.DictReader(f) if r['Sheet'] in ('H02','H03','H04')]
    current=BASE/'l31/electrical/fixtures/connector_schedule.csv'
    if current.exists():
        with current.open() as f:
            active=[r for r in csv.DictReader(f) if r['Sheet'] in ('H02','H03','H04')]
        def assignments(data):
            return {(r['Reference'],r['Logical_pin']):(r['Signal'],r['KiCad_net'],r['Contact_candidate']) for r in data}
        assert assignments(raw)==assignments(active)
    numbers={'J105A':'L31-A-14','J105B':'L31-B-14','J106':'L31-H-14','J107':'L31-T-06'}
    faces=[('Head','J106')]
    for i in range(1,4):
        faces.extend([('M'+str(i),pos) for pos in ('J105A','J105B')])
    faces.append(('Tail','J107'))
    matrix=[]
    with_pins=Counter()
    for i,(device,port) in enumerate(faces):
        pid=numbers[port]
        partner='.'.join(faces[i^1])
        assigned=[item for item in raw if item['Assembly']==port]
        assert {q['Logical_pin'] for q in assigned}=={f'S{j}' for j in range(1,13)}|{f'P{j}' for j in range(1,5)}
        assert len(assigned)==16
        for q in assigned:
            cavity=q['Logical_pin']
            empty=cavity in ('S11','S12') or port=='J107' and (cavity.startswith('P') or cavity in ('S3','S4','S5','S6'))
            assert (q['Contact_candidate']=='OMIT')==empty==(q['KiCad_net']=='NC')
            role='OMIT' if empty else cavity[0]+(' pin' if i%2 else ' socket')
            with_pins[role]+=1
            matrix.append([device,port,pid,partner,q['Sheet'],q['Reference'],cavity,q['Signal'],q['KiCad_net'],role,q['Housing_candidate'],q['Contact_candidate'],q['Destination'],'HOLD'])
    assert len(matrix)==128
    assert with_pins=={'P pin':12,'P socket':16,'S pin':36,'S socket':40,'OMIT':24}
    for i in range(0,128,32):
        bypin={r[6]:r for r in matrix[i+16:i+32]}
        for r in matrix[i:i+16]:
            m=bypin[r[6]]
            assert r[7]==m[7] and m[3]==r[0]+'.'+r[1]
    save('Logical_docks','Location|Face|Assembly ID|Other face|Sheet|Reference|Logical cavity|Signal|D.01 net|Role|Housing candidate|Contact candidate|Destination|Release',matrix)

def replay(records):
    """Replay one event per serialized face. Mate and cover events count at entry.
    A serial with missing initial evidence fails closed on its first event.
    """
    status={};hist=[];seen=set()
    for seq,sn,event,source in records:
        if not seq or seq in seen or not sn:raise ValueError(('Missing serial or duplicate entry',seq))
        seen.add(seq)
        if sn not in status:
            status[sn]=[0,False,event!='NEW']
        elif event=='NEW':raise ValueError(('Counter reset forbidden',sn))
        n,inspected,out=status[sn]
        if not source or event in ('DAMAGED','UNKNOWN'):out=True
        elif event in ('FACTORY','REPAIR','COVER','OPERATING'):
            n+=1
            if n>=100:out=True
        elif event=='INSPECTED':
            if n>=80:inspected=True
        elif event!='NEW':raise ValueError(('Unsupported face event',event))
        status[sn]=[n,inspected,out]
        flag='RETIRE' if out else 'INSPECTION DUE' if n>=80 and not inspected else 'TRACK'
        hist.append([seq,sn,event,source,n,flag])
    return hist

def wear():
    entries=[]
    def emit(sn,event,origin):
        entries.append([str(len(entries)+1),sn,event,origin])
    for s in ['DEMO-H.J106','DEMO-M1.J105A']:
        emit(s,'NEW','initial history')
    for trip in range(1,51):
        for event in ['COVER','OPERATING']:
            for s in ['DEMO-H.J106','DEMO-M1.J105A']:
                emit(s,event,'trip '+str(trip))
        if trip==40:
            for s in ['DEMO-H.J106','DEMO-M1.J105A']:
                emit(s,'INSPECTED','simulated review')
    for event in ['NEW','FACTORY','REPAIR','DAMAGED']:emit('DEMO-B',event,'example')
    emit('DEMO-MISSING','OPERATING','example')
    emit('DEMO-T','NEW','example')
    emit('DEMO-T','UNKNOWN','history gap')
    hist=replay(entries)
    assert [x[4] for x in hist if x[5]=='INSPECTION DUE']==[80,80]
    assert [x[4] for x in hist if x[5]=='RETIRE']==[100,100,2,1,0]
    save('Wear_replay','Event ID|Face serial|Event|Record|Conservative count|Disposition',hist)

def thermal():
    tests=[]
    for current in [14.48,57.92,64.,70.,100.]:
        for milliohms in [.25,.4,1.]:
            q=current**2*milliohms/1000.
            tests.append([current,milliohms,current*milliohms,q,15/q])
    save('Pole_stress','Through A|Extra pole mOhm|Added mV|Added heat W|Additional rise 15 K path K per W',tests)

if __name__=='__main__':
    import sys
    if len(sys.argv)>1:
        with open(sys.argv[1]) as f:
            records=list(csv.reader(f))
        assert records.pop(0)==['Event ID','Face serial','Event','Record']
        w=csv.writer(sys.stdout,lineterminator='\n')
        w.writerow(['Event ID','Face serial','Event','Record','Conservative count','Disposition'])
        w.writerows(replay(records))
    else:
        logical_map();wear();thermal();challenge();service();ac_access()
