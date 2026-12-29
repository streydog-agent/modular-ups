"""Registered component STEP geometry, used once for each product position."""
from tempfile import TemporaryDirectory
from collections import Counter
import hashlib,gzip
from datum import *


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def catalogue():
    yield from rows(PHYSICAL/'Harness'/'Exchange'/'Parts.csv')
    for kind in ('Station','Load'):
        base=PHYSICAL/kind/'Exchange'
        yield from rows(base/(kind+'Parts.csv'))
        if kind=='Station':
            yield from rows(base/'Parts.csv')


@lru_cache(None)
def poses(state):
    assert state in ('Packed','Deployed')
    out=[]
    for kind in ('Station','Load'):
        base=PHYSICAL/kind/'Exchange'
        for r in rows(base/'Poses.csv'):
            if r['Posture']==state:
                assert r['State']=='HOLD' and int(r['Quantity'])==1
                out.append((r,(base/r['Path']).resolve()))
                if r['Component']=='Station':
                    # The Station exporter owns the wire exits. The external
                    # harness register supplies the actual formed conductors.
                    label=r['Instance'].split('_')[0]+'_Harness'
                    h=dict(r,Instance=label,Component='Harness',Owner='Harness',Path='Harness.step.gz')
                    out.append((h,PHYSICAL/'Harness'/'Exchange'/h['Path']))
    assert len(set(r['Instance'] for r,p in out))==len(out)
    return out


def files():
    d={}
    for state in ('Packed','Deployed'):
        for r,p in poses(state):
            key=r['Component']
            if key in d:
                assert d[key]==p
            d[key]=p
    return d


def unwrap(p):
    if p.suffix=='.gz':
        with TemporaryDirectory() as d:
            t=Path(d)/p.stem
            t.write_bytes(gzip.decompress(p.read_bytes()))
            return Part.read(str(t))
    return Part.read(str(p))


def board(name,path,s):
    m=Model(name)
    swatches=[]
    palette=STATION/(name+'Colours.csv')
    if palette.is_file():
        with palette.open() as f:
            data=list(csv.reader(f))
        assert data[1][1]==digest(path)
        for first,last,swatch in data[3:]:
            assert len(swatches)==int(first)-1
            swatches.extend([swatch]*(int(last)-int(first)+1))
        assert len(swatches)==len(s.Solids)
    else:
        swatches=['347758' if i.Volume>1500. else '34373F' for i in s.Solids]
    groups={}
    for color,solid in zip(swatches,s.Solids,strict=True):
        groups.setdefault(color,[]).append(solid)
    for c,bodies in groups.items():
        m.add(name+'_'+c,name+' • installed KiCad solids',combine(*bodies),c,'populated PCB','KiCad STEP',name)
    return m


@lru_cache(None)
def imported(name):
    path=files()[name]
    if path.suffix=='.gz':
        info,=[r for r in rows(path.parent/'Envelopes.csv') if r['Component']==name]
        assert info['SHA256']==digest(path),(name,path)
    s=unwrap(path)
    assert s.isValid(),path
    if name in ('Power','Control','Inverter'):
        return board(name,path,s)
    m=Model(name)
    data=[r for r in catalogue() if r['Assembly']==name]
    shapes=s.childShapes() if len(data)>1 else [s]
    for r,a in zip(data,shapes,strict=True):
        assert len(a.Solids)==int(r['Solids']),(name,r['Instance'])
        assert abs(a.Volume-float(r['Volume_mm3']))<max(.001,1e-5*a.Volume)
        expected=[float(r[axis+k+'_mm']) for k in '01' for axis in 'XYZ']
        assert max(abs(t-u) for t,u in zip(expected,bounds(a)))<.001,(name,r['Instance'])
        m.add(r['Instance'],r['Description'],a,r['RGB'],r['Material'],r['Process'],r['Part'],
              group=r['Group'],origin=r.get('Source',''),role=r.get('Motion',''),note=r['Note'])
    return m


def targets(state):
    for r,path in poses(state):
        parent=r['Frame']
        local=Frame.pose(r)
        if state=='Packed':
            if parent=='Row':
                target,layer=ROW,'Stations'
            elif parent=='Load':
                target,layer=LOAD,'Inverter'
            else:
                assert parent.startswith('Lead'),parent
                target,layer=lane(int(parent[4:])-1).at(PACK_PLUG),'Leads'
        else:
            if parent=='Row':
                target=tr()
                layer='Stations' if r['Instance'].startswith('S0') else 'Inverter'
            elif parent=='UnusedCovers':
                target,layer=Frame(V(117.,-12.,13.4),Z,Y,-X),'Park'
            else:
                assert '_OffRow_' in parent
                i=int(parent[2])-1
                if parent.endswith('InletGuard'):
                    target=Frame(V(16.5+126.*i,124.85,87.85),X,-Y,-Z)
                else:
                    target=Frame(V(103.+126.*i,-56.,8.15),-Z,Y,X)
                layer='Park'
        yield r['Instance'],r['Component'],target.at(local),layer


def check():
    for state in ('Packed','Deployed'):
        seen=Counter()
        for label,k,f,layer in targets(state):
            seen[k]+=1
            if layer=='Leads' or k=='Plug':
                i=int(label[2])-1
                expected=lane(i).at(PACK_PLUG) if state=='Packed' else boot(i)
                assert max(abs(a-b) for a,b in zip(numbers(f),numbers(expected)))<1e-7
        assert all(seen[k]==3 for k in ('Station','Harness','Power','Control','Plug','LeadGuard','InletGuard'))
        assert all(seen[k]==1 for k in ('Cap','INV','Aguard','Aguardlock','INVlock','Aguardrear','INVrear','Pilot',
                                             'LoadAdapter','LoadOEM','LoadParking','Inverter','INVguard'))
        assert seen['LoadStored' if state=='Packed' else 'LoadExpanded']==1
        assert seen['Member']==seen['stationlock']==2
        print(state,sum(seen.values()),'registered source components',flush=True)
    for name in files():
        obj=imported(name)
        print(name,len(obj.items),len(obj.shape.Solids),dim(obj.shape),flush=True)


if __name__=='__main__':
    check()
