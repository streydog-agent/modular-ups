"""Reopen installed OCC solids, compare the inserts and retain failed trials.

The write path is explicit. Verification always compares in a temporary
directory and leaves the saved evidence intact.
"""
from itertools import permutations
from math import sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from assemble import App,Part,V,D,box,bounds,positive,rows,write
import auxiliary
from auxroutes import routes
from auxiliary import TEE,FAN,HEAD,DECKS
from auxview import review

def load(name,unit=None):
    doc=App.openDocument(str(D.parent/(name+'.FCStd')))
    doc.recompute()
    parts={}
    for o in doc.Objects:
        if o.TypeId!='Part::Feature' or (unit and o.Unit!=unit):
            continue
        shapes=[o.Shape] if name=='Source' else o.Shape.childShapes()
        for k,s in zip(o.Members.split(),shapes,strict=True):
            assert k not in parts
            parts[k]=s
    App.closeDocument(doc.Name)
    return parts

def same(stock,inventory):
    assert {p.key for p in stock}=={k for k in inventory if k.startswith('AX_')}
    for p in stock:
        s=inventory[p.key]
        assert bounds(s)==bounds(p.shape),p.key
        assert abs(s.Volume-p.shape.Volume)<1e-5,p.key
        assert abs(s.common(p.shape).Volume-s.Volume)<1e-5,p.key

def separation(a,b):
    return sqrt(sum(max(a[i]-b[i+3],b[i]-a[i+3],0)**2 for i in range(3)))

def run(folder):
    def report(name,header,data):
        write(folder/(name+'.csv'),header+' status',[[*r,'HOLD'] for r in data])
        print(name,len(data),flush=True)

    src=load('Source')
    head=load('Deployed','Head')
    stock=[]
    auxiliary.tee(stock)
    auxiliary.fan(stock)
    same(stock,src)
    headparts=[]
    auxiliary.head(headparts)
    same(headparts,head)
    same(review(),load('Auxiliary'))
    stock+=headparts
    occupants={TEE:src,FAN:src,HEAD:head}
    by={p.key:p for p in stock}
    def group(deck):
        return [p.key for p in stock if p.family==deck]
    mpns={r['Ref']:r['MPN'] for r in rows(D.parents[1]/'electronics'/'interfaces'/'Parts.csv')}
    limits=[]
    trials=[]
    fits=[]
    for deck in DECKS:
        print('Checking',deck,flush=True)
        parts=occupants[deck]
        sizes={k:bounds(s) for k,s in parts.items()}
        installed=group(deck)
        def measure(a,b,role,approach=.45):
            gap=parts[a].distToShape(parts[b])[0]
            limits.append([deck,role,a,b,round(gap,6),approach,round(gap-approach,6)])
            return gap
        # Identify the nearest foreign item to each independent insert.
        # Use distance between tight boxes only to eliminate worse pairs.
        supports={TEE:'MECH_Trunk005',FAN:'MECH_Cooler',HEAD:'MECH_Base'}
        target=supports[deck]
        best=float('inf')
        for low,k,t in sorted((separation(sizes[k],sizes[t]),k,t) for k in installed
                              for t in parts if t not in installed and t!=target):
            if low>=best-1.e-6:
                break
            g=parts[k].distToShape(parts[t])[0]
            if g<best:
                best=g
                pair=(k,t)
        assert measure(*pair,'nearest outside support')>.45
        # Adjacent case tolerances are more restrictive than housing shifts.
        # Use the complete high-stack DIP, and complete DWZ lead envelope.
        refs={by[k].part:parts[k] for k in installed if by[k].part}
        add={'U90138':['AX_DWZPrimary','AX_DWZSecondary'],
             **{r:[k for k in installed if k.startswith('AX_Pin'+r)] for r in ('U90007','U90010')}}
        for ref,keys in add.items():
            if ref in refs:
                refs[ref]=Part.makeCompound([refs[ref],*[parts[k] for k in keys]])
        envelopes={n:bounds(t) for n,t in refs.items()}
        for ref,s in sorted(refs.items()):
            b=envelopes[ref]
            edge=float('inf')
            for lower,n in sorted((separation(b,t),n) for n,t in envelopes.items() if n!=ref):
                if lower>=edge-1.e-6:break
                gap=s.distToShape(refs[n])[0]
                if gap<edge:edge,near=gap,n
            assert edge>.20,(ref,near,edge)
            fits.append([deck,ref,mpns[ref],*b,near,round(edge,5),round(edge-.20,5)])
        if deck==TEE:
            # Retain the first offset trial. The .05 nominal gap closes
            # under the proposed two-sided .10 per package allowance.
            shifted=parts['AX_C90192'].translated(V(.40,0,0))
            gap=shifted.distToShape(parts['AX_U90137'])[0]
            assert abs(gap-.05)<1.e-6
            limits.append([deck,'rejected C90192 offset','AX_C90192','AX_U90137',
                           round(gap,5),.20,round(gap-.20,5)])
            for wire in ['FS_T15','FS_T16','FS_FH501_CapTabBoot','FS_FH1101_CapTabBoot',
                         'FS_Guide15','MECH_Trunk001','DP2_U1802','DP2_X1801','FS_W02']:
                measure('AX_TeeWeb',wire,'adjacent wire or obstruction')
            measure('AX_TeeStem','FS_TeeBoot','P1 terminal overmold')
            measure('AX_TAPG','AX_TAPSS','guide web',.20)
            measure('AX_DWZPrimary','AX_DWZSecondary','formed row envelopes',.30)
            primary=['U90137','C90191','C90192','C90195','R90196','R90200','R90201']
            secondary=['C90193','C90194','R90199','R90202']
            assert min(sizes['AX_'+k][1] for k in primary)>=65.55
            assert max(sizes['AX_'+k][4] for k in secondary)<=56.45
            bands=[]
            for side in ('Primary','Secondary'):
                # Restrict this measurement to the 0.20-high lead feet.
                bands.append(parts['AX_DWZ'+side].common(box(44,50,20.65,11,20,.20)))
            land_gap=bands[0].distToShape(bands[1])[0]
            assert abs(land_gap-9.1)<1e-6
            limits.append([deck,'TI land rows only','AX_DWZPrimary','AX_DWZSecondary',9.10,.30,8.80])
            seats=['AX_TeeStem','AX_TAPG','AX_TAPSS']
        elif deck==FAN:
            for k,t in [('FanWeb','MECH_Cooler'),('U90145','MECH_Cooler'),
                        ('U90170','MECH_Cooler'),('D90011','W01_M02'),('D90012','W01_M02'),
                        ('C90221','MP_Logic2'),('L90011','MP_Logic2')]:
                measure('AX_'+k,t,'roof stack or bay')
            # Push the whole joint into the pocket by 0.05 to measure its
            # projected bearing. No through holes or hidden contact credits.
            bond=parts['AX_FanBond']
            contact=bond.translated(V(0,0,.05)).common(parts[target]).Volume/.05
            assert abs(contact-713.25)<1.e-5 and abs(bond.Volume/.25-contact)<1.e-5
            measure('AX_FanWeb','MECH_Cooler','controlled bond line',.05)
            seats=['AX_FanBond']
        else:
            for k,t in [('U90010','MECH_Frame007'),('U90007','MECH_Frame007'),('PinU90010_14','MECH_Reserved006'),
                        ('PinU90010_23','MECH_Reserved006'),('HeadWeb','MECH_Supervisor'),
                        ('Foot','MECH_Reserved'),('HeadWeb','MECH_Reserved005')]:
                measure('AX_'+k,t,'head stack or bay')
            measure('AX_R90034','AX_U90010','BR12 preload to case',.30)
            measure('AX_R90034','AX_Foot','BR12 preload to base',.30)
            measure('AX_U90010','AX_U90007','between bodies',.30)
            measure('AX_PinU90007_14','AX_PinU90007_22','BUS_5V to HOLD12',.50)
            measure('AX_PinU90010_14','AX_PinU90010_22','BR12 to HOLD12',.50)
            measure('AX_Foot',target,'base stack')
            measure('AX_Foot',target,'controlled bond line',.05)
            seats=['AX_FootBond']
        for k in seats:
            assert measure(k,target,'intentional seat',0)<1e-6

        # Preserve the full original I1 (f4137c8) module box including leads.
        # Remove just this insert to compare at six fixed-centre permutations.
        # Report actual penetrations, independent of the vector of clearance.
        dense={k:[(bounds(s),s) for s in t.Solids] for k,t in parts.items()
               if k.endswith('_Lands') or (deck==HEAD and k.startswith('MECH_Supervisor') and len(t.Solids)>30)}
        def test(label,q,expected=False):
            b=bounds(q)
            hits=[]
            for k,t in parts.items():
                if k in installed or not positive(b,sizes[k]):
                    continue
                if k in dense:
                    v=sum(q.common(s).Volume for h,s in dense[k] if positive(b,h))
                else:
                    v=q.common(t).Volume
                if v>1e-5:
                    hits.append((k,v))
            trials.append([deck,label,*b,len(hits),round(sum(v for _,v in hits),5),
                           ' '.join(k for k,v in hits)])
            if expected:
                assert hits,(deck,label)
        old,mid,dims={
            TEE:('U90135',(46.5,60,22),(31.8,20.3,16.01)),
            FAN:('U90145',(43,53,77),(33.02,22.86,13.74)),
            HEAD:('U90007',(-63.5,123,66.5),(31.8,20.3,16.01))}[deck]
        for i,abc in enumerate(permutations(dims)):
            test(old+' prior '+str(i+1),box(*[x-h/2 for x,h in zip(mid,abc)],*abc))
        # A bounding prism for straight removal through a fully closed module.
        x,y,z,X,Y,Z=bounds(Part.makeCompound([parts[k] for k in installed]))
        test('closed top access',box(x,y,Z,X-x,Y-y,115-Z),True)
        if deck==HEAD:
            # J2101.1 is on top of the Supervisor. A straight rise is blocked.
            test('J2101 direct rise',Part.makeCylinder(1.0,20,V(-67.5,138.1,72)),True)
        if deck==FAN:
            test('unrelieved straight fan drop',Part.makeCylinder(1.0,10,V(44,37,81)),True)
        if deck==TEE:
            test('T15 side overtravel',parts['AX_TeeWeb'].translated(V(-1.25,0,0)),True)
    routes(src,head,report,separation)
    report('AuxFit','deck ref mpn x0 y0 z0 x1 y1 z1 adjacent_ref gap_mm after_0.20_mm',fits)
    report('AuxLimits','deck check first second nominal_mm approach_mm remaining_mm',limits)
    report('AuxTrials','deck test x0 y0 z0 x1 y1 z1 hits common_mm3 keys',trials)

if __name__=='__main__':
    assert sys.argv[1] in ('record','verify')
    with TemporaryDirectory() as tmp:
        dest=D if sys.argv[1]=='record' else Path(tmp)
        run(dest)
        if dest!=D:
            for p in dest.glob('*.csv'):
                if p.read_bytes()!=(D/p.name).read_bytes():
                    raise SystemExit('Saved auxiliary report differs: '+p.name)
