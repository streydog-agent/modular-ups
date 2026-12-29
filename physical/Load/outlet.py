"""Dead storage gate and spare closure on the untouched GFCI end."""
from appliance import *
from plug_lock import *

FIXED='AC guard'
LIP=PLUG_FRAME[0].x+POST
PAD=ACF-.40
PIVOT=V(0,130.,GFCIZ)
PIN_X=-328.20
PULL=8.50
SPACING=2.20
STEM=3.00
SHELL_CAP=-330.60
ANCHORS=[V(LIP,192.1,z) for z in (27.,43.)]

def guard():
    m=Model('AC shield',FIXED)
    # Recess for the DIP and J402. Keep both upper and lower slot rows
    # open, and protect the redundant socket behind the fixed web.
    panel=lever_plate(LIP,120.7,14.2,PAD-LIP,75.9,35.2,2.5,X)
    panel=bore(panel,block(LIP-1.,162.,13.,PAD+1.,198.,21.0),
               cyl(39.85,(LIP-.1,FACE_Y,GFCIZ),8.*X))
    panel=bore(panel,slot(V(LIP-.1,RC_Y,28.),V(LIP-.1,RC_Y,42.),7.,8.*X))
    for tag,u in LOCKS:
        p=transform_point((u,TIE_Y,POST),PLUG_FRAME)
        panel=union(panel,cyl(7.2,p,(PAD-LIP)*X))
        panel=bore(panel,cyl(5.1,p-.1*X,5.55*X))
    insert(m,PLUG_FRAME,'Use')
    for name,u,col in BUTTONS:
        p=transform_point((u,KEY_Y,POST),PLUG_FRAME)
        panel=bore(panel,cyl(3.6,p-.1*X,7.*X))
        panel=bore(panel,lever_plate(ACF-1.60,BUTTON_Y-4.3,p.z-4.75,
                                     1.5,8.6,9.50,1.,X))
    for i,p in enumerate(ANCHORS,1):
        panel=bore(panel,cs(3.4,6.8,p-.01*X,7.*X))
        m.add('FaceBolt'+str(i),'Guard anchor M3',screw(3.,p+.08*X,12.*X,
              flat=True,head=6.,hexsize=2.),STEEL,SS,PURCHASE,'DIN 7991 M3 x 12')
    # Bottom-attached wire retainer. Both thread seats end below the
    # face bolts. Tap in one jig with the backstop, before final insertion.
    for y in (185.9,190.5):
        panel=bore(panel,cyl(2.,(-313.5,y,20.94),3.75*Z))
    m.add('ACShield','Unused port closure and press guide',panel,SKIRT,GF,CUT,'LD-47')
    # The slider cannot come off the front. The rear is closed by the
    # fixed insulating face after the retained stem has been inserted.
    tube=cyl(7.30,PIVOT+SHELL_CAP*X,(LIP-SHELL_CAP)*X)
    index=V(PIN_X,PIVOT.y,PIVOT.z)
    # Hold the dog by a pressed and staked insulating washer. Upper
    # boss clearance fails against the packed right angle cap.
    # Mill the retaining boss as a rectangular pad on the tube. It
    # stays within the seated nut land and presents a flat staking face.
    tube=union(tube,block(index.x-2.18,index.y-2.18,index.z-8.55,
                          index.x+2.18,index.y+2.18,index.z-2.40))
    tube=bore(tube,cyl(3.2,PIVOT+(SHELL_CAP-.1)*X,18.*X),
              cyl(5.15,PIVOT-326.4*X,12.*X),cyl(2.5,index,-9.60*Z),
              cyl(3.55,index-4.80*Z,-4.40*Z))
    m.add('SlideGuide','Shouldered pivot tube',tube,SKIRT,BUSH,CUT,'LD-48',
          note='Fixed to guard after inserting captive stem')
    pin=union(cyl(3.30,index-6.*Z,1.20*Z),cyl(2.5,index-4.80*Z,3.05*Z),
              cyl(1.5,index-1.75*Z,1.30*Z))
    pin=bore(pin,regular(1.50,index-6.01*Z,.96*Z))
    m.add('GatePin','Retained 1.5 dog point',pin,TIN,SS,TURN,'LD-49',
          role='index',note='M2.5 x .45. Retract four turns 1.80 toward negative Z to unlock.')
    m.add('GateEye','Staked collar',ring(3.55,2.05,index-7.93*Z,-.62*Z),SKIRT,BUSH,
          TURN,'LD-49R',note='Retainer shoulder. Install after the screw.')
    return m

def pivot():
    # Wipe the blank inward last. The left-hand outlet behind this
    # rotating blank has no parallel user endpoint in either pose.
    shape=cyl(STEM,PIVOT+(SHELL_CAP-2.1)*X,14.82*X)
    shape=union(shape,cyl(5.,PIVOT-317.90*X,1.45*X))
    for x in (PIN_X,PIN_X+PULL):
        shape=bore(shape,cyl(1.65,(x,PIVOT.y,PIVOT.z-2.),4.*Z))
    return shape

def blank():
    # Profile covers the complete projected side-earth and T slots.
    # The stepped corner clears the tilted outlet that travels in front.
    x=ACF-.23
    contour=[(89.0,19.2),(94.0,16.9),(116.8,16.9),(116.8,44.2),
             (99.2,44.2),(98.3,39.0),(96.5,36.8),(89.0,35.8)]
    panel=prism([(x,y,z) for y,z in contour],-1.10*X)
    root=union(block(-322.4,112.,28.4,x-.3,117.6,35.2),
               block(-322.9,112.,28.4,-320.6,124.3,35.2),
               block(SHELL_CAP-2.12,121.70,28.4,-321.3,124.3,35.2))
    bridge=lever_plate(SHELL_CAP-2.12,121.70,28.4,2.08,11.9,6.8,1.5,X)
    hub=cyl(6.8,PIVOT+(SHELL_CAP-2.14)*X,2.14*X)
    hub=bore(hub,cyl(3.,PIVOT+(SHELL_CAP-2.20)*X,2.4*X))
    shell=union(panel,root,bridge,hub)
    shell=bore(shell,cyl(3.,PIVOT+(SHELL_CAP-2.10)*X,2.3*X))
    return shell

@lru_cache(None)
def moving():
    g=Model('Gate',FIXED)
    g.add('GateStem','Two-position captive stem',pivot(),TIN,BUSH,CUT,'LD-50',role='gate')
    g.add('Gate','Transferred safety blank',blank(),ACCENT,GF,CUT,'LD-51',
          role='gate',note='Permanent join to stem after passing through tube')
    return g

def gate(draw=0.,swing=0.):
    assert 0.<=draw<=PULL and 0.<=swing<=180.
    assert abs(draw-PULL)<.0001 or swing==0.
    m=Model('Stroke').merge(moving(),v=-draw*X)
    for p in m.items.values():
        p.shape.rotate(PIVOT,X,-swing)
    return m

def face(packed=True):
    return guard().merge(gate() if packed else gate(PULL,180.))

def review_face(packed=True):
    m=Model('End').merge(face(packed)).merge(oem())
    if not packed:
        m.merge(keeper(False)).merge(elbow('J9301',INPUT,PLUG_FRAME))
    m.check()
    print('Deep',deep(m),flush=True)
    if packed:
        other=keeper().merge(stowed()).merge(parkwell())
        print('Park conflicts',list(m.collisions(other)))
    return m

if __name__=='__main__':
    review_face(True)
    review_face(False)
