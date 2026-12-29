"""Passive restraints. Nominal compressed contacts in the common frame."""
from datum import *
from bearings import lands

METAL_EDGE=1.20
BED_TOP=1.70
FRONT=3.7+.7
BACK=3.7+203.3
CUSHION='FR dielectric VMQ'


def pad(w,d,z,t):
    return roundrect(-w/2.,-d/2.,z,w,d,t,min(.85,w/5.,d/5.))


def support(m,top):
    for item in lands():
        if item.upper!=top:
            continue
        for key,c in item.centres():
            z=c.z if top else BED_TOP
            t=SHELF-z if top else c.z-BED_TOP
            pressure=pad(item.width,item.depth,z,t)
            sku='CK-Cushion-%g-%g-%g'%(item.width,item.depth,t)
            if item.pin:
                pressure=bore(pressure,cyl(4.05,(0.,0.,z-.10),(t+.20)*Z))
                sku+='-Hole'
                pin=union(cyl(3.80,c-2.00*Z,(t+2.00)*Z),
                          cone(3.10,3.80,c-2.20*Z,.20*Z))
                m.add('Button'+key,'Locator • '+key,pin,AMBER,
                      'dielectric 95A polyurethane','mould','CK-Locator-%g'%t,
                      note='Co-mould to pad. Tool and substrate proof open.')
            a=shift(pressure,V(c.x,c.y,0.))
            m.add('Hold'+key,'Bearing • '+key,a,SKIRT if top else SEAL,
                  CUSHION,'die cut',sku,
                  note='Installed thickness. Match free stack at preload, Lands.csv.')


def edge_strips(m):
    # Concentrate lateral normal on the two metal end folds. A below-
    # connector shim locates each lower station seam on both faces.
    for j in range(3):
        x0=ROW.p.x+126.*j
        for i,x in enumerate((x0+4.15,x0+121.85)):
            for n,(a,b) in enumerate(((METAL_EDGE,FRONT),(BACK,208.10))):
                # Clear both recessed panel screws.
                q=block(x-2.,a,15.,x+2.,b,24.)
                ref=str(j)+str(i)+str(n)
                m.add('End'+ref,'Frame arrest • Y',q,SEAL,CUSHION,'die cut','CK-Stop-'+str(n))
    for n,y in enumerate((40.,177.)):
        for j in range(4):
            ref=str(n)+str(j)
            x=ROW.p.x+126.*j
            if j in (0,3):
                if j==0:
                    a,b=x-5.,x+1.
                else:
                    a,b=x-1.,x+5.
            else:
                a,b=x-.90,x+.90
            q=block(a,y-10.,BED_TOP,b,y+10.,14.25)
            code='CK-Mouth-Outer' if j in (0,3) else 'CK-Mouth-Key'
            m.add('Side'+ref,'Frame arrest • X',q,SKIRT,'dielectric 95A polyurethane','mould',code,
                  note='Flexible entrance with bonded foot. Keep seam ends below rail contacts.')
