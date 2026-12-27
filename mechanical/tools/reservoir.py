"""Upright C502 in the occupied source. Keep all 62 failed direct trials.

The assembly is a proposal against the frozen DP2 Power PCB and inductor
centres. Part dimensions, hot resistance and field approximations are in
Reservoir.md. No procurement, manufacture, electrical or service release.
"""
import argparse
import postwitness as tap
from dataclasses import replace
import math
from pathlib import Path
import subprocess
import sys

from assemble import D, App, Part, Piece, V, bounds, box, capsule, positive, rows
from hardware import join
from fitcheck import FIT, REOPEN, Scene, load_source, readback, report, save

MODEL = D.parent/'Reservoir.FCStd'
Y = 147.80       # can centre, independent of the unchanged board holes
Z = 19.00        # terminal plane, leads point down
T = .40          # C11000 annealed strip
W = 16.00        # developed width before trimming tongues
GAP = .40        # bonded interlayer
R = 2.80         # outside foil centreline
CX, CZ1, CZ2 = 52.4, 15., 83.4
RIB = 54.5       # start of narrow terminals
REMOVED = ('DP2_C502','MP_Collar0','MP_Collar1','MP_Bracket0','MP_Bracket1','MP_Jacket','MP_Vent')
NETS = ((1,'CAP_P',1,'DA7038'), (2,'PGND',-1,'A56130'))


def regressions(stock,record):
    s={k:p.shape for k,p in stock.items()}
    b={k:bounds(q) for k,q in s.items()}
    # Retain other objects. Remove only the reservoir's component, its local
    # clamp, protective jacket, vent exclusion and solder. Each remedy first
    # needs a free case and vent volume, before wires, insulation and support.
    def retain(k):
        return not k.startswith(('DP2_C502','MP_Collar','MP_Bracket','MP_Jacket','MP_Vent'))
    def clash(q):
        a=bounds(q)
        return [k for k in sorted(s) if retain(k) and positive(a,b[k]) and s[k].common(q).Volume>1.e-5]
    def body(z,axis):
        v=V(60,147.5,z)
        if axis=='Z':
            case=box(55.75,135.25,z,8.5,24.5,54.3)
            vent=box(55.75,142.5,z+54.3,8.5,10,2.6)
        else:
            # Nominal 6.5 from lead axis to terminal plane. For +/- Y even
            # the pad pair would have to rotate. No lead routing credited.
            case=box(66.5,135.25,z-4.25,54.3,24.5,8.5)
            vent=box(120.8,142.5,z-4.25,2.6,10,8.5)
            for q in [case,vent]:q.rotate(v,V(0,0,1),{'X+':0,'X-':180,'Y+':90,'Y-':-90}[axis])
        return join(case,vent)
    trials=[]
    for axis in ('Z','X-','X+','Y+','Y-'):
        # First try front-mounted straight, then 90-degree orientations. Sweep
        # the most promising forward direction below the board, allowing the
        # lead length and inductance constraint to be relaxed for this screen.
        levels=[94.5] if axis=='Z' else list(range(82,24,-1)) if axis=='Y-' else [82]
        for z in levels:
            shape=body(z,axis)
            hits=clash(shape)
            trials.append([axis,z,*bounds(shape),len(hits),' '.join(hits),'HOLD'])
    report(D/'ReservoirFit.csv','axis datum_Z x0 y0 z0 x1 y1 z1 clashes keys',[r[:-1] for r in trials],record)
    assert len(trials)==62 and all(r[8]>0 for r in trials)
    # Direct mechanical load path, independent from the two straight terminals.
    # Width of each collar-to-stay and stay-to-frame joint verified by seating area.
    def touch(a,c,vec):
        q=s[a].translated(V(*vec))
        return q.common(s[c]).Volume/V(*vec).Length
    for j in ('0','1'):
        for a,c,area,vec in [('MP_Collar'+j,'MP_Bracket'+j,75,(.05,0,0)),
                             ('MP_Bracket'+j,'MECH_Boards021',75,(.05,0,0)),
                             ('MP_Jacket','MP_Collar'+j,125,(.05,0,0))]:
            x=touch(a,c,vec)
            assert abs(x-area)<1.e-5,(a,c,area,x)
    # Interrogate the unclipped vent reach and the intervening axial space in the
    # installed orientation. A floor hit is real, despite the open axial path.
    vent=box(55,141.5,9,10,12,19)
    assert not clash(vent)
    assert abs(touch('MP_Vent','MECH_Base',(0,0,-1)) - 60)<1e-5
    reservoir=[]
    for name,a,c in [('vent to floor','DP2_C502','MECH_Base'),('sleeve to board','MP_Jacket','DP2_Power'),
                     ('lower collar to vent exclusion','MP_Collar0','MP_Vent'),('bracket separation','MP_Bracket0','MP_Bracket1')]:
        d=s[a].distToShape(s[c])[0]
        reservoir.append([name,round(d,5),'mm','HOLD'])
    for g,m in [(30,14),(50,18)]:
        force=m/1000*g*9.80665
        # Two coordinates 37.5 and 60.5, upper/lower. CG assumed at mid-case 57.75.
        ratio=(57.75-37.5)/23
        for kind,share in [('two-support peak',ratio),('single-support sensitivity',1.)]:
            load=force*share
            for result,val,unit in [('reaction',load,'N'),('mean stress at 75 mm2',load/75,'MPa'),
                                   ('mean stress at half engagement',load/37.5,'MPa'),
                                   ('offset moment at S30',load*8.15,'Nmm')]:
                reservoir.append([str(m)+'g at '+str(g)+'g '+kind+' '+result,round(val,5),unit,'HOLD'])
    report(D/'ReservoirSupport.csv','feature value units',[r[:-1] for r in reservoir],record)


def direct_taps(add,parts):
    """P38 two separate low-force tabs per post on the can side of the fold.

    Real contacts and support envelopes on a stamped leadframe. The four
    rear pins are individually current limited. No common case connection.
    """
    copper=[]
    for i,net,side,color in NETS:
        y=Y+5*side
        for j,depth in enumerate(tap.LAYER):
            # Direct pass-through lugs around each straight terminal. Centre
            # the lug on the actual free lead, no bending of wire at the seal.
            x=(66.0 if i==1 else 69.30) if j==0 else (60 if i==1 else 63)
            lug=[tap.eye(y,depth,x==60)]
            if x==60:
                lug.append(box(x-.4,y+2.45,depth,.8,157.60-y-2.45,.20))
            else:
                lug.extend([box(62.45,y-.4,depth,x-62.45,.8,.20),
                            box(x-.4,y-.4,depth,.8,157.60-y,.20)])
            if j==0 and i==2:
                lug.append(box(64.5, Y-5.40, depth,3.5,2.95,.20))
            if j==0 and i==1:
                lug.append(box(66,152.4,depth,2.45,1.10,.20))
            lug.append(box(x-.95,156.1,depth,1.90,1.10,.20))
            tongue=join(*lug)
            fill=tap.fillet(y,depth,parts['CR_Lead'+str(i)].shape)
            # Additional gold landing at the bottom of a dry well. 3.4 mm
            # body in Y, allow solder under end caps. No exposed metal lip.
            blade=join(box(x-.95,159.4,depth,1.90,1.10,.20),
                       box(x-.40,160.3,depth,.80,1.70,.20),
                       Part.makeCylinder(.62,.55,V(x,161.9,depth+.10),V(0,1,0)))
            rlim=box(x-.9,156.6,depth+.20,1.8,3.40,.9)
            key=('P' if i==1 else 'N')+('A' if not j else 'B')
            add('Fill'+key,'Witness',f'{key}   /   annulus and two fillets',fill,'B7C3CB','P33')
            copper.append(fill)
            for label,s,description,tint in (
                ('Lug',tongue,net+' stamped sense lug',color),
                ('Probe',blade,net+' recessed test pin','CDA350'),
                ('Limit',rlim,'47k 1206 sense limit','314953')):
                add(label+key,'Witness',f'{key}   /   {description}',s,tint,'P38')
                copper.append(s)
    # The NC element must be on the can side too. No PCB. A small folded
    # stamped carrier holds the SMD PhotoMOS at the right edge of the can.
    # Recommended pads 1.50 x 1.90, pitch 2.54, row offset 8.30.
    bridge=join(box(64.5,149.95,15.25,3.95,1.6,.20),
                box(68.25,150.15,15.45,.20,.8,2.65),
                box(68.25,149.8,18.10,.20,1.5,1.9))
    post=join(box(68.25,152.69,15.45,.20,.8,2.65),
              box(68.25,152.34,18.10,.20,1.5,1.9))
    add('Mid','Witness','K90007 to R90169   /   CAN_BLEED',bridge,'CB9057','P38')
    add('Post','Witness','K90007   /   CAP_P',post,'C57153','P38')
    # Upper pads for LED. Lower mid-terminal and both LED terminations
    # are kept distinct through the three insulated exits to the harness.
    for i,(y,z,k) in enumerate(((150.55,19.05,'MID'),(150.55,27.35,'LED1'),
                                (153.09,27.35,'LED2'))):
        if i:
            pad=box(68.25,y-.75,z-.95,.20,1.5,1.90)
            add('Pad'+k,'Witness','K90007   /   '+k+' pad',pad,'DDB05E','P38')
            copper.append(pad)
        core=Part.makeCylinder(.18,2.20,V(68.45,y,z),V(1,0,0))
        sleeved=Part.makeCylinder(.52,2.20,V(68.45,y,z),V(1,0,0)).cut(core)
        add('Exit'+k,'Witness',k+'   /   control or witness exit',core,'F59833','P41')
        add('Skin'+k,'Witness',k+'   /   insulated departure',sleeved,'3E6568','P41')
        copper.extend((core,sleeved))
    copper.extend((post,bridge,*tap.relay(add)))
    bleed=box(64.55,Y-3.25,15.45,3.4,6.5,1.0)
    add('Bleed','Witness','R90169   /   8k2 NC bleed   /   CRCW25128K20FKEG',bleed,'21B4AC','P39')
    # Encapsulate the sense tabs without covering either seal. Rear flange
    # passes through the modified S02. Full dielectric between the wells.
    body=join(box(63.8,141,14.90,6.85,12.7,2.45),box(58.4,153.7,14.90,12.25,6.8,2.45),
              box(58.4,160.5,13.65,12.25,6.5,4.8),box(61.50,141,14.90,2.3,12.7,2.45))
    for i in (1,-1):
        y=Y+5*i
        body=body.fuse(box(58.4,y-1.55,14.35,5.40,4.75 if i==1 else 3.10,1.85))
        body=body.cut(Part.makeCylinder(tap.DIE,3,V(60,y,14)))
        # Keep all material under a R3.35 boss relief, Z16.20.
        body=body.cut(Part.makeCylinder(3.35,3,V(60,y,16.20)))
    for x,z in [(60,15.95),(63,15.95),(66,15.35),(69.30,15.35)]:
        body=body.cut(Part.makeCylinder(.95,6,V(x,162.45,z),V(0,1,0)))
    body=body.fuse(box(68.25,149.38,17.35,1.18,4.76,11.40))
    for q in [*copper,bleed]:
        body=body.cut(q)
    add('Cowl','Witness','Dry probe block, encapsulated barrier and flange',
        body.removeSplitter(),'1C536F','P40')
    # Encapsulant is cast around the measured wires after inspection.
    # No premolded neck closes down onto a lead or its feedthrough.
    for i,_,side,_ in NETS:
        y=Y+side*5
        cast=Part.makeCylinder(tap.DIE,tap.CAP-10.70,V(60,y,10.70))
        for key in ('Lead','Joint','Foil'):
            cast=cast.cut(parts['CR_'+key+str(i)].shape)
        for j in (('PA','PB') if i==1 else ('NA','NB')):
            for k in ('Lug','Fill'):
                cast=cast.cut(parts['CR_'+k+j].shape)
        add('Cast'+str(i),'Witness','Compliant post encapsulation • no seal contact',
            cast.removeSplitter(),'486A78','P40')
    return box(58.40,160.50,13.65,12.25,7,4.80)



def build(stock):
    """Replace only the inverted assembly and its rear exit. Keep Power PTHs."""
    # Keys local to one source. Legacy solder, wall and pads remain.
    new = {}
    def add(id, family, label, shape, color, stock_id=''):
        k = 'CR_'+id
        assert k not in new and k not in stock and shape.isValid() and len(shape.Solids),id
        new[k] = Piece('Source1',family,k,label,color,shape,stock_id)
        return shape

    # Rotate the actual seven-solid e-CAD body about the pitch axis. The
    # two trimmed leads get individual lengths. Do not mirror the terminals.
    orig=stock['DP2_C502'].shape.copy()
    orig.rotate(V(60,147.5,84.9),V(0,1,0),180)
    orig.translate(V(0,Y-147.5,Z-84.9))
    case,mark,vent,plus,l1,minus,l2 = orig.Solids
    assert bounds(case)==(55.75,Y-12.25,Z,64.25,Y+12.25,Z+54.3)
    assert abs(bounds(vent)[5]-Z-56.9)<1e-6
    add('Can','Cell','C502   /   APL90A821LH080 maximal body',case,'037E81','APL90A821LH080')
    add('Mark','Cell','Positive mark',mark,'FCE49C')
    add('Vent','Cell','Pressure relief   /   keep open',vent,'C5D3D9')
    # The old e-CAD package shows lead cylinders buried inside collars.
    # End each visible shank at the actual exterior shoulder face, then
    # retain its feedthrough inside the boss by boring the boss explicitly.
    for i,(boss,wire) in enumerate(((plus,l1),(minus,l2)),1):
        cy=Y+(5 if i==1 else -5)
        assert abs(wire.CenterOfMass.y-cy)<1e-5
        add('Boss'+str(i),'Cell',f'Feedthrough {i}',boss.cut(
            Part.makeCylinder(.50,5,V(60,cy,Z-4))),'2B4252')
    add('Wrap','Restraint','P5 open insulation, both ends exposed',
        box(55.5,Y-12.5,Z,9,25,54.3).cut(box(55.75,Y-12.25,Z-.5,8.5,24.5,56)),
        'DACDA6','P5')
    for i,z in enumerate((35,58),1):
        add('Band'+str(i),'Restraint',f'P6 band {i}   /   select by measured can',
            box(54.75,Y-13.25,z,10.5,26.5,5).cut(box(55.5,Y-12.5,z-.5,9,25,6)),
            'F59340','P6')
        add('Stay'+str(i),'Restraint',f'P7 stay {i}   /   to S30',
            box(65.25,Y-7.5,z,2.90,15,5),'D4C399','P7')
        add('Tie'+str(i),'Restraint',f'Insulating riser tie {i}   /   to collar',
            box(CX-R+2*T+GAP-T/2+.25,Y-7,z,
                54.75-(CX-R+2*T+GAP-T/2+.25),14,5),'D4C399','P35')

    def u_layer(ro,ri,width):
        # Concentric radiused bends on both ends. Constant thickness through
        # the bend, open at +X. Tangencies at CZ1, CZ2 and CX.
        def bend(rad,extra):
            s=box(CX-rad,Y-width/2-extra,CZ1-rad,
                  63-CX+rad+extra,width+2*extra,CZ2-CZ1+2*rad)
            edges=[e for e in s.Edges if e.BoundBox.YLength>width-.01
                   and e.CenterOfMass.x<CX]
            assert len(edges)==2
            return s.makeFillet(rad,edges)
        return bend(ro,0).cut(bend(ri,.1)).removeSplitter()

    films=[]
    for i,net,side,color in NETS:
        r=R-(i-1)*(T+GAP)
        zb,zt=CZ1-r,CZ2+r
        cy,py=Y+5*side,147.5+5*side
        term=box(RIB,cy-3,8,9,6,85)
        foil=u_layer(r+T/2,r-T/2,W)
        cut=box(RIB,130,8,12,35,85).cut(term)
        foil=foil.cut(cut).removeSplitter()
        films.append(foil)
        # Slot for the lead at free measured pitch, round upper brazed stud.
        slot=capsule(60,cy,1.70,2.90,zb-1,2)
        stud=Part.makeCylinder(.5,91.4-(zt-T/2),V(60,py,zt-T/2))
        foil=foil.cut(slot).cut(stud).removeSplitter()
        add('Foil'+str(i),'Pair',f'C502.{i}   /   {net} folded copper',foil,color,'P31')
        add('Stud'+str(i),'Pair',f'{net}   /   brazed board pin',stud,'DCA46E','P32')
        ztip=zb-1.10
        shank=Part.makeCylinder(.50,Z-ztip,V(60,cy,ztip))
        add('Lead'+str(i),'Cell',f'C502.{i} straight, trim to {Z-ztip:.2f} mm',shank,'CDD9D6')
        joint=join(capsule(60,cy,1.7,2.9,zb-T/2,T),
                   capsule(60,cy,2.4,3.6,zb-T/2-.45,.45)).cut(shank)
        add('Joint'+str(i),'Pair',f'{net}   /   lower fillet witness',joint,'B7C3CB','P33')
        bottom=box(54.9,cy-3.4,10.70,8.5,6.8,3.65)
        bottom=bottom.cut(foil).cut(Part.makeCylinder(tap.DIE,5,V(60,cy,10))).cut(joint)
        top=box(54.9,cy-3.4,84.35,8.5,6.8,2.65).cut(foil).cut(stud)
        add('Seal'+str(i),'Restraint',f'{net}   /   local dielectric boots',
            Part.makeCompound([bottom,top]),'225677','P34')
    # Encapsulated cable including interleaf and protected edges. Split the
    # tongues at X54.5, before the two individual insulating end boots.
    jacket=u_layer(R+T/2+.25,R-1.5*T-GAP-.25,W+.5)
    jacket=jacket.cut(box(54.9,130,8,12,35,85))
    for q in films:
        jacket=jacket.cut(q)
    add('Insulator','Pair','Broadside dielectric, edges and interleaf',jacket.removeSplitter(),
        '2785A5','P36')

    # S02 only. Rear opening sits beneath the roof. A three-sided insulating
    # deflector has 6.45 axial air above the *maximum* safety vent. Terminate
    # it flush with the outside face. No screen, tape or clamp over the vent.
    outer=box(53.75,140,76.40,12.5,27,6.70)
    inner=box(54.5,140.75,76.00,11,28,6.35)
    scoop=outer.cut(inner)
    outlet=box(53.75,158.25,76.40,12.5,10,6.70)
    rail=stock['MECH_Frame001'].shape
    socket=direct_taps(add,new)
    machined=rail.cut(outlet).cut(socket).removeSplitter()
    assert machined.isValid() and len(machined.Solids)==1 and machined.Volume<rail.Volume
    new['MECH_Frame001']=replace(stock['MECH_Frame001'],shape=machined,
                                 title='S02   /   rear exit below roof')
    add('Shield','Exhaust','Dielectric deflector   /   rear exit +Y',
        scoop,'A6C8CF','P37')
    return new


def assembled(stock):
    new=build(stock)
    parts={k:p for k,p in stock.items() if k not in REMOVED}
    assert len(parts)==len(stock)-len(REMOVED) and set(parts)&set(new)=={'MECH_Frame001'}
    return parts|new, new


def groups(p):
    if p.key=='MECH_Frame001':
        return ('Rear rail',(0,1,0))
    if p.key.startswith(('DP2_L50','MP_L50')):
        return ('Direct windings',(-1,0,0))
    if not p.key.startswith('CR_'):
        return ('Fixed neighbours',(0,0,1))
    return {'Pair':('Folded pair',(-.45,0,0)),
            'Cell':('C502 body',(0,0,0)),
            'Restraint':('Clamps and dielectric',(.70,0,0)),
            'Exhaust':('Deflector',(0,.5,.5)),
            'Witness':('Discharge and test',(.5,0,-.5))}[p.family]


def detail(parts,new):
    keys=['DP2_Power','DP2_D503','DP2_D504','MP_M04','MP_J589_Lower',
          'MP_J589_Jacket','MP_J589_Cu','MECH_Boards021','MECH_Boards001']
    keys += [k for k in parts if k.startswith(('DP2_L50','MP_L50','DP2_C502_'))]
    return list(new.values())+[parts[k] for k in keys]


def electrical(parts,record):
    """Use conductor centre lines. Bounds exclude PCB and intrinsic device ESL."""
    # At low frequency include uniform field penetration inside both planes.
    # C11000 nominal 100 % IACS, lengths in mm, resistances in milliohms.
    paths=[]
    for i,net,side,_ in NETS:
        r=R-(i-1)*(T+GAP)
        zb,zt=CZ1-r,CZ2+r
        broad=CZ2-CZ1+math.pi*r+2*(RIB-CX)
        tips=2*(60-RIB)
        pins=Z-zb+89.7-zt
        pin=parts[f'CR_Stud{i}'].shape
        lead=parts[f'CR_Lead{i}'].shape
        pads=[p for p in rows(D/'Lands.csv') if p['ref']=='C502' and int(p['pin'])==i]
        assert len(pads)==2 and {q['face'] for q in pads}=={'F.Cu','B.Cu'}
        assert all(q['net'].strip('/')==net and float(q['drill'])==1.4 for q in pads)
        assert abs(pin.CenterOfMass.x-77+float(pads[0]['u']))<1e-6
        assert abs(pin.CenterOfMass.y-107-float(pads[0]['v']))<1e-6
        assert abs(lead.CenterOfMass.y-Y-side*5)<1e-6
        paths.append([i,net,60,round(Y+side*5,3),Z,60,147.5+side*5,89.7,
                      round(broad,5),round(tips,5),round(pins,5)])
    report(D/'ReservoirPaths.csv','pin net can_x can_y can_z Power_x Power_y Power_z web_mm tabs_mm pins_mm',paths,record)
    loops=[]
    for name,temp,thickness,width,post,extra,joint in (
            ('nominal',20,T,W,1.,0.,0.), ('hot',105,T,W,1.,0.,.1),
            ('adverse',125,.36,15.8,.95,1.,.2), ('degraded joints',125,.36,15.8,.95,1.,.6)):
        rho=.017241*(1+.00393*(temp-20))
        web=sum(p[-3] for p in paths)
        tip=sum(p[-2] for p in paths)
        pins=sum(p[-1]+extra for p in paths)
        rs=rho*web/(thickness*width)
        rt=rho*tip/(thickness*(width-10))
        rp=rho*pins/(math.pi*post**2/4)
        total=rs+rt+rp+6*joint
        loops.append([name,temp,thickness,width,post,joint,
                      *[round(f,6) for f in (rs,rt,rp,rs+rt+rp,total,5-total,
                                             total*8.506**2/1000)]])
    report(D/'ReservoirCopper.csv',
           'case C thickness_mm width_mm post_d_mm joint_mOhm web_mOhm tabs_mOhm pins_mOhm Cu_mOhm loop_mOhm remaining_of_5mOhm W_at_8_506A',loops,record)
    fields=[]
    for name,gap,width,radius,pitch,posts in (
            ('plane skin limit',.4,16,1.5,10,1),
            ('uniform foil current',.4+2*T/3,16,1.5,10,1),
            ('adverse fan-out',.50+.8/3,15.8,.5,11,.95)):
        # L' = mu0*h/w for paired planes and mu0/pi*acosh(D/2r)
        # for round pair. nH/mm. Circular tab-equivalent radius is a
        # sensitivity, not a conversion of physical rectangular cross section.
        slab=.4*math.pi*gap/width*web/2
        tabs=.4*math.acosh(pitch/(2*radius))*tip/2
        posts_L=.4*math.acosh(pitch/posts)*sum(p[-1] for p in paths)/2
        total=slab+tabs+posts_L
        fields.append([name,round(gap,6),width,radius,pitch,posts,
                       *[round(f,6) for f in (slab,tabs,posts_L,total,
                                               2*math.pi*1e5*total*1e-6,total*10e-3)]])
    report(D/'ReservoirField.csv',
           'case effective_h_mm width_mm tab_r_mm pitch_mm post_d_mm web_nH tabs_nH pins_nH loop_nH X_mOhm_at_100kHz V_at_10A_per_us',fields,record)
    monitors=[]
    for case,res,inj in [('NC nominal',8200,0),('NC upper',8200*1.03+50,0),
                         ('NC injection',8200*1.03+50,50e-6), ('NC failed open',math.inf,0)]:
        v=52.5 if math.isinf(res) else inj*res+(52.5-inj*res)*math.exp(-60/(res*.0011316))
        monitors.append([case,res,inj*1e6,round(v,6),round(.5*.0011316*v*v*1e3,6),
                         'refuse' if v>=.5 else 'voltage only'])
    assert monitors[2][-1]==monitors[3][-1]=='refuse'
    report(D/'ReservoirDrain.csv','case R_ohm injected_uA at60s_V mJ voltage_screen',monitors,record)


def supports(parts,record):
    s={k:p.shape for k,p in parts.items()}
    f=[]
    copper_g=sum(s[f'CR_Foil{i}'].Volume+s[f'CR_Stud{i}'].Volume for i in (1,2))*.00896
    # Deflector and service socket mount at the rail. Charge copper, clamps
    # and wire terminations to the stays; do not credit either can lead.
    for j in (1,2):
        for key1,key2,target in [('Wrap','Band'+str(j),125),('Band'+str(j),'Stay'+str(j),75),
                                 ('Stay'+str(j),'S30',75),('Tie'+str(j),'Band'+str(j),70)]:
            a=s['CR_'+key1]
            b=s['MECH_Boards021' if key2=='S30' else 'CR_'+key2]
            area=a.translated(V(.02,0,0)).common(b).Volume/.02
            assert abs(area-target)<1e-4,(key1,key2,area)
    for accel,mass,extra in ((20,14,6),(30,14,6),(50,18,9)):
        mass_total=mass+copper_g+extra
        # Centroid estimate with 1.5 mm vertical uncertainty and moments
        # referred to the S30 support plane. Single-support case is adverse.
        zcg=(mass*(Z+53.8/2)+copper_g*(CZ1+CZ2)/2+extra*48)/mass_total
        ratio=max((60.5-zcg+1.5)/23,(zcg-37.5+1.5)/23)
        total=mass_total*accel*.00980665
        moment=accel*.00980665*(mass*8.15+(copper_g+extra)*(68.15-49.15))
        pressure=2*mass*accel*.00980665/(.25*4*5*23.5)
        for name,factor in (('two stays',ratio),('one stay',1.0)):
            force=total*factor
            f.append([name,accel,mass,round(copper_g,5),extra,*[round(v,5) for v in (
                     zcg,force,force/75,force/37.5,moment*factor,pressure)]])
    report(D/'ReservoirLoad.csv',
           'case accel_g can_g Cu_g extra_g CG_z_mm peak_N mean_MPa half_MPa offset_Nmm grip_trial_MPa',f,record)


def access(parts,new,scene,record):
    s=scene.shapes
    checks=[]
    def test(name,q,clearance,skip=(),touch=()):
        (gap,k),seats,hits=scene.probe(q,skip)
        assert not hits and set(seats)==set(touch),(name,seats,hits)
        assert gap>clearance,(name,gap,k)
        checks.append([name,*bounds(q),k,round(gap,6),clearance,round(gap-clearance,6),' '.join(seats)])
    # Open relief, including the transition to the rear. A second probe
    # reaches 44.8 beyond the exterior. Nothing may be stored in that jet.
    test('Axial vent corridor',box(55.4,141.8,75.9,9.2,12,6.0),.30,touch=['CR_Vent'])
    test('Rearward discharge corridor',box(55.4,141.8,76.95,9.2,70,4.95),.30)
    for x,z,key in [(60,15.95,'PB'),(63,15.95,'NB'),(66,15.35,'PA'),(69.3,15.35,'NA')]:
        test('Isolated pin '+key,Part.makeCylinder(.35,80,V(x,162.45,z),V(0,1,0)),.15,
             touch=['CR_Probe'+key])
    # Cell enters from the open side of the U before the rail, shield and
    # side stays. Raise 4.0, then descend through both slotted tabs. Test
    # conservative swept rectangular gauges, not just two endpoints.
    keep={'CR_Foil1','CR_Foil2','CR_Insulator','CR_Stud1','CR_Stud2'}
    loose=set(parts)-keep
    test('Side entry before potting',box(54.75,134.55,15.10,60,32.45,64.8),.35,loose)
    test('Can descent full-height sweep',box(54.75,134.55,19,10.5,26.5,60.9),.35,loose)
    test('Witness descent including cowl',box(58.4,141,14.35,12.25,19.5,18.40),.35,loose)
    for i,net,side,_ in NETS:
        y=Y+5*side
        test(net+' lower shank descent',Part.makeCylinder(.525,12,V(60,y,11.10)),
             .15,loose)
        # Lower joint from below with no floor, foot, fill or end potting.
        z=CZ1-R+(i-1)*(T+GAP)-T/2
        test(net+' underside solder tip',Part.makeCylinder(1.95,40,V(60,y,z-40)),.35,
             {k for k,p in parts.items() if p.family=='Base'} |
             {f'CR_{name}{i}' for name in ('Lead','Seal','Joint','Cast')},[f'CR_Foil{i}'])
        # Axial selective solder / jig approach on populated Power before
        # T10, roof and fan. Keep D503/D504 and all installed winding bodies.
        above={k for k,p in parts.items() if p.family!='Power'} | {
               f'DP2_C502_{i}_{n}' for n in ('Wall','Solder')} | {'DP2_Power','DP2_Power_Lands'}
        py=147.5+side*5
        test(net+' topside tool at PTH',Part.makeCylinder(1.25,40,V(60,py,90.49)),
             .20,above)
        # Before solder the full travel of the stud through the actual wall
        # stays on this axis. Do not count the post itself or its solder.
        keep={'DP2_Power','DP2_Power_Lands',f'DP2_C502_{i}_Wall','DP2_L501','DP2_L502',
              'DP2_D503','DP2_D504'}
        test(net+' pin through board from below',Part.makeCylinder(.525,15,V(60,py,76.4)),
             .125,set(parts)-keep)
    report(D/'ReservoirAccess.csv','check x0 y0 z0 x1 y1 z1 nearest gap_mm allowance_mm remaining_mm seat',
           checks,record)
    # Fixed direct contact chains. A shared terminal is still a single point
    # of failure. Neither these clearances nor this graph proves continuity.
    chains=[
        ('CR_Foil1','CR_Insulator','CR_Foil2'),('CR_Post','CR_Shoe3','CR_K90007','CR_Shoe4','CR_Mid','CR_Bleed','CR_LugNA'),
        ('CR_ExitMID','CR_Mid'), ('CR_ExitLED1','CR_PadLED1','CR_Shoe1','CR_K90007'),
        ('CR_ExitLED2','CR_PadLED2','CR_Shoe2','CR_K90007'),('CR_LugPA','CR_Post')]
    for i,net,_,_ in NETS:
        chains.append((f'CR_Lead{i}',f'CR_Joint{i}',f'CR_Foil{i}',f'CR_Stud{i}',
                       f'DP2_C502_{i}_Solder',f'DP2_C502_{i}_Wall'))
        for j in ('A','B'):
            key=('P' if i==1 else 'N')+j
            chains.append((f'CR_Lead{i}','CR_Fill'+key,'CR_Lug'+key,'CR_Limit'+key,'CR_Probe'+key))
    for chain in chains:
        for a,b in zip(chain,chain[1:]):
            assert s[a].distToShape(s[b])[0]<1e-6,(a,b)
    clear=[]
    def margin(name,d,allowed):
        clear.append([name,round(d,6),round(allowed,6),round(d-allowed,6),
                      'positive' if d-allowed>1e-5 else 'reject'])
    for a,b in [('CR_Band1','MP_J589_Jacket'),('CR_Wrap','MP_J589_Lower'),
                ('CR_Wrap','MP_M04'),('CR_Insulator','DP2_L501'),
                ('CR_Insulator','DP2_L502'),('CR_Cowl','W01_W04'),
                ('CR_Seal1','MECH_Base'),('CR_Cowl','CR_Boss1'),
                ('CR_K90007','CR_Wrap'), ('CR_Shield','CR_Seal2'),
                ('CR_Shield','MP_M04'), ('CR_Band2','MECH_Frame001'),
                ('CR_K90007','CR_Can'),('CR_Foil1','CR_Foil2'),
                ('CR_LugNB','CR_LugPA'),('CR_Stud1','DP2_D504')]:
        d=s[a].distToShape(s[b])[0]
        assert d>.20
        margin(a+' to '+b,d,.20)
        margin(a+' to '+b,d,.45)
    margin('Max overall vent to exit roof',82.35-bounds(s['CR_Vent'])[5],.35)
    margin('PTH radial low hole plus high pin',(1.35-1.05)/2,.10)
    margin('PTH radial unconstrained drift',(1.35-1.05)/2,.45)
    margin('Slot radial free pitch 9 to 11',(1.65-1.05)/2,math.hypot(.12,max(.5+.12-.55,0)))
    margin('Slot radial maximum pitch and loose fixture',(1.65-1.05)/2,
           math.hypot(.35,.5+.35-.55))
    margin('Board clamp pitch screening 10 plus or minus .08',.10,.04+.03)
    margin('Rigid tab pitch 9 to 11 without sorting',.10,.50)
    report(D/'ReservoirTolerance.csv','feature gap_mm approach_mm remaining_mm screen',clear,record)



def drawing(parts,record):
    from sections import Sheet, INK, BLUE, TEXT, AMBER, RULE
    sheet=Sheet('SOURCE     /     54     /     C502','Upright reservoir and folded return',
                'Station coordinates    ·    Power PTHs retained    ·    Rear exhaust and independent terminal witnesses')
    sx=lambda x: 93+(x-43)*7.2
    sy=lambda y: 622+(y-128)*7.2
    sz=lambda z: 929-z*7.2
    sheet.line(545,170,545,910,RULE)
    sheet.line(1037,170,1037,910,RULE)
    sheet.text(40,183,'A    /    Fold through positive post',19,INK,bold=True)
    sheet.text(40,210,'Y = 152.75    ·    +X to tail',15,TEXT)
    sheet.text(578,183,'B    /    Both terminals and relief',19,INK,bold=True)
    sheet.text(578,210,'X = 60.05    ·    +Y to rear',15,TEXT)
    keys=['DP2_Power','MECH_Frame001','MECH_Boards021']
    keys += [k for k in parts if k.startswith('CR_')]
    for k in keys:
        p=parts[k]
        if k not in ('DP2_Power','MECH_Frame001'):
            sheet.section(p.shape,'Y',152.75,sx,sz,'#'+p.color)
        if k not in ('DP2_Power','DP2_L501','MP_L501_Stand','MECH_Boards021'):
            sheet.section(p.shape,'X',60.05,sy,sz,'#'+p.color)
    # Add clipped PCB and base context using the same boolean sections.
    for section,axis,at,func in ((box(44,150,0,31,5,100),'Y',152.75,sx),
                                  (box(57,129,0,5,40,100),'X',60.05,sy)):
        for k in ('DP2_Power','MECH_Base'):
            sheet.section(parts[k].shape.common(section),axis,at,func,sz,'#'+parts[k].color)
    sheet.vdim(sz(75.9),sz(19),sx(79),sx(66),'56.9 maximum')
    sheet.vdim(sz(86.2),sz(12.2),sx(40),sx(49.6),'74.0 outer foil')
    sheet.vdim(sz(60.5),sz(37.5),sx(72.7),sx(68.15),'23.0')
    sheet.hdim(sx(55.75),sx(64.25),sz(96),sz(90),'8.5')
    sheet.text(sx(60.7),sz(47.4),'C502',16,'#ffffff','middle',True,-90)
    sheet.arrow(395,sz(77),sx(63),sz(79.5),AMBER)
    sheet.text(407,sz(77)+5,'Hood',15,AMBER)
    sheet.line(sx(68.5),sz(34),374,sz(34),TEXT)
    sheet.text(398,sz(34),'S30',16,INK,'middle',True)
    sheet.text(405,sz(26),'K90007',14,INK,'middle',True)
    sheet.line(sx(68),sz(25),360,sz(25),TEXT)
    sheet.text(390,sz(13),'Sense lugs',14,TEXT,'middle')
    sheet.line(sx(63),sz(15.45),345,sz(13)+2,TEXT)
    sheet.hdim(sy(142.8),sy(152.8),sz(1.15),sz(15.25),'10.0')
    sheet.hdim(sy(135.55),sy(160.05),sz(96),sz(90),'24.5 maximum')
    sheet.text(sy(147.8),sz(48),'APL90',22,'#ffffff','middle',True)
    sheet.text(sy(147.8),sz(44),'820 µF   /   80 V',16,'#ffffff','middle')
    sheet.text(sy(142.8),sz(24),'−',22,'#ffffff','middle',True)
    sheet.text(sy(152.8),sz(24),'+',22,'#ffffff','middle',True)
    sheet.arrow(sy(147.8),sz(75.75),sy(147.8),sz(79.35),AMBER,2.6)
    sheet.arrow(sy(147.8),sz(79.35),sy(177.5),sz(79.35),AMBER,2.6)
    sheet.text(sy(177.5),sz(82.5),'Exit +Y',16,AMBER,'end',True)
    sheet.arrow(sy(177.5),sz(15.95),sy(162.50),sz(15.95),BLUE)
    sheet.text(sy(177.5),sz(20),'Probe',15,BLUE,'end',True)
    sheet.text(1062,183,'Interface schedule',19,INK,bold=True)
    for j,(sub,a,b) in enumerate((
        ('01    Separate force posts','X60.0    ·    CAP_P Y152.5','PGND Y142.5    ·    Ø1.40 PTH'),
        ('02    Laminated C11000','0.40 × 16 web    ·    0.40 core','R2.8 / R2.0 at centre lines'),
        ('03    Exit below the PCB','6.45 above maximum vent','11.0 × 5.95 clear rear throat'),
        ('04    Direct NC branch','K90007 to R90169, 8.2 kΩ','Stamped carrier, no extra PCB'),
        ('05    Rear dry contacts','Y162.45    ·    4.55 recess','4 × 47 kΩ    ·    Ø0.70 probe'),
        ('06    Withdrawal limits','Open circuit or stale evidence','keeps the access lock closed'))):
        y=235+j*110
        sheet.text(1062,y,sub,16,BLUE,bold=True)
        sheet.text(1062,y+27,a,15,TEXT)
        sheet.text(1062,y+50,b,15,TEXT)
        sheet.line(1062,y+72,1396,y+72,RULE)
    sheet.finish(D.parent/'views/Reservoir.svg',record)


def run():
    if not __debug__:
        raise SystemExit('Use Python assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['record','verify','export'],nargs='?',default='verify')
    args=parser.parse_args()
    record=args.action=='record'
    if record:
        subprocess.run([sys.executable,'-B',__file__,'export'],check=True)
    stock=load_source()
    parts,new=assembled(stock)
    items=detail(parts,new)
    if args.action=='export':
        save(MODEL,items,groups,{'Rear rail','Fixed neighbours','Direct windings'},
             (58,147.5,49),108,(-22,78),tap.controls)
        return
    print('Upright C502 / physical interfaces',flush=True)
    report(D/'ReservoirReopen.csv',REOPEN,readback(MODEL,items,groups,tap.worksheet),record)
    electrical(parts,record)
    supports(parts,record)
    drawing(parts,record)
    tap.drawing(parts,record)
    scene=Scene(parts)
    access(parts,new,scene,record)
    tap.verify(scene,record)
    print('Upright C502 / assembly and adverse checks',flush=True)
    fit=scene.installed(new)
    tap.seats(fit)
    report(D/'ReservoirAssembly.csv',FIT,fit,record)
    report(D/'ReservoirAudit.csv','members changed probes_and_pairs common_tests distances hits',
           [[len(parts),len(new),scene.candidates,scene.booleans,scene.distances,0]],record)
    regressions(stock,record)
    print('Upright C502 / all',len(parts),'members,',len(new),'changes. HOLD',flush=True)


if __name__=='__main__':
    run()
