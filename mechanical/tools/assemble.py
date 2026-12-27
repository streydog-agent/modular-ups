"""DP2 source and 3-station kit. All geometry is for engineering review only."""
from pathlib import Path
import sys,math,hashlib
from collections import defaultdict,Counter
D=Path(__file__).resolve().parents[1]/'reports'
ROOT=D.parents[1]
sys.path.insert(0,str(D.parent/'kit'))
import model,build,loom
from model import App,Part,V,Piece,rows,write,palette,bounds,pose,apply,positive,rgb
from loom import box
import hardware,fusebay,auxiliary
from native import export,verify


def capsule(x,y,w,h,z,t):
    if w==h:return Part.makeCylinder(w/2,t,V(x,y,z))
    assert w<h
    a,b=y-(h-w)/2,y+(h-w)/2
    return hardware.join(box(x-w/2,a,z,w,h-w,t),*[Part.makeCylinder(w/2,t,V(x,k,z)) for k in (a,b)])
def new_boards():
    # Preserve K01's LFPAK treatment. Outside the 1.60 mask envelope the
    # 0.05 solids are contact allowances for solder tails and local joints.
    # Model true 70 um integral rings and 25 um wall on the new terminations.
    lands=model.copper(D/"Lands.csv")
    parts=[]
    def add(key,label,c,s):
        parts.append(Piece('Source',name,key,label,c,s))
    for name,x,y,z,w,h in [('Control',8,25,14,70,106),('Power',9,107,88.9,68,56)]:
        def locate(u,v):
            return (8+float(u),25+float(v)) if name=='Control' else (77-float(u),107+float(v))
        edges=[]
        for p in rows(D/'Outline.csv'):
            if p['board']!=name:continue
            def point(t):return V(*locate(p['u'+t],p['v'+t]),z)
            if p['uMid']:edges.append(Part.Arc(point(''),point('Mid'),point('End')).toShape())
            else:edges.append(Part.makeLine(point(''),point('End')))
        pcb=Part.Face(Part.Wire(edges)).extrude(V(0,0,1.6))
        area=4794+2*.8**2*(1-math.pi/4) if name=='Power' else 7420
        assert abs(pcb.Volume/1.6-area)<1e-4
        pads=list(lands[name].Solids)
        terminals=[]
        for p in rows(D/'Drills.csv'):
            if p['board']!=name:continue
            a,b=locate(p['u'],p['v'])
            cut=capsule(a,b,float(p['drill']),float(p['depth']),z-.2,2)
            if p['pin'] and p['ref'] in ('L501','L502','C502'):
                # Nominal dimensions are taken as FINISHED holes. Reserve .025
                # wall copper outside the opening plus a top solder witness.
                w,h=float(p['drill']),float(p['depth'])
                outer=capsule(a,b,w+.05,h+.05,z+.08,1.44)
                pcb=pcb.cut(outer)
                key=p['ref']+'_'+p['pin']
                add('DP2_'+key+'_Wall',key+' / PTH wall','BB7127',outer.cut(cut))
                terminals.append((key,p['ref'],a,b,w,h))
                # The nominal stack includes both masks. Recess each annulus
                # to the copper datum and leave .010 of mask relief above it.
                for q in rows(D/'Lands.csv'):
                    if q['ref']!=p['ref'] or q['pin']!=p['pin']:continue
                    front=q['face']=='F.Cu'
                    height=z+1.6 if front else z-.05
                    i,=[i for i,t in enumerate(pads) if (t.CenterOfMass-V(a,b,height+.025)).Length<1e-5]
                    def land(bottom,thickness):
                        u,v=float(q['width']),float(q['depth'])
                        if q['ref']=='C502' and q['pin']=='1':
                            return box(a-u/2,b-v/2,bottom,u,v,thickness)
                        return capsule(a,b,u,v,bottom,thickness)
                    pcb=pcb.cut(land(90.42 if front else 88.88,.10))
                    pads[i]=land(90.42 if front else 88.91,.070).cut(cut).Solids[0]
            else:pcb=pcb.cut(cut)
        add('DP2_'+name,'DP2 '+name+' / board including Cu and masks',palette['pcb'],pcb)
        add('DP2_'+name+'_Lands',name+' / numbered contact seats and PTH rings',palette['gold'],Part.makeCompound(pads))
        links={}
        for p in rows(D/'Components.csv'):
            if p['board']!=name or not p['model']:continue
            ref=p['ref'];key=p['model']
            if key not in links:
                path=D.parents[1]/'electronics'/name/'Shapes'/key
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
            if ref in hardware.coils:color='293842'
            add('DP2_'+ref,ref+' / '+p['value'],color,s)
            for key,r,a,b,w,h in terminals:
                if r!=ref:continue
                fill=hardware.join(capsule(a,b,w,h,88.91,1.58),capsule(a,b,w+.55,h+.55,90.49,.38))
                fill=fill.cut(s).removeSplitter()
                assert len(fill.Solids)==1
                add('DP2_'+key+'_Solder',key+' / solder volume witness','CDD9D6',fill)
    return parts

def retained(p):
    if fusebay.replace(p):return False
    if p.key in ('MECH_Reserved001','MECH_Reserved004'):return False
    if p.part in ('S23','S24','S25','S26','S10'):return False
    if p.key in ('W01_M03','W01_M04','W01_M07'):return False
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
    for p in out:
        if p.part=='S13':
            # Preserve the central 34.2 mm diameter of the one-millimetre grille.
            # The .25 underside rebate relieves only the perimeter over the fan.
            tool=box(8.7,16.7,110.95,41.6,41.6,.30).cut(Part.makeCylinder(17.1,.6,V(29.5,37.5,110.8)))
            p.shape=p.shape.cut(tool).removeSplitter()
            assert p.shape.isValid() and len(p.shape.Solids)==1
        if p.part in ('S14','S15'):
            p.shape=p.shape.cut(box(0,0,90.2,86,70,1))
        if p.family=='Fan' and p.title.startswith('B1401'):p.shape=p.shape.translated(V(0,0,-.50))
    hardware.create(out,D)
    fusebay.create(out,D)
    auxiliary.tee(out)
    auxiliary.fan(out)
    # These 6 local cuts expose the inner copper datum of the thermal
    # witnesses. The rest of the card includes Cu and mask within 1.60.
    pcb,=[p for p in out if p.key=='DP2_Power']
    contacts=[p for p in out if p.family=='Cooling' and p.key.endswith(('_Film','_Copper'))]
    assert len(contacts)==6
    for p in contacts:
        x,y,z,x1,y1,z1=bounds(p.shape)
        pcb.shape=pcb.shape.cut(box(x,y,90.42 if z>90 else 88.88,x1-x,y1-y,.10))
    assert pcb.shape.isValid() and len(pcb.shape.Solids)==1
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
            assert max(abs(a-float(witness[k])-v) for a,k,v in zip(b[i],'x0 y0 z0 x1 y1 z1'.split(),delta))<1e-5,(p.uid,b[i],witness,delta)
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
            if trial and not any(s.key.startswith(('DP2_','MP_','FS_','MECH_Panel','MECH_Frame','MECH_Reserved','MECH_Trunk')) for s in (p,t)):continue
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
    if task in ('verify', 'record'):
        for n in (sys.argv[3:] or ('Source', 'Packed', 'Deployed')):
            verify(n, regenerate=(task == 'record'))
        return
    base=model.core()
    auxiliary.head(base)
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
            exterior=[p for p in parts if not p.unit.startswith('Source') or p.family in ('Frame','Fasteners','Base','Panel','Cooler','Fan','Dock','Connector','Hatch','Sockets','Cartridges')]
            build.mesh(n,exterior,Path(temp))

if __name__=='__main__':run()
