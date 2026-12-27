"""Wet-side mounted electrical gauges in the common 86 mm station."""
from assemble import Part, V, bounds
from jointparts import (block, join, NAVY, TEAL, ARCTIC, STEEL, RED, GOLD,
                        ROSE, BLUE, GRAPHITE, BRASS, VIOLET)
from station_rails import folded, FRONT
from loom import X,Y,Z
from station_catalog import BODY

RELAYS='Cold carrier'
TH='Thermal fingers'
FAULT='Protected tees'
SENSE='Jaw input'


def gauge(a,k,description,host,lo,axes='xyz',color=NAVY):
    d=BODY[k]
    hi=[x+d['xyz'.index(direction)] for x,direction in zip(lo,axes,strict=True)]
    a.add(k,host,k+' • '+description,block(*lo,*hi),color,'Envelope including leads')


def entry(a):
    # Keep the complete 10 x 22 power-tab and lead span outside the plate.
    # Separate tabs face the exterior of the carrier. No shared bare drain.
    for k,z in [('Q401',22.35),('Q402',29.95)]:
        gauge(a,k,'CSD19536KCS with formed tails',FRONT,(11.9,44.8,z),'xzy')
        h=z-.40 if k=='Q401' else z+5.50
        a.add(k+'Pad',FRONT,k+'.2 • individual drain pad',
              block(12.3,45,h,22.5,62.2,h+.40),BRASS)
    a.add('QDivider',FRONT,'Common source fingers and gate separator',
          block(10.30,44.8,27.85,23.25,67.25,29.95),GRAPHITE)
    # Reset the shunt lead. The old cut ends inside the tee-drive reserve.
    a.replace('W01_M02','Extend from R8400 to Q401, clear tee and FEC boots')
    folded(a,'BatRaw',FRONT,'BAT_RAW','R8400.3','Q401.2',
           [(46.75,55.8,24.65),(46.75,60.9,24.65),(23.4,60.9,24.65)],
           3,Z,w=3.4,t=.90,color=RED)
    a.add('DrainJaw',FRONT,'Q401.2 • folded entry shoe',
          join(block(22.9,59,21.95,23.40,62.6,27.35),
               block(22.5,59,21.95,22.9,62.2,22.35)),BRASS)
    gauge(a,'R401','1 mΩ four-terminal',FRONT,(13.75,68.4,22.1),'yxz',ROSE)
    gauge(a,'K401','NO precharge and proof',FRONT,(13.75,68.4,28.85),'zxy')
    a.add('MainShelf',FRONT,'K401 / R401 • terminal separator',
          block(13.55,68,28.1,26.75,88.5,28.85),TEAL)
    # Over the tap cassette the available strip is narrow in X but clear
    # along Y. The insulation wraps 3.2 x .30 copper at the K402 approach.
    folded(a,'Prot',FRONT,'PROT','R401.3','K402.1',
           [(25.75,83.2,25),(27.20,83.2,25),(27.20,83.2,61.70)],[1.35],Y,color=RED)
    a.add('ProtGuide',FRONT,'K401.1 branch and riser seat',
          block(25.75,80.4,31,28.3,85.9,37).cut(a.loom.parts['ProtSkin']),TEAL)

    # R414 sits on the inner wall. The 20.7 +/- .3 body has an overmoulded
    # landing and 5 mm tail allowance inside the reserved body length.
    gauge(a,'R414','LTO 100 22 Ω pulse resistor',FRONT,(6.4,87.2,22.2),'zxy',ROSE)
    a.add('PulseTape',FRONT,'Dielectric pulse block seat',
          block(6,87.2,22.2,6.4,108.2,38.7),TEAL)


def service(a):
    # No extra logic board. Keep removable welded or crimped insulated
    # carrier assemblies separate from both PCB solder planes.
    gauge(a,'K90015','Fan safety and actual proof',RELAYS,(8.20,17,19.55),'zxy')
    a.add('FanSeat',RELAYS,'Fan cutoff • front carrier',
          block(6,15,19,8.20,38,30.1),TEAL)
    for k,x,y,z in [('K301',11.6,122.2,20.5),('K302',11.6,122.2,33.5),
                    ('K90013',32.5,122.6,20),('K90014',32.5,122.6,34)]:
        gauge(a,k,'TX2 + tails' if '90' in k else 'Off-state reed NO',RELAYS,(x,y,z))
    a.add('ReedCradle',RELAYS,'K301 / K302 • moulded cradle',
          join(block(10.8,132.2,20,32.1,133,46),
               block(10.8,121.85,32.5,32.1,132.2,33.5),
               block(10.8,133,24,11.5,137.4,39)),TEAL)
    a.add('HealthCradle',RELAYS,'K90013 / K90014 • moulded cradle',
          join(block(32.1,131.6,20,49.8,133,47.5),
               block(32.1,122.4,33,49.8,131.6,34)),TEAL)
    for k,x in [('K90009',11.65),('K90010',32.5)]:
        gauge(a,k,'Five-pole low EMF contacts and terminals',SENSE,(x,122.25,48.25))
    a.add('JawCarrier',SENSE,'K90009 / K90010 • insulated carrier',
          join(block(11.5,132.25,48.25,52.65,133,60.5),
               block(11.5,122.25,47.5,52.65,133,48.25)),TEAL)
    # S90015 is an independent reach witness, not the START pilot.
    # Behind the second B clevis the contact points toward the draw shoe.
    a.add('S90015',RELAYS,'Rear dock proof with solder tags',
          block(69.55,151,53,76.55,164,67),NAVY,'D2F size plus boots • RFQ')
    a.add('S90015Pin',RELAYS,'Dock follower at full seat',
          Part.makeCylinder(1.2,3.225,V(71.3,164,60),Y),GOLD)
    a.add('S90015Lock',RELAYS,'Split pocket and sealed tail',
          block(69,158.5,52.55,77,167,67.45).cut(a.parts['S90015'].shape).cut(
              Part.makeCylinder(1.45,3.5,V(71.3,164,60),Y)),TEAL)
    cut=block(69,158.45,52.55,77,167.05,67.45)
    k='MECH_Frame001'
    a.replace(k,'Pocket for the final dock proof',a.parts[k].shape.cut(cut))


def dump(a):
    # Two D2PAK equivalents on opposite faces of a common thermal U.
    # Both tabs require their own dielectric stack. No parallel electrical
    # path to the collector, roof or sense carriage.
    for k,z in (('RD7801',83.70),('RD7802',91.30)):
        gauge(a,k,'PWR263S-35 • 3 Ω terminal reservation',TH,(8.4,65.1,z),color=ROSE)
    for i,z in enumerate((88.95,90.90)):
        a.add('DumpPad'+str(i),TH,'Isolated drain stamping and AlN budget',
              block(8.4,65.1,z,24.4,77.1,z+.4),TEAL)
    a.add('DumpU',TH,'Stepped thermal carrier to S05',
          join(block(8,64.9,89.35,27.95,77.3,90.90),
               block(25.15,64.9,90.90,27.95,77.3,96.80)),BRASS)
    a.add('DumpBond',TH,'Stepped carrier • covered bond line',
          block(25.15,64.9,96.8,27.95,77.3,97),TEAL)


def auxiliaries(a):
    # One dedicated finger from the corresponding splice, separate output
    # and insulated surface for each body. Do not parallel A/B proof power.
    taps=[('F90009',3,38.0,89,0),('F1401',3,52.65,89,0),
          ('F90010',4,31.0,101,0),('F90011',4,37.45,101,0),
          ('F9601',4,52.65,101,0),('F9602',5,52.65,89,0),
          ('F9603',6,52.65,101,0)]
    a.drops=[]
    for k,way,x,y,above in taps:
        cz=45.5 if way<5 else 56.5
        p='JA_P'+str(way)+'Splice'
        z=cz+2.95 if above else cz-6.45
        gauge(a,k,'Protected auxiliary way P'+str(way),FAULT,(x-2.25,y-4.25,z),'yxz',RED)
        a.add(k+'Fingers',FAULT,'P'+str(way)+' • welded split fingers',
              block(x-2.25,y-4.25,z-.70 if above else z+3.5,
                    x+2.25,y+4.25,z if above else z+4.2),TEAL)
        a.drops.append((p,k+'Fingers',k))
        if k=='F1401':
            continue
        tag='X960'+str(('F90009','F90010','F90011','F9601','F9602','F9603').index(k)+1)
        # Overmoulded three-terminal limit and reverse block. Each device
        # owns a separate frame. No tee shares the preceding protection.
        if way<5:
            y0=85 if way==3 else y-3.5
            gauge(a,tag,'Three-terminal limit / block',FAULT,(x-3,y0,36.55),'yxz')
            leg=block(x-2.25,y0,38.55,x+2.25,y0+7,39.05)
        else:
            gauge(a,tag,'Three-terminal limit / block',FAULT,(56.2,y-3.5,48),'zxy')
            leg=block(54.9,y-3.5,50.05,56.2,y+3.5,53.55)
        a.add(tag+'Tab',FAULT,tag+' • covered fuse joint',leg,TEAL)
        a.drops.append((k,tag+'Tab',tag))


def primary(a):
    entry(a)
    service(a)
    dump(a)
    auxiliaries(a)
    gauge(a,'U90142','Port guardian on rear witness',RELAYS,(70,151,68),'zyx')
    a.add('PortBoss',RELAYS,'Guardian mounting ear',
          block(69.55,151,67,76.55,158.4,68),TEAL)
    for ref,at,name in [('RT1401',(35,145,57.71),'L501 arch'),
                        ('RT1402',(16,145,57.71),'L502 arch'),
                        ('RT1403',(58.25,129.55,58.5),'C502 upper band'),
                        ('RT1404',(12.35,45,35.85),'Q402 insulated tab'),
                        ('RT1405',(36.5,98.5,59.5),'K501 contact end')]:
        gauge(a,ref,name,TH,at,color=BLUE)


# X9652 substitutes TPSI3050-Q1 in the former TPSI3052-Q1 stamped carrier.
# y=58.40…62.40 across its two lead rows is a bare dielectric barrier.
TEE_DRIVE={
 'X9652':(47.65,53.75,1),'X9652.Cb':(52.3,67.25,0),
 'X9652.Cdiv.1':(51.35,48.85,1),'X9652.Cdiv.2':(42.1,54.25,1),
 'X9652.Cin.1':(48.1,67.25,0),'X9652.Cin.2':(48.1,69.5,0),
 'X9652.Rmode':(48.1,71.85,0),'X9652.Rdown':(44.8,68.2,0),
 'X9652.Dgs':(38.1,54.25,1),'X9652.Rgate.1':(39,60.1,0),
 'X9652.Rgate.2':(42,60.1,0),'X9652.Rgs.1':(39,62.1,0),'X9652.Rgs.2':(42,62.1,0)}


def driver(a,sites):
    for ref,(x,y,rot) in TEE_DRIVE.items():
        u,v,h=sites[ref].whd
        if rot:u,v=v,u
        a.add(ref,'Tee drive',ref+' • overmoulded leadframe',
              block(x,y,20.65,x+u,y+v,20.65+h),NAVY if ref=='X9652' else ROSE,
              sites[ref].maker)
    a.add('TeeDriveStem','Tee drive','Isolated gate and floating source fingers',
          block(43.15,52.3,20.65,44.65,53.6,33),TEAL)
