"""Optional BOOST_IN storage room for #50. No electrical substitution."""
from dataclasses import replace
from math import acosh,pi
from assemble import Part,V
from jointparts import (block, join, NAVY, TEAL, ARCTIC, STEEL, RED, GOLD,
                        ROSE, BLUE, GRAPHITE, BRASS, VIOLET)
from loom import X,Y,Z
from station_rails import folded

GROUP='Optional space'
UPSTREAM='Upstream launch'
INPUT_X=(61.5,73.5)
BAR_X=67.7
Z0=31.60


def reserve(a):
    # Ø10 + .5 and 20 + 2, plus .30 jacket radial, installed horizontally
    # in two independent 6 mm clamps. Leave the valve end unobstructed.
    for i,x in enumerate(INPUT_X,1):
        key='Boost'+str(i)
        p=V(x,67.5,Z0)
        def can(r,y,h):
            return Part.makeCylinder(r,h,V(x,y,Z0),Y)
        a.add(key,GROUP,'EEU-FS1H331 • maximum body gauge',can(5.25,67.5,22),
              NAVY,'OPTION only')
        a.add(key+'Wrap',GROUP,'Independent insulation',
              can(5.55,67.5,22).cut(can(5.25,67,23)),TEAL)
        a.add(key+'Valve',GROUP,'Pressure relief space • keep empty',
              can(5.55,89.5,4.5),ARCTIC)
        outer=block(x-5.95,73.5,25.7,x+5.95,79.5,37.5)
        a.add(key+'Band',GROUP,'Split insulated clamp',
              outer.cut(can(5.55,73,7)),STEEL)
        for sign in (1,-1):
            ref=key+('P' if sign==1 else 'N')
            y=63.15 if sign==1 else 64.15
            z=Z0+sign*2.5
            q=Part.makeCylinder(.425,67.5-y-.30,V(x,y+.30,z),Y)
            a.add(ref,GROUP,ref+' • axially cropped lead',q,GOLD)
    for i,x in enumerate((61.5,73.5)):
        tab=block(55.55 if not i else 67.55,73.5,37.50,80,75.75,38.6)
        if i:tab=block(67.55,77.25,37.50,80,79.5,38.6)
        a.add('BoostFoot'+str(i+1),GROUP,'Clip to B wall',tab,TEAL)
    # Coaxial neutral radii about a single X axis. Reinforce both J560
    # and J561. These are proposed top-side seats over a new via field.
    for sign in (1,-1):
        k='BoostIn' if sign==1 else 'BoostRet'
        name='BOOST_IN' if sign==1 else 'PGND'
        y=63.15 if sign==1 else 64.15
        z=Z0+sign*2.5
        height=17.5 if sign==1 else 16.5
        rad=3.0 if sign==1 else 4
        first=51.75 if sign==1 else 56.25
        folded(a,k,UPSTREAM,name,'J560.1' if sign==1 else 'J561.1',
               'Paired '+name,[(BAR_X,first,height),(BAR_X,y,height),(BAR_X,y,z-1.3)],
               rad,X,w=3.2,t=.60,color=RED if sign==1 else TEAL)
        a.add(k+'Head',UPSTREAM,name+' • welded transverse bar',
              block(60,y-.30,z-1.3,75,y+.30,z+1.3),BRASS)
        a.add(k+'Seat',UPSTREAM,name+' • launch over reinforced landing',
              block(BAR_X-1.6,first,15.6,BAR_X+1.6,first+3,height-.30),BRASS)

        # Strip beneath the lap. Preserve the edge and the upper film.
        p=a.parts[k+'Skin']
        a.parts[k+'Skin']=replace(p,shape=p.shape.cut(a.parts[k+'Seat'].shape))

        root=60.4 if sign==1 else BAR_X+1.6
        end=BAR_X-1.6 if sign==1 else 73.6
        a.add(k+'Foot',UPSTREAM,name+' • tab fan-out on Control',
              block(root,first,15.6,end,first+3,16.05),BRASS)
    cartridge(a)


def cartridge(a):
    """Two independent stationary leadframes, no third PCB.

    A direct high-Z probe gets a resistor at each terminal, a stamped
    guarded tail and a second, disassembly-only inspection point. The
    two NCs attach independently at the can legs. Clamped mouldings
    contain the sharp lap details. They are not free air splices.
    """
    f='Optional direct taps'
    before=a.active.copy()
    for i,x in enumerate(INPUT_X):
        k='Boost'+str(i+1)
        y=70.3+9*i
        def add(label,desc,s,c=BRASS):
            a.add(k+label,f,k+' • '+desc,s,c)
        # DIP-4 SMD. Recommended pads 1.50 × 1.90 at 8.30 × 2.54.
        # Keep the active output pair at the −Z end of the package.
        nc=block(48.7,y-2.54,30.10,51.7,y+2.54,36.80)
        for sign in (-1,1):
            j=y+1.27*sign
            key='P' if sign==1 else 'N'
            for z in (29.30,37.60):
                toe=block(49.75,j-.45,z-.95,51.9,j+.45,z+1.10)
                nc=nc.fuse(toe)
            add('LED'+key,'Independent LED termination',
                join(block(51.9,j-.75,36.65,52.10,j+.75,38.55),
                     block(51.9,j-.35,38.55,52.10,j+.35,41.6)),GOLD)
            # Two independent output pads land on the reverse side of
            # the leadframe. The positive pad also takes the first 1206.
            add('NC'+key,'Output pad',
                block(51.9,j-.75,28.35,52.30 if sign==1 else 52.10,j+.75,30.25))
        add('NC','AQY410EHAX • normally closed',nc.removeSplitter(),NAVY)
        u=y+1.27
        for j,z in enumerate((28.25,33.25)):
            add('R'+str(j+1),'3.30 kΩ 1206 • series '+str(j+1),
                block(52.30,u-1.25,z,54.10,u+1.25,z+4.50),ROSE)
        add('Mid','Series midpoint',block(51.9,u-.75,31.55,52.30,u+.75,34.45))
        add('RPlus','Positive resistor land',
            block(54.10,u-.70,36.50,54.30,u+.70,37.70))
        for sign in (-1,1):
            positive=sign==1
            key='P' if positive else 'N'
            z=Z0+sign*2.5
            j=y+1.27*sign
            hz=z+.9*sign*i
            # Cross the first leg on a separate Z level. Both tines
            # remain welded upstream of the common transverse bars.
            px=(54.52+.52*i) if positive else (52.6+1.95*i)
            rim=block(x-.75,64.95,min(z,hz)-.16,x-.20,65.55,max(z,hz)+.16)
            t=a.parts[k+key].shape
            lug=rim.cut(t)
            edge=block(px-.14,65.10,hz-.14,x-.75,65.40,hz+.14)
            run=block(px-.14,65.40,hz-.14,px+.14,j+.15,hz+.14)
            level=37.10 if positive else 29.3
            leg=block(px-.14,j-.15,hz+.14,px+.14,j+.15,level+.14)
            flag=block(54.30 if positive else 52.10,j-.15,level-.14,
                       px-.14,j+.15,level+.14)
            add('Drain'+key,'Independent NC finger',join(lug,edge,run,leg,flag))
            # Local probe resistor. Its output leaves only after the
            # 47 kΩ, via a separate level and lateral departure.
            zh=Z0+sign*4.98
            add('Sense'+key,'47 kΩ 1206 • protected terminal',
                block(x+.20,64.90,zh-1.25,x+4.70,66.70,zh+1.25),NAVY)
            a0=zh-sign*1.25
            strap=block(x+.2,65.85,min(z-.12,a0),x+1.15,66.2,max(z+.12,a0))
            add('Pickup'+key,'Separate probe lug',strap.cut(t))
            tail=Z0+sign*6.94
            yc=65.35+i
            dz=zh+sign*1.25
            take=block(x+3.65,yc-.20,min(tail,dz),x+4.6,yc+.2,max(tail,dz))
            ribbon=block(48.3,yc-.2,tail-.12,x+4.6,yc+.2,tail+.12)
            add('Tail'+key,'Protected handoff',join(take,ribbon),GOLD)
            # No external conductor on the second witness. Probe only
            # before the complete cassette and the force bars are installed.
            pad=block(x-.9,66.35,z-.37,x-.23,67.00,z+.37)
            add('Dry'+key,'Assembly-only direct witness',pad.cut(t),GOLD)
    # Separate windows relieve the lead welds. Dry pads accessible only
    # with the moulded split cap opened in a dead fixture.
    cage=join(block(48.3,64.65,25.45,55.32,83.6,41.60),
              block(48.3,64.65,24.18,79.10,67.30,39.15),
              block(55.32,73.5,30,55.55,75.75,37.5))
    tools=[a.parts[q].shape for q in sorted(a.active-before)]
    for x in INPUT_X:
        for z in (Z0-2.5,Z0+2.5):
            tools.append(Part.makeCylinder(.5,3,V(x,64.6,z),Y))
    cage=cage.cut(tools).removeSplitter()
    assert len(cage.Solids)==1
    a.add('BoostCage',f,'Insulated split frame on first clamp',cage,TEAL)


def series(a):
    # OUT_AN is unsplit until the primary, sense and protection owners
    # agree on a specific insertion. Keep this envelope directly below
    # the Y run of M03, between J553.1 and R502.1.
    a.add('ExportL',GROUP,'#50 output choke • 12 × 12 × 6',
          block(65,105,79.5,77,117,85.5),NAVY,'No circuit change')
    a.add('ExportFoot',GROUP,'Insulated chassis mounting flange',
          join(block(65,105,78.65,80,117,79.5),
               block(77,105,79.5,80,117,85.5)),TEAL)
    for i,y in enumerate((106.0,114.0)):
        a.add('ExportSeat'+str(i+1),GROUP,'Split press termination reserve',
              block(71.2,y,85.5,74.8,y+2,87),GOLD)


def high(a):
    """Alternative to the empty series footprint. Before R580 only.

    Do not shift P1 or the branch, nor rely on R90203 for either can.
    Separate insulated windows are required at the blind via transitions.
    """
    f='Optional local damping'
    bars='Optional local tabs'
    xset=(62.,73.5)
    z0=79.45
    face=124.55
    for i,x in enumerate(xset,1):
        k='LocalC'+str(i)
        def cy(r,y,length):
            return Part.makeCylinder(r,length,V(x,y,z0),Y)
        a.add(k,f,'EEHAZS1J151B • maximum body',cy(5.25,107.85,16.7),NAVY,'OPTION only')
        a.add(k+'Wrap',f,'Insulating jacket',
              cy(5.55,107.85,16.7).cut(cy(5.25,107,18)),TEAL)
        a.add(k+'Valve',f,'Keep empty • pressure valve',cy(5.55,105.40,2.45),ARCTIC)
        for sign,y in ((1,127.10),(-1,128.10)):
            tag=k+('P' if sign==1 else 'N')
            z=z0+2.50*sign
            pn='HV_LOCAL' if sign==1 else 'PGND'
            core=Part.makeCylinder(.425,y-.3-face,V(x,face,z),Y)
            a.add(tag,bars,pn+' • trimmed lead',core,GOLD)
            # A separate takeoff at each can leg before the joining bar.
            # Terminate below the broadside plates, adjacent to the drain
            # and protected probe reserve. A second dry pad is assembly only.
            u=x-1.4 if sign==1 else x
            tail=join(block(u-.28,125.55,73.3,u+.28,126.11,z-.12),
                      block(u-.28,125.55,z-.12,x+.17,126.11,z+.18))
            a.add(tag+'Drain',bars,pn+' • local NC and witness departure',tail.cut(core),TEAL)
            dry=block(x+.25,124.92,z-.29,x+1.20,125.35,z+.29)
            a.add(tag+'Dry',bars,pn+' • independent dry witness',dry.cut(core),GOLD)
        # Leadframe location, not a third circuit board. All module
        # subcomponent reservations are inside the occupied carrier.
        b=block(x-5.35,112.8,67.05,x+5.35,126.60,73.30)
        for name,t,lo,d,c in (
            ('NC','AQY410EHAX Form B',(-5.1,119.4,67.5),(10.2,5.08,3.2),NAVY),
            ('8K2','8.2 kΩ CRCW2512',(-4.25,113.75,67.5),(8.5,4.5,1.8),ROSE),
            ('P47','47 kΩ 1206 positive sense',(-4.75,122.25,71.15),(4.5,2.5,1.8),GOLD),
            ('N47','47 kΩ 1206 negative sense',(.25,122.25,71.15),(4.5,2.5,1.8),GOLD),
            ('Ends','Independent LED and protected outputs',(-3.5,112.8,71),(7.,4.,1.8),TEAL)):
            at=V(x+lo[0],lo[1],lo[2])
            part=Part.makeBox(*d,at)
            a.add(k+name,f,t,part,c)
            b=b.cut(part)
        a.add(k+'Seat',f,'Split carrier • internal wiring RFQ',b,STEEL)
    # Capture both sleeves on distinct insulating saddles. The inner
    # bridge and the second body both fasten at the B side.
    bridge=block(56.3,113.1,73.30,80.,119.1,85.55)
    for x in xset:
        bridge=bridge.cut(Part.makeCylinder(5.55,7,V(x,113.,z0),Y))
    a.add('LocalBridge',f,'Separate sleeves in B seat',bridge,TEAL)
    # Full-height broadside plates face each other across 0.40 dielectric.
    # End lands on Power are dedicated blind vias, no credit for the
    # existing opposite-face solder mask or for metal contact to M03.
    pieces=[]
    for side,y,z,x1,x2,upper in (
        ('HV_LOCAL',127.1,81.95,68.10,70.80,(126.80,128.9)),
        ('PGND',128.1,76.95,61.95,64.20,(128.15,130.05))):
        t=join(block(60.8,y-.30,z-1.10,74.7,y+.30,z+1.10),
               block(61,y-.30,z+1.10,70.8,y+.30,86.5),
               block(x1,y-.30,86.5,x2,y+.30,87.05),
               block(x1,upper[0],87.05,x2,upper[1],88.90))
        a.add('Local'+side,bars,side+' • paired external Cu and via pad',t,BRASS)
        pieces.append(t)
    mould=block(60.3,126.60,75.4,74.90,128.60,86.3)
    for x in xset:
        for z in (76.95,81.95):
            mould=mould.cut(Part.makeCylinder(.5,2.5,V(x,126.4,z),Y))
    a.add('LocalLiner',bars,'Continuous joint insulation',mould.cut(pieces),TEAL)
