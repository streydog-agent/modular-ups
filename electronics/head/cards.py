"""Nominal S06 front/back reservation including retained Guardian and OV1.

Orthogonal clearances only. No tracks, pad escape, spacing approval or mass.
Dimensions are conservative proposed reservations for the packages and lands.
"""
from itertools import combinations
from capture import read, rows, sync
from fit import coordinates, packed, intersects, REPORTS, HERE, REPLACED
from over import P

E=HERE.parent
GAPS={
    '0603':(3.1,1.6,1.05),'0805':(3.6,2.1,1.65),'1206':(4.9,2.6,1.65),
    '2512':(8.0,4.3,1.3),'SC70-6':(3.5,2.65,1.35),
    'SOT23-5':(4.1,3.65,1.65),'SOT23-6':(4.1,3.65,1.65),
    'TSOT23-6':(4.1,3.65,1.3),'SOT23-3':(4.1,3.65,1.65),
    'SOIC-8':(7.9,5.9,2.),'BQA-14':(4.3,4.,1.05),
    'VSSOP-8':(4.8,3.25,1.25),'Gullwing-4':(11.75,5.65,5.25),
    'SMC':(9.5,6.6,3.1),'SMB':(6.8,4.45,2.85),'Nano2':(9.5,4.2,3.1)
}
def contents():
    changes={r['Ref']:int(r['Compact_new']) for r in read(P.parent/'Assembly/Population.csv')
             if r['Project']=='Guardian'}
    result={}
    for r in read(E/'interfaces/Envelopes.csv'):
        k=r['Ref']
        if r['Assembly']!='Guardian' or not changes.get(k,int(r['Compact_qty'])): continue
        if k=='INT9707':
            assert r['Unit_box_cm3']=='0.0'
            continue
        d=tuple(float(r[w]) for w in ('L_mm','W_mm','H_mm'))
        # The earlier 5 mm optical and 2 mm resistor boxes do not cover the proposed lands.
        if k[0] in 'RC': d=(3.1,1.6,max(1.05,d[2]))
        if k[0]=='S': d=(8.,8.,5.)
        if r['MPN']=='LTV-817S': d=GAPS['Gullwing-4']
        i=int(k[1:])
        lane=int(i>={'C':90075,'R':90095,'S':90014,'U':90047}[k[0]])
        if k=='U90065': lane=0
        result[k]=('Guardian',lane,d,r['MPN'])
    for r in read(P/'OverPins.csv'):
        if r['Kind']=='ALIAS': continue
        k=r['Ref']
        result[k]=('OV1',int(int(k[1:])%100>=50),GAPS[r['Package']],r['MPN'])
    return result


def layout():
    parts=contents()
    assigned={}
    for i in range(2):
        # Same 47 x 66 mm laminate on both sides. X and Z are local card axes.
        base=138.7+11.5*i
        ch='AB'[i]
        front=base+1.2
        def ref(prefix,n):
            return prefix+str(98800+i*50+n)
        def site(k,host,x,z,side='front',turn=False):
            project,lane,(w,h,t),mpn=parts[k]
            assert i==lane and k not in assigned,k
            if turn: w,h=h,w
            y=front if side=='front' else base-t
            assert .65<=x<=47-w-.65 and .65<=z<=66-h-.65,(k,x,z,w,h)
            assigned[k]=('S06-'+ch,host,side,coordinates((-70+x,y,14+z,-70+x+w,y+t,14+z+h)))
        def off(k,host,mark,box):
            assert k not in assigned and parts[k][1]==i
            assigned[k]=(host,mark,'external',coordinates(box))
        # Positive-contact keys on lid. Fixed flex and bridge are in #65.
        center=-55+30*i
        off('S9001'+str(3+i),'lid','#65 sealed actuator gauge',
            (center-4,140.5,104,center+4,148.5,109))
        # Resistor at the guarded edge of each host. This deducts real volume
        # from bank fusing and the as yet unresolved DC switch subassembly.
        x=-70.4
        off(ref('R',0),'MECH_Bank019','bank pickoff RFQ',(x,164+11*i,77,x+8,168.3+11*i,78.3))
        for j in range(4):
            x,y=-50+i*9.,100.+4*j
            off(ref('R',20+j),'MECH_Distribution003','K2403 tap RFQ',
                (x,y,57.8,x+4.9,y+2.6,59.45))
        if not i:
            off('D98800','Supervisor','paired Kelvin loop open',
                (-54.5,125.5,89.6,-45.,132.1,92.7))
        # All legacy S06 RFQs retain their design boxes except the consent keys.
        for j,(ref0,x,z) in enumerate([(90029,1,1),(90046,1,22.25),(90036,29,1),
                                         (90065,29,12.25),(90044,29,23.5),(90045,29,36.)]):
            k='U'+str(ref0+i*(1 if j==3 else 18))
            site(k,'legacy functional or optical',x,z)
        for j in range(2):
            site(ref('U',38+j),'floating clamp warning',1+13*j,44)
            site(ref('R',18+j),'floating LED branch',1+13*j,50.2)
        site(ref('F',0),'unheld feed',29,44)
        site(ref('D',1),'unheld block',39.25,44)
        # Keep high-voltage differential front-end separate from the optical feedback.
        site(ref('U',8),'residual sense',1,55)
        site(ref('C',8),'local bypass',1,61.75)
        site(ref('U',9),'reference buffer',10.25,55.2)
        site(ref('C',9),'local bypass',10.25,59.2)
        site(ref('R',24),'injection limit',10.25,51.45)
        # Keep the bank and residual front ends separate, with no digital
        # shelf in this band. U98808/9 and their B twins are on the opposite side.
        analog=[('U',0,29,55.60),('C',0,29,53.55),('U',1,33.60,55.60),
                ('C',1,33.60,53.55),('U',2,38.00,56.50),('C',2,38.,54.50),
                ('C',40,38.,51.95),('C',41,42.,51.95),
                ('R',1,18.70,60.10),('R',2,24.10,60.10),('R',3,29.50,60.10),
                ('R',4,24.90,55.60),('R',5,24.90,53.05),
                ('R',6,42.,54.50),('R',7,42.,49.85),
                ('R',25,1.,57.5),('R',26,5.1,57.50),('R',27,10.5,57.50),
                ('R',28,14.6,57.50)]
        for j in range(3):
            analog += [('U',10+j,1.+5*j,50.),('C',10+j,1.+5*j,54.20)]
        for j in range(4):
            analog.append(('R',29+j,1.+4.1*j,61.10))
        for code,no,x,z in analog:
            site(ref(code,no),'precision analog',x,z,'back')
        # Keep out a full edge strip on each side for terminations.
        # Pack low-side bodies with bypass and orientation fixed by role.
        spare={k:parts[k][2] for k in parts if parts[k][1]==i and k not in assigned}
        cells=[]
        def cluster(k,other,role):
            w,h,t=spare.pop(k)
            if other:
                a,b,_=spare.pop(other)
                w,h=max(w,a),h+b+.34
            cells.append((w,h,k,other,role))
        # Collapse the IC and its own bypass into a single packing cell.
        for k in sorted(list(spare)):
            if k[0]!='U': continue
            num=int(k[1:])
            if num<98800:
                seq=[90030,90031,90032,90033,90034,90035,90037,90038,90039,90040,90041]
                j=seq.index(num-18*i)
                c='C'+str(90056+j+19*i)
            else:
                c='C'+k[1:]
            cluster(k,c,'logic or sensor')
        for k in sorted(list(spare)):
            cluster(k,None,'legacy' if parts[k][0]=='Guardian' else 'sense or bias')
        # Sort high first, then best-fit by remaining shelf width.
        shelves=[]
        for w,h,k,c,role in sorted(cells,key=lambda r:(-r[1],-r[0],r[2])):
            limits=[q for q in shelves if q[2]>=h and q[1]+w<=46.0]
            if not limits:
                z=shelves[-1][0]+shelves[-1][2]+.28 if shelves else 1.
                assert z+h<=49.,(ch,k,z,h)
                shelves.append([z,1.,h])
                limits=[shelves[-1]]
            shelf=max(limits,key=lambda q:q[1])
            z,x,_=shelf
            site(k,role,x,z,'back')
            if c: site(c,'local bypass',x,z+parts[k][2][1]+.34,'back')
            shelf[1]=x+w+.28
        # Exclude the actuator edge, board and all parts outside the assigned box.
        flex=(center-1.7,front,75,center+1.7,front+1.4,80)
        for k,(host,role,side,b) in assigned.items():
            if host!='S06-'+ch:continue
            assert not intersects(b,flex),(k,'flex',b)
            assert 136.4+11.5*i<=b[1]+1e-5 and b[4]<=147.1+11.5*i+1e-5,k
    assert set(assigned)==set(parts)
    for (k,(_,_,_,a)),(j,(_,_,_,b)) in combinations(assigned.items(),2):
        assert not intersects(a,b),(k,j,a,b)
    return parts,assigned


def examine(parts,assigned):
    obstacles={}
    for mode in ('Deployed','Packed'):
        obstacles[mode]=[(r['key'],tuple(float(r[f]) for f in 'x0 y0 z0 x1 y1 z1'.split()))
                         for r in read(REPORTS/(mode+'.csv')) if r['unit']=='Head'
                         and r['deck']!='Supervisor']
    old=[]
    for r in read(HERE/'Pads.csv'):
        if r['Pad'] in REPLACED: continue
        x,y,u,v=[float(r[q]) for q in 'X0 Y0 X1 Y1'.split()]
        old.append((r['Pad'],(x,y,80 if int(r['Through']) else 89.6,u,v,95)))
    for file,col in [(HERE/'Positions.csv','Ref'),(REPORTS/'SelectionFit.csv','member')]:
        for r in read(file):
            old.append((r[col],tuple(float(r[q]) for q in 'X0 Y0 Z0 X1 Y1 Z1'.split())))
    for name,(host,role,side,box) in sorted(assigned.items()):
        for k,b in old:
            assert not intersects(b,box),(name,k,b,box)
        where='MECH_Reserved005' if host.startswith('S06-') else host
        for mode,test in [('Deployed',box),('Packed',packed(box))]:
            for k,b in obstacles[mode]:
                if k==where:
                    assert all(b[i]<=test[i] and b[i+3]>=test[i+3] for i in range(3))
                    continue
                # Reserved006 is cut around the occupied Distribution solids.
                if host=='MECH_Distribution003' and k=='MECH_Reserved006': continue
                if host=='lid' and k=='MECH_Panel022': continue
                assert not intersects(b,test),(name,k,mode,b,test)
        origin,i,_,sku=parts[name]
        yield name,origin,'AB'[i],sku,host,role,side,*box,*packed(box),'HOLD'


def update(write=False):
    p,b=layout()
    rows_out=list(examine(p,b))
    sync(HERE/'Cards.csv',rows(('Ref Project Lane MPN Host Role Side X0 Y0 Z0 X1 Y1 Z1 '
         'PackX0 PackY0 PackZ0 PackX1 PackY1 PackZ1 Status').split(),rows_out),write)
    return len(p)


if __name__=='__main__':
    print(update())
