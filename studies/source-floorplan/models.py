"""FreeCAD batch geometry from actual R1 package origins and pad coordinates, in station mm."""
from pathlib import Path
import csv,sys,math
import FreeCAD as App,Part
D=Path(__file__).resolve().parent;ROOT=D.parents[1]
S=ROOT/'consolidation/source-integration';H=ROOT/'housings/source'
V=App.Vector
def rows(f):
    with open(f) as fp:return list(csv.DictReader(fp))
def save(name,header,data):
    with (D/(name+'.csv')).open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(header.split());w.writerows(data)
index=rows(S/'Index.csv');pins=rows(S/'Pins.csv')
idx={p['reference']:p for p in index};new=[p for p in index if p['prior_card']=='R1']
# Design envelopes (not package qualifications). Z includes 50 um standoff. Real pins need vendor review.
sizes={'C_0402_1005Metric':(1.1,.6,.7),'R_0402_1005Metric':(1.1,.6,.65),
       'C_0603_1608Metric':(1.75,.95,1.05),'L_0603_1608Metric':(1.75,.95,1),'R_0603_1608Metric':(1.75,.95,.65),
       'C_0805_2012Metric':(2.2,1.45,1.45),'L_Bourns-SRN4018':(4.1,4.1,1.9),
       'DCU0008':(2.3,2.,1.1),'LQFP-64_10x10mm_P0.5mm':(10.2,10.2,1.6),
       'Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm':(3.3,2.6,1.3),
       'SOIC-8_7.5x5.85mm_P1.27mm':(7.65,6.,2.8),'TSSOP-14_4.4x5mm_P0.65mm':(4.5,5.1,1.4),
       'TSSOP-20_4.4x6.5mm_P0.65mm':(4.5,6.6,1.4),'TSOT-23-6':(1.75,3.05,1.1),
       'Infineon_PG-TDSON-8_6.15x5.15mm':(6.25,5.25,1.35),'SOT-23-5':(1.75,3.05,1.45),
       'SOT-23-6':(1.75,3.05,1.45),'SOT-353_SC-70-5':(1.4,2.2,1.1),'WSK2512_T119_R1':(6.604,3.434,1.05)}
def rot(x,y,a):
    t=math.radians(a);return x*math.cos(t)-y*math.sin(t),x*math.sin(t)+y*math.cos(t)
def package(row):
    r=row['reference'];name=row['package'];w,d,h=sizes[name]
    x,y,a=(float(row[k]) for k in ('anchor_x_mm','anchor_y_mm','angle_deg'))
    parts=[];start=.175
    main=Part.makeBox(w,d,h-start,V(-w/2,-d/2,start))
    if r.startswith(('U','X','Q')):
        # Recess on the index side viewed from the component face.
        rad=min(.22,w/10,d/9)
        main=main.cut(Part.makeCylinder(rad,.095,V(-w/2+2.1*rad,d/2-2.1*rad,h-.08)))
    for p in pins:
        if p['reference']!=r:continue
        u,v,s,t=(float(p[k]) for k in ('u_mm','v_mm','dx_mm','dy_mm'))
        dx,dy=rot(u-x,y-v,-a)
        if row['side']=='B.Cu':dy=-dy
        if a%180:s,t=t,s
        if r=='Q7801' and p['pin']=='5' and s<2:continue # common drain paddle
        # Each metal rectangle follows the actual indexed contact, inset for a visible fillet.
        parts.append(Part.makeBox(s*.83,t*.83,start-.05,V(dx-.415*s,dy-.415*t,.05)))
    return Part.makeCompound([main]+parts)
def install(obj,row):
    sh=obj.copy()
    u,v,a=(float(row[k]) for k in ('anchor_x_mm','anchor_y_mm','angle_deg'))
    back=row['side']=='B.Cu'
    if back:sh.rotate(V(),V(1,0,0),180)
    sh.rotate(V(),V(0,0,1),a)
    if row['board']=='Control':
        sh.rotate(V(),V(1,0,0),180);sh.translate(V(8+u,25+v,15.6 if back else 14))
    else:
        sh.rotate(V(),V(0,0,1),180);sh.translate(V(77-u,107+v,88.9 if back else 90.5))
    return sh
def bounds(shape):
    b=shape.BoundBox
    return [round(x,5) for x in [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]]
def lower(a,b):
    return math.sqrt(sum(max(a[i]-b[i+3],b[i]-a[i+3],0)**2 for i in range(3)))
def main():
    rebuild='--audit-only' not in sys.argv
    App.ParamGet('User parameter:BaseApp/Preferences/Document').SetInt('CountBackupFiles',0)
    doc=App.newDocument('R1')
    physical={};models={};rec=[];g={}
    for name in ('Control','Power'):g[name]=doc.addObject('App::DocumentObjectGroup',name)
    for row in new:
        ref=row['reference'];board=row['board'];pkg=row['package']
        if ref.startswith(('J','TP')):continue
        key=board,pkg
        if key not in models:
            sh=package(row);assert sh.isValid()
            path=S/board/'Shapes'/('R1_'+pkg+'.step')
            if rebuild:sh.exportStep(str(path))
            check=Part.read(str(path));assert check.isValid() and abs(check.Volume-sh.Volume)<.0001
            models[key]=sh
        piece=install(models[key],row);physical[ref]=piece
        o=doc.addObject('Part::Feature','R1_'+ref);o.Label=ref+'  /  '+row['value'];o.Shape=piece;g[board].addObject(o)
        rec.append((board,ref,pkg,*bounds(piece),len(piece.Solids),round(piece.Volume,6),'HOLD'))
    print("models complete",len(rec),flush=True)
    save('Added','board ref footprint x0 y0 z0 x1 y1 z1 solids volume_mm3 release',rec)
    doc.recompute()
    if rebuild:doc.saveAs(str(D/'Additions.FCStd'))
    whole=Part.makeCompound(list(physical.values()))
    if rebuild:whole.exportStep(str(D/'Additions.step'))
    check=Part.read(str(D/'Additions.step'));assert check.isValid() and len(check.Solids)==len(whole.Solids)
    a=App.openDocument(str(H/'Assembly.FCStd'));a.recompute()
    old={}
    for item in rows(H/'Inventory.csv'):
        if item['label'].startswith(('Laminate','Terminal lands')):continue # planes and pads replaced in KiCad
        obj=a.getObject(item['object'])
        assert obj and not obj.Shape.isNull(),item
        old[item['object']]=(item['group']+' / '+item['label'],obj.Shape,bounds(obj.Shape))
    def nearest(ref,sh,obstacles):
        bb=bounds(sh);dmin=1000;near='';tested=0
        for dist,name,key in sorted((lower(bb,pos),label,id) for id,(label,shape,pos) in obstacles.items() if id!=ref):
            if dist>dmin+.00001:break
            if dist>.55:
                if dist<dmin:dmin=dist;near='AABB lower bound / '+name
                break
            other=obstacles[key][1]
            d=sh.distToShape(other)[0];tested+=1
            if d<dmin:dmin=d;near=name
            if d<1e-5:
                vol=sh.common(other).Volume
                if vol>1e-5:hits.append((ref,name,round(vol,6),'HOLD'))
        return near,round(dmin,5),tested
    # Separate new vs new / historical electrical / retained obstacles, including unassigned envelopes.
    hits=[];screen=[]
    a0={r:(r,v,bounds(v)) for r,v in physical.items()}
    a1={r:v for r,v in old.items() if v[0].split(' / ')[0] in ('Control','Power')}
    a2={r:v for r,v in old.items() if r not in a1}
    for r,sh in physical.items():
        print(r,flush=True)
        for source,obstacles in [('other new',a0),('previous electrical',a1),('housing, harness, restraints and reserves',a2)]:
            n,d,ct=nearest(r,sh,obstacles)
            screen.append((r,source,n,d,round(d-.5,5),ct,len(obstacles)-(r in obstacles),'HOLD'))
    # Access probes are deliberately separate. Installed positions do not imply
    # a soldering path after closure. Vertical trial conservatively extends 4 mm off the face.
    access=[]
    for row in new:
        r=row['reference']
        if not r.startswith(('J','TP')):continue
        sh=install(Part.makeCylinder(.45,3.95,V(0,0,.05)),row)
        blocked=[]
        for key,(label,shape,bb) in (old|a0).items():
            if lower(bb,bounds(sh))<.001 and sh.common(shape).Volume>1e-5:blocked.append(label)
        access.append((row['board'],r,row['value'],row['side'],*bounds(sh),len(blocked),' | '.join(blocked),'HOLD'))
    save('Access','board ref function face x0 y0 z0 x1 y1 z1 obstacles names release',access)
    save('Clearance','ref comparison nearest nominal_mm after_trial_0p5_mm exact_checks pairs release',screen)
    save('Interference','ref other common_mm3 release',hits)
    print('Additional bodies',len(rec),'solids',len(whole.Solids),'hits',hits)
if __name__=='__main__':main()
