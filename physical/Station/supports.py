"""Positive anti-vibration retention at the two windings and flat capacitor.

Pin keys are metered into the existing nonplated holes. The C502 clip clears
the maximum package budget even when evaluated without the fitted cushions.
No electrical or thermal rating is claimed.
"""
from solid import *
from sheet import Channel,Metal


INDUCTORS={'L501':43.,'L502':82.}
PIN=1.22
BORE=2.24
POT=1.32
PEG_Z=7.74
ANCHOR_Z=(25.10,31.80)
WIDTH=11.50
SPRING=Metal('301 stainless quarter hard',.25,.80,.42,3.)
SEAT='PEEK-GF30'
RESIN='LOCTITE EA E-60HP'
FOAM='silicone foam'
POLY='polyimide laminate'
# KiCad component STEP uses the maximum case. Add the separate courtyard
# on every side only when checking the independent conservative allowance.
CLEAR=.425


def pegs():
    for ref,x in INDUCTORS.items():
        for i,(dx,dy) in enumerate(((-5.69,-7.95),(5.69,-7.95),(-5.69,7.95),(5.69,7.95)),1):
            yield ref+'Mount'+str(i),V(x+dx,80.50+dy,PEG_Z)


def pinholes():
    return [cyl(BORE,p-Z,3.50*Z) for k,p in pegs()]


def keys(m):
    for k,p in pegs():
        m.add(k,k[:4]+' • insulated post cast',ring(BORE,PIN,p,POT*Z),AMBER,
              RESIN,'meter','ST-Winding-key',
              note='Keep within NPTH. Unsoldered pin, no flash on copper or mask.')


def clip(m):
    """A formed open band. Discontinuous in the back block to prevent a loop."""
    c=Channel(90.05,stock=SPRING)
    c.span(22.60,22.60+WIDTH,94.85,105.15,31.55,31.55,(3.10,3.10))
    c.finish(m,'C502Band','C502 • insulated spring restraint',STEEL,(O,Y,Z,X))
    # The two ends engage matching blind hooks. The polymer block provides
    # a positive shoulder at the lower edge and a controlled potting gap.
    core=block(116.65,95.10,22.,121.35,104.90,34.50)
    edges=[e for e in core.Edges if abs(e.tangentAt(0).z)>.99 and e.CenterOfMass.x>121.]
    core=core.makeFillet(.80,edges)
    main=union(core,block(121.30,98.10,22.,122.50,101.90,34.50),
               block(121.80,95.10,22.,122.50,104.90,34.50),
               block(120.50,95.10,22.,122.50,104.90,22.60))
    for z in ANCHOR_Z:
        # Blind taps leave a closed bearing face for the compliant end pad.
        main=bore(main,cs(2.,2.54,V(122.51,100.,z),-4.51*X),
                  cyl(1.60,V(118.01,100.,z),-.51*X),
                  cone(1.60,.01,V(117.50,100.,z),-.48*X))
    m.add('C502Socket','C502 • return seat',main,SHELL,SEAT,CUT,'ST-Can-buckle',
          note='M2 × 0.4. Two isolated hooks. Load tongues from top before can.')
    for i,y in enumerate((96.05,102.25)):
        m.add('C502Stake'+str(i),'C502 • axial bead',block(121.60,y,22.65,121.80,y+1.70,34.10),
              AMBER,RESIN,'meter','ST-Can-bond')
    # Protective electrical lining stops at the pad block. Rounded outside
    # lies on the bare strap. The formed metal never meets the enclosure.
    liner=bore(roundrect(90.30,95.10,22.50,31.05,9.80,11.70,.80),
               roundrect(90.40,95.20,22.40,30.85,9.60,11.90,.70),
               block(116.65,94.,22.,123.,106.,35.))
    m.add('C502Barrier','C502 • full dielectric strip',liner,AMBER,POLY,'die cut',
          'ST-Can-film',note='100 µm total installed. Keep .10 edge overhang top and bottom.')


def pads(m,grow=0.):
    """Select to the loaded shell. All pressure seats, no hard contact."""
    def insert(k,x0,y0,x1,y1,stock):
        m.add('C502Pad'+str(k),'C502 • graded pressure pad',
              block(x0,y0,23.80,x1,y1,32.80),ACCENT,FOAM,'die cut',stock,
              note='Dry gauge at measured case dimensions. Test squeeze, movement and dielectric.')
    insert(0,90.40,98.75,91.25-grow,101.25,'ST-Can-end-L')
    insert(1,115.75+grow,98.75,116.65,101.25,'ST-Can-end-R')
    for i,x in enumerate((92.25,113.25)):
        insert(i+2,x,95.20,x+1.50,95.75-grow,'ST-Can-side')
        insert(i+4,x,104.25+grow,x+1.50,104.80,'ST-Can-side')


def thermal_pad(m,grow=0.):
    """Match the separate upper sensor band to the package and shoulder."""
    sleeve=bore(roundrect(90.325,94.935,52.,26.35,10.140,6.,.48),
                block(91.25-grow,95.75-grow,51.9,115.75+grow,104.25+grow,58.1),
                block(98.75,104.20,51.9,108.25,105.3,58.1))
    m.add('C502Sleeve','C502 • insulation and strap guide',sleeve,ACCENT,
          'dielectric silicone','mould','ST-C502-sleeve',
          note='Match to measured package. No vent coverage.')


def conservative(m):
    """Replay only the eight sized bearings on a maximum swept can.

    All other solids, including the fixture and band, retain their geometry.
    Prove these alternative shapes have material remaining at maximum size.
    """
    from thermal import monitor
    alt=Model('Compression')
    pads(alt,CLEAR)
    thermal_pad(alt,CLEAR)
    monitor(alt,'TS9414',13.30,9.94,[(13.30,.65),(7.,1.10),(1.05,4.425)],.55-CLEAR)
    keys=[k for k in alt.items if k.startswith('C502') or k=='TS9414Film']
    assert len(keys)==8
    result=Model(m.name)
    result.items=dict(m.items)
    for k in keys:
        if k not in result.items:
            continue
        sh=alt.items[k].shape
        original=result.items[k]
        assert sh.Volume>1. and abs(sh.cut(original.shape).Volume)<1.e-5,k
        result.items[k]=replace(original,shape=sh)
    return result


def mount(m,tray):
    keys(m)
    clip(m)
    pads(m)
    spreader=m.items['Spreader']
    for i,z in enumerate(ANCHOR_Z):
        p=V(125.,100.,z)
        tray.drill('C502 M2','wall',p,-X,3.,4.484,post=True)
        spreader.native.drill('C502 M2','wall',p-1.30*X,-X,2.40,post=True)
        tool=cyl(2.40,p,-3.*X)
        spreader.shape=bore(spreader.shape,tool)
        m.items['WallBond'].shape=bore(m.items['WallBond'].shape,tool)
        m.add('CanSide'+str(i),'C502 • side clamp M2',screw(2.,p-.04*X,-6.*X,
              flat=True,head=4.,hexsize=1.30),STEEL,SS,PURCHASE,'DIN 7991 M2 x 6')
    spreader.native.shape=spreader.shape
