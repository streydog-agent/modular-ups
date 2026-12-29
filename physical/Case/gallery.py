"""Underside lay-in paths and separation between the lower thermal harness and jaw."""
from datum import *

SCREWS=((16.5,-7.),(16.5,7.),(71.5,-6.95),(81.5,6.8),(105.5,-6.60))


def recess(m,a,pole):
    # Upper insert has a permanent moulded bare contact and the straight
    # termination. An underside channel accepts the pre-crimped force end.
    hole=union(block(12.,-4.55,-8.9,45.6,4.55,3.80),
               block(41.,-6.4,-2.20,82.,6.4,9.0),
               block(81.,-3.65,-2.2,87.5,3.65,-1.),
               block(81.,-8.20,-2.2,102.,-3.5,-1.))
    # Side stops at X12..22 and X52..92 leave posts clear for the cover.
    groove=union(block(12.,-4.65,-9.,87.5,4.65,-3.60),
                 block(21.,-9.05,-9.,54.,9.05,-3.60),
                 block(76.,-8.65,-9.,89.,-.50,-3.60),
                 block(84.,-8.65,-9.,101.,-3.5,-3.60))
    blank=union(block(12.,-9.4,-11.4,88.5,9.4,-8.75),
                block(88.0,-9.4,-11.4,108.5,-3.50,-8.75))
    plate=union(block(12.2,-9.2,-11.,88.3,9.2,-8.75),
                block(88.0,-9.2,-11.,108.3,-3.70,-8.75))
    a=bore(a,hole,groove,blank)
    shield=block(23.,-4.55,-3.60,45.60,4.55,-2.25)
    m.add('Interleaf','Force • insulating channel floor',shield,WHITE,GF,CUT,'CK-Baffle',
          note='Capture in two cheek bonds after laying force wire. Keep free wires dry.')
    for i,(x,y) in enumerate(SCREWS):
        p=V(x,y,-11.)
        length=14. if i<2 else 6.
        a=bore(a,cyl(2.,p+2.15*Z,(length-1.9)*Z))
        if i<2:
            a=bore(a,cyl(2.25,p+2.15*Z,6.65*Z))
        plate=bore(plate,cs(2.25,4.63,p-.02*Z,2.50*Z))
        m.add('HeelLock'+str(i),'Clamp • underside screw',screw(2.,p+.04*Z,length*Z,
              flat=True,head=4.,hexsize=1.25),STEEL,SS,PURCHASE,'DIN 7991 M2 x '+str(int(length)))
    m.add('Lower','Clamp • underside insulating cover',plate,SKIRT,GF,CUT,'CK-Plate',
          note='Factory joint. Renew seal if disturbed.')
    return a


def split(m,a,pole):
    # Main split opens the force channel for a complete crimped insert.
    # The closed gland has a stepped split on its axis instead.
    for j,x in enumerate((90.5,109.5)):
        p=V(x,27.35,-11.)
        a=bore(a,cs(2.25,4.63,p-.02*Z,8.82*Z),cyl(2.,p+8.80*Z,5.65*Z))
        m.add('SplitLock'+str(j),'Grip • seam through screw',screw(2.,p+.04*Z,14.*Z,
              flat=True,head=4.,hexsize=1.25),STEEL,SS,PURCHASE,'DIN 7991 M2 x 14')
    fixture=union(block(5.,-15.,-15.,117.,36.,-2.20),block(5.,-15.,-3.,12.,36.,0.))
    sole=a.common(fixture).removeSplitter()
    cap=a.cut(fixture).removeSplitter()
    assert len(sole.Solids)==len(cap.Solids)==1
    assert abs(sole.Volume+cap.Volume-a.Volume)<1e-5
    for name,part in [('Body',cap),('Base',sole)]:
        m.add(name,'Insulated grip • '+name+' '+pole,part,RED if pole=='P' else BLACK,GF,
              CUT,'C3-CLIP-'+pole+'-'+name,note='Cold assembly about pre-terminated inserts.')
