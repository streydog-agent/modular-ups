"""OCC contact, fit and access checks on the saved DP1 station, at rest only."""
import math,sys
from pathlib import Path
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
sys.path[:0]=[str(ROOT/'compact-kit'),str(ROOT/'studies/source-wiring')]
from model import V,App,Part,bounds,write,rows,positive
from loom import box,X,Y,Z
from hardware import SEAT,TOP,LINK,EDGE,coils,YC
def distance(a,b):
    return math.sqrt(sum(max(a[i]-b[i+3],b[i]-a[i+3],0)**2 for i in (0,1,2)))

doc=App.openDocument(str(D/'Source.FCStd'))
doc.recompute()
parts={o.Members:o.Shape for o in doc.Objects if o.TypeId=='Part::Feature'}
metadata={p['key']:p for p in rows(D/'Source.csv')}
assert parts.keys()==metadata.keys()
bounds_map={k:bounds(s) for k,s in parts.items()}
def near(a,b):return round(a.distToShape(b)[0],6)
def gap(k,j):return near(parts[k],parts[j])
def exact(p,item):
    return positive(bounds(p),bounds_map[item]) and p.common(parts[item]).Volume>1e-5

# Investigate close interfaces independently of the full assembly overlap check.
critical=[]
def test(a,b,note,trial=.45):
    q=gap(a,b)
    critical.append([a,b,note,q,trial,round(q-trial,5),'HOLD'])
for a,b,note in [
    ('MP_J591_Jacket','MP_J551_Jacket','phase 1 pair'),
    ('MP_J592_Jacket','MP_J590_Jacket','phase 2 pair'),
    ('MP_J591_Jacket','DP1_D503','diode lead'),
    ('MP_J591_Jacket','W01_M04','output bus'),
    ('MP_J592_Jacket','DP1_C525','passive'),
    ('MP_J592_Jacket','DP1_R628','passive'),
    ('MP_J590_Jacket','MP_M06','folded return'),
    ('MP_Collector','MP_M06','folded return'),
    ('MP_J589_Jacket','DP1_U501','driver clearance'),
    ('MP_J589_Jacket','DP1_Control','input return'),
    ('MP_J589_Jacket','DP1_R621','bias series resistor'),
    ('MP_J589_Jacket','MECH_Trunk','J105A keepout'),
    ('MP_J589_Upper','MECH_Trunk','bond against keepout edge'),
    ('MP_J562_Joint','MP_M06','return'),
    ('MP_M06','DP1_Control','floor run'),
    ('MP_M06','DP1_U611','legacy low pass'),
    ('MP_L501_Plate','MECH_Boards021','shunt seat'),
    ('MP_L502_SideL','MECH_Frame001','rear post'),
    ('MP_L502_Body','MECH_Frame001','rear rail'),
    ('MP_L501_2','W01_M04','tip to output'),
    ('MP_L501_Plate','MECH_Frame001','rear plate'),
    ('MP_L502_Plate','MECH_Frame001','rear plate'),
    ('MP_Collector','MECH_Boards011','collar gap'),
    ('MP_Collector','MECH_Frame002','sidewall gap'),
    ('MP_Guard','MECH_Cooler026','diode interface'),
    ('DP1_R501','W01_W03','nominal Q01 to pickup'),
    ('DP1_R591','MECH_Cooler','shunt top'),
    ('DP1_R592','MECH_Cooler','shunt top')]:
    test(a,b,note)
for p in rows(D/'Registration.csv'):
    if p['pin'][:1]=='M':continue
    ref=p['part'];pin=p['pin']
    k={('L501','1'):'591',('L501','2'):'551',('L502','1'):'592',('L502','2'):'590'}[ref,pin]
    for m in ('M1','M2','M3','M4'):
        test('MP_J'+k+'_Cu','MP_'+ref+'_'+m,'conductive edge to mounting pin')
        test('MP_J'+k+'_Toe','MP_'+ref+'_'+m,'solder to mounting pin')
# Q01 independent conservative exclusion, in station coordinates.
shunt=box(63-3.45,102.5-5.155,13.95-3.05,6.90,10.31,3.05).fuse(box(63-3.65,102.5-5.30,13.7,7.30,10.6,.25))
for item in ['W01_W03','MECH_Base']:
    g=near(shunt,parts[item])
    critical.append(['R501 max',item,'Q01 body and solder apron',g,.45,round(g-.45,5),'HOLD'])
write(D/'Clearances.csv','first other region exact_mm trial_mm residual_mm status',critical)
print('Clearances',len(critical),flush=True)
# Contact topology through each strip, toe and pin. Check the pad projection
# against its own extracted rectangle, not just a large net or all copper.
checks=[]
def touch(a,b,note):
    g=gap(a,b)
    assert g<.0001,(a,b,g)
    checks.append([a,b,note,g,'HOLD'])
for j in rows(D/'Formed.csv'):
    a,b=j['start'],j['end'];strip='MP_'+a+'_Cu'
    touch(strip,'MP_'+a+'_Joint',j['net'])
    if b=='J562':
        touch(strip,'MP_J562_Joint','total input on Control')
    else:
        touch(strip,'MP_'+a+'_Toe','blade fill')
        touch('MP_'+a+'_Toe','MP_'+b.replace('.','_'),'blade')
        touch('MP_'+a+'_Stay','MP_'+b.split('.')[0]+'_Plate','saddle to yoke')
        touch('MP_'+a+'_Stay','MP_'+a+'_Jacket','saddle to insulation')
for ref in coils:
    keys=['MECH_Base']+['MP_'+ref+'_'+s for s in ('Bond','Pedestal','Bed','Body','Base','Plate')]
    for a,b in zip(keys,keys[1:]):touch(a,b,'pedestal stack')
    for side in ('SideL','SideR'):
        for host in ('Pedestal','Plate'):touch('MP_'+ref+'_'+side,'MP_'+ref+'_'+host,'stay attachment')
for q in ('Q602','Q603','Q502','Q503'):
    touch('DP1_'+q,'MP_'+q+'_Upper','top dielectric interface')
    touch('MP_'+q+'_Upper','MP_Bridge','top dielectric interface')
    touch('DP1_Power','MP_'+q+'_Lower','back of board')
    touch('MP_'+q+'_Lower','MP_Collector','collector TIM')
for a,b in [('MP_Bridge','MP_BridgeBond'),('MP_BridgeBond','MECH_Cooler'),
            ('MP_Collector','MP_CollectorBond'),('MP_CollectorBond','MECH_Cooler'),
            ('DP1_D503','MECH_Cooler026'),('DP1_D504','MECH_Cooler027'),
            ('MP_J589_Lower','MECH_Base'),('MP_J589_Upper','MP_L502_SideR')]:
    touch(a,b,'seating')
write(D/'Contacts.csv','first second role gap_mm status',checks)
joints=[]
for j in rows(D/'Lands.csv'):
    r=j['ref']
    if r not in ('J589','J591','J592','J551','J590','J562'):continue
    board=j['board'];u,v,w,h=(float(j[n]) for n in ('u','v','width','depth'))
    x,y,z=(77-u,107+v,88.85) if board=='Power' else (8+u,25+v,13.95)
    c='MP_'+r+'_Joint'
    a,b,lo,d,e,hi=bounds_map[c]
    inset=min(a-x+w/2,x+w/2-d,b-y+h/2,y+h/2-e)
    contact=near(parts[c],parts['DP1_'+board+'_Lands'])
    assert contact==0 and abs(z-hi)<1e-6 and inset>0,(r,contact,inset)
    joints.append([board,r,j['net'],x,y,z,a,b,d,e,round(inset,5),round(inset-.45,5),contact,'HOLD'])
write(D/'Pads.csv','board ref net x y z x0 y0 x1 y1 inset_mm after_045_mm pad_gap_mm status',joints)
assert len(joints)==6
print('Contacts',len(checks),len(joints),flush=True)
access=[]
def gauge(k,stage,tool,include):
    box0=bounds(tool)
    blocked=[r for r in parts if include(r) and positive(box0,bounds_map[r]) and exact(tool,r)]
    access.append([k,stage,*box0,len(blocked),' '.join(blocked),'HOLD'])
    return blocked
for p in rows(D/'Registration.csv'):
    if p['pin'].startswith('M'):continue
    x,y=(float(p[i]) for i in ('X','Y'))
    k=p['part']+'.'+p['pin']
    # A 1.4 mm inspection probe starts just above the wire tip.
    tool=Part.makeCylinder(.7,55,V(x,y,SEAT+3.30))
    assert not gauge(k,'loose reactor and links',tool,lambda r:r.startswith('MP_') and metadata[r]['deck']!='Cooling')
    gauge(k,'closed',tool,lambda r:True)
for p in rows(D/'Pads.csv'):
    x,y,z=(float(p[i]) for i in ('x','y','z'))
    tool=Part.makeCylinder(.7,32,V(x,y,z),-Z)
    include=lambda r:metadata[r]['deck']==p['board']
    assert not gauge(p['ref'],'bare termination on populated card',tool,include)
    gauge(p['ref'],'closed access to joint underside',Part.makeCylinder(.7,32,V(x,y,z-1.2),-Z),lambda r:True)
housing=App.openDocument(str(ROOT/'housings/source/Assembly.FCStd'))
tools={o.Name:o.Shape for o in housing.Objects if o.Name.startswith('TOOL_')}
assert len(tools)==8
for name,t in tools.items():
    assert not gauge(name,'M01 driver against DP1 revisions',t,lambda r:r.startswith(('MP_','DP1_')))
App.closeDocument(housing.Name)
write(D/'Access.csv','target stage x0 y0 z0 x1 y1 z1 hits keys status',access)
# Interrupted blind insertion screen, not a moving contact or bond analysis.
negative=[]
for key,other,shift in [
    ('MP_J591_Jacket','MP_J551_Jacket',V(.45,0,0)),('MP_J592_Jacket','DP1_C525',V(.45,0,0)),
    ('MP_J590_Jacket','MP_M06',V(-.45,0,0)),('MP_Collector','MP_M06',V(0,0,-.45))]:
    vol=parts[key].translated(shift).common(parts[other]).Volume
    negative.append([key,other,*shift,round(vol,6),'INTERSECTION' if vol>1e-5 else 'clear','HOLD'])
write(D/'Adverse.csv','moving fixed dx dy dz common_mm3 trial status',negative)
print('Negative controls',negative,flush=True)
assert any(r[-2]=='INTERSECTION' for r in negative)
App.closeDocument(doc.Name)
