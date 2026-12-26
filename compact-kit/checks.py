"""Solid intersection, service access and membership evidence for each pose."""
from model import *
from build import outline
from collections import Counter
def source_copies(name,parts,base):
    by_ref=defaultdict(list);report=[]
    valid={p['ref']:p for p in rows(F/'KiCad3D.csv')}
    frozen={p.key:p for p in base if p.unit=='Source'}
    for p in parts:
        if not p.unit.startswith('Source'):continue
        if p.family=='W01':
            import loom
            k=replace(p,shape=loom.station().parts[p.key[4:]])
        else:k=frozen[p.key]
        # Rigid copy check on all features, including each copper set and both shunts.
        back=apply(p.shape,pose(p.unit,name=='Packed').inverse())
        assert back.isPartner(k.shape),p.uid
        assert (back.Placement.Base-k.shape.Placement.Base).Length<1e-6
        assert back.Placement.Rotation.isSame(k.shape.Placement.Rotation,1e-7)
        if p.family in ['Power','Control']:
            ref=p.title.split()[0].split('.')[0]
            if ref in valid:by_ref[p.unit,ref].append(p)
    for unit in ('Source1','Source2','Source3'):
        for ref,k in valid.items():
            group=by_ref.pop((unit,ref))
            count=sum(len(p.shape.Solids) for p in group)
            assert k['result']=='PASS'
            if ref!='R501':assert int(k['solids'])==count,(ref,count)
            else:assert count==5
            report.append([unit,k['board'],ref,' '.join(p.key for p in group),count,k['solids'],
                'revised WSK envelope' if ref=='R501' else 'matched original KiCad comparison','PASS','HOLD'])
    assert not by_ref and len(report)==3*347
    write(D/(name+'Boards.csv'),'unit board ref members solids previous_KiCad_solids basis rigid_copy release',report)

def original_clashes(parts,b):
    # Reinsert superseded fits to verify that the detector catches them.
    old=Assembly();case.storage(old)
    prior=[s for _,n,c,s in old.items if n=='Head foot pocket' and s.BoundBox.XMin<100]
    out=[]
    for i,p in enumerate(parts):
        if p.unit=='Head' and p.part=='H07':
            for s in prior:
                v=s.common(p.shape).Volume
                if v>1e-5:out.append(['K01-01',p.uid,'L32 rear foot socket',round(v,6),'+6 X socket'])
        if p.key=='MECH_Boards003':
            lands=next(q for q in parts if q.unit==p.unit and q.key=='R1_Control_Lands')
            old=p.shape.translated(V(0,7,0))
            v=sum(q.common(old).Volume for q in lands.shape.Solids if positive(bounds(q),bounds(old)))
            assert v>1e-5
            out.append(['K01-02',p.uid,'J7401 J7402 J7403',round(v,6),'-7 Y block'])
    assert len(out)==5
    write(T/'Regression.csv','change occurrence against clash_mm3 remedy_mm',out)

def inspect(name,parts,base,kit):
    source_copies(name,parts,base)
    b=[bounds(p.shape) for p in parts]
    print(name,'bounds',flush=True)
    info=[]
    for i,p in enumerate(parts):
        s=p.shape
        assert s.isValid() and len(s.Solids),(p.uid,p.title)
        info.append([p.unit,p.family,p.key,p.title,p.part,*b[i],len(s.Solids),round(s.Volume,6),p.color,'HOLD'])
    write(D/(name+'.csv'),'unit deck key title item x0 y0 z0 x1 y1 z1 solids volume_mm3 rgb release',info)
    print(name,'inventory',flush=True)
    if name=='Packed':original_clashes(parts,b)
    pads={i:[(bounds(t),t) for t in p.shape.Solids] for i,p in enumerate(parts) if p.key.endswith('_Lands')}
    import loom
    routes=loom.station()
    spans={}
    for i,p in enumerate(parts):
        k=p.key[4:]
        if p.family=='W01' and k in routes.axes:
            rad=math.hypot(*routes.routes[k][-2:])/2+1e-5
            delta=tuple(pose(p.unit,name=='Packed').Base)*2
            spans[i]=[tuple(x+shift+side*rad for x,shift,side in zip(bounds(e),delta,[-1]*3+[1]*3))
                      for e in routes.axes[k].Edges]
    repeated={};hits=[];count=0;cache=0;summary=Counter()
    for i,p in enumerate(parts):
        for j in range(i):
            if not positive(b[i],b[j]):continue
            t=parts[j]
            count+=1;summary[tuple(sorted([p.unit,t.unit]))]+=1
            key=(p.key,t.key) if p.unit==t.unit and p.unit.startswith('Source') else None
            if key in repeated:
                v=repeated[key];cache+=1
            elif i in pads or j in pads:
                u,z=(i,j) if i in pads else (j,i)
                v=sum(s.common(parts[z].shape).Volume for a,s in pads[u] if positive(a,b[z]) and (z not in spans or any(positive(a,edge) for edge in spans[z])))
            else:v=p.shape.common(t.shape).Volume
            if key is not None:repeated[key]=v
            if v>1e-5:hits.append([p.uid,p.title,t.uid,t.title,round(v,8)])
    dims=outline(b)
    write(D/(name+'Pairs.csv'),'first second candidates',[[*k,v] for k,v in sorted(summary.items())])
    write(D/(name+'Clashes.csv'),'occurrence description other name common_mm3',hits)
    write(D/(name+'Audit.csv'),'pose objects pairs narrow rigid_cache hits width depth height boards release',
          [[name,len(parts),len(parts)*(len(parts)-1)//2,count,cache,len(hits),*dims,10,'HOLD']])
    print(name,dims,count,cache,len(hits),hits[:6],flush=True)
    assert not hits
    if name=='Packed':assert dims==[314,282,224]
