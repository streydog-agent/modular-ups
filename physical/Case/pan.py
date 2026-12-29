"""Travel box and removable lead tray. Case origin at bottom front left."""
from datum import *


def corner(z,height):
    return roundrect(0,0,z,L,D,height,2.4)


def bowl():
    """Folded bottom sheet and sides. Welded corners close after forming."""
    m=Model('Base','Lower tray')
    shape=block(0.,0.,0.,L,D,H-METAL)
    shape=shape.makeFillet(2.40,[e for e in shape.Edges if e.BoundBox.ZMax<.1])
    cavity=block(METAL,METAL,METAL,L-METAL,D-METAL,H)
    cavity=cavity.makeFillet(1.20,[e for e in cavity.Edges if e.BoundBox.ZMax<1.3])
    shape=bore(shape,cavity)
    for x in (12.,L-12.):
        for j in (0,1):
            p=V(x,j*D,H-10.)
            e=Y*(1.-2.*j)
            shape=bore(shape,cs(3.7,6.9,p-.03*e,e*1.50))
    m.add('Pan','Lower well • 1.2 folded 5052',shape,INK,CASE,FORM,'CK-Pan')
    m.add('Foot','Base • abrasion liner',roundrect(2.5,2.5,METAL,L-5.,D-5.,.5,2.),
          SEAL,'V-0 PC','die cut','CK-Bed')
    m.add('Split','Lower tier • separator',block(2.70,208.10,1.70,L-2.70,209.10,SHELF),
          SEAL,'V-0 PC','laser','CK-Split')
    return m


def lid():
    m=Model('Roof','Lid')
    m.add('Skin','Flat • lift off lid',corner(H-METAL,METAL),SHELL,CASE,LASER,'CK-Roof')
    for i,x in enumerate((12.,L-12.)):
        for j in (0,1):
            p=V(x,j*D,H-10.)
            e=Y*(1-2*j)
            pad=block(x-7.,j*D+e.y*1.3,H-18.,x+7.,j*D+e.y*13.0,H-METAL)
            pad=bore(pad,cyl(3.,p,10.5*e),cs(3.25,6.9,p-.03*e,2.55*e))
            ref=str(i)+str(j)
            m.add('Pad'+ref,'Lid • corner receiver',pad,AL,'6061-T6',CUT,'CK-Seat')
            m.add('Lock'+ref,'Lid • flush lock',screw(3.,p+.04*e,10.*e,
                  flat=True,head=6.,hexsize=2.),STEEL,SS,PURCHASE,'DIN 7991 M3 x 10')
    return m


def shelf():
    m=Model('Shelf','Removable shelf')
    m.add('Sheet','Leads • separator',roundrect(2.50,2.5,SHELF,L-5.,D-5.,1.,3.0),
          AL,CASE,LASER,'CK-Shelf')
    m.add('Pad','Leads • tray liner',roundrect(2.5,2.5,SHELF+1.,L-5.,D-5.,.25,3.),
          'A5B8BC','V-0 PC','laser','CK-Liner')
    for i in (1,2):
        y=3.5+SLOT*i
        m.add('Bay'+str(i),'Leads • divider',block(4.,y-.5,TRAY,L-4.,y+.5,TRAY+23.),
              SEAL,'V-0 PC','laser','CK-Bay')
    return m
