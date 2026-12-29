"""SCHURTER FEC 0031.1631 plus 0031.1613 and 6.35 x 31.75 cartridge.

Local Y0 is the panel front; +Y goes into the enclosure. X,Z are transverse.
FEC data sheet pp2–3, carrier drawing p2, Littelfuse 314 p3 in Sources.csv.
Internals and solder-tab clocking are clearance proposals, not connector CAD.
"""
from solid import *


def hole(panel_t=1.5):
    """Ø16 +0.15 / width 15 +0.15 keyed hole, mid-tolerance profile."""
    return bore(cyl(16.075,(0,-.20,0),(panel_t+.4)*Y),
                block(-10,-.3,-9,-7.0375,panel_t+.3,9))


def socket(ref='501',panel_t=1.5,draw=0.,angle=0.,fuse='0314010.MXP'):
    """Return one physically separate serviceable assembly including SW19 nut.

    The optional draw shifts carrier and cartridge toward -Y. Project terminal
    numbering follows the distributed station fuse traces and is reversed on
    1101. Deep tab is at -Z, adjacent solder tag at +Z.
    """
    assert 1.<=panel_t<=9. and draw>=0.
    ref=str(ref)
    m=Model('FH'+ref,'Fuse holders')
    def add(k,label,shape,colour,material,source='0031.1631',*,move=False):
        if move:
            shape=shape.copy()
            shape.rotate(O,Y,angle)
            shape.translate(-draw*Y)
        m.add('FH'+ref+'_'+k,label,shape,colour,material,PURCHASE,source,
              origin='SCHURTER FEC' if source!=fuse else 'Littelfuse 314',
              role='pull'+ref if move else '')
    def shaft(d,a,b):
        return cyl(d,(0,a,0),Y*(b-a))
    # Body. Single flat on threaded shank, M16 x 2 P1 at major diameter.
    shank=bore(shaft(15.9,0,14),block(-10,-.1,-10,-6.90,14.1,10))
    case=union(shaft(19.,-4.,0.),shank,shaft(14.6,14.,36.),shaft(9.3,36.,45.))
    case=bore(case,shaft(12.2,-4.1,31.3),shaft(7.5,31.2,39.9))
    # Tag eye centres at Y50, Z-4.5 and Y45.5, Z6.0 in the mounting frame.
    deep=block(-3.15,39.8,-4.9,3.15,52.5,-4.1)
    deep=bore(deep,cyl(2.,(0,50.,-5.),Z))
    cap=block(-3.15,34.,5.6,3.15,46.86,6.4)
    cap=bore(cap,cyl(2.,(0,45.5,5.45),1.2*Z))
    cap.rotate(V(0,45.5,6.),X,10.)
    case=bore(case,deep,cap)
    add('socket','FEC • solder holder',case,BLACK,'insulated body')
    nut=regular(19.,V(0,panel_t,0),2.00*Y)
    add('nut','SW19 nut',bore(nut,shaft(16.,panel_t-.1,panel_t+2.1)),
        AL,'plated alloy','Included with holder')
    for n,t in enumerate((deep,cap)):
        order=str(2-n if ref=='1101' else n+1)
        add('term'+order,'FH'+ref+'.'+order+' • '+('carrier' if n else 'deep')+' tag',
            t,TIN,'plated copper','Included with holder')
    add('seat','Deep spring seat',shaft(5.2,38.25,39.9),BRASS,'alloy','Included with holder')
    # Carrier installed face Y-4. Ø11.85 maximum outer, total 34.5.
    crown=union(shaft(11.85,-4.,.5),cone(11.85,9.95,(0,.5,0),1.55*Y),
                shaft(9.95,2.05,3.),shaft(11.30,3.,28.2))
    crown=bore(crown,block(-3.5,-4.2,-.9,3.5,-2.25,.9),shaft(7.2,4.,28.8))
    add('carrier','FC'+ref+' • removable slotted cap',crown,SKIRT,'insulating cap',
        '0031.1613',move=True)
    add('lip','Carrier ring',ring(11.85,7.2,V(0,28.2,0),2.3*Y),TIN,'plated alloy',
        'Included with carrier',move=True)
    add('spring','Carrier spring allowance',shaft(5.2,4.,6.5),BRASS,'alloy',
        'Included with carrier',move=True)
    # The tube and both ferrules remain individual solids for the stuck-link case.
    add('link','F'+ref+' • cartridge',shaft(6.1,12.5,32.25),WHITE,'ceramic',fuse,move=True)
    add('ferrules','F'+ref+' • ferrules',combine(shaft(6.35,6.5,12.5),
          shaft(6.35,32.25,38.25)),TIN,'plated alloy','Included with link',move=True)
    return m
