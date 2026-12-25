"""Nominal two-laminate source study. Run via run.sh. Coordinates in mm."""
from pathlib import Path
import csv, json, os, sys, math, subprocess
from collections import defaultdict
from screen import check, rows

D=Path(__file__).resolve().parent
os.chdir(D)
sys.path.insert(0,str(D.parents[1]/'l32/mechanical/source'))
from base import App,Part,V,palette
import FreeCADGui as Gui,layout,dock,MeshPart
import driver, links, sense, tabs, backface, loom

Gui.showMainWindow()
App.ParamGet('User parameter:BaseApp/Preferences/Document').SetInt('CountBackupFiles',0)
App.ParamGet('User parameter:BaseApp/Preferences/Document').SetBool('SaveThumbnail',False)
boards={b['id']:b for b in json.loads((D/'../review/geometry.json').read_text())}
assert all(x in boards for x in ('Power','Control'))
driver_parts={row['ref'] for row in json.loads((D/'../boost/circuit.json').read_text())['parts']}
assert driver_parts<={p['ref'] for p in boards['Power']['parts']}
limits=check(list(boards.values()))
assert all(not row[-1] for row in limits)
# The board origin is the upper left projected on F.Cu. Positive t goes outwards.
axes={'Power':lambda u,v,t:V(77-u,107+v,90.5+t),
      'Control':lambda u,v,t:V(8+u,25+v,14-t)}
pieces=[]
newparts=[]
pads=[]
exits=[]
tails=[]
decisions=[]
def add(group,ref,color,s,kind='component'):
    assert s.isValid() and s.Solids and s.Volume>0, (group,ref)
    pieces.append((group,ref,color,s,kind))
    if kind!='legacy':newparts.append(len(pieces)-1)
    return s

def box(x,y,z,w,d,h):
    return Part.makeBox(w,d,h,V(x,y,z))

def body(loc,u,v,t,w,d,h):
    a=loc(u,v,t);b=loc(u+w,v+d,t+h)
    return Part.makeBox(*(abs(i-j) for i,j in zip(a,b)),V(*[min(i,j) for i,j in zip(a,b)]))

# Cache exact OCC bounds of installed shapes through clearance and trial passes.
# Only registered pieces are cached. Temporary transforms can reuse Python ids.
piece_bounds={}
def bb(s):
    if id(s) in piece_bounds:return piece_bounds[id(s)]
    a=s.optimalBoundingBox(False,False)
    return [a.XMin,a.YMin,a.ZMin,a.XMax,a.YMax,a.ZMax]

def overlap(a,b):
    return min(min(a[j+3],b[j+3])-max(a[j],b[j]) for j in range(3))>1e-6

def fixed():
    """Never silently drop a connector, tee, cooler or power component."""
    for _,n,c,s in dock._master():
        if n.startswith(('M01 |','HV_LOCAL |','C504 |','M12 |','M18 | 100','C502 |','C503 |')):
            decisions.append([n,'replace','Routed Control and Power, bent cans, separate R502 reserve'])
            continue
        if n.startswith(('Q502 |','Q503 |','D503 |','D504 |')):
            if 'insulation' in n:
                add('Interfaces',n,c,s,'legacy')
                continue
            decisions.append([n,'replace','Power pad-aligned horizontal TO-220 and bent terminals'])
            continue
        if n.startswith(('M02P |','M02N |','M03 |','Metrology |')):
            decisions.append([n,'preserve volume','Collective sensing reserve, no populated board credit'])
            continue
        if n.startswith(('M04 and','M06 and','M18 |')):
            group='Reserved'
            decisions.append([n,'preserve volume','Future function only'])
        elif n.startswith(('F501','F1101','J104','K501','L501')):
            group='Interfaces'
        elif n.startswith(('B1401','M14')):
            group='Cooling'
        elif n.startswith(('J105','J180','P1 ','P2 ','P3 ','P4 ','RT110','CAN,')):
            group='Dock'
        else:group='Housing'
        add(group,n,c,s,'legacy')
    add('Reserved','M02P, M02N and M03   /   Sensing volume only','blue',
        box(9,18,15.6,32,22,65),'reservation')
    add('Reserved','R502   /   External shunt allocation only','blue',
        box(69,133,17,8,29,70),'reservation')
    rows('Delta.csv','original,action,disposition',decisions)

def mount():
    # Nonconducting seats only. Clipping, retention and fasteners remain open.
    for j,(x,y) in enumerate((x,y) for x in (6,76.85) for y in (28.2,121.2)):
        add('Supports','Control seat '+str(j+1),'orange',box(x,y,9,3.15,5.6,5),'seat')
    for j,(x,y) in enumerate((x,y) for x in (6,76) for y in (111,146)):
        add('Supports','Power seat '+str(j+1),'orange',box(x,y,87.9,4,3,1),'seat')

def pin(name,r,p):
    pp=[q for q in boards[name]['pads'] if q[0]==r and q[1]==str(p)]
    assert len(pp)==1,(name,r,p)
    return axes[name](pp[0][3],pp[0][4],0 if 'F.Cu' in pp[0][-1] else -1.6)

def elbow(begin,corner,end,radius,wire_r):
    """Nominal centre line with tangent radius. The wire is a circular proxy."""
    incoming=corner-begin;outgoing=end-corner
    assert incoming.Length>radius and outgoing.Length>radius
    u=incoming/incoming.Length;v=outgoing/outgoing.Length
    assert abs(u.dot(v))<1e-6
    start=corner-u*radius;finish=corner+v*radius
    mid=start+v*radius+(u-v)*(radius/math.sqrt(2))
    curve=Part.Wire([Part.makeLine(begin,start),Part.Arc(start,mid,finish).toShape(),Part.makeLine(finish,end)])
    section=Part.Wire([Part.makeCircle(wire_r,begin,u)])
    return curve.makePipeShell([section],True,False)

def devices():
    # 1 mm isolated thermal interfaces are retained from syncfit.stage.
    tabs.populate(boards['Power'],pin,add)
    for ref,yt in [('C502',140),('C503',155)]:
        pp=[pin('Power',ref,i) for i in (1,2)]
        center=(pp[0]+pp[1])*.5
        assert abs(center.x-58)<.01 and abs(center.y-yt)<.01 and abs(abs(pp[0].y-pp[1].y)-5)<.01,(ref,center)
        add('Power',ref+'   /   sleeve','blue',Part.makeCylinder(6.5,42,V(12.5,yt,82),V(1,0,0)))
        add('Reserved',ref+'   /   vent reserve','trim',Part.makeCylinder(5.8,5,V(7.5,yt,82),V(1,0,0)),'reservation')
        for i,pt in enumerate(pp,1):
            add('Power',ref+'.'+str(i)+'   /   formed lead','gold',
                elbow(V(54.5,pt.y,82),V(pt.x,pt.y,82),V(pt.x,pt.y,91.4),1.5,.4),'lead')

def laminate(name):
    b=boards[name];loc=axes[name]
    pts=[loc(x,y,-1.6) for x,y in b['outline']]
    n=loc(0,0,1)-loc(0,0,0)
    board=Part.Face(Part.makePolygon(pts+pts[:1])).extrude(n*1.6)
    holes=[]
    for ref,num,net,u,v,w,d,rad,angle,drill,layers in b['pads']:
        if drill>0:holes.append(Part.makeCylinder(drill*.5,2,loc(u,v,-1.8),n))
    if holes:board=board.cut(Part.Compound(holes))
    add(name,'Laminate','pcb',board,'laminate')
    placements=backface.load() if name=='Control' else {}
    for p in b['parts']:
        ref=p['ref'];x,y,w,d=p['box']
        if ref in ('C502','C503','Q502','Q503','D503','D504'):continue
        if name=='Control' and p['face']=='B.Cu':
            backface.populate(p,b,placements,add)
            continue
        if ref.startswith(('J','H','TP')): continue
        if name=='Power' and ref in driver_parts:
            if ref=='U501':driver.package(b,p,loc,add,body)
            else:driver.passive(p,loc,add,body)
            continue
        upward=p['face']=='F.Cu'
        package=p['package']
        dz=next((h for key,h in [('SOIC-16W',2.7),('SOIC-',2),('D_SM',2.7),('1210',2),
                    ('LFPAK',2),('TSSOP-',1.2),('MSOP-',1.2),('SOT-',1.45),
                    ('0603',.9),('0805',1.05),('2512',1.3)] if key in package),1.45)
        ic=ref[0] in 'UXQD'
        # Bounding proxy only, shrunk to separate body from footprint and leads.
        add(name,ref+'   /   '+p['value'],'ink' if ic else 'gold' if ref[0]=='C' else 'signal',
            body(loc,x-w*.37,y-d*.37,.08 if upward else -1.68-dz,w*.74,d*.74,dz))
    copper=[]
    for ref,num,net,u,v,w,d,rad,angle,drill,layers in b['pads']:
        if not num:continue
        if round(angle)%180:w,d=d,w
        for face,t in [('F.Cu',0),('B.Cu',-1.65)]:
            if face not in layers:continue
            if abs(w-d)<1e-6 and abs(rad-.5*w)<1e-5:
                pad=Part.makeCylinder(w/2,.05,loc(u,v,t),n)
            else:
                pad=body(loc,u-w/2,v-d/2,t,w,d,.05)
                if rad>.001:
                    pad=pad.makeFillet(min(rad,.4999*min(w,d)),[e for e in pad.Edges if e.BoundBox.ZLength>.049])
            if drill:
                pad=pad.cut(Part.makeCylinder(.5*drill,.2,loc(u,v,t-.05),n))
            copper.append(pad)
        if not ref.startswith(('J','TP')):continue
        point=loc(u,v,0 if 'F.Cu' in layers else -1.6)
        exits.append([name,ref,num,net,*[round(t,3) for t in point],w,d,drill])
        if drill:
            # Allow 0.8 mm of tail beyond back face and a 1 mm rise on the front.
            t=Part.makeCylinder(min(.25,.4*drill),3.4,loc(u,v,-2.4),n)
            add(name,ref+'.'+num+'   /   wire tail','metal',t,'lead')
            tails.append((name,ref+'.'+num,t))
    add(name,'Terminal lands','gold',Part.Compound(copper),'lands')
    return board

def collision():
    # Exact common volume after conservative box culling. Excludes old-old pairs.
    piece_bounds.update({id(s):bb(s) for g,n,c,s,k in pieces})
    boxes=[bb(s) for g,n,c,s,k in pieces]
    land_bounds={i:[(t,bb(t)) for t in s.Solids]
                 for i,(_,_,_,s,k) in enumerate(pieces) if k=='lands'}
    hits=[]
    trials=0
    for i,(g,n,c,s,kind) in enumerate(pieces):
        for j in range(i):
            h,m,_,q,k2=pieces[j]
            if kind==k2=='legacy' or not overlap(boxes[i],boxes[j]):continue
            trials+=1
            # For compound terminal lands, evaluate only individual pads overlapping the item.
            if k2=='lands' or kind=='lands':
                index,other,others=(j,s,boxes[i]) if k2=='lands' else (i,q,boxes[j])
                vol=sum(t.common(other).Volume for t,b in land_bounds[index] if overlap(b,others))
            else:vol=s.common(q).Volume
            if vol>.00001:hits.append([g,n,h,m,round(vol,6)])
    rows('Interference.csv','first_group,first,second_group,second,overlap_mm3',hits)
    rows('Inventory.csv','group,reference,kind,solids,x0,y0,z0,x1,y1,z1',
         [[g,n,k,len(s.Solids),*[round(x,4) for x in b]] for (g,n,c,s,k),b in zip(pieces,boxes)])
    rows('Lands.csv','board,reference,pin,net,x_mm,y_mm,z_mm,width_mm,depth_mm,drill_mm',exits)
    print(len(pieces),'objects',trials,'candidates',len(hits),'hits',flush=True)
    for r in hits:print(r)
    return trials,hits

def pose_table(cards):
    out=[]
    for state,count in [('Packed',3),('Deployed',3),('Upgrade',3),('Expansion',14)]:
        for i in range(count):
            station='Source'+str(i+1)
            pose=layout.pose(station,state=='Packed',count)
            for name,card in cards.items():
                r=bb(layout.place(card,pose))
                out.append([state,station,name,*[round(t,4) for t in r]])
    rows('Poses.csv','assembly,module,card,x0,y0,z0,x1,y1,z1',out)
    # Require all new objects to be contained by the retained shell silhouette.
    for i in newparts:
        x,y,z,x2,y2,z2=bb(pieces[i][3])
        assert x>=6-1e-6 and x2<=80+1e-6 and y>=15-1e-6 and y2<=164.5+1e-6 and z>=9-1e-6 and z2<=97+1e-6, pieces[i][:2]
    # Test each installed source against the existing 3-station travel clearances.
    limits=tuple(zip(*(bb(s) for g,r,c,s,k in pieces)))
    x0,y0,z0,x1,y1,z1=[min(v) if j<3 else max(v) for j,v in enumerate(limits)]
    assert abs(dock.PITCH-86)<1e-8
    assert x0+21>=9 and x1+21+172<=305 and y0+6>=6 and y1+6<=180 and z0+6>=6 and z1+6<=118.0001
    print('Source bounds',x0,y0,z0,x1,y1,z1,'All new solids inside shell',flush=True)

def export():
    doc=App.newDocument('Battery')
    doc.Label='U501 source   /   10 A engineering review   /   HOLD'
    groups={}
    mesh=[]
    hidden=('Housing','Cooling','Dock','Reserved')
    for j,g in enumerate(("Control","Power","Supports","Interfaces","Harness",*hidden),1):
        group=doc.addObject('App::Part',g)
        group.Label=f'{j:02}   /   {g}'
        groups[g]=group
    for group,ref,c,s,kind in pieces:
        o=doc.addObject('Part::Feature','Piece')
        groups[group].addObject(o)
        o.Shape=s;o.Label=ref
        o.addProperty('App::PropertyString','Qualification','Study').Qualification='Nominal study only / no manufacturing or power'
        o.addProperty('App::PropertyString','Role','Study').Role=kind
        vo=o.ViewObject
        vo.ShapeColor=tuple(int(palette[c][k:k+2],16)/255 for k in (0,2,4))
        vo.LineWidth=1.;vo.Deviation=.24;vo.AngularDeflection=12.;vo.DisplayMode='Shaded'
        xyz,tri=MeshPart.meshFromShape(Shape=s,LinearDeflection=.07,AngularDeflection=.23,Relative=False).Topology
        mesh.append(dict(group='Source1',card=group,ref=ref,kind=kind,color=palette[c],
                         points=[[round(t,5) for t in pt] for pt in xyz],faces=tri))
    for g in hidden:groups[g].Visibility=False
    doc.recompute()
    assert all('Invalid' not in o.State for o in doc.Objects)
    view=Gui.activeDocument().activeView()
    view.viewAxonometric();view.fitAll()
    dest=str(D/'Source.FCStd')
    doc.saveAs(dest)
    Path('mesh.json').write_text(json.dumps(mesh,separators=(',',':')))
    geom=Part.Compound([o[3] for o in pieces])
    geom.exportStep(str(D/'Source.step'))
    App.closeDocument(doc.Name)
    n=len(geom.Solids)
    volume=geom.Volume
    subprocess.run([sys.executable,'-B','reload_model.py','Source',str(len(pieces)),str(n),str(volume)],
                   check=True)
    print('Reload passed',n,'solids,',round(volume,5),'mm3',flush=True)
    return n,round(volume,5)

def detail(name):
    """Open each electronics detail in a useful orientation."""
    doc=App.newDocument(name)
    titles={'Power':'M05 + M11   /   Power board seen from B.Cu',
            'Control':'Auxiliary supply and phase control   /   B.Cu',
            'Harness':'Thirteen Power to Control connections'}
    doc.Label=titles[name]+'   /   HOLD'
    labels={'U501':'LM5170-Q1','M11':'Local control','Links':'Candidate transitions',
            'M05':'Power train','aux':'Bias and supervision','phase':'Local phase and clock',
            'Harness':'Signal contacts','Board':'Board and copper','Stakes':'Strain relief',
            'Signals':'11 signal and bias wires','Kelvin':'Two sense wires','Contacts':'26 joints'}
    placed=backface.load()
    groups={}
    count=0
    for g,ref,c,s,k in pieces:
        if g!=name:continue
        if name=='Power':
            family=('U501' if ref.startswith('U501') else 'M11' if ref.split()[0] in driver_parts
                    else 'Links' if k in ('link','bond','cover') else 'M05')
        elif name=='Control':
            r=ref.split()[0].split('.')[0]
            family=placed[r]['origin'] if r in placed else 'Board'
        else:
            family={'bond':'Contacts','pair':'Kelvin','signal':'Signals','restraint':'Stakes'}[k]
        if family not in groups:
            groups[family]=doc.addObject('App::Part',family)
            groups[family].Label=family+('   /   '+labels[family] if family in labels else '')
        piece=doc.addObject('Part::Feature','Member')
        groups[family].addObject(piece)
        piece.Shape=s
        piece.Label=ref
        piece.ViewObject.ShapeColor=tuple(int(palette[c][i:i+2],16)/255 for i in (0,2,4))
        piece.ViewObject.DisplayMode='Shaded'
        piece.ViewObject.LineWidth=1.
        count+=1
    doc.recompute()
    view=Gui.activeDocument().activeView()
    # Offscreen FreeCAD still animates the view. Save after the last frame.
    import time
    if name=='Harness':
        view.viewAxonometric()
    else:
        sign=1 if name=='Power' else -1
        if name=='Power':view.viewBottom()
        else:view.viewTop()
        for _ in range(120):
            Gui.updateGui()
            if sign*view.getViewDirection().z>.99999:break
            time.sleep(.02)
        assert sign*view.getViewDirection().z>.9999
    view.fitAll()
    dest=str(D/(name+'.FCStd'))
    doc.saveAs(dest)
    App.closeDocument(doc.Name)
    subprocess.run([sys.executable,'-B','reload_model.py',name,str(count)],check=True)
    return count

def build():
    fixed()
    mount()
    cards={name:laminate(name) for name in ('Control','Power')}
    devices()
    links.build(pin,add)
    paths=sense.build(boards,pin,add)
    trials,hits=collision()
    pose_table(cards)
    assert not hits,'Interference found. Inspect Interference.csv.'
    loom.test(paths,pieces,bb)
    from clearance import measure
    measure(pieces)
    from trials import tests
    wires=tests(pieces,exits,bb,overlap)
    solids,volume=export()
    counts={name:detail(name) for name in ('Power','Control','Harness')}
    rows('Audit.csv','quantity,result',[
        ['Card count',2],['New or changed features',len(newparts)],['Features',len(pieces)],
        ['Collision candidates',trials],['Intersections over 1e-5 mm3',len(hits)],
        ['Terminal trials',len(wires)],['Terminal trials with overlap',sum(r[8]>0 for r in wires)],
        *[r for name,n in counts.items() for r in ([name+' detail features',n],[name+' detail reload','PASS'])],
        ['Controller leads',48],['Exposed pad',49],
        ['Kelvin leads',sum(k=='pair' for g,r,c,s,k in pieces)],
        ['Additional signal and bias leads',sum(k=='signal' for g,r,c,s,k in pieces)],
        ['Harness joints',sum(g=='Harness' and k=='bond' for g,r,c,s,k in pieces)],
        ['Harness restraints',sum(k=='restraint' for g,r,c,s,k in pieces)],
        ['External signal stubs',sum(k=='stub' for g,r,c,s,k in pieces)],
        ['Formed copper links',sum(k=='link' for g,r,c,s,k in pieces)],
        ['Native reload','PASS'],['STEP reload','PASS'],['STEP solids',solids],
        ['Solid volume including reserves mm3',volume],['Power and fabrication','HOLD']])
    print('Finished',flush=True)

if __name__=='__main__':build()
