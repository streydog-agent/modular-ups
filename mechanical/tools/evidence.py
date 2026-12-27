"""Repeat fit, insertion, service and contact screens from saved DP2 geometry."""
import math,sys
from pathlib import Path
from assemble import D,ROOT,V,App,Part,bounds,write,rows,positive,box,capsule
from hardware import coils,Z

doc=App.openDocument(str(D.parent/'Source.FCStd'))
doc.recompute()
parts={o.Members:o.Shape for o in doc.Objects if o.TypeId=='Part::Feature'}
metadata={p['key']:p for p in rows(D/'Source.csv')}
assert parts.keys()==metadata.keys()
b={k:bounds(s) for k,s in parts.items()}
def near(a,c):return round(a.distToShape(c)[0],6)
pads_near={name:[(bounds(s),s) for s in parts[name].Solids] for name in ['DP2_Power_Lands','DP2_Control_Lands']}
def sep(a,c):return math.sqrt(sum(max(a[i]-c[i+3],c[i]-a[i+3],0)**2 for i in range(3)))
def gap(k,j):
    if j in pads_near:
        ds=sorted([(sep(q,b[k]),s) for q,s in pads_near[j]],key=lambda z:z[0])
        best=1e6
        for estimate,item in ds:
            if estimate>=best:break
            best=min(best,near(parts[k],item))
        return best
    return near(parts[k],parts[j])
def hit(p,k):
    return positive(bounds(p),b[k]) and p.common(parts[k]).Volume>1e-5
def save(file,header,items):
    write(D/(file+'.csv'),header+' status',[[*r,'HOLD'] for r in items])
    print(file,len(items),flush=True)
def trial(d,t):return [round(d,6),t,round(d-t,6)]
def center(r):return round(77-float(r['u']),6),round(107+float(r['v']),6)
def at(s):return tuple(round((a+c)/2,6) for a,c in zip(bounds(s)[:2],bounds(s)[3:5]))
def drill(r):
    x,y=center(r)
    return (x,y,float(r['drill']),float(r['depth']))

checks=[];reg=[];bad=[];on_card={}
def touch(k,j,n):
    q=gap(k,j)
    assert q<1e-5,(k,j,q)
    checks.append([k,j,n,q])
# Supplier top view -> B.Cu coordinates, 90 degrees -> right-handed station.
spec=rows(ROOT/'verification/magnetics/Terminals.csv')
points=rows(D/'Drills.csv')
lands=rows(D/'Lands.csv')
for r in [*coils,'C502']:
    key='DP2_'+r
    if r in coils:
        x,y=coils[r]
        expected={p['pin']:(round(x+float(p['y_down_mm']),6),round(y-float(p['x_right_mm']),6)) for p in spec}
    else:expected={'1':(60,152.5),'2':(60,142.5)}
    for pin,(x,y) in expected.items():
        hole,=[p for p in points if p['ref']==r and center(p)==(x,y)]
        _,_,w,h=drill(hole)
        support=pin.startswith('M')
        assert hole['pin']==('' if support else pin)
        lead,=[s for s in parts[key].Solids if at(s)==(x,y) and bounds(s)[5]>90.9]
        a,c,z,u,v,t=bounds(lead)
        size=(round(u-a,6),round(v-c,6))
        if r in coils:
            p,=[s for s in spec if s['pin']==pin]
            assert size==(float(p['lead_y_mm']),float(p['lead_x_mm']))
            assert (w,h)==(float(p['opening_y_mm']),float(p['opening_x_mm']))
            assert z==88.75 and abs(t-z-float(p['projection_nom_mm']))<1e-5
        else:assert size==(1.,1.) and z==84.9 and t==91.4
        # An OCC shape-to-shape distance captures blade corners at the round ends.
        side=box(x-4,y-4,88.9,8,8,1.6).cut(capsule(x,y,w,h,88,3))
        margin=near(lead,side)
        net='none';name=key+'_'+pin
        if support:
            assert abs(margin-.51)<1e-5
            assert not any(p['ref']==r and center(p)==(x,y) for p in lands)
        else:
            entries=[p for p in lands if p['ref']==r and p['pin']==pin]
            assert {p['face'] for p in entries}=={'F.Cu','B.Cu'}
            net=entries[0]['net'].strip('/')
            assert all(p['net'].strip('/')==net and center(p)==(x,y) for p in entries)
            assert net==({'1':'CAP_P','2':'PGND'} if r=='C502' else {'1':'L'+r[-1]+'_IN','2':'SW'+r[-1]})[pin]
            assert abs(near(lead,parts[name+'_Wall'])-margin)<1e-5
            assert abs(margin-(.2 if r=='C502' else .77-math.hypot(.38,.26)))<1e-5
            for k,j in [(key,name+'_Solder'),(name+'_Solder',name+'_Wall'),(name+'_Wall','DP2_Power'),
                        (name+'_Wall','DP2_Power_Lands'),(name+'_Solder','DP2_Power_Lands')]:
                touch(k,j,net+' termination')
        on_card[r,pin]=(x,y,t,lead)
        reg.append([r,pin,net,x,y,z,*size,w,h,margin,round(t-90.49,6),round(t-.5-90.49,6) if r in coils else 'trim'])
        for q in [.15,.45]:
            vol=lead.translated(V(q,0,0)).common(side).Volume
            bad.append([r+'.'+pin,'finished opening',q,0,0,round(vol,7),'clash' if vol>1e-5 else 'clear'])
            assert (vol>1e-5)==(not support and q==.45)
save('Registration','part pin net X Y shoulder_Z blade_X blade_Y hole_X hole_Y nearest_wall_mm above_Cu_mm min_above_Cu_mm',reg)

for ref in coils:
    for leg in ['A','B']:
        keys=['MECH_Base','MP_'+ref+'_Bond'+leg,'MP_'+ref+'_Stand']
        for k,j in zip(keys,keys[1:]):touch(k,j,'arch attachment')
    keys=['MP_'+ref+'_Stand','MP_'+ref+'_Bed','DP2_'+ref,'MP_'+ref+'_Seat','DP2_Power']
    for k,j in zip(keys,keys[1:]):touch(k,j,'magnetic support')
for i in '01':
    keys=['DP2_C502','MP_Jacket','MP_Collar'+i,'MP_Bracket'+i,'MECH_Boards021']
    for k,j in zip(keys,keys[1:]):touch(k,j,'C502 to S30')
for a,j,n in [('MP_J589_Cu','MP_J589_Joint','power joint'),('MP_J589_Cu','MP_J562_Joint','control joint'),
              ('MP_J589_Lower','MECH_Base','floor'),('MP_J589_Lower','MP_J589_Jacket','retainer'),
              ('MP_M03','MECH_Power092','J553'),('MP_M03','MECH_Wiring005','R502.1'),
              ('MP_M03','W01_G05','guide'),('MP_M04','MECH_Wiring007','R502.3'),
              ('MP_M06','MECH_Power089','J552'),('MP_M06','W01_F563','J563 foot'),
              ('MP_M07','MECH_Power095','J554'),('MP_M07','MP_Logic0','K90011 allocation')]:
    touch(a,j,n)
for i in range(20,24):touch('MECH_Cooler0'+str(i),'MECH_Fan','fan post')
touch('MP_FanSeal','MECH_Fan','inlet seal')
touch('MP_FanSeal','MECH_Cooler019','inlet seal')
seal=parts['MP_FanSeal']
bearing=seal.Volume/1.05
assert abs(bearing-(39**2-math.pi*(18.8**2+4*2.1**2)))<1e-5
faces=[]
for k,dz in [('MECH_Fan',-.05),('MECH_Cooler019',.05)]:
    contact=seal.translated(V(0,0,dz)).common(parts[k]).Volume/abs(dz)
    assert abs(bearing-contact)<1e-5,(k,bearing,contact)
    faces.append([k,'nominal bearing',round(contact,5),'mm2'])
for h in [19.5,20.,20.5]:
    g=21.05-h
    # Select grade from the measured stack. A +/- .10 installed variation
    # would be excessive at the short-height end of the seal population.
    free=1.30 if h==20. else g/.8
    limit=min(.10,.08*free)
    for delta in [-limit,0,limit]:
        comp=100*(1-(g+delta)/free)
        assert 10<=comp<=30
        faces.append(['fan h '+str(h),'free %.5f installed %.5f'%(free,g+delta),round(comp,4),'percent'])
save('Inlet','target trial value units',faces)
for r in ('Q502','Q503','Q602','Q603'):
    touch('DP2_'+r,'MP_'+r+'_Upper','upper TIM')
    touch('MP_'+r+'_Upper','MP_Cap','stepped bridge')
for i in [1,2]:
    sw='MP_SW'+str(i)+'_'
    lg='MP_LEG'+str(i)+'_'
    for keys in [
        ['DP2_Power',*[lg+k for k in ('Copper','Mask','Bond','Tile','Top')],'MP_Cap'],
        ['DP2_Power',*[sw+k for k in ('Copper','Mask','Bond','Tile','Top')],'MP_Cap'],
        ['DP2_Power','MP_Q'+str(i+4)+'02_Film','MP_Q'+str(i+4)+'02_Lower','MP_Collector'],
        ['DP2_D50'+str(i+2),'MP_D50'+str(i+2)+'_Pad','MECH_Cooler']]:
        for k,j in zip(keys,keys[1:]):touch(k,j,'thermal path')
for name in ('MP_Collector','MP_Cap'):
    touch(name,name+'Bond','roof interface')
    touch(name+'Bond','MECH_Cooler','roof interface')
for i in range(35):
    root='MP_Root%02d'%i
    touch('MECH_Cooler',root,'fin bond')
    touch(root,'MP_Fin%02d'%i,'fin bond')
save('Contacts','first second role gap_mm',checks)

# The inset is measured against the intended pad. Contact alone does not prove
# that an enlarged fillet would be contained within that pad.
pads=[]
for ref,joint in [('J562','MP_J562_Joint'),('J589','MP_J589_Joint'),('J563','W01_F563'),
                   ('J552','MECH_Power090'),('J553','MECH_Power093'),('J554','MECH_Power096')]:
    r,=[p for p in lands if p['ref']==ref]
    u,v,w,h=[float(r[p]) for p in ('u','v','width','depth')]
    x,y=center(r) if r['board']=='Power' else (8+u,25+v)
    x0,y0,z0,x1,y1,z1=b[joint]
    inset=min(x0-x+w/2,x+w/2-x1,y0-y+h/2,y+h/2-y1)
    d=gap(joint,'DP2_'+r['board']+'_Lands')
    assert d<1e-5 and inset>0,(ref,d,inset)
    pads.append([r['board'],ref,r['net'],x,y,x0,y0,x1,y1,*trial(inset,.45),d])
save('Pads','board ref net x y x0 y0 x1 y1 inset_mm trial_mm residual_mm gap_mm',pads)

# Explicit near pairs. The 0.45 screen is a trial closure, not a specified tolerance.
critical=[]
def compare(k,j,why,close=.45):critical.append([k,j,why,*trial(gap(k,j),close)])
for k,j,why in [
    ('DP2_Power','MECH_Interfaces008','K501 body'),('DP2_Power','MECH_Interfaces009','K501 contacts'),
    ('DP2_Power','MP_Logic0','logic pocket'),('DP2_Power','MP_Logic1','logic pocket'),
    ('DP2_L502','MECH_Boards007','power ledge'),('DP2_L501','DP2_L502','winding cases'),
    ('DP2_L501','MECH_Frame001','rear rail'),('DP2_L502','MECH_Frame001','rear rail'),
    ('DP2_L501','MP_Jacket','to reservoir sleeve'),('DP2_L501','MP_M04','output force lead'),
    ('DP2_C502','MECH_Base','reservoir vent to floor'),('MP_Collar1','MECH_Frame001','insulated clamp'),
    ('MP_Collar1','MECH_Boards021','clamp adjacent to shunt support'),
    ('MP_Jacket','MP_M04','reservoir to output force lead'),
    ('MP_M04','MECH_Trunk001','output force lead'),
    ('MP_J589_Jacket','MP_Collar0','power input drop'),('MP_J589_Jacket','MECH_Trunk001','input drop'),
    ('MP_J589_Jacket','MP_M06','input to return'),('MP_J589_Jacket','DP2_Control','input to control'),
    ('MP_M03','MECH_Frame003','output force lead'),('MP_M03','DP2_D504','diode tail'),
    ('MP_M06','MECH_Boards006','shelf'),('MP_M06','MECH_Frame002','sidewall'),
    ('MP_M06','DP2_U611','legacy logic'),('MP_M06','DP2_U707','legacy logic'),
    ('MP_M06','DP2_Control','control edge'),('MP_M06','W01_W03','Kelvin lead'),
    ('MP_M06','W01_W04','Kelvin lead'),('MP_M06','MP_Collector','bus to T1'),
    ('MP_Collector','DP2_L501','under-board shoe'),('MP_Collector','DP2_L502','under-board shoe'),
    ('MP_Collector','DP2_D611','recess'),('MP_Collector','DP2_R621','recess'),
    ('MP_Collector','DP2_C518','passive'),('MP_Collector','DP2_C612','passive'),
    ('MP_Collector','MECH_Trunk','J105A termination'),('MP_Collector','MECH_Frame002','sidewall'),
    ('DP2_D504','DP2_R580','diode to resistor'),
    ('DP2_D504','DP2_C502_2_Solder','diode to cap'),
    ('DP2_R501','W01_W03','Q01 current shunt'),('DP2_R591','MECH_Cooler','R591 roof'),
    ('DP2_R592','MECH_Cooler','R592 roof'),('MECH_Fan','MECH_Cooler019','B1401 to grille'),
    ('MP_Skirt','DP2_Q502','skirt to mould'),('MP_Skirt','DP2_C509','upper ceramic bank')]:
    compare(k,j,why)
for i in (1,2):
    ref='L50'+str(i)
    for q in ('2','3'):compare('MP_'+('SW' if q=='2' else 'LEG')+str(i)+'_Tile','DP2_Q'+str(i+4)+'0'+q,'mould clearance')
    compare('MP_LEG'+str(i)+'_Tile','DP2_Power_Lands','high side to nearest numbered pad')
    compare('MP_LEG'+str(i)+'_Tile','DP2_'+ref+'_2_Solder','high side to switch solder')
    compare('MP_Skirt','DP2_'+ref+'_2_Solder','skirt edge to switch solder')
    for pin in '12':
        witness=parts['DP2_'+ref+'_'+pin+'_Solder']
        for m in ('M1','M2','M3','M4'):
            shaft=on_card[ref,m][-1]
            critical.append([ref+'.'+pin,ref+'.'+m,'solder to support',*trial(near(witness,shaft),.45)])
# Exact distances from each moving harness to the occupants inside the wing regions.
for index,keys in enumerate([['MP_M06'],['MP_M03','MP_M07']]):
    for k in keys:
        candidates=[q for q,row in metadata.items() if row['deck']=='Power' and q.startswith('DP2_')
                    and b[q][1]<107 and b[q][0]>=(55 if index else 8) and b[q][3]<(78 if index else 28)]
        assert candidates
        d,j=min((gap(k,j),j) for j in candidates)
        critical.append([k,j,'closest wing body',*trial(d,.45)])
# Supplied ±0.50 extension applies before assembly. Add .10 each for card
# thickness and seating, then .45 relative approach to the roof.
for (r,pin),(x,y,z,lead) in on_card.items():
    d=near(lead,parts['MECH_Cooler'])
    critical.append([r+'.'+pin,'MECH_Cooler','pin tip to roof',*trial(d,1.15 if r in coils else .65)])
    if not pin.startswith('M'):
        compare('DP2_'+r+'_'+pin+'_Solder','MECH_Cooler','witness to roof')
for i in (1,2):
    compare('MP_Q'+str(i+4)+'02_Lower','DP2_Power_Lands','insulator to adjacent pad')
    compare('MP_Q'+str(i+4)+'02_Film','DP2_Power_Lands','reverse film to adjacent pad')
save('Clearances','first other region exact_mm trial_mm residual_mm',critical)

# Substitution of supplier maxima. Test outward growth and whole-body registration
# separately from the lead fit and load-transferring surfaces.
risks=[]
for r,(x,y) in coils.items():
    block=box(x-8.485,y-27.43/2,65,16.97,27.43,23.75)
    for item in ['MECH_Frame001','MECH_Boards007','MP_Collector','MP_J589_Jacket','MP_M04','MP_Jacket']:
        d=near(block,parts[item])
        risks.append([r,item,'maximum body to obstacle',*trial(d,.45)])
    for hh in (22.73,23.24,23.75):
        # Select the dimension of the open arch. At each height the bed is .80.
        arch=88.75-hh-.80-9.20
        risks.append([r,'arch for '+str(hh),'required machined height',round(arch,5),0,round(arch,5)])
for item,k,d,t in [
    ('AGP','lead corner','slot corner radial allowance',.15),
    ('AGP','tip above solder','short lead plus .1 each for thickness and seat',.20),
    ('C502','lead radius','1.05 wire and pitch 9.92..10.08 plus .10 registration',.14),
    ('C502','lead radius','1.05 wire and pitch 9..11',.50),
    ('fan','grille','20.5 height on new posts',.50),
    ('fan','grille','20.5 height plus bracket and cover motion',.95),
    ('fin','air gap','two .05 edge and two .10 opposing placement errors',.30),
    ('bed','compression','1.00 free against 0.80 installed and unmatched height',.51),
    ('bed','compression','1.00 free against 0.80 installed and matched height',.12),
    ('upper TIM','compression','0.40 free, 0.30 installed, assumed scatter',.15)]:
    margin={'AGP':reg[0][10] if k=='lead corner' else .68,'C502':.175,'fan':gap('MECH_Fan','MECH_Cooler019'),
            'fin':70.9/34-.5,'bed':.20,'upper TIM':.10}[item]
    risks.append([item,k,d,*trial(margin,t)])
save('Stacks','part stack description nominal_mm adverse_mm residual_mm',risks)
for key,other,shift in [
    ('MP_M06','MP_Collector',V(.45,0,0)),('MP_M06','MECH_Frame002',V(-.45,0,0)),
    ('MP_M06','DP2_U611',V(0,0,.45)),('DP2_R580','DP2_D504',V(-.45,0,0)),
    ('MP_Collector','DP2_D611',V(0,-.45,0)),
    ('MP_Collector','DP2_C518',V(0,-.45,0)),('MP_Collector','DP2_C612',V(0,-.45,0)),
    ('MECH_Fan','MECH_Cooler019',V(0,0,.50)),('MECH_Fan','MECH_Cooler019',V(0,0,.95)),
    ('MECH_Fan','MECH_Cooler019',V(0,0,1.10))]:
    v=parts[key].translated(shift).common(parts[other]).Volume
    bad.append([key,other,*shift,round(v,7),'clash' if v>1e-5 else 'clear'])
assert bad[-1][-1]=='clash' and all(r[-1]=='clear' for r in bad[-10:-1])
save('Adverse','moving fixed dx dy dz common_mm3 result',bad)

# Probe access, housing drivers and sampled S05 lift. Assume the thermal
# hardware has released from S05 before lifting it. No pin force model.
access=[]
def gauge(k,stage,tool,include):
    box0=bounds(tool)
    blocked=[r for r in parts if include(r) and positive(box0,b[r]) and hit(tool,r)]
    access.append([k,stage,*box0,len(blocked),' '.join(blocked)])
    return blocked
for (r,pin),(x,y,z,lead) in on_card.items():
    k=r+'.'+pin
    tool=Part.makeCylinder(.70,39,V(x,y,z))
    assert not gauge(k,'populated loose power card',tool,lambda q:metadata[q]['deck']=='Power')
    gauge(k,'closed',tool,lambda q:True)
for ref in ('J589','J562'):
    p,=[p for p in pads if p[1]==ref]
    x,y=p[3:5]; z=88.85 if ref=='J589' else 13.95
    tool=Part.makeCylinder(.70,35,V(x,y,z),-Z)
    assert not gauge(ref,'loose before link',tool,lambda q:metadata[q]['deck']==p[0])
    gauge(ref,'closed',tool,lambda q:True)
housing=App.openDocument(str(ROOT/'mechanical/parts/source/Assembly.FCStd'))
tools={o.Name:o.Shape for o in housing.Objects if o.Name.startswith('TOOL_')}
assert len(tools)==8
for name,t in tools.items():
    assert not gauge(name,'driver against DP2 changes',t,lambda r:r.startswith(('MP_','DP2_','AX_')))
App.closeDocument(housing.Name)
save('Access','target stage x0 y0 z0 x1 y1 z1 hits keys',access)
service=[]
moving={k for k,r in metadata.items() if r['deck'] in ('Cooler','Fan','Fan supply')}
fixed={k for k,r in metadata.items() if k not in moving and r['deck']!='Fasteners'}
for z in (.10,.5,1,3,8,15,24,40):
    count=0;hits=[]
    for k in sorted(moving):
        bb=tuple(a+(z if j%3==2 else 0) for j,a in enumerate(b[k]))
        for j in fixed:
            if not positive(bb,b[j]):continue
            count+=1
            if parts[k].translated(V(0,0,z)).common(parts[j]).Volume>1e-5:hits.append(k+'/'+j)
    service.append([z,len(moving),len(fixed),count,len(hits),' '.join(sorted(hits))])
save('Lift','Z_lift_mm moving fixed candidates hits keys',service)
assert not any(p[4] for p in service)
# Load targets at a 30 g sensitivity, no allowable adhesive or lead load is assumed.
# The foot group section modulus is the worse axis of two 3 x 24 strips on 12 pitch.
# Include a stand inertia allowance from actual arch volume at 2.70 g/cm³.
loads=[]
for ref in coils:
    stand=parts['MP_'+ref+'_Stand']
    stand_mass=stand.Volume*2.70e-6
    zbar=stand.Solids[0].CenterOfMass.z
    for g in (1,10,30):
        force=.037*g*9.80665
        pedestal=stand_mass*g*9.80665
        bending=(77.13-9)*force+(zbar-9)*pedestal
        modulus=min((2*(24*3**3/12+72*6**2))/7.5,2*(3*24**3/12)/12)
        loads.append([ref,g,round(stand_mass*1000,4),round(force,5),round(force/360,5),
                      round((force+pedestal)/144,5),round(bending,4),round(bending/modulus,5)])
save('Supports','part acceleration_g arch_mass_g winding_N bed_mean_MPa foot_mean_MPa overturn_Nmm edge_bending_MPa',loads)
App.closeDocument(doc.Name)
