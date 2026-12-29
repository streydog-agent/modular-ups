"""Review geometry and occupied profiles for case integration. Units mm.

Run with Debian FreeCAD 1.0. Temporary STEP expansion never writes into
the PCB or Station tree. A fresh write refreshes only Load/Exchange.
"""
from loadkit import *
from cord import OEM_MOVE,BRANCH_MOVE
from tempfile import TemporaryDirectory
import gzip
import hashlib

FOLDER=HERE/'Exchange'
CORE_LIST=('LoadAdapter','LoadParking','LoadOEM','LoadBranch','LoadStored','LoadExpanded')
POSE_COLS='Posture Frame Owner Instance Component Path X Y Z Ux Uy Uz Vx Vy Vz Wx Wy Wz Quantity Note State'
PART_COLS='Assembly Group Instance Part Description Material Process Solids Volume_mm3 X0_mm Y0_mm Z0_mm X1_mm Y1_mm Z1_mm RGB Source Motion Note State'
STATS='Component Path Entries Solids Volume_mm3 MinX MinY MinZ MaxX MaxY MaxZ Bytes SHA256 State'
SIDES=('INV','INVguard','INVlock','INVrear')
ONE=(O,X,Y,Z)

def inventory():
    # Import the parametric builders only when checking the source design.
    from dock import populated
    from interlocks import parking
    from branch_fit import branch
    from cord import stowed,deployed
    from earth import earth
    from outlet import gate,guard,PULL,oem
    from plug_lock import keeper,parkwell
    from collar import cradle
    from appliance_base import bed
    from dock_frame import body as plinth
    from protect import door,shields
    from control import fixed_control,variable
    from remote import guide,xh_lock
    from feed import rings
    from suspend import retention
    from foot import foot,ANGLE as TRAVEL
    from bridle import retain,lower
    a=populated(False).merge(fixed_control()).merge(plinth())
    board=a.items.pop('Inverter')
    assert board.origin.startswith('Inverter/')
    body=Model('Appliance').merge(oem()).merge(guard()).merge(bed())
    body.merge(shields()).merge(rings()).merge(xh_lock()).merge(guide())
    body.merge(retain()).merge(lower())
    q=branch().merge(parkwell()).merge(cradle())
    stored=stowed().merge(earth(True)).merge(keeper(True)).merge(gate())
    opened=deployed().merge(earth(False)).merge(keeper(False),v=OEM_MOVE)
    opened.merge(gate(PULL,180.),v=OEM_MOVE)
    stored.merge(variable(0.)).merge(door())
    opened.merge(variable(-OEM_MOVE.x)).merge(door(),v=OEM_MOVE)
    stored.merge(foot())
    opened.merge(foot(TRAVEL),v=BRANCH_MOVE)
    a.merge(retention(Model('Passage').merge(a).merge(stored)))
    assert set(stored.items)==set(opened.items)
    result=dict(zip(CORE_LIST,(a,parking(),body,q,stored,opened),strict=True))
    for name,kit in result.items():
        kit.name=name
        count,issues=deep(kit)
        assert not issues,(name,issues)
        print(name,count,'solids verified',flush=True)
    return result

def poses():
    for cold in (True,False):
        state='Packed' if cold else 'Deployed'
        frame='Load' if cold else 'Row'
        def component(name,transform=ONE,note='',owner='Load',position=frame):
            file=name+'.step.gz'
            if name=='Inverter':
                file='../../Inverter/Inverter.step'
            if name in SIDES:
                file='../../Station/Exchange/'+name+'.step'
            return (state,position,owner,'L01_'+name,name,file,
                    *[round(q,10)+0. for v in transform for q in v],1,note,HOLD)
        yield component('LoadAdapter',note='Interlocks and carrier support in S01 frame')
        yield component('Inverter',C4FRAME,note='Actual populated PCB. Include once.')
        yield component('LoadOEM',(O if cold else OEM_MOVE,X,Y,Z),note='Intact appliance, base and fixed shield')
        yield component('LoadBranch',(O if cold else BRANCH_MOVE,X,Y,Z),note='Breaker, grip, parking sleeves and shelf')
        yield component('LoadStored' if cold else 'LoadExpanded',
                        note='One pose of same moving items. AC, PE, DC, RC, both shutters and retention.')
        yield component('LoadParking',position='Load' if cold else 'UnusedCovers',
                        note='Stowage bracket follows INVguard')
        if cold:
            for name in SIDES:
                yield component(name,owner='Station',note='Station geometry. Included here only for travel.')

def scene(parts,cold=True):
    from carrier import board
    m=Model('Packed' if cold else 'Deployed')
    for pose in poses():
        if pose[0]!=m.name or pose[1]=='UnusedCovers': continue
        k=pose[4]
        if k=='Inverter':
            m.add(k,'Actual board',board(),GREEN,'FR-4','PCB',k)
        elif k in parts:
            v=V(*pose[6:9])
            m.merge(parts[k],v=v)
    return m.merge(station(cold))

def scenecheck(parts):
    for cold in (True,False):
        m=scene(parts,cold)
        assert m.check()==([],[])
        b=bounds(m.shape)
        if cold:
            assert all(a>=f-.0001 and j<=g+.0001 for a,j,f,g in zip(b,b[3:],LIMITS,LIMITS[3:])),b
        else:
            from clocking import slots,lamps,dcvent
            from mouth_fit import touch
            other=Model('Air corridors')
            other.items={k:p for k,p in m.items.items()
                         if not k.startswith('NTS_') and k!='INV90001'}
            for p in (slots(),lamps(),dcvent()):
                hit=touch(other,shift(p,OEM_MOVE))
                assert not hit,hit

def read_step(path,records):
    shape=Part.read(str(path))
    assert shape.isValid(),str(path)
    children=shape.childShapes() if len(records)>1 else [shape]
    assert len(records)==len(children),(len(records),len(children))
    for child,row in zip(children,records,strict=True):
        key=row['Instance']
        b=bounds(child)
        expected=tuple(float(row[c+i+'_mm']) for i in ('0','1') for c in 'XYZ')
        assert max(abs(x-y) for x,y in zip(b,expected))<.001,(key,b,expected)
        assert len(child.Solids)==int(row['Solids']),key
        assert abs(child.Volume-float(row['Volume_mm3']))<max(.001,.00001*child.Volume),key
        for i,s in enumerate(child.Solids):
            try:
                s.check(True)
            except Exception as error:
                raise ValueError(key,i,str(error)[:180]) from error
    return shape

def stream(path,tmp):
    with gzip.open(path,'rb') as f:
        tmp.write_bytes(f.read())

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def exchange(parts=None,save=False,renew=CORE_LIST):
    if parts is not None:
        schedule(FOLDER/'LoadParts.csv',PART_COLS,(row for m in parts.values() for row in m.rows()),save)
    data=read(FOLDER/'LoadParts.csv')
    schedule(FOLDER/'Poses.csv',POSE_COLS,poses(),save)
    for p in read(FOLDER/'Poses.csv'):
        if p['Component'] not in CORE_LIST: assert (FOLDER/p['Path']).is_file()
    stats=[]
    with TemporaryDirectory() as d:
        for key in CORE_LIST:
            file=FOLDER/(key+'.step.gz')
            target=Path(d)/(key+'.step')
            if save and key in renew:
                parts[key].export(target)
                raw=target.read_bytes()
                assert b'PCURVE(' in raw,'Use fresh FreeCAD process before importing Part'
                file.write_bytes(gzip.compress(raw,compresslevel=6,mtime=0))
            stream(file,target)
            rows=[r for r in data if r['Assembly']==key]
            checked=read_step(target,rows)
            summary=[len(rows),len(checked.Solids),round(checked.Volume,3)]
            stats.append((key,file.name,*summary,*[round(q,4)+0. for q in bounds(checked)],
                          file.stat().st_size,digest(file),HOLD))
            print('Readback',key,*summary,flush=True)
    schedule(FOLDER/'Envelopes.csv',STATS,stats,save)

def placed(posture='Packed',frame='Load'):
    """Read the supplied STEP poses for a single frame. No repeated interfaces."""
    rows=read(FOLDER/'Poses.csv')
    parts=[]
    with TemporaryDirectory() as folder:
        for p in rows:
            if p['Posture']!=posture or p['Frame']!=frame: continue
            f=FOLDER/p['Path']
            if f.suffix=='.gz':
                target=Path(folder)/(p['Component']+'.step')
                stream(f,target)
                f=target
            a=Part.read(str(f))
            axes=[V(*(float(p[k+axis]) for axis in ('XYZ' if not k else 'xyz'))) for k in ('','U','V','W')]
            parts.append(orient(a,*axes))
    assert parts,(posture,frame)
    return combine(*parts)

if __name__=='__main__':
    if '--posed' in sys.argv:
        for pair in (('Packed','Load'),('Deployed','Row'),('Deployed','UnusedCovers')):
            a=placed(*pair)
            print(*pair,len(a.Solids),vec(bounds(a)),flush=True)
    elif '--check' in sys.argv:
        exchange()
    else:
        models=inventory()
        if '--geometry' in sys.argv:
            scenecheck(models)
        else:
            exchange(models,'--write' in sys.argv)
