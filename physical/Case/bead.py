"""Electrically independent NTC on the outside of the cabled stock arm."""
from datum import *
from breakout import THERM_Z,RT_Y,LANE,LAP_START
from loom import trace

PTF='PTF564K9900BYEK'
NTC='NTCLE100E3103JB0'
RZ=THERM_Z+.63
NTC_Z=RZ+.62


def lap_joint(m,k,a,y,z,d):
    """Retain both round leads inside an insulated 3 mm solder lap."""
    mid=.5*(z+RZ)
    p=V(a,y,mid)
    v=3.*X
    m.add(k+'_seal','Lap • local insulation',ring(2.20,1.64,p,v),SEAL,
          'insulating sleeve','recover','CK-Lap')
    slug=cyl(1.64,p,v)
    relief=block(a-.1,y-.065,z,a+3.1,y+.065,RZ)
    metal=bore(slug,relief,cyl(d,(a-.1,y,z),3.2*X),cyl(.64,(a-.1,y,RZ),3.2*X))
    m.add(k+'_lap','Lap • retained round tails and solder',metal,TIN,
          'lap joint envelope','qualify','CK-Joint',
          note='Gauge only. Verify wetting, ionics and insulation after curing.')


def install(m,i,lap=0.):
    """Lay flat on the fixed insulating wall. No opening in the moulding."""
    sub=Model('Sense','Temperature • '+('red' if not i else 'black'))
    ntc='RT10'+str(i+1)
    bead=roundrect(92.,RT_Y-1.9,NTC_Z-1.5,6.,3.80,3.,.8)
    sub.add(ntc,'Post temperature • '+ntc,bead,'B86F4E','NTC ceramic',PURCHASE,NTC,
            origin='Vishay NTCLE100E3 29049 p2',note='Width 3.8, pitch 2.54, length 6.')
    # Full cast thickness at the part. Model lead pockets with explicit
    # relief so that the mould does not require a tangent Boolean seam.
    bed=roundrect(67.5,5.70,-12.35,31.50,6.90,4.65,.65)
    tools=[bead]
    for j,s in enumerate((-1.,1.)):
        y=RT_Y+1.27*s
        out=RT_Y+s*LANE
        k='R'+str(10106+10*i+j)
        a=LAP_START+lap
        lead1=cyl(.64,(a,out,RZ),(73.-a)*X)
        body=cyl(2.54,(73.,out,RZ),7.62*X)
        tail=Bend((80.62,out,RZ),X,.64,k+'_wire')
        tail.line(1.6)
        tail.shift(-s*Y,4.,LANE-1.27)
        tail.line(89.-tail.p.x)
        lead2,_=trace(tail)
        resistor=union(lead1,body,lead2)
        sub.add(k,k+' • 4.99 kΩ',resistor,BLUE,'metal film',PURCHASE,PTF,
                note='Ø2.54 × 7.62 maximum body exclusion. Leads Ø0.64.')
        rtlead=cyl(.60,(86.,y,NTC_Z),6.*X)
        sub.add(ntc+'_'+str(j+1),ntc+' • '+str(j+1),rtlead,TIN,'tinned leads',
                PURCHASE,'Included with '+NTC)
        lap_joint(sub,k+'Outer',a,out,THERM_Z,.62)
        lap_joint(sub,k+'Inner',86.,y,NTC_Z,.60)
        tools.extend([resistor,rtlead,
                      cyl(2.22,(63.,out,(THERM_Z+RZ)/2.),(a+3.01-63.)*X),
                      cyl(2.22,(85.99,y,(NTC_Z+RZ)/2.),3.02*X)])
    sub.add('Seat','NTC • fixed dielectric bond',bore(bed,*tools),ACCENT,
            'thermally conductive dielectric','encapsulate','CK-NTC',
            note='Exterior only. Verify adhesion to nylon, dielectric strength and response.')
    return m.merge(sub)


if __name__=='__main__':
    from clamp import clip,blind
    m=Model('Probe')
    install(m,0)
    assert not m.strict()
    assert m.check()==([],[])
    assert not list(m.collisions(clip(0).merge(blind())))
