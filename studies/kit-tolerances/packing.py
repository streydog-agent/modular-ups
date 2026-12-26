"""Deterministic five-cell review fixture. No credit toward installed operation."""
from pathlib import Path
import math,csv,itertools,collections
D=Path(__file__).resolve().parent
R=D.parents[1]
I=R/'consolidation/interfaces'
def read(p):
    with open(p) as f:return list(csv.DictReader(f))
def write(name,header,data):
    with open(D/(name+'.csv'),'w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(header.split());w.writerows(data)
cells={'S1':(6,7,102,169),'S2':(104,7,203,169),'S3':(205,7,308,169),'Head':(6,171,232,275),'AC':(234,171,308,275)}
allow=1.35**(1/3)                       # isotropic sensitivity, not a detailed loom
partitions={r['ID']:r['Population'] for r in read(I/'Assemblies.csv')}
def identify():
    sets=collections.defaultdict(list)
    audit=[]
    for p in read(I/'Envelopes.csv'):
        k=p['Geometry'];q=int(p['Compact_qty']);ref=p['Ref'];part=p['Assembly']
        if partitions[part] in ('station','jaw'):targets=['S1','S2','S3']
        elif part in ('Meter','Inverter'):targets=['AC']
        else:targets=['Head']
        if q==0:status='excluded by population'
        elif k in ('estimate','candidate'):
            assert q==len(targets),(ref,q)
            dims=tuple(float(p[a]) for a in ('L_mm','W_mm','H_mm'))
            assert min(dims)>0,ref
            for t in targets:sets[t].append((part,ref,dims))
            status='alternate envelope only'
        else:
            status={'reserved':'six bank sleeves in Head','carrier':'S05 mounted carrier',
                    'external':'one AC appliance proxy','separate uplift':'integration allowance'}[k]
        audit.append([part,ref,q,k,p['Unit_box_cm3'],status,' '.join(targets) if q else '','HOLD'])
    write('Coverage','partition reference compact_qty basis unit_box_cm3 evidence target_cells status',audit)
    return sets
def place(items,limit,preference):
    # 0.01 mm integer units rounded outward after inflating each envelope by 35% volume.
    free=[((0,0,0),tuple(int(x*100) for x in limit))]
    out=[]
    for module,ref,raw in sorted(items,key=lambda r:(math.prod(r[2]),max(r[2]),r[1]),reverse=True):
        sizes=[math.ceil(100*v*allow) for v in raw]
        best=None
        for i,(p,d) in enumerate(free):
            if max(sizes)>max(d) or min(sizes)>min(d):continue
            for perm in itertools.permutations(range(3)):
                dd=tuple(sizes[k] for k in perm)
                slack=tuple(d[k]-dd[k] for k in range(3))
                if min(slack)<0:continue
                cost=(math.prod(d),min(slack),max(slack),p[2],perm) if preference==0 else (min(slack),math.prod(d),max(slack),p[2],perm)
                if best is None or cost<best[0]:best=(cost,i,p,d,dd,perm)
        if best is None:return out,ref
        _,i,p,d,dd,perm=best
        free.pop(i)
        out.append((module,ref,p,dd,tuple(raw[j] for j in perm)))
        rest=list(d)
        for k in sorted(range(3),key=lambda j:(d[j]-dd[j])/d[j],reverse=True):
            offset=list(p);offset[k]+=dd[k]
            rest[k]-=dd[k]
            if rest[k]:free.append((tuple(offset),tuple(rest)))
            rest[k]=dd[k]
    return out,''
def trial():
    sets=identify();trials=[];best=None
    assert set(sets)==set(cells)
    for h in range(40,105,2):
        placements=[]
        for cell,(x,y,X,Y) in cells.items():
            limit=(X-x-2,Y-y-2,h)
            a=sets[cell]
            out,miss=place(a,limit,0)
            if miss:
                alt,p=place(a,limit,1)
                if len(alt)>len(out):out,miss=alt,p
            trials.append([h,cell,*limit[:2],len(a),len(out),miss,
                round(sum(math.prod(r[2]) for r in a)/1000,3),round(math.prod(limit)/1000,3),'HOLD'])
            for i,(m,r,p,d,size) in enumerate(out):
                assert all(p[j]+d[j]<=100*limit[j] for j in range(3))
                for _,_,q,w,_ in out[:i]:
                    assert any((p[j]+d[j]<=q[j] or q[j]+w[j]<=p[j]) for j in range(3))
                origin=[round(x0+(p[k]+d[k]/2)/100-size[k]/2,5) for k,x0 in enumerate((x+1,y+1,123+1))]
                placements.append([cell,m,r,*origin,*size,*[v/100 for v in d],'HOLD'])
        if len(placements)==sum(map(len,sets.values())):
            best=h;break
    assert best is not None
    write('Alternates','clear_z cell clear_x clear_y required placed first_missed body_cm3 cell_cm3 status',trials)
    write('Shelf','cell partition reference x0 y0 z0 dx dy dz inflated_dx inflated_dy inflated_dz status',placements)
    # Base Z120–123, 1 mm setback above and below field; 2 mm hard cover.
    height=best+7
    print('Alternate',height,'mm taller',len(placements),'parts',flush=True)
    return height
if __name__=='__main__':trial()
