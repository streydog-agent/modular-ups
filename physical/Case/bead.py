"""Insulated post temperature channel. No PCB and no electrical tooth tap."""
from datum import *
from breakout import POT,THERM_Z,RT_Y,LANE
from loom import trace

PTF='PTF564K9900BYEK'
NTC='NTCLE100E3103JB0'
RZ=THERM_Z+.61


def wrap(m,tag,a,b,y,z,d1,d2):
    # Round overmould and welded/tinned lap represented by concentric stocks.
    # The two round tails already touch along their generators.
    p=V(a,y,z)
    v=(b-a)*X
    m.add(tag+'_seal','Lap • primary insulation',ring(d2,d1,p,v),SEAL,
          'insulating sleeve','recover','CK-Lap')
    return cyl(d1,p,v)


def joint(m,k,slug):
    # Single conductive geometric filler. Remove both conductor envelopes and
    # leave a tiny groove at the mutual tangency for robust Boolean checks.
    # Both tails remain separately identified by their own component.
    lo,hi=slug.BoundBox.XMin,slug.BoundBox.XMax
    y=slug.CenterOfMass.y
    diam=.62 if k.endswith('Outer') else .60
    # Relief links the bores. This avoids a zero-thickness bridge where
    # the two round generators meet. Both wetted flanks remain tangent.
    relief=block(lo-.1,y-.065,THERM_Z,hi+.1,y+.065,RZ)
    metal=bore(slug,relief,cyl(diam,(lo-.1,y,THERM_Z),(hi-lo+.2)*X),
               cyl(.60,(lo-.1,y,RZ),(hi-lo+.2)*X))
    m.add(k+'_lap','Splice • filler around two retained tails',metal,TIN,
          'lap joint envelope','qualify','CK-Joint',
          note='Envelope only. Validate wetted overlap, sleeve and cleaning.')


def install(m,i,lap=0.):
    # PTF lead reaches its cable at X59.5. NTC mounted longitudinally beside
    # the fixed contact with a 0.50 thermal and dielectric bed to the copper.
    origin='Vishay NTCLE100E3 29049 p2'
    ntc='RT10'+str(i+1)
    bead=roundrect(93.,RT_Y-1.9,THERM_Z-1.5,6.,3.80,3.,.8)
    m.add(ntc,'Post temperature • '+ntc,bead,'B86F4E','NTC ceramic',PURCHASE,
          NTC,origin=origin,note='Envelope width 3.8, pitch 2.54, 6 high along X.')
    bed=block(92.25,-8.30,-8.5,99.75,-3.50,-4.50)
    bed=bore(bed,bead)
    for j,s in enumerate((-1.,1.)):
        y=RT_Y+1.27*s
        bed=bore(bed,cyl(.6,(92.,y,THERM_Z),1.2*X))
        k='R'+str(10106+10*i+j)
        lead1=cyl(.60,(59.5+lap,s*LANE,RZ),(6.3-lap)*X)
        body=cyl(2.8,(65.80,s*LANE,RZ),8.*X)
        tail=Bend((73.80,s*LANE,RZ),X,.60,k+'_wire')
        tail.line(1.50)
        assert y<s*LANE
        tail.shift(-Y,4.,s*LANE-y)
        assert tail.p.x<83.50
        tail.line(86.5-tail.p.x)
        lead2,records=trace(tail)
        element=union(lead1,body,lead2)
        m.add(k,k+' • 4.99 kΩ in series',element,BLUE,'metal film',PURCHASE,
              PTF,note='Ø2.8 × 8 trial body. Leads Ø.60. Verify order drawing, trim and forming.')
        rtlead=cyl(.6,(83.50,y,THERM_Z),9.50*X)
        m.add(ntc+'_'+str(j+1),ntc+' • '+str(j+1),rtlead,TIN,'tinned leads',
              PURCHASE,'Included with '+NTC)
        for ref,a,py,dia in (('Outer',59.60+lap,s*LANE,2.28),('Inner',83.60,y,2.28)):
            pair=k+ref
            slug=wrap(m,pair,a,a+2.8,py,THERM_Z+.305,1.64,dia)
            joint(m,pair,slug)
    m.add('Seat','NTC • captured dielectric shoe',bed,ACCENT,
          'thermally conductive dielectric','encapsulate','CK-NTC',
          note='0.5 between bead and fixed shoe. Require adhesion, dielectric and lag tests.')


if __name__=='__main__':
    from breakout import mouth
    m=Model('Probe')
    install(m,0)
    assert not m.strict()
    assert m.check()==([],[])
    for state in ('Packed','Deployed'):
        tail,_,_=mouth(0,state)
        assert not list(m.collisions(tail)),state
