"""DP1 source and 3-station kit. Only write within this variation."""
from pathlib import Path
import sys,math,hashlib
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
ROOT=D.parents[1];K=ROOT/'compact-kit'
sys.path[:0]=[str(K),str(ROOT/'studies/source-wiring')]
import model,build,loom
from model import App,Part,V,Piece,rows,write,palette,bounds,pose,apply,positive,rgb
from loom import box
import hardware
from native import export,verify
# K01 export and readback functions address names relative to this variation.
build.D=D

def new_boards():
    # Keep K01's LFPAK custom paddle treatment and retain real numbered copper on each side.
    original=model.D
    try:
        model.D=D
        lands=model.copper()
    finally:model.D=original
    parts=[]
    def add(key,label,c,s):
        parts.append(Piece('Source',name,key,label,c,s))
    for name,x,y,z,w,h in [('Control',8,25,14,70,106),('Power',9,107,88.9,68,56)]:
        pcb=box(x,y,z,w,h,1.6)
        def locate(u,v):
            return (8+float(u),25+float(v)) if name=='Control' else (77-float(u),107+float(v))
        for p in rows(D/'Drills.csv'):
            if p['board']!=name:continue
            a,b=locate(p['u'],p['v'])
            pcb=pcb.cut(Part.makeCylinder(float(p['drill'])/2,2,V(a,b,z-.2)))
        add('DP1_'+name,'DP1 '+name+' / laminate',palette['pcb'],pcb)
        add('DP1_'+name+'_Lands',name+' / numbered pads',palette['gold'],lands[name])
        links={}
        for p in rows(D/'Components.csv'):
            if p['board']!=name or not p['model']:continue
            ref=p['ref'];key=p['model']
            if key not in links:
                path=D.parent/'kicad'/name/'Shapes'/key
                assert hashlib.sha256(path.read_bytes()).hexdigest()==p['SHA256']
                links[key]=Part.read(str(path))
            s=links[key].translated(V(0,0,float(p['offset'])))
            back=p['face']=='B.Cu'
            if back:s.rotate(V(),V(1,0,0),180)
            s.rotate(V(),V(0,0,1),float(p['angle']))
            if name=='Control':s.rotate(V(),V(1,0,0),180)
            else:s.rotate(V(),V(0,0,1),180)
            offset=15.6 if back and name=='Control' else 14 if name=='Control' else 88.9 if back else 90.5
            s.translate(V(*locate(p['u'],p['v']),offset))
            color='152D38' if ref[0] in 'UQXD' else '9BAAAF' if ref.startswith('R') else 'CD963D'
            if ref=='C502':color='007C8D'
            if ref in ('R591','R592','R501'):color='D38351'
            add('DP1_'+ref,ref+' / '+p['value'],color,s)
    return parts

def retained(p):
    if p.key in ['MECH_Interfaces','MECH_Boards015','MECH_Cooler024','MECH_Cooler025']:return False
    if p.family=='Power':return p.title.startswith(('J552 ','J553 ','J554 '))
    if p.family=='Control':return 'wire tail' in p.title
    if p.family=='W01':return p.key not in ('W01_M05','W01_M08','W01_F562A','W01_F562','W01_M06')
    return True

def source(base):
    allparts=[p for p in base if p.unit=='Source']
    for unit,n,c,s in loom.extra(False):
        if unit=='Source1':allparts.append(Piece('Source','W01','W01_'+n.split()[0],n,c,s))
    out=[p for p in allparts if retained(p)]+new_boards()
    print('Installed boards',len(out),flush=True)
    hardware.create(out,D)
    assert len({p.key for p in out})==len(out)
    return out

def check(name,parts,trial=False):
    # Check every occurrence against every other occurrence. The three identical
    # station interiors inherit the standalone checks after rigid identity tests.
    if name!='Source':
        ref={p['key']:p for p in rows(D/'Source.csv')}
        result,=rows(D/'SourceAudit.csv')
        assert int(result['hits'])==0 and len(ref)==int(result['objects'])
    b=[bounds(p.shape) for p in parts]
    info=[]
    for i,p in enumerate(parts):
        s=p.shape
        if name!='Source' and p.unit.startswith('Source'):
            witness=ref[p.key]
            delta=tuple(pose(p.unit,name=='Packed').Base)*2
            assert max(abs(a-float(witness[k])-v) for a,k,v in zip(b[i],'x0 y0 z0 x1 y1 z1'.split(),delta))<1e-5
            assert abs(s.Volume-float(witness['volume_mm3']))<.0001
            assert len(s.Solids)==int(witness['solids'])
        else:assert s.isValid() and len(s.Solids),(p.uid,p.title)
        info.append([p.unit,p.family,p.key,p.title,p.part,*b[i],len(s.Solids),round(s.Volume,6),p.color,'HOLD'])
    write(D/(name+'.csv'),'unit deck key title item x0 y0 z0 x1 y1 z1 solids volume_mm3 rgb release',info)
    print(name,'inventory',len(parts),flush=True)
    pads={i:[(bounds(t),t) for t in p.shape.Solids] for i,p in enumerate(parts) if p.key.endswith('_Lands') and name=='Source'}
    hits=[];count=cache=0
    for i,p in enumerate(parts):
        for j,t in enumerate(parts[:i]):
            if not positive(b[i],b[j]):continue
            if trial and not any(s.key.startswith(('DP1_','MP_')) for s in (p,t)):continue
            count+=1
            if name!='Source' and p.unit==t.unit and p.unit.startswith('Source'):
                cache+=1
                continue
            elif i in pads or j in pads:
                u,z=(i,j) if i in pads else (j,i)
                v=sum(s.common(parts[z].shape).Volume for a,s in pads[u] if positive(a,b[z]))
            else:v=p.shape.common(t.shape).Volume
            if v>1e-5:
                print('Clash',p.uid,t.uid,round(v,6),flush=True)
                hits.append([p.uid,p.title,t.uid,t.title,round(v,8)])
    dims=build.outline(b)
    write(D/(name+'Clashes.csv'),'occurrence description other name common_mm3',hits)
    write(D/(name+'Audit.csv'),'pose objects pairs narrow rigid_cache hits width depth height boards release',
          [[name,len(parts),len(parts)*(len(parts)-1)//2,count,cache,len(hits),*dims,2 if name=='Source' else 10,'HOLD']])
    print(name,dims,count,cache,len(hits),flush=True)
    if name=='Packed':assert dims==[314,282,224]
    if not trial:assert not hits,hits[:3]

def run():
    task,temp=sys.argv[1:3]
    if task=='verify':
        for n in (sys.argv[3:] or ('Source','Packed','Deployed')):verify(n)
        return
    base=model.core()
    src=source(base)
    if task=='trial':
        check('Source',src,True)
        return
    if task=='study':
        check('Source',src)
        return
    kit=model.hardware(base) if sys.argv[3:]!=['Source'] else []
    for n in (sys.argv[3:] or ('Source','Packed','Deployed')):
        if n=='Source':parts=src
        else:
            packed=n=='Packed'
            parts=[p for p in model.assemble(base,kit,packed) if not p.unit.startswith('Source')]
            for unit in ['Source1','Source2','Source3']:
                pl=pose(unit,packed)
                for p in src:
                    q=p.placed(unit,pl)
                    back=apply(q.shape,pl.inverse())
                    assert back.isPartner(p.shape) and (back.Placement.Base-p.shape.Placement.Base).Length<1e-6
                    assert back.Placement.Rotation.isSame(p.shape.Placement.Rotation,1e-7)
                    parts.append(q)
        if task=='build':
            check(n,parts)
            export(n,parts)
        if task=='mesh' or n=='Source':build.mesh(n,parts,Path(temp))
        else:
            # Exterior studio views omit internal boards and unit-specific wiring.
            exterior=[p for p in parts if not p.unit.startswith('Source') or p.family in ('Frame','Fasteners','Base','Panel','Cooler','Fan','Dock','Connector')]
            build.mesh(n,exterior,Path(temp))

if __name__=='__main__':run()
