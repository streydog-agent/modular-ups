"""Compressed, indexed mechanical STEP and two complete row placement tables.

No PCB STEP duplication. The upstream component STEP files are installed from
the explicit rigid frames in Poses.csv. All solves are local and de-energized.
"""
from station import *
from shared import manifest
from datums import PHYSICAL,read
from io import StringIO
import gzip,hashlib,os,sys
from tempfile import TemporaryDirectory


FOLDER=HERE/'Exchange'
CORE_LIST=('Station','Member','Pilot','EndRole','VacantRole','Engaged','Disengaged',
           'InletGuard','Plug','LeadGuard','Cap','stationlock','Keylock')
COLUMNS=('Posture','Frame','Owner','Instance','Component','Path',
         'X','Y','Z','Ux','Uy','Uz','Vx','Vy','Vz','Wx','Wy','Wz','Quantity','Note','State')


def save_table(name,rows,save):
    b=StringIO()
    csv.writer(b,lineterminator='\n').writerows(rows)
    target=FOLDER/name
    if save:
        target.write_text(b.getvalue())
    assert target.read_text()==b.getvalue(),name


def pose(posture,frame,instance,name,offset=O,basis=(X,Y,Z),note='',owner='Station'):
    path=name+'.step'
    if name in CORE_LIST:
        path+='.gz'
    if name in ('Power','Control'):
        path='../../'+name+'/'+path
    return (posture,frame,owner,instance,name,path,
            *[round(r,10)+0. for v in (offset,*basis) for r in v],1,note,HOLD)


def placements():
    rows=[COLUMNS]
    for packed in (True,False):
        state='Packed' if packed else 'Deployed'
        for i in range(3):
            delta=i*126.*X
            ref='S0'+str(i+1)+'_'
            variants=('Station','Pilot' if i==1 else 'Member',
                      'EndRole' if i==2 else 'VacantRole','Disengaged' if packed else 'Engaged')
            for name in variants:
                rows.append(pose(state,'Row',ref+name,name,delta))
            for board,z in (('Power',9.20),('Control',52.80)):
                rows.append(pose(state,'Row',ref+board,board,delta+V(18.,20.,z-1.585),
                                 (Y,-X,Z),note='Board native STEP. Install once per station.'))
            if packed:
                rows.append(pose(state,'Row',ref+'InletGuard','InletGuard',delta))
                for name in ('Plug','LeadGuard'):
                    rows.append(pose(state,'Lead'+str(i+1),ref+name,name,note='Local plug frame. Apply tray location.'))
            else:
                p,u,v,w=boot.BASIS
                rows.append(pose(state,'Row',ref+'Plug','Plug',delta+p,(u,v,w)))
                for name in ('InletGuard','LeadGuard'):
                    rows.append(pose(state,ref+'OffRow_'+name,ref+name,name,
                                     note='Off the row, disabled. Keep with empty travel kit. Local frame only.'))
            anchor=delta+126.*X
            name='stationlock' if i<2 else 'Keylock'
            rows.append(pose(state,'Row',ref+'Bridge',name,anchor))
            if i==2:
                rows.append(pose(state,'Row',ref+'Cap','Cap',anchor))
        if packed:
            for name in ('Aguard','Aguardlock','Aguardrear'):
                rows.append(pose(state,'Row','First_'+name,name))
        else:
            for name in ('INV','INVlock','Aguardrear'):
                rows.append(pose(state,'Row','Dock_'+name,name,
                                 note='Included in this table for deployment. Do not add separately.'))
            for name in ('Aguard','Aguardlock','INVguard','INVrear'):
                rows.append(pose(state,'UnusedCovers','Paired_'+name,name,owner='Joint',
                                 note='Pair away from the row. Load guard carries the detached D4DS screw plate.'))
    return rows


def unzip(file,destination):
    with gzip.open(file,'rb') as stream:
        Path(destination).write_bytes(stream.read())


def read_step(stp,shapes,*,report=False):
    model=Part.read(str(stp))
    solids=model.Solids
    kids=model.childShapes()
    if len(shapes)==1:
        kids=[model]
    assert model.isValid(),str(stp)
    assert len(kids)==len(shapes),(stp,len(kids),len(shapes),len(solids))
    for kid,rec in zip(kids,shapes,strict=True):
        ref=rec['Instance']
        assert len(kid.Solids)==int(rec['Solids']),ref
        b=bounds(kid)
        expected=[float(rec[a+end+'_mm']) for end in ('0','1') for a in 'XYZ']
        assert max(abs(x-y) for x,y in zip(b,expected))<.001,(ref,b,expected)
        assert abs(kid.Volume-float(rec['Volume_mm3']))<max(.001,.00001*kid.Volume),(ref,kid.Volume)
    return model


def step_out(parts,save,renew=CORE_LIST):
    declared=FOLDER/'StationParts.csv'
    if save:
        declared.write_text(manifest(parts))
    assert declared.read_text()==manifest(parts)
    data=read(declared)
    save_table('Poses.csv',placements(),save)
    stats=[('Component','Path','Entries','Solids','Volume_mm3','MinX','MinY','MinZ','MaxX','MaxY',
            'MaxZ','Bytes','SHA256','State')]
    with TemporaryDirectory() as d:
        for name,m in parts.items():
            path=FOLDER/(name+'.step.gz')
            tmp=Path(d)/(name+'.step')
            if save and name in renew:
                m.export(tmp)
                path.write_bytes(gzip.compress(tmp.read_bytes(),compresslevel=6,mtime=0))
            unzip(path,tmp)
            control=read_step(tmp,[r for r in data if r['Assembly']==name])
            metric=(len(m.items),len(control.Solids),round(control.Volume,3))
            stats.append((name,path.name,*metric,*[round(v,4)+0. for v in bounds(control)],
                          path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),HOLD))
            print('Readback',name,*metric,flush=True)
    save_table('Envelopes.csv',stats,save)


def verify():
    """Standalone exchange test without replay of the parametric design."""
    data=read(FOLDER/'StationParts.csv')
    stats=read(FOLDER/'Envelopes.csv')
    assert len(stats)==len(CORE_LIST)
    assert CORE_LIST==tuple(r['Component'] for r in stats)
    with TemporaryDirectory() as d:
        for row in stats:
            name=row['Component']
            f=FOLDER/row['Path']
            assert row['SHA256']==hashlib.sha256(f.read_bytes()).hexdigest()
            tmp=Path(d)/(name+'.step')
            unzip(f,tmp)
            subset=[r for r in data if r['Assembly']==name]
            rev=read_step(tmp,subset)
            assert int(row['Solids'])==len(rev.Solids)
            print('Verified',name,len(subset),'items',len(rev.Solids),'solids',flush=True)
    save_table('Poses.csv',placements(),False)
    for row in read(FOLDER/'Poses.csv'):
        assert (FOLDER/row['Path']).is_file(),row['Path']


if __name__=='__main__':
    if '--check' in sys.argv:
        verify()
    else:
        step_out(inventory(),'--write' in sys.argv,
                 ('Station',) if '--station-only' in sys.argv else CORE_LIST)
