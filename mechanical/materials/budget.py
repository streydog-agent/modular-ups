"""Manufacturing screens. Metric throughout, loads in N, pressures in Pa."""
from math import pi,sqrt,cos,radians,sin,prod,fsum
from collections import Counter
from assemble import D,rows,bounds
import carrier as ca

BASE=D.parents[1]/'verification'/'cost'/'redesign'

# These are allocations on the complete span. No statistical cancellation.
X_BUDGET=(('Finished frame',.23),('Loaded outward bow',.42),('Cap corners and wear',.10),
          ('Gauge',.10))
Y_BUDGET=(('Form and set',.25),('Loaded outward bow',.40),('Both grips',.12),
          ('Both stowed creases',.35),('Wear',.10),('Gauge',.10))
Z_BUDGET=(('Wall plus floor',.25),('Stop',.08),('Lip',.08),('Sheet',.075),
          ('Guard and adhesive',.10),('Panel bow',.42),('Floor bulge',.35),('Gauge',.10))
STOCK={'5052':2680,'6061':2700,'FR4':1850,'VMQ':1250,'17-7':7800,
       'Retainer':7800,'HT870':240,'PEEK':1300,'PC':1220,'Epoxy':1200,
       'Urethane':1200,'Web':1250,'A4':8000,'PSA':1150,'Label':1400,
       'VMQ foam':340,'2 mm 5052':2680,'PA12':1100}
LEGACY={'P04':'2 mm 5052','C12':'VMQ','C13':'VMQ','P01':'VMQ foam','P02':'VMQ foam',
        'L09':'VMQ foam','P11':'FR4','P06':'VMQ','P07':'VMQ','P08':'PEEK',
        'P12':'FR4','P13':'FR4','P14':'FR4','P15':'PA12','P16':'PA12','P17':'PA12'}


def envelope(sizes,emit):
    # Compare historic gauges directly. A previous passing arithmetic box
    # does not imply that the old skins and keeper geometry could be built.
    previous=list(rows(D/'Case.csv'))
    old=next(r for r in previous if r['case']=='Independent outer stack')
    assert float(old['litres'])>20
    folds=list(rows(BASE/'Case.csv'))
    candidate=next(r for r in folds if r['condition']=='Outer' and r['lid']=='Fold')
    nominal=[sizes[i+3]-sizes[i] for i in range(3)]
    assert all(abs(v-x)<1e-6 for v,x in zip(nominal,(314.,281.76,221.316)))
    positives=[X_BUDGET,Y_BUDGET,Z_BUDGET]
    growth=((314.,25.),(280.,25.),(ca.TOP,29.))
    budget=[]
    for axis,cases,(length,ppm) in zip('XYZ',positives,growth):
        for k,u in cases:
            budget.append([axis,k,u,'',''])
        budget.append([axis,'Free thermal allowance 20 to 70 C',round(length*ppm*50e-6,7),length,ppm])
    emit('Outer','axis component span_growth_mm base_mm assumed_ppm_K',budget)
    data=[]
    def case(tag,env):
        x,y,z=env
        volume=prod(env)/1e6
        data.append([tag,*[round(i,7) for i in env],round(volume,8),round(20-volume,8),
                     round(20e6/x/y-z,6),'under' if volume<20 else 'reject'])
        return volume
    case('Reference, upper stack',[float(old[k]) for k in ('width','depth','height')])
    case('Earlier folded estimate',[float(candidate[k]) for k in ('X_mm','Y_mm','Z_mm')])
    case('Closed, CAD pitches only',nominal)
    fixed=[x+fsum(v for k,v in seq) for x,seq in zip(nominal,positives)]
    case('Fabrication, wear, bow and gauge',fixed)
    for dtemp in (50,60):
        limits=[x+length*ppm*dtemp*1e-6 for x,(length,ppm) in zip(fixed,growth)]
        tag='Storage +70 C' if dtemp==50 else '60 K absolute shift, no contraction credit'
        assert case(tag,limits)<20
    for dx,dy,dz,title in [(.3,.3,.3,'Unallocated 0.30 on each axis'),
                           (0,1.,0,'Grip lift beyond stow'),
                           (0,0,.60,'Additional Z bow'),
                           (0,0,1.2,'Raised fastener'),
                           (0,1.60,0,'Both grips stand off')]:
        assert case(title,[v+w for v,w in zip(limits,(dx,dy,dz))])>=20
    emit('Envelope','condition x_mm y_mm z_mm litres spare_L spare_z_mm result',data)


def layout(emit):
    # Actual blank reserve. Sheet long edge follows X. Preserve all
    # conditional broad panels even where the thicker frame remains.
    w,h=1219.20,914.40
    rectangles=[]
    previous=Counter(v['source'] for v in rows(BASE/'Sheet.csv'))
    def add(tag,x,y,dx,dy,condition='Transport'):
        count=sum(1 for row in rectangles if row[0]==tag)+1
        assert min(x,y,w-x-dx,h-y-dy)>=7.99,(tag,x,y)
        for k,_,a,b,m,n,*_ in rectangles:
            assert x>=a+m+2 or a>=x+dx+2 or y>=b+n+2 or b>=y+dy+2,(k,tag)
        rectangles.append([tag,count,x,y,dx,dy,round(dx*dy,3),condition])
    add('L03',8,8,326,292)
    add('C01',336,8,326,292)
    add('P03',664,8,318,284)
    add('P03',8,302,318,284)
    add('C02 long',328,302,344,202)
    add('C02 long',674,314,344,202)
    for x in (8,268):
        add('C02 short',x,588,258,202)
    for y in (844,875):
        add('Carrier straps',830,y,315,29)
    conditional='Space only • thick rail retained'
    for x,y in ((984,8),(984,110),(984,212),(1020,314),(1020,416),(1020,518)):
        add('S03',x,y,155.5,100,conditional)
    for x in (528,620,712):
        add('S01',x,518,90,100,conditional)
        add('S02',x,620,90,100,conditional)
    add('H01',804,518,84,102,conditional)
    add('H03',530,722,255,102,conditional)
    add('H04',787,722,255,102,conditional)
    add('H06',804,622,269,84,conditional)
    for x in (8,182,356):
        add('S04',x,792,172,90,conditional)
    assert previous+Counter({'C01':1,'P03':2,'Carrier straps':2})==Counter(r[0] for r in rectangles)
    emit('Blanks','source index x y width_mm height_mm area_mm2 application',rectangles)
    skin=fsum(row[6] for row in rectangles if row[-1]=='Transport')
    packed=fsum(row[6] for row in rectangles)
    listing=next(r for r in rows(BASE/'Quotes.csv') if '7126' in r.values())
    assert '1@71.72' in listing.values()
    emit('Stock','code width_mm height_mm t_mm net_mm2 reserved_mm2 used_percent '
         'stock_kg listed_USD availability',[
        ['7126',w,h,ca.SHEET,skin,packed,round(100*packed/w/h,4),
         round(w*h*ca.SHEET*2680e-9,5),71.72,'Unconfirmed'],
        ['P04',1160,94,2.,'','','',round(1160*94*2*2680e-9,5),'','RFQ']])
    rolls=[]
    for tag,inside,t,lines,turns,blank in (
            ('C02 long',11-ca.SHEET,ca.SHEET,292+2*5.8,2,344),
            ('Carrier straps',1.75,ca.SHEET,134+2*75,2,315),
            ('P04',5.,2.,2*(306+272-4*7),4,1160)):
        for k in (.33,.41,.50):
            bend=pi*(inside+k*t)/2
            total=lines+turns*bend
            assert blank>total
            rolls.append([tag,t,round(inside,5),turns,round(lines,5),k,round(bend,5),
                          round(total,5),blank,round(blank-total,5)])
    emit('Bend','member metal_t inside_r turns straight_mm k each_BA_mm net_mm '
         'blank_mm trim_mm',rolls)


def stock(c,emit):
    units={'Chest','Lid','HeadShelf','SourceShelf','Tray','Leaf1','Leaf2'}
    keep={k for k,p in c.parts.items() if p.unit in units or k.startswith('Inverter/Handle')}
    assert not c.active-keep,c.active-keep
    detail=[]
    groups={}
    for k in sorted(keep):
        p=c.parts[k]
        grade=LEGACY.get(p.part,p.part)
        rho=STOCK[grade]
        q=p.shape
        m=q.Volume*rho*1e-6
        line=[k,p.title,p.part,grade,len(q.Solids),*bounds(q),round(q.Volume,6),rho,round(m,4)]
        detail.append(line)
        groups.setdefault(grade,[]).append(line)
    emit('Parts','member description reference grade solids x0 y0 z0 x1 y1 z1 '
         'net_mm3 assumed_kg_m3 net_g',detail)
    summary=[]
    for tag,g in [('All',detail),*sorted(groups.items())]:
        summary.append([tag,len(g),sum(v[4] for v in g),round(fsum(v[11] for v in g)/1000,4),
                        round(fsum(v[13] for v in g)/1000,5)])
    emit('Takeoff','grade entries solids net_cm3 net_kg',summary)
    emit('Superseded','member previous_code previous_title disposition',[
        [k,p.part,p.title,note] for k,(p,note) in sorted(c.removed.items())])


def plates(emit):
    def navier(a,b,q,D,n):
        terms=(sin(m*pi/2)*sin(k*pi/2)/(m*k*((m/a)**2+(k/b)**2)**2)
               for m in range(1,n,2) for k in range(1,n,2))
        return 16*q*1e-6*fsum(terms)/(pi**6*D)
    def thickness(E,t,v=.33):
        return E*t**3/(12*(1-v*v))
    lid=thickness(70000,.94)
    # Equal-metal bonded skins only. Discount the core's own bending
    # stiffness and the nominal adhesive thickness in the separation.
    tray=2*(thickness(70000,.94)+70000*.94*((.94+.768)/2)**2/(1-.33**2))
    samples=[]
    for tag,a,b,D in [('Lid without bearing',305,274,lid),('Lid AC side',305,155,lid),
                      ('Lid harness side',305,119,lid),('Tray perimeter support',302,268,tray),
                      ('Tray delaminated',302,268,2*lid)]:
        for p in (100,500,1000,2000):
            w=navier(a,b,p,D,48)
            difference=abs(w-navier(a,b,p,D,24))
            assert difference<.001
            samples.append([tag,a,b,round(D,4),p,round(p*a*b*1e-6,4),round(w,5),
                            round(difference,7),
                            'outside small-deflection range' if w>.47 else 'linear screen'])
    emit('Sag','bay a_mm b_mm D_Nmm pressure_Pa sum_N inward_mm series_delta_mm model',samples)
    return tray


def pressures(c,emit):
    proj=c.parts['Lid/Seal'].shape.Volume/2.
    centre=c.parts['Lid/Buffer'].shape.Volume/1.6
    ring=pi*(1.65**2-1.13**2)
    screws=[]
    for torque in (.020,.025,.030):
        for nut in (.18,.26):
            F=torque/(nut*.002)
            screws.append([torque,nut,round(F,4),round(F*len(ca.LOCS),3),
                           round(F/ring,4),round(F/(pi*.73**2),4),
                           round(F/(.5*pi*1.57*5.50),4)])
    emit('Drive','torque_Nm nut_factor each_N total_N head_MPa shank_MPa ideal_shear_MPa',screws)
    # Recover the conditioned annulus area from the installed joint.
    # This load belongs to its own latch pair, never to a lid screw.
    joint=c.parts['Head/JB_Seal'].shape.Volume/2.40
    assert abs(joint-(102*76-98*72-(4-pi)*(4**2-2**2)))<1e-5
    components=[]
    for tag,members,area,free_min,free_max,t,err,wear,cap in [
            ('Case lip',1,proj,2.54,2.66,2.,.11,.10,48),
            ('Lid rail',1,centre,2.00,2.10,1.60,.12,.08,48),
            ('K01 edge',4,40*2,9.60,10.,8.,.37,.25,35),
            ('K01 module',12,2.40*60,13.65,14.30,12.,.45,.30,25),
            ('K01 controller',2,5*42,11.55,12.1,10.,.45,.25,25),
            ('Dock B',1,joint,2.98,3.06,2.40,.14,.07,85),
            ('HT870, ungraded stock',1,joint,3.18-.635,3.18+.635,2.40,.14,.07,48)]:
        lo=1-(t+err)/(free_min-wear)
        hi=1-(t-err)/free_max
        components.append([tag,members,round(area,4),round(free_min,6),round(free_max,6),t,err,wear,
                           round(100*lo,4),round(100*hi,4),cap,round(cap*members*area/1000,3),
                           'reject' if lo<=0 or hi>.31 else 'screen'])
    assert components[-1][-1]=='reject' and all(x[-1]=='screen' for x in components[:-1])
    emit('Compression','part count each_mm2 free_low free_high installed cavity_error loss '
         'low_percent high_percent max_kPa resultant_N result',components)
    cap=sum(v[-2] for v in components[:5])
    strength=min(s[3] for s in screws)
    emit('Seating','max_reaction_N min_nominal_clamp_N min_clamp_after_50pct_loss_N '
         'nominal_margin_N residual_margin_N',[[round(cap,4),strength,round(strength/2,4),
                                              round(strength-cap,4),round(strength/2-cap,4)]])


def handload(emit):
    checks=[]
    for m in (12.,16.,20.):
        for dynamic in (1.,2.,3.):
            for share in (.50,.65,1.):
                for angle in (15,30,45,60):
                    F=m*9.80665*dynamic*share
                    leg=F/(2*cos(radians(angle)))
                    # t0.80 minus 0.06, 20 minus 1. Retain the nominal web
                    # area only in the grip calculation, not in stress.
                    checks.append([m,dynamic,share,angle,round(F,3),round(leg,3),
                                   round(leg/(19*.74),3),round(F/94/20,4),round(leg/19/4.18,4)])
    emit('Carry','mass_trial_kg factor higher_grip_share pull_deg grip_N each_leg_N '
         'net_web_MPa average_hand_MPa bend_pressure_MPa',checks)
    radii=[]
    for tag,t,r,angle in [('Grip web',ca.WEB,4.18,60),('Lower web',.60,3.,90),
                         ('Driver flap',.57,3.,90)]:
        neutral=r+t/2
        radii.append([tag,t,r,round(neutral,6),angle,round(neutral*radians(angle),5),
                      round(100*t/(2*neutral),3)])
    emit('Flex','item thickness inner_R neutral_R max_deg arc_mm surface_strain_pct',radii)


def check(c,occupied,scene,emit):
    b=scene.bb.values()
    box=[min(q[j] for q in b) for j in (0,1,2)]+[max(q[j] for q in b) for j in (3,4,5)]
    envelope(box,emit)
    layout(emit)
    stock(c,emit)
    plates(emit)
    pressures(c,emit)
    handload(emit)
    margins(scene,emit)
    corridors(occupied,scene,emit)
    drive_stack(scene,emit)
    reactions(emit)


def margins(scene,emit):
    data=[]
    def check(name,mm,build,pose,condition,gauge,elastic=0.,anchor=''):
        residual=round(mm-build-pose-condition-gauge,6)
        state='positive' if residual>0 else 'compliant' if residual+elastic>0 else 'reject'
        data.append([name,anchor,round(mm,6),build,round(pose,7),round(condition,7),gauge,
                     residual,elastic,round(residual+elastic,6),state])
    def pair(name,k,w,build,move,temp,meter,spring=0.):
        g=scene.shapes[k].distToShape(scene.shapes[w])[0]
        check(name,g,build,move,temp,meter,spring,k+' / '+w)
    pair('Replacement window','Chest/Pickup0','Blank2/J101',.13,.18,.14,.04)
    pair('Cold carrier roof','Lid/Sheet','Inverter/HandleGrip1',.58,.32,.21,.06)
    pair('Outlet protection','Lid/Sheet','Inverter/K240',.63,.32,.25,.06)
    pair('Factory enclosure','Lid/Sheet','Inverter/K173',.63,.32,.25,.06)
    pair('Finger tab','SourceShelf/Tab1','Tray/K087_1',.26,.40,.15,.06)
    pair('Station fin','Source1/MECH_Cooler019','Tray/K087_1',.43,.40,.16,.06)
    pair('Head fin','Head/MECH_Lid001','Tray/K087_1',.43,.40,.16,.06)
    pair('Front register','Chest/K075','Tray/K088',.08,.06,60*4e-6*140,.03)
    pair('End register','Chest/K083','Tray/K088',.08,.06,60*4e-6*157,.03)
    pair('Original PC-ABS rim','Chest/K083','Tray/K088',.08,.06,60*46e-6*157,.03)
    pair('Foot socket','SourceShelf/K030','Source1/MECH_Base001',.08,.09,60*220e-6*12,.03,.15)
    pair('Foot socket','Tray/K092','Inverter/K155',.09,.09,60*220e-6*9,.03,.15)
    pair('Pivot release','Tray/Dog1','Inverter/K171',.15,.08,.08,.04)
    pair('Optional endcap','Head/S98603Nose','CoverB/JA_Insert',.18,.19,.11,.04)
    gap=scene.bb['SourceShelf/Stud11'][1]-scene.bb['Chest/K075'][4]
    check('Front head on lift',gap,.07,.08,.012,.025,0.,'Stud11 / K075, 20–30 C only')
    check('Uncentred lift',gap,.07,.20,.012,.025)
    check('Window to front shell',.35,.105,.095,60*4e-6*157,.03)
    check('Pilot corner shift',.35,.105,.095*sqrt(2),60*4e-6*157,.03)
    check('Old screw head',1.85-1.825,.06,.085,.008,.025)
    check('Narrow screw head',scene.bb['Lid/Screw09'][0],.06,.085,.008,.025)
    check('Abrasion setback',ca.TOP-scene.bb['Lid/Screw09'][5],.095,.09,.040,.03)
    check('Pilot shaft withdrawal',8.574-8.35,.095,.035,.012,.025)
    check('Split hold overlap',1.-.855,.047,.025,.010,.020)
    check('Lip to collar',1.13-1.,.039,.037,.021,.015)
    check('Tool slot thickness',.52-.42,.035,.015,.006,.012)
    check('Tool slot length',2.64-2.4,.065,.05,.006,.025)
    check('Underside stow',.12,.035,.03,.025,.015)
    check('Driver sheath recess',1.30-.95,.09,.08,.05,.03)
    check('Case grip against lid at 2 kPa',2.50,.58,.32+2.13,.21,.06)
    emit('Fits','interface anchors nominal_mm build_mm placement_mm climate_mm '
         'gauge_mm rigid_mm elastic_trial_mm final_mm result',data)


def reactions(emit):
    loads=[]
    for m in (4.,6.,8.):
        for factor in (1.,2.,3.):
            W=m*factor*9.80665
            # Four seats, deliberately bias one to 40% and assume only
            # 1.05 of the 1.60 overlap survives. No pad contribution.
            loads.append([m,factor,round(W,4),round(.40*W,4),
                          round(.40*W/(40*1.05),5),round(.40*W/(40*6),5),
                          round(.40*W*1.8*6/(40*6**2),4)])
    emit('Seats','upper_trial_kg factor applied_N one_stop_N edge_MPa lap_shear_MPa '
         'edge_moment_MPa',loads)
    sling=[]
    for item,m,width,thickness,span,offset in (
            ('External web',20.,19.,.74,2,0.),('Each of three tiles',3.,13.,.55,1,0.),
            ('End',1.,9.,.55,1,0.),('Head',4.,13.,.55,2,0.),
            ('Prior narrow inverter strap',3.,11.5,.94,2,14.),
            ('Inverter',3.,23.5,.94,2,14.)):
        for f in (1.,2.,3.):
            T=.65*m*9.80665*f/span
            bearing=T/(thickness*1.80) if item in ('Each of three tiles','End') else ''
            bending=6*T*offset/(width*thickness**2) if offset else ''
            sling.append([item,m,f,round(T,3),round(T/(thickness*width),3),
                          round(bearing,3) if bearing else '',round(bending,3) if bending else ''])
    emit('Supports','body mass_trial_kg factor end_load_N straight_MPa web_eye_MPa '
         'free_offset_MPa',sling)
    # Simply supported narrow grip. Section includes the two overlapping
    # tee rectangles once each. Evaluate the neutral axis and both fibres.
    flange=(5.35,2.10,4.60)
    stem=(1.45,6.10,.50)
    centre=sum(w*t*z for w,t,z in (flange,stem))/sum(w*t for w,t,z in (flange,stem))
    I=sum(w*t**3/12+w*t*(z-centre)**2 for w,t,z in (flange,stem))
    lever=max(centre+2.55,5.65-centre)
    beams=[]
    for tag,m,L,E in [('Head',4.,44.,69000.),('Earlier aluminium grip',10.,118.,69000.),
                      ('Sources and end',10.,118.,195000.)]:
        for f in (1.,2.,3.):
            T=m*9.80665*f*.65
            moment=T*L/4
            defl=T*L**3/(48*E*I)
            beams.append([tag,m,L,f,round(T,4),round(I,4),round(moment*lever/I,4),
                          round(defl,4),round(T/2/(pi*1.**2),4),round(T/2/(1.2*2),4)])
    emit('Bars','grip trial_kg span_mm factor point_N I_mm4 nominal_MPa sag_mm '
         'pin_shear_MPa link_bearing_MPa',beams)


def corridors(occupied,scene,emit):
    """A shifted extraction path improves on the tight straight-lift trial.

    Enclose all lower parts in each sweep. Keep the source tape flat for
    the initial move, then include the entire raised handle allowance.
    The remaining wall inserts and hard seats stay fixed throughout.
    """
    from packcheck import SEQUENCE
    from jointparts import block
    tray,head=SEQUENCE[-1],SEQUENCE[-2]
    walls={k:scene.shapes[k] for k,p in occupied.items()
           if p.unit=='Chest' and scene.bb[k][5]>4.00001}
    def extent(group):
        bt=[scene.bb[k] for k,p in occupied.items() if p.unit in group]
        return [min(b[i] for b in bt) if i<3 else max(b[i] for b in bt) for i in range(6)]
    x,y,z,u,v,w=extent(tray)
    a,b,c,d,e,f=extent(head)
    assert min(z,c)>=4 and max(w,f)<119
    assert x<38<307<u and y<5.8<179<v
    assert a<8.4<305.6<d and b<187<273<e
    dx,dy=-.20,3.00
    records=[]
    def check(stage,bb,allowed,neighbour=None):
        probe=block(*bb)
        distances=[(probe.distToShape(q)[0],k) for k,q in walls.items()]
        if neighbour:
            distances.append(neighbour)
        gap,k=min(distances)
        assert all(abs(probe.common(q).Volume)<1e-5 for q in walls.values())
        balance=gap-sum(allowed)
        assert balance>0,(stage,gap,k)
        records.append([stage,*[round(x,6) for x in bb],k,round(gap,6),*allowed,round(balance,6)])
    # Point location, local position/tilt error at the most exposed corner,
    # thermal difference (bench only), and measurement uncertainty.
    check('Controller lift',[a,b,c,d,e,421.],(.29,.60,.04,.05),(b-v,'Source group'))
    check('Source shift on floor',[x+dx,y,z,u,v+dy,119.],(.12,.18,.02,.03))
    check('Source lift after shift',[x+dx,y+dy,z,u+dx,v+dy,421.],(.12,.30,.02,.03))
    emit('Corridor','stage x0 y0 z0 x1 y1 z1 nearest gap_mm build_mm placement_mm '
         'thermal_mm gauge_mm margin_mm',records)


def drive_stack(scene,emit):
    """Axial allowances and torque screen including runout and edge tear-out."""
    trials=[]
    collar=scene.shapes['Chest/Collar']
    ground=bounds(collar)[5]
    for i,(x,y) in enumerate(ca.LOCS,1):
        key=f'Lid/Screw{i:02}'
        q=scene.shapes[key]
        ring=scene.shapes[f'Lid/Ring{i:02}']
        foot=bounds(q)[2]
        # Bore base read from the finished shape rather than free length.
        pilot=ca.disk(x,y,200.,.50,2.)
        bottom=bounds(collar.common(pilot))[5]
        assert abs(bottom-200.30)<1e-6 and abs(ground-208.)<1e-6
        engagement=ground-foot
        # Sheet .075 + hard stops .08 + lip .08 + length .06 +
        # differential thermal .02 + measurement .025. Allow 1.2 pitches
        # each end for incomplete male/female threads.
        scatter=.075+.08+.08+.06+.02+.025
        effective=engagement-scatter-2*1.2*.40
        reserve=foot-bottom-scatter-.08-.40
        hold=ca.screw(x,y,8.35)
        assert abs(hold.common(ring).Volume)<1e-6
        annulus=ca.ring(x,y,209.,.97,.92,11.)
        end=hold.common(annulus)
        free=bounds(ring)[2]-bounds(end)[5]
        assert abs(hold.distToShape(ring)[0]-.125)<1e-5
        assert abs(free-.224)<1e-5
        slot_edge=min(x,314.-x,y-1.,281.-y)-1.0
        edge=slot_edge-.06-.04
        assert min(effective-4.6,reserve-.85,edge-.69)>0
        trials.append([key,x,y,round(engagement,6),round(effective,6),round(reserve,6),
                       round(free,6),round(slot_edge,6),round(edge,6)])
    emit('Fasteners','member x y engagement_mm usable_mm bottom_mm travel_left_mm '
         'edge_mm edge_min_mm',trials)
    output=[]
    for T in (20.,25.,30.):
        nominal=T/(.18*2.)
        t=1.42
        normal=nominal/(pi*t*t/4)
        shear=16*T/(pi*t**3)
        for leg in (.18,.35):
            # Bounding rectangular section of blade. Engaged material
            # starts at radius 0.35 and ends by 1.16 on each side.
            bearing=T/(leg*(1.16**2-.35**2))
            output.append([T,leg,round(nominal,4),round(normal,4),round(shear,4),
                           round(sqrt(normal**2+3*shear**2),4),round(bearing,4),
                           round(nominal/(2*.70*4.68),4)])
    emit('Blade','torque_Nmm blade_depth_mm screw_N axial_MPa shank_MPa combined_MPa '
         'slot_bearing_MPa side_tear_MPa',output)
