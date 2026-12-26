"""Standalone DP1 thermal substitution and removable gauges. Source remains unchanged."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parents[1]/'reports'; sys.path.insert(0,str(D.parent/'kit'))
from model import V,App,Part,bounds,write,rows,positive,rgb
from hardware import box,join
d=App.openDocument(str(D.parent/'Source.FCStd'));d.recompute()
parts={o.Members:o.Shape for o in d.Objects if o.TypeId=='Part::Feature'}
App.closeDocument(d.Name)
meta={p['key']:p for p in rows(D/'Source.csv')}
sizes={k:bounds(t) for k,t in parts.items()}
omit={'MP_Bridge','MP_Guard','MP_BridgeBond'}|{'MP_Q'+q+'_Upper' for q in ['502','503','602','603']}
assert omit<=set(parts)
collection=[]
def add(key,note,shape,tint):
    assert shape.isValid() and len(shape.Solids)==1,key
    collection.append((key,note,shape,tint))
def flange(z,t):
    items=[box(10,134.7,z,31.15,4.6,t)]
    for x in (14.6,31.6):items.append(box(x-2.7,139.3,z,5.4,2.85,t))
    return join(*items)
# Replacement cap. All four mould tops still have independent dielectric pads.
top=flange(92.15,4.65)
guard=box(9.65,134.35,92.02,31.85,5.30,4.78)
for r,x in [('Q502',30.5),('Q602',13.5),('Q503',39.2),('Q603',22.2)]:
    add('Pad_'+r,'dielectric top TIM',box(x-2.45,135,91.85,4.3,4,.30),'28B5AD')
for n,x in [('SW1',31.6),('SW2',14.6)]:
    # 0.05 occupancy for front copper and 0.025 for mask. Confirm both heights
    # on actual boards. This witness is not a PCB artwork change.
    def foot(z,h):return box(x-2.60,140.2,z,5.2,1.95,h)
    add('Copper_'+n,'front zone witness',foot(90.5,.05),'BC854B')
    add('Mask_'+n,'mask witness only',foot(90.55,.025),'128470')
    add('Bond_'+n,'dielectric compound',foot(90.575,.10),'028E99')
    add('Tile_'+n,'isolating AlN seat',foot(90.675,.50),'E7EBD9')
    add('Top_'+n,'dielectric compound',box(x-2.30,140.5,91.175,4.6,1.35,.10),'028E99')
    top=join(top,box(x-2.30,140.5,91.275,4.6,1.35,.875))
    guard=join(guard,box(x-3.05,139.65,92.02,6.1,2.85,4.78))
add('Cap','stepped copper collector',top,'C5823F')
add('Skirt','insulating edge guard',guard.cut(flange(92,5)).removeSplitter(),'E3DEC5')
add('Bond','collector to S05',flange(96.8,.2),'28B5AD')
cool=list(collection);collection.clear()
# U slots facing the board. Gauge only used on loose Power. At Y128 the two
# phase-input webs have reached full offset. Slots leave 0.08 on each flank.
for n,a,b in [('L502',14.47,18.50),('L501',55.07,59.15)]:
    block=box(a-2.25,128.35,83.2,b-a+4.5,2.2,5.60)
    for x in [a,b]:block=block.cut(box(x-1.88,128.2,88.11,3.76,2.5,1))
    add('Gauge_'+n,'loose-card pilot',block,'007480')
fixtures=list(collection)
report=[];negative=[]
def check(name,group,old):
    catalog={k:parts[k] for k in old}
    for key,note,s,color in group:
        hit=[];narrow=0
        b=bounds(s)
        for other,t in catalog.items():
            if not positive(b,sizes[other] if other in sizes else bounds(t)):continue
            narrow+=1
            clash=s.common(t).Volume
            if clash>1e-5:hit.append((other,clash))
        print(name,key,narrow,hit,flush=True)
        assert not hit
        report.append([name,key,note,*b,len(catalog),narrow,len(hit),round(s.Volume,6),'HOLD'])
        catalog[key]=s
check('CoolingTrial',cool,set(parts)-omit)
check('Guides',fixtures,[k for k in parts if meta[k]['deck']=='Power' or k.startswith(('MP_J590','MP_J592','MP_J551','MP_J591'))])
write(D/'TrialFit.csv','file key label x0 y0 z0 x1 y1 z1 obstacles narrow hits volume_mm3 status',report)
for a,b,x in [('MP_J592_Jacket','MP_J590_Jacket',-.45),('MP_J591_Jacket','MP_J551_Jacket',.45)]:
    for t in [.16,.3,abs(x)]:
        offset=t if x>0 else -t
        v=parts[a].translated(V(offset,0,0)).common(parts[b]).Volume
        negative.append([a,b,offset,round(v,7),'reject' if v>1e-5 else 'clear','HOLD'])
assert negative[2][3]>1e-5
write(D/'GuideTrial.csv','moving fixed trial_dx intersection_mm3 result status',negative)
import FreeCADGui as Gui
Gui.showMainWindow()
pref=App.ParamGet('User parameter:BaseApp/Preferences/Document')
pref.SetInt('CountBackupFiles',0);pref.SetBool('CreateBackupFiles',False);pref.SetBool('SaveThumbnail',False)
evidence=[]
for name,group in [('CoolingTrial',cool),('Guides',fixtures)]:
    d=App.newDocument(name);d.Label=name+' / separate trial / HOLD'
    for key,note,s,c in group:
        o=d.addObject('Part::Feature',key);o.Shape=s
        o.Label=key+' / '+note;o.ViewObject.ShapeColor=rgb(c)
    d.recompute();view=Gui.activeDocument().activeView()
    view.viewAxonometric()
    if name=='CoolingTrial':view.setCameraOrientation(App.Rotation(V(0,0,1),150).multiply(App.Rotation(V(1,0,0),123)))
    view.fitAll()
    d.saveAs(str(D.parent/'parts/fixtures'/(name+'.FCStd')))
    shape=Part.makeCompound([o.Shape for o in d.Objects]);shape.exportStep(str(D.parent/'parts/fixtures'/(name+'.step')))
    App.closeDocument(d.Name)
    doc=App.openDocument(str(D.parent/'parts/fixtures'/(name+'.FCStd')))
    doc.recompute();q=Part.makeCompound([o.Shape for o in doc.Objects]);t=Part.read(str(D.parent/'parts/fixtures'/(name+'.step')))
    assert q.isValid() and t.isValid() and len(q.Solids)==len(t.Solids)==len(group)
    assert abs(q.Volume-t.Volume)<1e-5 and bounds(q)==bounds(t)
    evidence.append([name,len(q.Solids),len(t.Solids),round(q.Volume,6),round(t.Volume,6),'PASS','HOLD'])
    App.closeDocument(doc.Name)
write(D/'TrialReopen.csv','file FCStd_solids STEP_solids FCStd_mm3 STEP_mm3 valid status',evidence)
