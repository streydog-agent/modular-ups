"""Two unpowered service tools, in their own frames. One of each per kit.

The common 2 mm AF short hex key is in the Case register. The release tool
is entirely dielectric. The separate double-ended driver is for slotted
closures only. No voltage, touch or safe-maintenance rating is asserted.
"""
from solid import *
from datums import HERE
from ledgers import checkfile
import boot
import sys

PILOT=V(5.10,159.50,83.0)
LOW=70.30
EDGE=147.5+6.7-boot.release_travel(10.)
END=72.80
RAMP=.40
TIP=EDGE+RAMP*(END-LOW)
BACK=155.55
BLADE=8.30
WIDTH=1.45
ANGLE=10.
SHAFT='17-4 PH H1150'
PEEK='unfilled PEEK'
FINE=2.75
GAUGE=.43


def wedge():
    """Deployed position against latch of A on S01. Same tool at J9107."""
    shape=prism([(BLADE,y,z) for y,z in [(TIP,LOW),(BACK,LOW),(BACK,87.4),
                  (EDGE,87.4),(EDGE,END)]],WIDTH*X)
    root=union(cyl(3.45,PILOT-4.35*Z,4.65*Z),cyl(6.20,PILOT,4.0*Z),
               block(5.0,155.85,83.30,9.75,161.10,87.4),
               block(BLADE,EDGE,86.58,9.75,157.30,87.4))
    handle=roundrect(.80,153.3,86.56,9.00,9.40,16.54,1.30)
    shank=cyl(2.50,V(5.30,158.,103.),7.20*Z)
    body=union(shape,root,handle,shank)
    assert len(body.Solids)==1
    return body


def distance(angle):
    """Drop with the cam. First contact on the upper paddle edge."""
    return (73.430-END)+(boot.release_travel(ANGLE)-boot.release_travel(angle))/RAMP


def driver():
    """Tool axis Z, narrow blade beyond Z0 and wide blade ending at Z58."""
    m=Model('Blade','Service driver')
    handle=roundrect(-4.65,-4.65,14.,9.30,9.30,30.,1.35)
    for end,dia,width,t,ref in ((0.,3.20,FINE,GAUGE,'Fine'),(58.,6.55,6.20,1.30,'Wide')):
        sign=1. if end==0. else -1.
        base=V(0.,0.,end)
        blade=block(-width/2,-t/2,end,width/2,t/2,end+3.5*sign)
        if end==0.:
            # Shoulder sits deeper than the longest used slot. Grind the
            # 1.50 tip down to .43 for the .51 blind-cap slots.
            blade=union(blade,block(-1.50,-.275,1.50,1.50,.275,3.50))
        stem=union(blade,
                   cyl(dia,base+sign*3.45*Z,sign*10.55*Z),
                   regular(3.00,base+sign*14.*Z,sign*8.0*Z))
        handle=bore(handle,regular(3.04,base+sign*13.9*Z,sign*8.2*Z))
        m.add(ref,'Slotted • '+ref,stem,STEEL,SHAFT,CUT,'ST-Blade-'+ref)
    m.add('Handle','Driver • noncircular grip',handle,SKIRT,PEEK,CUT,'ST-Handle')
    return m


def stock():
    m=Model('Tools','Service tools')
    m.add('Wedge','Seam latch and boot release',shift(wedge(),-V(.80,153.30,LOW)),ACCENT,
          PEEK,CUT,'ST-Release')
    m.merge(driver(),v=V(18.65,4.65,0.))
    return m


def table(save=False):
    header=['Instance','Owner','Qty','Use','MaxX','MaxY','MaxZ','Unit','State']
    rows=[header,['Wedge','Station',1,'Bridge latch pull and insulated boot release',
                  9.2,9.6,40.1,'mm',HOLD],
          ['Driver','Station',1,'Slotted boot locks, fuse cover, carrier, service and pilot',
           9.5,9.5,58.2,'mm',HOLD],
          ['Common 2 AF','Case',1,'M3 seam bolts, shared with Load','','','','By Case',HOLD]]
    tool=stock()
    for shapes,r in ((tool.items['Wedge'].shape,rows[1]),(driver().shape,rows[2])):
        b=bounds(shapes)
        assert all(a-u<=v for u,a,v in zip(b,b[3:],r[4:7]))
    assert tool.check()==([],[])
    assert not tool.strict()
    checkfile('Tools.csv',rows,save)
    file=HERE/'Exchange'/'Tools.step'
    from shared import manifest
    if save:
        tool.export(file)
        (HERE/'Exchange'/'Tools.csv').write_text(manifest({tool.name:tool}))
    assert (HERE/'Exchange'/'Tools.csv').read_text()==manifest({tool.name:tool})
    tool.verify_step(file)


if __name__=='__main__':
    table('--write' in sys.argv)
