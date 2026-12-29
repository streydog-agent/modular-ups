"""DC isolation, cable capture and strain support."""
from feed import NOMINAL,Run,bare
from loadkit import *

CAST='addition-cure FR VMQ 45A'
POTTING='FR urethane'
FR_POT='cast in fixture'
PAD='Pressure restraints'

def gauge(m,*names):
    return [m.items[k].shape for k in names]

def glands(m,a):
    for label,n,x,w,y,y1,z,vias in [
        ('FECGrip',89,-62.30,-61.50,103.,140.,60.,('P1','DCN')),
        ('OutputGrip',90,-93.30,-92.50,104.,124.,56.,('DCN','INV48_P')),
        ('StopGrip',91,-62.30,-61.50,171.,184.,28.,('STOP',))]:
        end=38. if n==91 else 84.45
        d=union(block(x-2.10,y,z,w+1.75,y1,end),
                block(x-2.1,y,z-2.20,x,y1,z),
                block(w,y,z-2.20,w+1.75,y1,z))
        if n!=91:
            d=bore(d,block(x-3.,100.,50.,w+3.,111.70,63.05))
        d=bore(d,*gauge(a,*vias))
        m.add(label,'Split strain relief · '+', '.join(vias),d,SKIRT,CAST,FR_POT,
              'LD-'+str(n),note='Fitted at 2–4% local jacket squeeze. Verify approved interface and holding force.')
    # Pot the branch and FEC lap separately. Preserve the removable fuse
    # path inside the socket with the full shank as a hard keepout.
    tee=block(-44.,130.85,68.65,-25.25,138.70,74.35)
    tee=bore(tee,*gauge(a,'P2','DCN','P2Lap'))
    m.add('P2Boot','Insulated P2 tap',tee,BLACK,POTTING,FR_POT,'LD-92',
          note='Match mould in fixture, lap and peel inspection first.')
    boot=block(-87.5,100.50,63.30,-70.80,118.05,83.60)
    boot=bore(boot,block(-89.,99.,62.,-68.,103.,65.65),
              cyl(9.30,(-79.5,100.45,74.),9.05*Y),
              *gauge(a,'FH2101_term1','FH2101_term2','P1','EntryLap','INV48_P','ExitLap'))
    m.add('FuseBoot','Insulated FEC solder terminals',boot,BLACK,POTTING,FR_POT,'LD-93',
          note='Cast to protected body. Inspect fill, lamination and process heat.')
    return m

def sleeve(m):
    from feed import fixed
    # Permanent lengths on the stationary pair where the AC cable passes
    # overhead during packing. Keep the sleeves behind the outlet saddle.
    for i,name in enumerate(('DCP','DCN'),1):
        a=fixed(name)
        start,end=((1,5) if i==1 else (4,7))
        d=NOMINAL[10][1]
        u=Run(a.reaches[start].start,a.reaches[start].tangent)
        u.reaches=a.reaches[start:end]
        u.pos=u.reaches[-1].end
        outer=block(-125.,100.,50.,-96.5,132.,83.)
        part=bore(u.solid(d+.60),u.solid(d)).common(outer)
        m.add('Slip'+str(i),'Abrasion sleeve · '+name,part,WHITE,'FEP 0.30','preform','LD-94-'+str(i),
              note='Preform on mandrel. Slip on loose wire. No heating of installed assembly.')
    return m

def retention(a):
    return sleeve(glands(Model('Restraints',PAD),a))

if __name__=='__main__':
    from control import fixed_control,variable
    from dock import populated
    a=populated().merge(fixed_control()).merge(variable(0.))
    w=retention(a)
    print(w.check(),deep(w),list(w.collisions(a)))
