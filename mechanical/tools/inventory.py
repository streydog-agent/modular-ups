"""DP2 counts and nominal heat-path thicknesses, in mm unless indicated."""
import csv
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parents[1]/'reports'
with (D/'Source.csv').open() as f:
    inventory={p['key']:p for p in csv.DictReader(f)}
def write(file,header,lines):
    with (D/file).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split()+['status'])
        w.writerows([*line,'HOLD'] for line in lines)
# The count is the number of instances/contact regions, not a buy quantity.
labels={
'P1':'Foot bond, structural and thermally conductive, 0.20',
'P2':'6061 open arch, height selected by measured winding assembly',
'P3':'Compliant dielectric bed, installed 0.80, stake separately or qualify adhesive',
'P4':'Compliant masked-face locator, 0.15',
'P5':'C502 sleeve, 0.25 insulating film with vent open',
'P6':'C502 compliant dielectric collar, take up to actual case',
'P7':'C502 insulating support to S30',
'P8':'Insulated input bus lower anchor to S04',
'M03':'Reformed insulated OUT_AN, envelope only',
'M04':'Reformed insulated OUT_K, envelope only',
'M06':'Reformed insulated PGND to Control, envelope only',
'M07':'Reformed insulated PGND to K90011 allocation, envelope only',
'J589':'Formed common L_IN, 3.2 x 0.30 Cu',
'I1':'L_IN electrical insulation',
'A2':'L_IN pad joint allowance',
'T1':'Reverse stepped Cu shoe with integral side flange',
'T2':'Shoe to S05 interface, 0.20',
'T3':'Reverse dielectric, 0.45, two different footprints',
'T4':'Upper switch TIM, 0.30',
'T5':'Dielectric compound, 0.175 beneath AlN, 0.10 above',
'T6':'Insulating AlN, two each 5.2 x 2.5 and 4.6 x 1.7, thickness 0.50',
'T7':'Stepped Cu cap, 4.65 main, four local feet',
'T8':'Insulating edge guard',
'T9':'Cap to S05 interface, 0.20',
'T10':'Diode-tab dielectric, 1.00, different widths',
'S10D':'Duct fin, 6061, 0.50 x 8.90 x 92',
'S10B':'Conductive root bond, 0.10',
'S13':'Duct cap and grille, machine local relief 0.25',
'S13G':'Fan inlet seal, insulating closed-cell 39 x 39, opening D37.6, 1.05 installed nominal',
'S14':'Fan post, VMQ, installed 7.20',
'S15':'Short fan post, VMQ, installed 2.20'
}
items=Counter(r['item'] for k,r in inventory.items()
              if r['item'] and (k.startswith('MP_') or r['item'] in ('S13','S14','S15')))
assert set(labels)==items.keys()
lines=[]
for ref in ('Power','L501','L502','C502'):
    s=inventory['DP2_'+ref]
    lines.append([ref,'revised mounting',s['title'],1,3,'PCB project'])
for key,label in labels.items():
    lines.append([key,'DP2 scope',label,items[key],3*items[key],'RFQ open'])
write('Hardware.csv','id change allocation per_source per_kit accounting',lines)
paths=[]
def path(name,seq,start,stop):
    prev=start
    for key in seq:
        p=inventory['MP_'+key]
        z0,z1=float(p['z0']),float(p['z1'])
        if key=='Cap':
            z0=prev
        assert abs(z0-prev)<.00001,(key,name,z0,prev)
        paths.append([name,key,z0,z1,round(z1-z0,6),p['title']])
        prev=z1
    assert abs(prev-stop)<.00001
for n in ('SW1','SW2','LEG1','LEG2'):
    path(n,[n+'_'+k for k in ('Copper','Mask','Bond','Tile','Top')]+['Cap','CapBond'],90.42,97.)
for n in ('Q502','Q602'):
    path(n+' reverse',[n+'_Lower',n+'_Film'],88.45,88.98)
for n in ('Q502','Q602','Q503','Q603'):
    path(n+' top',[n+'_Upper','Cap','CapBond'],91.85,97.)
for n in ('D503','D504'):
    path(n,[n+'_Pad'],96.,97.)
write('ThermalStack.csv','path feature z0 z1 thickness description',paths)
assert all(abs(float(inventory['MP_'+n+'_Tile']['volume_mm3'])-(6.5 if n.startswith('SW') else 3.91))<1e-6
           for n in ('SW1','SW2','LEG1','LEG2'))
