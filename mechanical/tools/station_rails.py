"""Carrier-level power paths in the occupied station, mm. Design hold.

T19 and its receiver are inherited. A separate T21 and an unswitched W9601
are required in series after that receiver. No parallel return or metal case
path is assumed. Stamped islands, full TOLL outline and transfer surfaces
remain reservations pending package and thermal design.
"""
from assemble import App, Part, V
from jointparts import (block, join, NAVY, TEAL, ARCTIC, STEEL, RED, GOLD,
                        ROSE, BLUE, GRAPHITE, BRASS, VIOLET)
from loom import X, Y, Z

RETURN='Single return'
CUT='Positive disconnect'
FRONT='Battery force'
T21=[(44,110,24.3),(44,110,20.25),(44,102,20.25),(44,102,28),
     (44,71,28),(44,71,33)]
BOND=[(44,71,34),(44,71,46)]


def folded(a,k,family,net,start,stop,xyz,rad,axis=X,w=3.2,t=.3,color=TEAL):
    """Neutral contour and sleeve share endpoints. Face sheets .15, edges .20."""
    a.loom.sweep(k,net,start,stop,xyz,rad,w,t,axis)
    a.loom.sweep(k+'Skin',net,start,stop,xyz,rad,w+.4,t+.3,axis)
    cu=a.loom.parts[k]
    jacket=a.loom.parts[k+'Skin'].cut(cu)
    assert len(jacket.Solids)==1
    a.add(k,family,k+' • '+start+' → '+stop,cu,BRASS,'C11000 strip')
    a.add(k+'Skin',family,net+' • formed insulation',jacket,color,'Dielectric trial')


def passive(a):
    # Cut the receiver from the remaining J104 allowance without moving
    # J104.1, T15/16 or the T19 throat. The lower joint is insert-moulded.
    folded(a,'T21',RETURN,'PGND','J104.2','J90006.6',T21,3)
    body='MECH_Interfaces007'
    q=a.parts[body].shape
    opening=block(41.75,97.9,19.35,46.25,111.05,28.85)
    a.replace(body,'Formed T21 insert',q.cut(opening))
    a.add('T21Guide',RETURN,'J104 • moulded exit',
          q.common(opening).cut(a.loom.parts['T21Skin']),GRAPHITE)
    a.replace('MECH_Trunk011','Replace return shoe with W9601')
    # J90006.6 is a captive one-piece terminal with welded faces, upstream
    # service access only through the de-energized split shell.
    a.add('Star',RETURN,'J90006.6 • single bond landing',
          block(41.75,70.5,33,46.25,71.5,34),GOLD)
    folded(a,'W9601',RETURN,'SYS_RET','J90006.6','J9601.P2',BOND,0,t=.60)
    shoe=block(39,67.5,33,47.8,74.5,46)
    a.add('BondBoot',RETURN,'P2 • double welded support',
          shoe.cut(a.parts['Star'].shape).cut(a.loom.parts['W9601Skin']),GRAPHITE)
    clip=block(40.4,70.2,25.75,47.3,76,33)
    a.add('T21Anchor',RETURN,'W9601 • insert strain relief',
          clip.cut(a.loom.parts['T21Skin']),STEEL)


def disconnect(a):
    # TOLL max 10.58 × 11.88 × 2.40 (PG-HSOF-8). Keep both packages and
    # their lead span, solder, exposed drains and a distinct encapsulant.
    # The leads face the bus at opposite Z ends. The two inward-facing
    # package bodies do not share a tab. Protect the stepped source links.
    stem=a.parts['MECH_Trunk005'].shape
    a.replace('MECH_Trunk005','P1 stamped tee shoe replaces RFQ cylinder')
    for tee in (True,False):
        name='Tee' if tee else 'Local'
        x,y,z=(43.25,55.55,37.75) if tee else (42.35,125.90,63.30)
        def land(x0,y0,z0,x1,y1,z1):
            return block(x+x0,y+y0,z+z0,x+x1,y+y1,z+z1)
        shape=land(-6.25,-7.20,0,6.25,7.20,8.25)
        for i,base in enumerate((.6,4.95)):
            k='Q'+str((90009 if tee else 90007)+i)
            p=land(-5.65,-6.70,base,5.65,6.70,base+2.70)
            a.add(k,CUT,k+' • '+name+' TOLL with lead span',p,NAVY,
                  'IPT015N10N5ATMA1')
            shape=shape.cut(p)
            # Heat and force transfer is on the drain side only. Separate
            # masked end sections remain for the gate and source fingers.
            h=0 if not i else 7.65
            pad=land(-5.4,-3.5,h,5.4,6.55,h+.60)
            if tee and i:
                pad=pad.fuse(land(-3.8,-6.5,h,3.8,-3.5,h+.60)).removeSplitter()
            a.add(k+'Pad',CUT,k+'.2 • insulated drain land',pad,BRASS,
                  'C11000 • independent drain islands')
            shape=shape.cut(pad)
        a.add(name+'Mould',CUT,name+' • source and gate leadframe reserve',
              shape,STEEL,'Dielectric RFQ')
        k='D90009' if tee else 'D90008'
        tvs=(49.95,49,38.55,57.15,59,41.75) if tee else (28,120.9,63.8,35.2,130.9,67)
        a.add(k,CUT,k+' • bidirectional TVS with lands',block(*tvs),ROSE,'SMC envelope')
        bridge=(49.5,49,38.55,49.95,59,41.75) if tee else (35.2,120.9,63.8,36.1,130.9,67)
        a.add(k+'Bridge',CUT,k+' • insulated crimp edge',block(*bridge),TEAL)
    # Retain the lower ferrule, insulating shroud and guarded T17 intake.
    p=stem.common(block(37,50,33,49,62,37.75))
    a.add('TeeFeed',CUT,'Q90009.2 • stepped feed, timing and capture RFQ',
          p,TEAL,'Insulated shoe')
    flag=join(block(47,119.2,63.3,50.7,123,63.9),
              block(48.6,119.2,63.9,50.7,123,65))
    # Let the flag enter the moulded pocket. Trimming it against the
    # outside of the encapsulation would leave a hidden 0.85 mm gap.
    face=flag.cut(a.parts['Q90007Pad'].shape)
    a.replace('LocalMould','Insert the Q90007 drain flag',
              a.parts['LocalMould'].shape.cut(face))
    a.add('LocalFeed',CUT,'Q90007.2 • M04 flag',face,BRASS)
    folded(a,'LocalSw',CUT,'LOCAL_SW','K501.1','Q90008.2',
           [(49.875,105,74.5),(49.875,113,74.5),(43,113,74.5),
            (43,125.9,74.5),(43,125.9,71.55)],[3,3,2.5],Z,color=RED)


def fit(a):
    passive(a)
    disconnect(a)
def tabs(a):
    f='Starter path'
    # Cylinder-backed welds at individual terminals
    for s,x,y,yl,zz in [('P',61.5,49.8,56.5,69),('N',66.5,57.7,61.5,69)]:
        i=1 if s=='P' else 2
        c=RED if i==1 else GRAPHITE
        folded(a,'Cold'+s,f,'TAP_OUT' if i==1 else 'PRESS_N','J9671.'+str(i),
               'J9671'+s,[(36.5,y,zz),(x,y,zz),(x,y,73.85),(x,yl,83.0),(x,yl,86.9)],
               [3,3,3],Y,2.7,.60,c)
        x=62. if i==1 else 69.9
        folded(a,'Pack'+s,FRONT,'PORT_'+s,'J101.'+str(i),'J101'+s,
               [(x,37.6,79.90),(x,42.,79.90),(x,42.,86.90)],3,X,3.65,.80,c)
        if i==1:x=62.45
        folded(a,'Iso'+s,FRONT,'PORT_S_'+s,'K8101.'+str(2*i-1),'K8101'+s,
               [(x,44.10,73.6),(x,44.10,76.0),(x,46.3,80.50),(x,46.3,86.90)],3,X,3.25,.80,c)
        y=32.6 if i==1 else 37.65
        # Two discrete insulated copper links reach the independent
        # backup contact pair over the top of the press terminals.
        p=block(45.0,y-1.6,73.95,57.5,y+1.6,74.75)
        for u in (45.,54.5):
            p=join(p,block(u,y-1.6,73.60,u+3.,y+1.6,73.95))
        a.add('Backup'+s,FRONT,'K8101.'+str(2*i)+' → K90008.'+str(2*i-1),p,BRASS)
        a.add('Cover'+s,FRONT,'PORT_G_'+s,
              block(44.8,y-1.8,73.60,57.7,y+1.8,74.95).cut(p),c)
    folded(a,'PostN',FRONT,'STN_RET_HIGH_CURRENT','K90008.4','J561.1',
           [(50.55,27.95,37.5),(72,27.95,37.5),(72,27.95,27.25),
            (72,22.5,21.5),(72,22.5,17.1)],[3,4,4],Y,3.2,.8,GRAPHITE)
    a.add('PostNSeat',FRONT,'K90008.4 • insulated block',
          block(47.3,26.15,36.80,50.55,29.75,38.60),GRAPHITE)
    a.add('PostNWeld',FRONT,'STN_RET_HIGH_CURRENT • PGND weld',
          block(70.2,20.7,15.6,73.8,24.3,17.1),GRAPHITE)
    # Axial cradles soldered before overmould.
    folded(a,'StartFuseA',f,'POST_P','F9671.1','F9671A',
           [(17.45,23.5,78.80),(23,23.5,78.80),(37.5,32,78.80),
            (58.2,32,78.80),(58.2,32,81.85),(58.2,29,85.6),(58.2,29,86.90)],
           [5,5,2.1,2.1,2.1],Y,2.6,.55,RED)
    folded(a,'StartFuseB',f,'TAP_F','F9671.2','F9671B',
           [(17.45,29.2,77.55),(23.,29.2,77.55),(37.5,32,77.55),
            (58.8,32,77.55),(58.8,51.,77.55),(58.8,51.,86.90)],
           [5,5,3,3],Y,2.6,.55,RED)

    # Short, externally insulated folded tags. Bottom fuse reaches the
    # radial splash shield before turning back along the separate cradle.
    a.add('StartAClip',f,'F9671.1 • folded top tag',block(14.45,22.0,77,17.45,25.0,79.225),RED)
    a.add('StartBClip',f,'F9671.2 • return tag',
          join(block(14.45,22,30.15,17.45,29.8,32.),block(14.45,28.5,32.,17.45,29.85,77),
               block(14.45,27.7,77,17.45,30.7,77.975)),RED)
    # Reserve the extended insulated copper shoe to each landing.
    a.add('StartALap',f,'F9671A • PB solder-on tab',
          block(57.75,27.45,86.90,59.25,30.55,88.55),GOLD)
    a.add('StartBLap',f,'F9671B • PB solder-on tab',
          block(57.20,50.45,86.90,59.25,51.55,88.55),GOLD)
    # Bias has its own separated lead. A 1.2 mm OD gauge includes a
    # 0.32 mm² Cu trial. Two solder-end clearances are explicit handoffs.
    a.loom.sweep('BiasA','PRE_P','F9673.1','F9673A',
                 [(15.95,34.95,77.),(15.95,34.95,78.45),(19.3,34.95,78.45),(24.,41.05,76.05),
                  (73.35,41.05,76.05),(73.35,29.,76.05),(73.35,29.,86.9)],
                 [1.2,2.5,4,4,4],1.2)
    a.loom.sweep('BiasB','BIAS_F','F9673.2','F9673B',
                 [(15.95,34.95,32.),(15.95,34.95,30.75),(21.20,34.95,30.75),
                  (21.20,32.5,30.75),(21.20,32.5,16.9)],[1.0,1.2,1.2],1.2)
    for n in ('BiasA','BiasB'):
        a.add(n,f,'F9673 • '+a.loom.links[n][0]+' lead',a.loom.parts[n],GOLD)

def main_open(a):
    """Continuous LV_IN only as far as the open JP401 station. No bridge."""
    f='Battery force'
    # The 3.2 × .80 rising tongue reaches K402.2. An isolated folded
    # saddle takes both R414 and the riser behind K401. JP401.1 stops
    # at the end of the short square section below the FEC socket.
    folded(a,'MainIn',f,'LV_IN','K402.2','LV rear shoe',
           [(27.35,95.1,61.7),(27.35,95.1,23.3)],0,Y,3.2,.80,RED)
    folded(a,'MainFlat',f,'LV_IN','LV rear shoe','LV front shoe',
           [(25.95,93.2,20.60),(25.95,18.8,20.60)],0,X,3.2,.80,RED)
    folded(a,'MainBar',f,'LV_IN','LV front shoe','JP401.1',
           [(27.85,16.30,19.15),(55.0,16.30,19.15)],0,Y,1.65,1.65,RED)
    for name,tag,p in (
        ('LVRear','LV rear shoe',(24.1,93.2,20.05,27.95,97,23.3)),
        ('LVFront','LV front shoe',(24.1,15.2,18.0,27.85,18.8,21.35)),
        ('LVStop','JP401.1 • insulated dead end',(55,15.20,18.,59,17.45,20.3)),
        ('BoostStop','JP401.2 • insulated dead end',(55,20.5,15.60,59,24.5,18.8))):
        a.add(name,f,tag,block(*p),TEAL,'Isolated terminal budget')
    # Preserve the empty gap under a closed cover. No conductive part,
    # paste, jumper or energized test access is implied by this keep-out.
    a.add('JP401','Open sites','JP401 • barrier between two sealed ends',
          block(55,17.45,16.6,59,20.5,20.3),GRAPHITE,'Insulation • DNP metal')
    # Connections to the 22 Ω element before either main contact closes.
    # The jumper remains physically absent downstream of this branch.
    a.add('PreSeat',f,'K401.2 to R414.1 • PRE_R',
          block(12.1,87.20,31.6,13.75,88.35,34.6),TEAL)
    folded(a,'PreOut',f,'LV_IN','R414.2','LV rear shoe',
           [(12.1,88.35,23.8),(12.95,88.35,23.8),(12.95,95.1,21.65),
            (24.1,95.1,21.65)],[.75,1.8],Z,1.8,.40,GOLD)
    a.add('ShuntIn',f,'Q402.2 to R401.1 • upright current finger',
          join(block(17,66.80,31,21,67.95,34.30),
               block(17,67.30,25,21,67.95,31),
               block(17,67.95,25,21,68.40,27)),TEAL)
