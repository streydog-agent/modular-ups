"""Moving tools, pressure paths, terminal seats and old-gauge regressions."""
from dataclasses import replace
from math import hypot,pi
from assemble import D,V,Part,bounds,positive,rows
from fitcheck import report
from loom import X,Y,Z
from jointparts import block,INDEX
import joint
import station_reserve
import station_port


def table(name,hdr,data,record):
    report(D/('Station'+name+'.csv'),hdr,data,record)


def contacts(a,scene,record):
    """These checks enforce handoffs. No current, weld or seal is assumed."""
    chains=[
      'J101_1 J101Feed1 PackP Land_J101P','J101_2 J101Feed2 PackN Land_J101N',
      'Land_K8101P IsoP K8101 BackupP K90008 PostLink MECH_Boards',
      'Land_K8101N IsoN K8101 BackupN K90008 PostNSeat PostN PostNWeld W01_M561',
      'MECH_Wiring003 BatRaw DrainJaw Q401Pad Q401 QDivider Q402 Q402Pad',
      'Q402 ShuntIn R401 Prot K402 MainIn LVRear MainFlat LVFront MainBar LVStop',
      'R401 MainShelf K401 PreSeat R414 PreOut LVRear',
      'K401 ProtGuide ProtSkin Prot','BoostStop W01_M560',
      'Land_J9671P ColdP JA_Lead1 JA_Start1','Land_J9671N ColdN JA_Lead2 JA_Start2',
      'Land_F9671A StartALap StartFuseA StartAClip F9671End1 F9671 F9671End0 '
      'StartBClip StartFuseB StartBLap Land_F9671B',
      'Land_F9673A BiasA F9673End1 F9673 F9673End0 BiasB Land_F9673B',
      'MECH_Wiring FS_W01 W01_J8401','MECH_Wiring002 FS_W02 W01_J8402',
      'MECH_Power092 MP_M03 MECH_Wiring005','MECH_Wiring007 MP_M04 LocalFeed Q90007Pad Q90007',
      'Q90008 Q90008Pad LocalSw MECH_Interfaces009',
      'MECH_Interfaces009 FS_Relay FS_T14 FS_FH501_DeepJoint',
      'FS_FH501_CapTabJoint FS_T15 FS_Fork FS_T16 FS_FH1101_CapTabJoint',
      'FS_FH1101_DeepJoint FS_T17 FS_Tee TeeFeed Q90009Pad Q90009',
      'Q90010 Q90010Pad MECH_Trunk004',
      'MECH_Power095 T19 T19_Jaw T21 Star W9601 MECH_Trunk010',
      'RD7801 DumpPad0 DumpU DumpPad1 RD7802','DumpU DumpBond MECH_Cooler',
      'S90015 S90015Pin JB_Shoe2','ArmButton ArmNose',
      'U90142 PortBoss S90015',
      'BoostInFoot BoostInSeat BoostIn BoostInHead','BoostRetFoot BoostRetSeat BoostRet BoostRetHead']
    for k in range(1,4):
        chains.append(f'Clamp{k} DP2_Power Hanger{k}')
    for k in range(1,3):
        for side,partner,net in [('P','BoostInHead','HV_LOCAL'),('N','BoostRetHead','PGND')]:
            tag='Boost'+str(k)
            chains.extend([f'{partner} {tag}{side} {tag}',f'{tag}Drain{side} {tag}{side} {tag}Dry{side}',
                f'{tag}{side} {tag}Pickup{side} {tag}Sense{side} {tag}Tail{side}'])
            tag='LocalC'+str(k)
            chains.extend([f'{tag} {tag}Wrap',f'{tag}Wrap LocalBridge',
                           f'{tag}Seat {tag}{side}Drain {tag}{side} Local{net} DP2_Power'])
    chains+=[' '.join(r) for r in a.drops]
    data=[]
    seen=set()
    for chain in chains:
        steps=chain.split()
        for first,last in zip(steps,steps[1:]):
            if (first,last) in seen:
                continue
            seen.add((first,last))
            q=scene.shapes[first]
            r=scene.shapes[last]
            gap=q.distToShape(r)[0]
            data.append([first,last,round(gap,6)])
    failures=[r for r in data if r[2]>1e-5]
    assert not failures,failures
    table('Seats','part neighbor gap_mm',data,record)


def probe(scene,obj,omit=()):
    bb=bounds(obj)
    hits={}
    n=0
    for name,b in sorted(scene.bb.items()):
        if name in omit or not positive(bb,b):
            continue
        n+=1
        v=scene.overlap(name,obj)
        if v>1e-5:
            hits[name]=v
    return n,hits


def access(a,scene,record):
    """Assembly order, radiused blade insertion and captive front key."""
    checks=[]
    def trial(name,stage,s,skip=(),defer=()):
        n,hits=probe(scene,s,skip)
        assert hits.keys()<=set(defer),(name,stage,hits)
        checks.append([name,stage,*bounds(s),n,' '.join(sorted(hits)),round(sum(hits.values()),5),0])
        return hits

    pair=Part.makeCompound([scene.shapes[k] for k in ('T19','T19_Jacket')])
    for dz in (5.45,5.2,4,3,2.3,2,1,.25,0):
        bumps=trial('T19 lift '+str(dz),'Before cooler, K501 and clips',pair.translated(Z*dz),
                    {'T19','T19_Jacket','T19_Upper','T19_Lower'},
                    {'MECH_Cooler','MECH_Interfaces008'})
        if dz==5.45:
            assert bumps
    for i,(x,y) in enumerate(a.mounts,1):
        driver=Part.makeCylinder(2.15,31,V(x,y,92.15))
        trial('M2 wing '+str(i),'Before fan deck and cold plate',driver,
              defer={k for k in a.parts if k.startswith(('MECH_Cooler','MP_Fin','MP_Root'))})
    # The whole production housing blocks test. In-service access is not
    # intended. Probe on a dead jig before loading Power.
    dry=Part.makeCylinder(.85,100,V(67.9,129.1,15.65))
    allowed={k for k in a.parts if k.startswith(('MECH_Cooler','MP_Fin','MP_Root'))}
    allowed|={'DP2_Power','DP2_Power_Lands','Site_R90194'}
    allowed|={'LocalHV_LOCAL','LocalPGND','LocalLiner'}
    assert 'DP2_Power' in trial('J9603 OD1.70','Before Power, damping and cold plate',dry,defer=allowed)
    # Check shroud insertion at every critical shoulder. A full block
    # immediately in front of the stops clears both retainers.
    boot=Part.makeCompound([p.shape for p in station_port.plug().values()])
    for y in (34,14,8.7,7.65,6.52,4.5,3.75,2,1.2,.5,.2,0):
        trial('Pack connector '+str(y),'Released locks, cold only',boot.translated(-Y*y))
    trial('Arm key OD3.1','Switch reach with dead pack detached',
          Part.makeCylinder(1.55,25.3,V(14.2,-24,60),Y))
    table('Tools','trial stage x0 y0 z0 x1 y1 z1 tests deferred_hits deferred_mm3 final_hits',checks,record)


def margin(a,scene,record):
    """Distance screens for manufacturing, not creepage approvals."""
    checks=[]
    def test(name,q,clearance,touch=()):
        (gap,k),seats,hits=scene.probe(q,limit=3)
        assert not hits and set(seats)==set(touch),(name,seats,hits)
        assert gap>clearance,(name,gap,k)
        checks.append([name,*bounds(q),k,gap,clearance,round(gap-clearance,6),' '.join(seats)])
    test('C502 axial valve',block(55.4,141.8,75.9,64.6,153.8,81.9),.30,['CR_Vent'])
    test('C502 rear corridor',block(55.4,141.8,76.95,64.6,211.8,81.9),.30)
    for x,z,key in [(60,15.95,'PB'),(63,15.95,'NB'),(66,15.35,'PA'),(69.3,15.35,'NA')]:
        test('Dry pin '+key,Part.makeCylinder(.35,80,V(x,162.45,z),Y),.15,['CR_Probe'+key])
    table('Vents','feature x0 y0 z0 x1 y1 z1 nearest gap_mm approach_mm margin_mm contact',checks,record)

    # Under both calibrated closure and a less controlled assembly. The
    # positional gates are deliberately separate from connector float.
    pairs=[
      ('R414','K401'),('R414','JA_Block'),('K401','JA_Block'),('K402','MECH_Interfaces008'),
      ('K402','JA_Block'),('K402','JA_S9671Body'),('K402','DumpPad0'),
      ('K90008','K8101'),('K90008','F9671Boot'),('K90008','F9673Boot'),
      ('K8101','MECH_Frame'),('K8101','J101Feed1'),('K8101','FS_FH1101_Socket'),
      ('J101Feed2','BiasA'),('J101_2','BiasA'),('MainBarSkin','FS_FH501_Socket'),
      ('MainBarSkin','MECH_Boards'),('MainBarSkin','MECH_Frame'),
      ('StartFuseBSkin','StartFuseASkin'),('StartFuseBSkin','IsoPSkin'),
      ('StartFuseBSkin','AX_FanWeb'),('StartFuseASkin','JawSense6'),
      ('StartFuseBSkin','JawSense6'),('StartFuseBSkin','JawSense1'),
      ('StartFuseASkin','AX_FanWeb'),('StartFuseASkin','J101Feed1'),
      ('K90015','StartBClip'),('K90015','F9671Boot'),('K90015','BiasB'),
      ('BoostCage','BondBoot'),('BoostCage','FS_Guide16'),('BoostCage','X9652'),
      ('Boost1Valve','F1401'),('Boost2Valve','JB_Block'),('LocalC2Valve','MECH_Interfaces009'),
      ('LocalC1Valve','MECH_Interfaces009'),('LocalC2Wrap','JB_Face2'),
      ('LocalBridge','MP_M03'),('LocalLiner','JB_Face2'),('LocalLiner','MP_M03'),
      ('LocalHV_LOCAL','LocalPGND'),('LocalPGND','Site_R90189'),('LocalHV_LOCAL','Site_R90194'),
      ('LocalC2Seat','JB_Clip'),('LocalC1Wrap','MP_J589_Jacket'),
      ('CR_Insulator','DP2_L501'),('CR_Insulator','DP2_L502'),('CR_Wrap','MP_M04'),
      ('CR_Band1','MP_J589_Jacket'),('DP2_L501','DP2_L502'),('DP2_D503','DP2_D504'),
      ('DP2_L501','DP2_D503'),('T19_Jacket','DP2_Power'),('T19_Jacket','Clamp3'),
      ('T19_Jacket','K402'),('T21Skin','FS_T16'),('T21Skin','BoostCage'),
      ('TeeMould','StartFuseBSkin'),('S90015Lock','CR_Band2'),
      ('TeeMould','BoostInSkin'),('J9603Well','CR_Band1')]
    clear=[]
    def row(k,v,d,trial,kind):
        allow=round(d-trial,6)
        clear.append([k,v,round(d,6),trial,allow,kind,'positive' if allow>1e-5 else 'reject'])
    for k,v in pairs:
        d=scene.shapes[k].distToShape(scene.shapes[v])[0]
        for trial in (.20,.45):
            row(k,v,d,trial,'Stack')
    for k,v,x in [('Boost1','Valve',4.5),('Boost2','Valve',4.5),
                  ('LocalC1','Valve',2.45),('LocalC2','Valve',2.45)]:
        length=scene.bb[k+v][4]-scene.bb[k+v][1]
        assert abs(length-x)<1e-6
        for intrusion in (.25,.45):
            row(k,'Open vent',length,2+intrusion,'2 mm plus closure')
    # Series path has two independently insulated endpoints around the
    # no-fit barrier. A separation check cannot authorize a part there.
    for trial in (.20,.45):
        row('LVStop','BoostStop',scene.shapes['LVStop'].distToShape(scene.shapes['BoostStop'])[0],
            trial,'Barrier width')
    table('Clearance','member other gap_mm approach_mm remain_mm case result',clear,record)


def rejects(a,scene,record):
    """Regression probes of alternatives known to fail, kept reproducible."""
    lost=[]
    def reject(note,s,target,minloss=1e-5):
        loss=s.common(target).Volume
        assert loss>minloss,(note,loss)
        lost.append([note,*bounds(s),round(loss,6),'mm3'])
    # Real keys extend inside the adjoining module. Internal clearance
    # alone misses both of these inter-unit conflicts.
    h=joint.create('Head','B').mounted()
    b=h['JB_Key'].shape
    tail=h['JB_HeadOnly'].shape
    reject('K402 original vs incoming key',block(7.7,80.95,61.7,25.2,111.65,87.4),b,70)
    reject('R414 original vs head exclusion',block(6.4,68.3,22.2,12.1,94.3,38.7),tail,185)
    for k,obj in [('K402',b),('R414',tail),('PulseTape',tail)]:
        gap=scene.shapes[k].distToShape(obj)[0]
        assert gap>.45
        lost.append([k+' selected clearance to mating key',*bounds(obj),round(gap,6),'mm'])
    reject('K402 prior 35 high',block(10.3,80.95,61.7,38.3,110.95,96.7),
           scene.shapes['MECH_Interfaces008'])
    reject('K402 prior width turned above trunk',block(10.3,80.95,61.7,40.3,115.95,89.7),
           scene.shapes['MECH_Interfaces009'])
    # The earlier metal stopped flush at the outside of the overmould.
    # Test that miss and the final metal-to-metal termination independently.
    earlier=scene.shapes['LocalFeed'].common(block(48.6,119,63,51,124,65.1))
    gap=earlier.distToShape(scene.shapes['Q90007Pad'])[0]
    assert abs(gap-.85)<1e-5
    lost.append(['Q90007 flag at mould edge misses',*bounds(earlier),round(gap,6),'mm'])
    class Alternative:
        def add(self,key,group,title,s,color,note=''):
            self.shapes[key]=s
    q=Alternative()
    q.shapes={}
    station_reserve.series(q)
    for key in ('ExportL','ExportFoot'):
        n,hits=probe(scene,q.shapes[key])
        assert hits and all(k.startswith('Local') for k in hits),hits
        lost.append([key+' incompatible with HV pair',*bounds(q.shapes[key]),
                     round(sum(hits.values()),5),'mm3'])
    table('Reject','trial x0 y0 z0 x1 y1 z1 intersection_or_gap unit',lost,record)


def timing(record):
    # Geometry constrains the first-break contact, but not spring speed.
    # The 1.1 ms interval is a requirement upstream of actual qualification.
    stack={r['test']:r for r in rows(D/'DockStack.csv')}
    assert float(stack['Pressure dwell']['demand'])==.37
    assert float(stack['Pressure dwell']['capacity'])==1.20
    advance=float(stack['Parked opening']['capacity'])-float(stack['Home witness lead']['capacity'])
    d=INDEX.stroke-advance
    window=1.10
    assert abs(d-10.65)<1e-6
    timing=[]
    for speed in (.02,.04,.10,.25,1.,5.,9.,10.,20.):
        between=d/speed
        home=INDEX.stroke/speed
        timing.append([speed,round(between,6),round(home,6),round(between-window,6),
                       round(299-home,6),'Timing possible' if between>window and home<299 else 'Reject'])
    table('FirstBreak','mean_m_s earliest_HOME_ms nominal_return_ms margin_to_1p1_ms '
          'margin_to_299at1ms result',timing,record)
