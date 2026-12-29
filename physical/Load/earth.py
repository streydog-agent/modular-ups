"""One stationary, unswitched frame bond on the appliance bed. Units mm."""
from appliance import *
from leads import *
import solistrand as te

FEED_Y=61.00
FEED_Z=4.00
FEED_OD=3.023
CORE=2.36
SLEEVE=9.
INLET=FG-(4.-CORE*.5)*Z
STRIP=SLEEVE+.25
STUD=V(-176.,65.8,14.)
TIP=STUD+(te.END+te.RELIEF)*X-te.AXIS*Y
R_ENT=V(INLET.x+1.50,FEED_Y,FEED_Z)
R_ENTRY=hypot(FG.y-FEED_Y,INLET.z-FEED_Z)*.5
JOINT='Protective frame bond'
FIELDS='Piece Net From To Series Colour AWG Strand ODmax_mm Core_mm StartStrip_mm EndStrip_mm Centreline_mm TrialBlank_mm InsideR_mm Nominal_mohm Terminal Tool State'

def start():
    # Trial wire rests on the floor of the Ø8 horizontal bore. Its upper
    # tangent is the face of the vertical screw. Measure actual compression.
    base=INLET-SLEEVE*X
    return Run(base,X).leg(SLEEVE+1.5).turn(-X,R_ENTRY,R_ENT-INLET-1.5*X)

def route():
    a=start()
    a.to(V(-115.,FEED_Y,FEED_Z))
    v=TIP-a.pos
    transition(a,v-v.x*X,24.,45.)
    a.to(TIP-te.STRIP*X)
    assert a.minimum-FEED_OD*.5>5.*FEED_OD
    return a

def hardware(m):
    # Machine seat normal to Y after permanently welding the foot at
    # the front edge. The upper step passes above the base flange.
    x=STUD.x
    shoe=union(block(x-9.,62.4,1.30,x+9.,67.,5.80),
               block(x-9.,65.8,4.,x+9.,67.,21.),
               block(x-9.,65.8,7.,x+9.,72.6,21.))
    shoe=bore(shoe,cyl(5.,STUD-.1*Y,7.*Y))
    m.add('BondEar','M5 frame earth lug mount',shoe,AL,CASE,CUT,'LD-135',
          note='Full penetration seam to bed. Face and tap through after welding. Mask contact land.')
    p=te.terminal(m,'PE90001','M5',STUD,X,-Y)
    assert (p-TIP).Length<1.e-6
    w=STUD-te.CODES['M5'][2]*Y
    m.add('BondWasher','Serrated washer',ring(10.,5.3,w,-.60*Y),
          TIN,'stainless steel',PURCHASE,'DIN 6798 A 5.3',
          note='Installed stack gauge. Verify actual compressed height and retention.')
    m.add('BondScrew','Sole frame fastener',screw(5.,w-.6*Y,8.*Y,h=2.75,
          head=9.5,hexsize=3.),STEEL,SS,PURCHASE,'ISO 7380-1 M5 x 8',
          note='A2-70 socket. Qualify locking and seat torque in finished tapped boss.')

def earth():
    m=Model('Frame',JOINT)
    hardware(m)
    a=route()
    wire(m,'FG','PE_HEAD',a,FEED_OD,'3B9A60','MPPE · 12 AWG Cu',
         'INV90001.FG to PE90001.1','Alpha 6718 GN/YL',role='bond')
    bare(m,'FG',a.start,X,STRIP,CORE,FEED_OD)
    bare(m,'FG',a.pos,X,te.STRIP,CORE,FEED_OD)
    return m

def register(write=False):
    m=earth()
    a=m.items['FG'].native
    row=('FG','PE_HEAD','INV90001.FG','PE90001.1','Alpha 6718','Green/Yellow',12,'65/30',
         mm(FEED_OD),mm(CORE),mm(STRIP),mm(te.STRIP),mm(a.length),ceil(a.length+12.),
         mm(a.minimum-.5*FEED_OD),mm(a.length*1750./304800.),'TE 130191','TE 49935',HOLD)
    print(*row,flush=True)
    schedule(HERE/'Bond.csv',FIELDS,[row],write)
    schedule(HERE/'BondPath.csv','Group Piece Reach StartXYZ EndXYZ CentreXYZ R_mm Arc_deg UnitTangent Length_mm',
             line_table(m),write)
    return m

if __name__=='__main__':
    m=register('--write' in sys.argv)
    assert m.check()==([],[])
    assert not deep(m)[1]
    from appliance_base import bed
    from protect import shields,door
    from dock_frame import body
    from dock import populated
    q=bed().merge(oem()).merge(shields()).merge(door()).merge(body()).merge(populated())
    bad=list(m.collisions(q))
    print(bad,flush=True)
    assert not bad,bad
