"""31-wire left channel. Swept exclusions are not populated wires or cut lengths."""
from math import pi
from datums import PHYSICAL, INTERCONNECT, read, HERE
from solid import *

# Jacket limits drive matched half-round compliant inserts. Rework the die
# after wire selection. The 18 AWG radius exceeds 6 times maximum OD.
JACKET={18:2.08,22:1.53,26:1.30}
GROOVE=4.30
RADIUS=12.50


def pairs():
    entries=read(PHYSICAL/'Power'/'Pairs.csv')
    runs=read(INTERCONNECT/'Wires.csv')
    assert len(entries)==31
    for p in entries:
        key=set(('Power.'+p['Power'],'Control.'+p['Control']))
        row,=[r for r in runs if set(r['Terminals'].split(' / '))==key]
        size=int(row['AWG'])
        assert float(p['Y_mm'])==2.5 and int(row['mm_each'])==80
        yield p['Index'],p['Power'],p['Control'],20+float(p['X_mm']),size,JACKET[size]


def routes():
    m=Model('Exclusions','Power / Control • formed side leads')
    table=[]
    for i,p,q,y,awg,od in pairs():
        x=GROOVE+RADIUS
        radius=od/2
        low,high=9.2+radius+.10,52.8+radius+.10
        components=[cyl(od,(GROOVE,y,low+RADIUS),(high-low-2*RADIUS)*Z)]
        for z,s in ((low,1),(high,-1)):
            p0=V(x,y,z)
            profile=Part.Face(Part.Wire(Part.makeCircle(radius,p0,X)))
            turn=profile.revolve(V(x,y,z+s*RADIUS),s*Y,90)
            components+=[cyl(od,p0,(20.5-x)*X),turn]
        ref='BR'+i
        s=union(*components)
        developed=(20.5-x)*2+high-low+(pi-2)*RADIUS
        assert len(s.Solids)==1 and abs(s.Volume-pi*radius**2*developed)<.0001
        m.add(ref,p+' to '+q,s,AMBER if awg==18 else BLUE,'air','reservation',
              'side-wire-OD',role='exclusion')
        table.append([i,p,q,awg,od,y,round(low,3),round(high,3),x,GROOVE,
                      RADIUS,round(developed,3),round(80-developed,3),'HOLD'])
    return m,table


def saddle(m,c):
    # End-mounted strap with positive stops. Nominal ID at installed jacket,
    # procure inserts with undersize bores selected by pull and insulation tests.
    rail=union(block(6.40,46.5,26.,9.6,147.5,38.),
               block(2.20,46.5,26.,6.40,53.1,38.),
               block(2.20,140.9,31.8,6.40,147.5,38.))
    for i,(y,z) in enumerate(((49.8,32.),(144.2,34.9))):
        c.drill('Comb M2','wall',(1.,y,z),X,2.2,4.58)
        rail=bore(rail,cs(2.,2.54,(2.19,y,z),6.2*X))
        m.add('CombBolt'+str(i),'Comb • M2 x 6',
              screw(2.,V(1.04,y,z),6.*X,flat=True,head=4.,hexsize=1.25),
              STEEL,SS,PURCHASE,'DIN 7991 M2 x 6')
    m.add('CombRail','Removable handoff • pressure bar',rail,AL,'6061-T6',CUT,'ST-Comb')
    cuts=[cyl(od,(GROOVE,y,25.8),12.4*Z) for i,p,q,y,awg,od in pairs()]
    for k,a,b in (('L',2.2,GROOVE),('R',GROOVE,6.4)):
        liner=bore(block(a,53.15,26.,b,140.85,38.),*cuts)
        m.add('Comb'+k,'Wire comb • half insert '+k,liner,ACCENT,
              'silicone V-0 50A','mould','ST-Comb-'+k,
              note='Zero inferred clamp force. Match insert to measured harness.')


def write():
    m,table=routes()
    with open(HERE/'Comb.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['Index','Power','Control','AWG','OD_limit','Y','Z0','Z1','X_tangent',
                    'X_vertical','Centreline_R','Sweep_length','Allowance_left','Status'])
        w.writerows(table)
    return m
