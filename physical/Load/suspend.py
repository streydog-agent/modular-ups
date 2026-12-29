"""DC isolation, cable capture and strain support."""
from feed import NOMINAL,Run,bare
from loadkit import *
from leads import unit

CAST='addition-cure FR VMQ 45A'
POTTING='FR urethane'
FR_POT='cast in fixture'
PAD='Pressure restraints'

def gauge(m,*names):
    return [m.items[k].shape for k in names]

def section(a,x):
    """Station on the upstream leg, winding to decreasing X."""
    for i,r in enumerate(a.reaches):
        if r.start.x>=x>r.end.x:
            lo,hi=0.,1.
            for _ in range(44):
                t=(lo+hi)*.5
                if r.at(t).x>x:lo=t
                else:hi=t
            d=r.tangent
            if r.rad:
                d=d*cos(r.angle*t)+unit(r.centre-r.start)*sin(r.angle*t)
            return (i,t,r.at(t),d)
    raise ValueError(x)

def fairlead(a,x,direction,relief=2.45):
    """Recess each mouth square to the run. No knife-edge lips."""
    _,_,p,w=section(a,x)
    z=direction*w
    u=unit(Y.cross(z))
    v=z.cross(u)
    half=orient(block(-10.,-10.,0.,10.,10.,9.),p,u,v,z)
    return half.common(block(p.x-6.,p.y-relief,p.z-relief,p.x+6.,p.y+relief,p.z+relief))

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
            for key in vias:
                run=a.items[key].native
                radius=3.65 if n==89 else 2.45
                d=bore(d,fairlead(run,w+.50,-1,radius),fairlead(run,x-.85,1,radius))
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
              fairlead(a.items['INV48_P'].native,-86.65,1),
              fairlead(a.items['P1'].native,-71.65,-1),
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
        d=NOMINAL[10][1]
        first,_,p,w=section(a,-97.25)
        last,_,q,t=section(a,-124.60)
        u=Run(p,w)
        for j in range(first,last+1):
            r=a.reaches[j]
            nxt=t if j==last else a.reaches[j+1].tangent
            if r.rad:u.turn(nxt,r.rad)
            else:u.to(q if j==last else r.end)
        assert (u.pos-q).Length<1.e-6
        part=bore(u.solid(d+.60),u.solid(d))
        m.add('Slip'+str(i),'Abrasion sleeve · '+name,part,WHITE,'FEP 0.30','preform','LD-94-'+str(i),
              note=mm(u.length)+' mm. Preform on mandrel. Slip on loose wire. No heating of installed assembly.')
    return m

def retention(a):
    return sleeve(glands(Model('Restraints',PAD),a))

if __name__=='__main__':
    from control import fixed_control,variable
    from dock import populated
    a=populated().merge(fixed_control()).merge(variable(0.))
    w=retention(a)
    print(w.check(),deep(w),list(w.collisions(a)))
