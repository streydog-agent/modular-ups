"""Fail closed on geometry changes. Recompute reports without a display."""
from collections import Counter
from dataclasses import replace
import itertools
import math

from assemble import D, App, V, Part, rows, pose, apply, bounds, positive
from fitcheck import Scene, report
from jointparts import (INDEX,POWER,SIGNALS,PILOTS,CLOCK,COLD,Interface,
                        block,pinx,yzrect,X,Y,Z)
from slider import commutation, follower, BUTTON, STOP, PX, PX_NAMES
import inlet

ROOT=D.parents[1]
FILES=ROOT/'electronics'/'distribution'/'Assembly'


def table(name,fields,data,record):
    report(D/('Dock'+name+'.csv'),fields,data,record)


def collisions(scene,keys):
    """Visit each unskipped candidate pair once. Face seats are not overlaps."""
    hits=[]
    pairs=0
    for k in sorted(keys):
        a=scene.bb[k]
        s=scene.shapes[k]
        assert s.isValid() and len(s.Solids)>0,k
        for peer,bb in scene.bb.items():
            if peer in keys and k>=peer:
                continue
            pairs+=1
            if positive(a,bb):
                vol=scene.overlap(peer,s)
                if vol>1e-5:
                    hits.append((k,peer,round(vol,6)))
    assert not hits,hits
    return pairs


def installed(parts,fresh,tag,record):
    scene=Scene(parts)
    n=collisions(scene,fresh)
    data=[]
    for k in sorted(fresh):
        p=parts[k]
        data.append([k,p.family,p.title,*scene.bb[k],len(p.shape.Solids),
                     round(p.shape.Volume,4),p.part])
    table(tag,'member group title x0 y0 z0 x1 y1 z1 solids mm3 gauge',data,record)
    return scene,[tag,len(parts),len(fresh),n,scene.booleans,0]


def legacy(data,layouts,record):
    """A mismatch has to meet a hard dielectric part ahead of the first pole.

    Use actual inherited obstruction solids, then deliberately intrude the
    wrong part at a fixed plane. Min penetration over the grid must be >0.
    """
    h=layouts['Head'][0]
    a=layouts['Source1'][0]
    t=layouts['Tail'][0]
    wrong=data['Source1/MECH_Connector008'].shape
    back=data['Head/MECH_Connector008'].shape
    rows_=[]
    def run(test,one,two,delta,span,reach,minimum,axis=1):
        assert delta>reach
        entries=[]
        for y,z in itertools.product((-span,0,span),repeat=2):
            q=two.translated(V(delta*axis,y,z))
            v=one.common(q).Volume
            entries.append((v,y,z))
        v,y,z=min(entries)
        assert v>minimum,(test,entries)
        rows_.append([test,delta,reach,round(delta-reach,4),span,len(entries),
                      round(v,5),y,z,'Geometric block • electrical permit absent'])
    run('J9106 or B vs old A',h['JB_Key'].shape,wrong,9.4,1.25,5.15,1)
    run('J9105A vs old J106 or B',back,a['JA_Key'].shape,4.95,1.25,4.45,1)
    run('J9106 directly into tail',h['JB_HeadOnly'].shape,t['JA_Insert'].shape,
        9.02,1.25,8.45,1)
    for i in (1,2):
        inv=a['JA_Guide'+str(3-i)].shape.copy()
        inv.rotate(V(0,87,54),X,180)
        run('Inverted A • pilot '+str(i),h['JB_Guide'+str(i)].shape,
            inv,10.3,1.25,8.45,.05)
    # In the same orientation the two appendages meet, not the contacts.
    for label,prefix,unit in (('B to B','JB_',h),('A to A','JA_',a)):
        rib=unit[prefix+'Key'].shape
        opposed=rib.mirror(V(),X)
        left,right=(rib,opposed) if prefix=='JB_' else (opposed,rib)
        run(label,left,right,12.0,1.25,8.45,1.)
    table('Reject','trial test_gap_mm adverse_electrical_reach_mm remaining_mm offset_each_axis_mm '
          'positions min_intersection_mm3 offset_y offset_z result',rows_,record)


def motion(parts,scene,record):
    """Regenerate actual kinematics and check all changed solids against the kit."""
    trials=[]
    g=INDEX
    def screen(tag,s,update,extra):
        # Geometry not related to the moving subsystem is shared exactly with
        # the installed scene, including both PCBs, all supports and looms.
        saved=[]
        for k,q in update.items():
            saved.append((k,scene.shapes[k],scene.bb[k]))
            scene.shapes[k]=q
            scene.bb[k]=bounds(q)
        count=scene.booleans
        n=collisions(scene,set(update))
        trials.append([tag,s,len(update),n,scene.booleans-count,0,extra])
        for k,old,bb in saved:
            scene.shapes[k],scene.bb[k]=old,bb
    for s in (.13,.63,1.4,3.4,6,9.4,11.4,12.47,12.97,13.1):
        updates={}
        for u,side in (('Head','B'),('Source1','A')):
            j=Interface(u,side)
            commutation(j,s,True)
            for p in j.parts.values():
                if p.uid in scene.bb and bounds(p.shape)!=scene.bb[p.uid]:
                    updates[p.uid]=p.shape
        screen('START',s,updates,'Dwell' if s>g.stroke else 'Follow')
    for phase in (2,3):
        update={k:p.shape for k,p in inlet.faces(phase)[0].items()
                if bounds(p.shape)!=scene.bb[k]}
        screen('J401',phase,update,'Shutters clear' if phase==2 else 'Stud advance')
    # Cold tool corridors. The operator grip is deployed above both lids.
    # The rear driver reaches the 43025 arm without removing a source.
    checks=[]
    for name,key,s in (
        ('S01 • latch release','Source1/JA_Release',
         Part.makeCylinder(.685,40,V(9,167,52),Y)),
        ('S03 • latch release','Source3/JA_Release',
         Part.makeCylinder(.685,40,V(181,167,52),Y)),
        ('H04 • latch release','Tail/JA_Release',
         Part.makeCylinder(.685,40,V(267,167,52),Y)),
        ('J9106 • deployed key','Head/JB_Handle',
         Part.makeCylinder(41.8,18,V(-8.4,66.25,119))),
        ('J9106 • rear latch drive','Head/JB_Lock2',
         Part.makeCylinder(2.55,36,V(-13.3,170.35,105.45))),
        ('INV • first lock','Head/DC_Crown1',
         Part.makeCylinder(1.68,24,V(-78,42,107.5))),
        ('INV • second lock','Head/DC_Crown2',
         Part.makeCylinder(1.68,24,V(-78,118,107.5)))):
        best,seats,hits=scene.probe(s,{key},limit=3)
        assert not hits,(name,hits)
        checks.append([name,key,*bounds(s),*best,' '.join(seats)])
    table('Tools','test touch x0 y0 z0 x1 y1 z1 gap_mm nearest seats',checks,record)
    table('Motion','mechanism mm_or_phase moving candidates common_tests overlaps state',
          trials,record)


def approach(layouts,record):
    """Insertion and withdrawal, in the head datum. Check each B against A.

    The E-clip, spring interfaces, shaped contacts and cam roller must still
    be measured. Mating contacts intentionally use their seated split shapes.
    """
    g=INDEX
    def face(unit,side):
        d=layouts[unit][1]
        offset=V(-86,0,0) if unit=='Source1' and side=='B' else V()
        return {k:p.shape.translated(offset) for k,p in d.items() if k.startswith('J'+side+'_')}
    data=[]
    # Withdraw both keeper pins by 10 mm while approaching, then trap the
    # tongues, use 6.8 mm captive overreach and finally rotate eccentric shoe.
    reach=6.8+g.grip*(1+math.cos(math.radians(8)))
    for bu,au in (('Head','Source1'),('Source1','Source1'),('Source1','Tail'),
                  ('CoverA','Source1'),('Head','CoverB')):
        b,a=face(bu,'B'),face(au,'A')
        # Refer to the same immutable shape definitions for both witnesses.
        for gap in (12.2,10.2,9.3,8,6.12,2.48,.62,.2,0):
            draw=min(gap,reach)
            pull=max(draw-6.8,0)
            if gap<=reach:
                dz=0
            else:
                dz=10.0
            moved={}
            for k,s in b.items():
                if k.startswith('JB_Tongue'):
                    s=s.translated(X*draw)
                elif k.startswith(('JB_Shoe','JB_Compliance','JB_Thread')):
                    s=s.translated(X*pull)
                moved[k]=s
            near={}
            for k,s in a.items():
                if k.startswith('JA_Cross'):
                    s=s.translated(Z*dz)
                if bu=='Head' and k.startswith('JA_S96') and k.endswith('Nose'):
                    n=int(k[6:8])
                    x,y,z,u,v,w=bounds(s)
                    if n in (73,74,75):
                        s=block(max(BUTTON,STOP-gap),y,z,u,v,w)
                near[k]=s.translated(X*gap)
            tests=0
            boxes={k:bounds(s) for k,s in near.items()}
            for k,s in moved.items():
                v=bounds(s)
                for name,q in near.items():
                    if positive(v,boxes[name]):
                        tests+=1
                        vol=s.common(q).Volume
                        assert vol<1e-5,(bu,au,gap,k,name,vol)
            data.append([bu,au,gap,round(draw,6),round(pull,6),dz,tests,0,
                         'Seated • proof required' if gap==0 else 'Open • block'])
    table('Approach','B A gap_mm total_draw_mm cam_mm keeper_lift_mm common_tests overlaps state',
          data,record)


def interfaces(layouts,record):
    """Physical aliases, never a guessed crimp or cavity assignment."""
    p=layouts['Source1'][0]
    h=layouts['Head'][0]
    t=layouts['Tail'][0]
    contacts=[]
    for k,y,z,net,_ in POWER:
        path=[r for r in rows(FILES/'Trunk.csv') if r['From']=='Head.J9106.'+k]
        assert len(path)==1 and path[0]['Net']==net
        for unit,key in ((p,'JA_'),(h,'JB_'),(p,'JB_')):
            assert unit[key+k].title.endswith(net)
        assert 'JA_'+k not in t and 'JA_Blind'+k in t
        contacts.append(['Power',k,net,y,z,'J9106 / J9105B','J9105A','J9107 blind',
                         '1327FP family / 261G3-LPBK • 10 AWG'])
    bind=rows(ROOT/'electronics'/'interfaces'/'Bindings.csv')
    for i,net in enumerate(SIGNALS,1):
        k='S'+str(i)
        tail='No terminal'
        if i<=10:
            label=next(r['Net'] for r in bind if r['From']=='Head.J106.'+k)
            assert label in (net,net+'_A'),(k,label,net)
            if i in (1,2,7,8,9,10):
                tail=t['Tail_'+k].title.split(' to ')[1]
            else:
                assert 'JA_'+k not in t
            assert p['JA_'+k].title.endswith(net) and h['JB_'+k].title.endswith(net)
        contacts.append(['Signals',k,net,115.5+3*((i-1)//6),46.5+3*((i-1)%6),
                         '43020-1200','43025-1200',tail,'Blocked' if i>10 else '3 mm • 2 × 6'])
    for i,net in enumerate(CLOCK):
        k='C'+str(i+1)
        assert p['JA_'+k].title==net and h['JB_'+k].title==net
        contacts.append(['Clock',k,net,24.5,34.5+4*i,'J3801 / J1802','J1801',
                         'J1803.'+str(i+1) if i in (1,2) else 'No terminal',
                         'P70-1000045R on 2.90 mm seat'])
    start=rows(FILES/'StartPair.csv')
    for i,(y,net,_) in enumerate(COLD,1):
        v=[r for r in start if r['From']=='S01.J9671.'+str(i)]
        assert len(v)==1 and v[0]['To']=='Head.J91005.'+str(i)
        assert all('JB_Movable'+str(i) not in q for q in (p,t))
        contacts.append(['K9671',str(i),net,y,69,'Head J91005.'+str(i),
                         'J9671.'+str(i),'No continuation','1327FP family / silver 1331 • 12 AWG'])
    for i,(name,yz) in enumerate(zip(PX_NAMES,PX),1):
        key='PX'+str(i)
        assert key not in t and h['JB_'+key].title.endswith(name)
        assert 'JB_'+key not in p
        contacts.append(['Proof',key,name,*yz,'Head J97350','J9672',
                         'No continuation','P70-1020045R on 4.50 mm seat'])
    for i,y,z in ((74,49.3,79.95),(75,60.8,79.95),(73,68.6,67.4),(71,76.4,67.4)):
        r='S96'+str(i)
        contacts.append(['Stroke',r,{74:'HOME_P',75:'HOME_N',73:'DOG',71:'PRESS'}[i],
                         y,z,'Head actuates only','Station switch','No continuation',
                         'D2F-01F-D3 • COM NO NC'])
        assert 'JA_'+r+'Nose' in p
    for ref,(name,y,z) in inlet.circuits().items():
        contacts.append(['Inverter',ref,name,y,z,'Head','Cradle','None','P70-1020045R'])
    for i,y in enumerate((68,92),1):
        contacts.append(['Inverter','J401.'+str(i),'INV48_P' if i==1 else 'INV48_N',
                         y,48,'Head','Cradle','None','Ø8 Ag pressure gauge RFQ'])
    table('Contacts','bank alias function Y Z left right tail physical',contacts,record)


def budgets(record):
    g=INDEX
    budget=[]
    def check(name,unit,demand,capacity,reason):
        delta=capacity-demand
        assert delta>0,(name,delta)
        budget.append([name,unit,round(demand,5),round(capacity,5),round(delta,5),reason])
    # Target dimensions after finish and spring conditioning. These are
    # acceptance windows, never measured or statistical properties.
    nominal=math.hypot(128,48)
    radial=g.guide_play+.015+.015   # machined fit change and lifetime wear
    check('Cold entry','mm',1.30+.12,1.70+g.guide_play-.015,
          'Resultant alignment at each tip including angular error')
    check('Journal minimum play','mm',.015+.025,g.guide_play,
          'Size and adverse differential thermal shift')
    check('Relieved pilot','mm',nominal*18e-6*85+.14,.48,
          'Material differential 18 ppm/K over 85 K plus centre stack')
    register=[]
    for k,y,z in [(k,y,z) for k,y,z,_,_ in POWER]+[
            ('Skirt',107.3,62.6),('Skirt front',49.7,38.1),('PX4',84.5,80.2),
            ('S01',115.5,46.5),('Clock',24.5,34.5),('Home',60.8,79.95),
            ('START',57.7,69),('Press',76.4,67.4),('Rib',96,67)]:
        t=((y-23)*128-(z-76)*48)/nominal
        d=abs((y-23)*48+(z-76)*128)/nominal
        # Interpolate the transverse error between the two pilot stations.
        # Add yaw due to the point's offset normal to the pilot baseline.
        yaw=2*radial*d/nominal
        pos=.08+.035+.045+.02  # two seats, residual shrink, local thermal, skew
        dev=radial*(abs(1-t/nominal)+abs(t/nominal))+yaw+pos
        register.append([k,y,z,round(t,4),round(d,4),round(yaw,5),round(dev,5)])
    limit=max(r[-1] for r in register)
    check('Nested rims','mm',limit,.50,'Smallest Y or Z side clearance')
    check('Inside starter shroud','mm',limit,.73,'PP moving tip to station guide')
    check('Tip to clock pad','mm',limit+.45,1.15,'P70 at 2.90 working')
    check('Tip to PX pad','mm',limit+.45,1.60,'P70 at 4.50 working')
    check('S-cassette float','mm',limit,.55,'Required compliant panel and tapered centring')
    check('D2F datum overlap','mm',limit,.60,'1.2 mm actuator footprint • verify strike position')
    check('Release port driver','mm',.685+.14,.98,'Tool radius plus misalignment')
    check('First witness','mm',8.45,g.tip-g.taper-g.throat-.25,
          'Full diameter engagement before earliest electrical reach')
    check('Pilot before shroud','mm',10+.25,g.tip-g.throat-.25,'Rim entry after guide tip')
    check('Pilot end clearance','mm',g.tip+.30,10.95,'Through opening on H04 short bushing')
    check('Draw before contact','mm',g.lap+.45,6.8+g.grip*(1+math.cos(math.radians(8)))-.22,
          '6.8 thread take-up plus 8° over centre')
    check('Thread residual','mm',4.5,12.6-6.8-.2,'Min 1.5 × M3 engaged')
    check('Keeper lift','mm',9.5+.23,10.,'Tangency to tongue plus stack')
    check('Pressure aperture','mm',limit,.66,'61.85…63.65 rack • 64.46 notch')
    check('Braid straight return','mm',.15+.30,34.9-28.5-g.stroke/2,
          'Fixed tail reverse tangent after stroke')
    check('Parked opening','mm',2.0,g.stroke-g.lap-.50,
          'Matched PP lengths, mounting, spring seat and wear')
    # Require independent closure of both pilots only in the last 0.75 mm.
    check('Home witness lead','mm',2.0,g.stroke-g.lap-.5-.75,
          'Require ≥2.0 mm even at earliest allowed home')
    check('D2F threshold','mm',.05+.03,STOP-8.55,
          'Per-switch adjustment ±.05 plus thermal and wear .03')
    check('D2F overtravel','mm',STOP-8.55+.05+.03,.25,'OT minimum • measured OP reference')
    check('Pilot pretravel reserve','mm',.50+.12+.20,g.overrun,
          'Maximum pretravel, differential and lost motion')
    check('Pressure dwell','mm',.12+.25,g.overrun-.50,
          'Require complete pilot reset before rack motion')
    check('PX minimum height','mm',4.20,4.5-.14,'J97350 target compressed height')
    check('PX maximum height','mm',4.5+.14,4.70,'J97350 target compressed height')
    check('Clock minimum height','mm',2.70,2.9-.14,'2.90 seat • short pin')
    check('Clock maximum height','mm',2.9+.14,3.10,'2.90 seat • short pin')
    check('Seal minimum squeeze','%',12,100*(1-(2.4+.14)/(3.02-.04-.07)),
          'Allowance for wear and compression set')
    check('Seal maximum squeeze','%',100*(1-(2.4-.14)/(3.02+.04)),28,
          'Matched stops and finished thickness')
    check('Inverter pilot capture','mm',1.0+.15,1.2+.19-.04,'Ø5 and Ø4 tapered pair')
    check('Inverter guide depth','mm',5.05+.35,6.85,'Both extended, never under a packed blank')
    check('Inverter shutter relief','mm',4+.55,6.15,'DC stud radius and lateral allowance')
    check('Inverter lock sweep','mm',math.hypot(8.6,1.62)+.12,9.0,'Cradle sector clearance')
    check('Inverter seal min','%',12,100*(1-(2+.10)/(2.55-.05-.07)),
          'Independent inlet and monitor gaskets')
    check('Inverter seal max','%',100*(1-(2-.10)/(2.55+.05)),28,
          'Separate carrier • same face stop')
    table('Registration','item Y Z along_mm normal_mm yaw_mm required_lateral_mm',register,record)
    table('Stack','test unit demand capacity margin basis',budget,record)


def loads(record):
    g=INDEX
    trials=[]
    def screen(part,u,required,allowed,notes):
        assert required<allowed,(part,required,allowed)
        trials.append([part,u,round(required,6),round(allowed,6),round(allowed-required,6),notes])
    # The gasket's actual cross-section is a rounded rectangular annulus.
    ring=102*76-98*72-(4-math.pi)*(4**2-2**2)
    rim=15*19-13*17
    seals=ring*.085+rim*.10
    insert=6*35+10*6+4*1.5+4*1.5+2*2+seals
    screen('Mating demand on worse latch','N',insert*.65,300,
           '65/35 split • both required • 35 N per power, 6 N per signal, compression and pilots')
    screen('Latch package compression','MPa',350/(4.8*5),25,
           'Series spring pack • force window 300…350 N per latch')
    screen('Stops','MPa',(2*350)/(2*49),25,'Two pads take the full reaction')
    proof=2*350
    screen('Keeper in double shear','MPa',proof/(2*math.pi*1.65**2),200,'Diameter 3.3')
    screen('Keeper bending','MPa',proof*9.5*.25*32/(math.pi*3.3**3),550,
           'Centre point load and simply supported ends')
    screen('Keeper eye','MPa',proof/((5.18-3.56)*5),155,'Net ligament at proof')
    screen('Axial M3','MPa',proof/5.03,225,'Pitch .5 tensile area')
    screen('Draw cam roller','MPa',proof*8.8*.125*32/(math.pi*2.72**3),550,
           'Distributed load across full shoe • require actual bearing pattern')
    screen('Spindle torque','N mm',350*g.grip+85,620,'Captured drive with friction budget')
    screen('Controller cradle latches','MPa',180/((3.24-1.98)*3.6),140,
           'Each pin proof target • inverter independently supported')
    # Extension spring coil model. Screw eyes have separate fatigue duty.
    G,d,Dm,n=76000,1.15,7.35,24
    rate=G*d**4/(8*Dm**3*n)
    index=Dm/d
    wahl=(4*index-1)/(4*index-4)+.615/index
    home=9+rate*(53.8-39.)
    pressed=home+rate*g.stroke
    tau=wahl*8*pressed*Dm/(math.pi*d**3)
    screen('START independent pull','N',20+3+2+.74,home*.90*.90,
           'Per pole • spring low, 90% line, guides 3, flex 2, witness .74')
    screen('Wire torsion','MPa',tau*1.10,980,'Wahl correction • supplier qualification required')
    screen('Return cord proof','N',5*pressed*1.10,330,'Five times peak, both eyes and swage')
    rack=2*(pressed*1.1/.9+20+3+2+.74)
    moment=rack*2.6/.84
    screen('START rack torque','N mm',moment,700,'Pitch radius 2.6 • 84% residual drive efficiency')
    screen('START shaft torsion','MPa',16*moment/(math.pi*2.6**3),260,'Minimum solid diameter 2.6')
    screen('START grip','N',moment/38,25,'Captured raised handle, 38 effective arm')
    table('Loads','element unit trial target margin basis',trials,record)
    rows_=[]
    for t in (0,3.4,6,9.4,11.4):
        rows_.append([t,round(53.8+t,3),round(rate,5),round(home+t*rate,5),
                      round((home+t*rate)*.81,5),round((home+t*rate)*1.1,5),
                      round(wahl*8*(home+t*rate)*Dm/(math.pi*d**3),5)])
    table('Spring','stroke_mm eye_span_mm N_per_mm nominal_N low_after_friction_N peak_N wire_MPa',
          rows_,record)
    # Two concentric 180 degree loops. Account for rolling contact displacement.
    series=[]
    for s in (0,3.4,6,11.4):
        L=[]
        for y,net,c in COLD:
            R=65.7-y
            a=34.9-30.6+s/2
            b=34.9-28.5-s/2
            L.append(a+b+math.pi*R+3.1)
            series.append([net,s,round(R,4),round(a,4),round(b,4),round(L[-1],5)])
    table('Braid','pole stroke_mm bend_radius_mm moving_tangent_mm fixed_tangent_mm '
          'developed_plus_barrel_mm',series,record)
    r=[]
    for temp,l,area,contact,joint in ((20,sum(L),3.31,.6,0),(125,sum(L)+2,3.15,1.10,.35)):
        copper=.017241*l/area*(1+.00393*(temp-20))
        total=copper+2*(contact+joint)
        # A straight-wire partial-inductance estimate with positive coupling
        # is a sensitivity screen, not a bound on the actual folded pair.
        partial=lambda x:.2*x*(math.log(2*x/.7)-.75)
        lag=sum(math.sqrt(partial(v+28)) for v in L)**2
        assert total<4 and lag<1000
        r.append([temp,round(l,5),area,round(copper,5),contact,joint,
                  round(total,5),round(4-total,5),round(lag,5)])
    table('Link','C total_length_mm copper_mm2 wire_mohm contact_each_mohm allowance_each_mohm '
          'pair_mohm margin_to_4mohm L_screen_nH',r,record)
