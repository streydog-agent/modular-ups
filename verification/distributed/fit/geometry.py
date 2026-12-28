"""Reproducible collision, service and shape tests for the feasibility gauges."""
from collections import Counter
from itertools import combinations
from math import dist, prod, radians, sin, cos, pi, sqrt
import numpy as np
from scipy.spatial import cKDTree
import model as m


def inventory(s):
    return Counter((b.group,b.name,b.kind,tuple(sorted(b.size))) for b in s.items
                   if b.group!='Clear')


def dense(p):
    """Sample each chord at <0.16 mm. Allow 0.10 mm per radius for sampling and sag."""
    out=[]
    for a,b in zip(p,p[1:]):
        out.extend(np.linspace(a,b,int(dist(a,b)/.16)+1,endpoint=False))
    return np.array([*out,p[-1]])


def cable_rows(scene):
    points=[dense(c.path) for c in scene.cables]
    trees=[cKDTree(p) for p in points]
    rows=[]
    for i,(c,p,tree) in enumerate(zip(scene.cables,points,trees)):
        lengths=np.linalg.norm(np.diff(p,axis=0),axis=1)
        error=float(sum(lengths)-c.length)
        arc=np.r_[0,lengths.cumsum()]
        gap=1000.
        for j,target in enumerate(trees):
            if i!=j:
                d=float(target.query(p)[0].min())
                gap=min(gap,d-(c.diameter+scene.cables[j].diameter)/2)
        # Local smooth neighborhoods touch by design. Reject the next wrap.
        hit=tree.query_pairs(c.diameter+.21,output_type='ndarray')
        wraps=hit[np.abs(arc[hit[:,1]]-arc[hit[:,0]])>2*c.diameter]
        assert not len(wraps),c.lead
        lower=p.min(axis=0)-12
        upper=p.max(axis=0)+12
        clearance=12-c.diameter/2
        for b in scene.items:
            key=b.group,b.name
            trace=p
            if key in c.ends:
                t=arc if key==c.ends[0] else arc[-1]-arc
                trace=p[t>c.diameter]
            if any(t<u or v<r for t,u,v,r in zip(upper,b.xyz,b.end,lower)):
                continue
            d=np.maximum(np.maximum(b.xyz-trace,trace-b.end),0.)
            g=float(np.linalg.norm(d,axis=1).min()-c.diameter/2)
            assert g>.1,(c.lead,b,g)
            clearance=min(g,clearance)
        assert gap>.2 and abs(error)<.02 and c.radius>=m.DRESS*c.diameter, (c.lead,gap,error)
        coords=lambda x:' '.join(f'{v:.3f}' for v in x)
        rows.append([scene.name,c.lead,c.diameter,c.length,round(error,5),
                     'straight' if c.radius==float('inf') else round(c.radius,3),
                     round(m.DRESS*c.diameter,3),coords(c.path[0]),coords(c.path[-1]),
                     round(clearance-.1,3),round(gap-.2,3)])
    return rows


def access(s):
    rows=[]
    for n in range(3):
        ref='S0'+str(n+1)
        x=m.DC+m.PITCH*n
        # Separate screw-tool, hinge and extraction operations. A key must first
        # remove the power harness and lock both doors cold. Keep adjacent units.
        parts=[b for b in s.items if (b.group,b.name) not in [
            (ref,'gasketed door hinge and screw'),('T0'+str(n+1),'locked plug key boot and gland')]]
        def swept(label,x0,y0,z0,w,d,h,except_name=''):
            test=m.Box(ref,label,'test',(x+x0,y0,z0),(w,d,h))
            conflicts=[(p.group,p.name) for p in parts if m.overlap(p,test)
                       and not (p.group==ref and p.name==except_name)]
            assert not conflicts,(test,conflicts)
            rows.append([ref,label,x0,y0,z0,w,d,h])
        swept('tool',54,-90,30,12,91,12)
        # Hinge y=1 z=16. Outermost point distance sqrt(33²+2.5²).
        # 2.5 mm flap opens to z=18.5. Remaining 4.5 mm is stationary seal.
        swept('flap union',35,-32,16,57,35.5,33.1)
        for x0,tag in ((50,'F501'),(78,'F1101')):
            swept(tag+' isolated pull',x0-12,-94,20,24,102,24)
            for other in (50,78):
                assert x0==other or abs(x0-other)>24
            assert 16+3<32-12 and 32+12<49
    return rows


def size_trials():
    # Unit counts and rigid gauges. Collapse mated rows, or charge BOTH travel
    # blinds on every station for the separated version. The plug stays captive.
    # DP keys use sorted dimensions. Enumerate all binary splits and both pairings
    # of the remaining axes. Pareto discard only a box no smaller on all axes.
    from functools import lru_cache
    from itertools import product
    @lru_cache(None)
    def pack(boxes):
        if len(boxes)==1:
            name,dims=boxes[0]
            return {tuple(sorted(dims)):name}
        cand={}
        cuts=set()
        for mask in range(1,1<<(len(boxes)-1)):
            l,r=[],[]
            for i,b in enumerate(boxes):
                (l if mask>>i&1 else r).append(b)
            cuts.add((tuple(l),tuple(r)))
        for left,right in sorted(cuts):
            for (a,pa),(b,pb) in product(pack(left).items(),pack(right).items()):
                for i,j in product(range(3),repeat=2):
                    x,y=a[:i]+a[i+1:]
                    u,v=b[:j]+b[j+1:]
                    z=a[i]+b[j]+1
                    for h,k in ((u,v),(v,u)):
                        dims=tuple(sorted((z,max(x,h),max(y,k))))
                        if prod(dims)<=35e6:
                            cand.setdefault(dims,(pa,pb,a[i],b[j]))
        keep={}
        for dims in sorted(cand):
            _,y,z=dims
            if not any(v<=y and w<=z for _,v,w in keep):
                keep[dims]=cand[dims]
        return keep

    def layout(tree):
        if isinstance(tree,str):
            return tree
        a,b,i,j=tree
        return f'({layout(a)} {i}+{j} {layout(b)})'

    rows=[]
    for label,tray,separate in (('mated drawers',m.TRAY,False),
                                ('mated nested',(208,164,39),False),
                                ('separate nested',(208,164,39),True)):
        boxes=[('T',tray)]*3+[('D',(102,370,130)),('A',(370,148,102))]
        if separate:
            boxes+=[('S',(136,194,130))]*3+[('K',(26,194,130))]
        else:
            boxes+=[('SK',(374,194,130))]
        plans=pack(tuple(sorted(boxes)))
        sizes=min(plans,key=lambda b:prod(x+12 for x in b))
        trial=tuple(x+12 for x in sizes)
        rows.append([label,len(plans),sum(prod(s) for _,s in boxes)/1e6,
                     *sizes,*trial,round(prod(trial)/1e6,6),layout(plans[sizes])])
    return rows


def stacks(packed,partitions):
    from electrical import read
    rows=[]
    def append(name,dims,scope):
        v=prod(dims)/1e6
        rows.append([name,*dims,v,20-v,scope,'reject' if v>=20 else 'nominal only'])
    old=read('../../../mechanical/reports/Case.csv')
    for r in old:
        if r['case'] in ('Nominal CAD','Independent outer stack'):
            dims=[float(r[k]) for k in ('width','depth','height')]
            assert abs(prod(dims)/1e6-float(r['litres']))<1e-7
            append('historical '+r['case'],dims,'obsolete configuration')
    bare=(m.X,m.Y,m.Z)
    append('B7 bare shell',bare,'excludes protrusions')
    measured=tuple(max(b.end[i] for b in packed.items)-min(b.xyz[i] for b in packed.items)
                   for i in range(3))
    assert measured==(m.X+4,m.Y+16,m.Z+14)
    append('B7 hardware',measured,'all case fittings')
    def worst(dims,edge):
        # Sum dimensions in one direction, never RSS or average.
        return tuple(d*1.0028+u+1+edge+.2 for d,u in zip(dims,(2.1,1.9,1.8)))
    append('B7 upper',worst(measured,1.5),'maximum simultaneous trial')
    for p in partitions:
        append(p[0],p[6:9],'thin rim and flush fittings')
        append(p[0]+' upper',worst(p[6:9],.6),'optimistic maximum trial')
    # A genuinely smaller drawing envelope cannot erase installed dimensions.
    target=(344,250,228)
    append('compressed drawing',target,'dimensional trial fails rigid fit')
    append('compressed upper',worst(target,.6),'fails size and rigid fit')
    occupied=sum(b.volume for b in packed.zones)
    assert occupied>20e6 and occupied>prod(target)
    assert all(p[9]>20 for p in partitions)
    return rows


def bank_rows():
    out=[]
    for count,part,d,cap in ((6,'LLS1K682MELB',30,6.8),(6,'LLS1K103MELC',35,10),
                              (8,'LLS1K682MELB',30,6.8),(10,'LLS1K682MELB',30,6.8)):
        pitch=d+4
        extent=pitch*(count//2)-1
        fuse=count*10
        out.append([count,part,count*cap*.64,count*cap*1.44,d+3,extent,116-extent,
                    2*pitch-1,78-(2*pitch-1),fuse,64-fuse,.5*count*cap*.001*1.44*66**2])
    return out


def boards():
    from electrical import read
    old=read('../../../mechanical/reports/StationFit.csv')
    trial=m.station()
    for role,ref,clear,extra in (
        ('Control','Control',('logic ADC','coil gate','vetoes'),2350),
        ('Power','Power',('Power low','front gate','auxiliary power','gate bucks','phase bridge'),1650)):
        area=sum(b.size[0]*b.size[1] for b in trial.items
                 if b.kind=='pcb' and b.name.startswith(ref))
        pockets=sum(b.size[0]*b.size[1] for b in trial.items if b.name.startswith(clear))
        items=[r for r in old if r['group'] in (role,role+' tap',role+' new')
               and not r['member'].startswith('DP2_'+role) and float(r['z1'])-float(r['z0'])<=6]
        legacy=sum((float(r['x1'])-float(r['x0']))*(float(r['y1'])-float(r['y0'])) for r in items)
        for fraction in (.35,.5,.6):
            yield [role,area,pockets,len(items),legacy,extra,fraction,pockets*fraction-legacy-extra]


def reduced():
    """Freeze interior at 332 × 238 × 216 and solve required caps by layer."""
    # Lower x12 blind + 3 x98 stations + 26 key. Lower y164, 1, 12 blind, 61 DC.
    # Upper x228, 1, 103. Upper y120, 1, 117. Three tiers with two 1 mm separations.
    assert 12+3*98+26==332==228+1+103
    assert 164+1+12+61==238==120+1+117
    assert 111+1+104==216 and 3*34+2==104
    rows=[]
    for mod,qty,new in ((m.station(),3,(98,164,111)),(m.end_key(),1,(26,164,111)),
                        (m.endpoint(),1,(61,332,111)),(m.appliance(),1,(228,120,76)),
                        (m.outlet(),1,(103,120,100)),(m.tray('Tray'),3,(332,117,34))):
        lost=[b for b in mod.items if any(u>v for u,v in zip(b.end,new))]
        rigid=[b for b in lost if any(x>y for x,y in zip(sorted(b.size),sorted(new)))]
        rows.append([mod.name,qty,*mod.dims,*new,prod(mod.dims)*qty/1e6,
                     prod(new)*qty/1e6,(prod(mod.dims)-prod(new))*qty/1e6,
                     len(lost),', '.join(b.name for b in rigid),', '.join(b.name for b in lost)])
    return rows


def same_glands(packed,deployed):
    """All six wires terminate at the same point in the local jaw and boot frames."""
    original={(b.group,b.name):b for b in packed.items}
    moved={(b.group,b.name):b for b in deployed.items}
    for c,d in zip(packed.cables,deployed.cables,strict=True):
        for endpoint,a,b in zip(c.ends,(c.path[0],c.path[-1]),(d.path[-1],d.path[0])):
            u,v,w=original[endpoint].xyz
            p,q,r=moved[endpoint].xyz
            x,y,z=a
            assert dist((p+original[endpoint].size[1]-(y-v),q+x-u,r+z-w),b)<1e-6
    for n in range(1,4):
        key=(f'T0{n}','0314020 and covered holder')
        jaw=(key[0],'positive jaw and keeper')
        dx,dy,dz=(v-u for u,v in zip(original[jaw].xyz,original[key].xyz))
        x,y,z=moved[jaw].xyz
        assert dist((x+54-dy-15,y+dx,z+dz),moved[key].xyz)<1e-6
