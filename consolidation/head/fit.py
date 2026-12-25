"""S18 front-entry ECO in the retained controller solids, in local millimetres."""
from pathlib import Path
from math import pi,sqrt
import csv,json,os,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'l32/mechanical/source'))
from base import App,Part,V,palette
import layout,FreeCADGui as Gui

def box(x,y,z,dx,dy,dz):
    return Part.makeBox(dx,dy,dz,V(x,y,z))
def csvout(name,header,rows):
    with (D/name).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)
new=[]
old=[]
def add(group,name,colour,shape):
    assert shape.isValid() and len(shape.Solids)>0, name
    new.append((group,name,colour,shape))
    return shape

def route(pts,axis):
    """Each point is a station or (arc midpoint, arc end)."""
    p=V(*pts[0])
    edges=[]
    for node in pts[1:]:
        if len(node)==2:
            mid,q=[V(*v) for v in node]
            edge=Part.Arc(p,mid,q).toShape()
        else:
            q=V(*node)
            edge=Part.makeLine(p,q)
        edges.append(edge)
        p=q
    path=Part.Wire(edges)
    ring=Part.Wire([Part.makeCircle(.75,V(*pts[0]),V(*axis))])
    return path.makePipeShell([ring],True,False),path.Length

def blade(x,y,z,p):
    # Orthogonal insert-molding allowance. Retain the original contact centers.
    b,t=31+2.5*p,34.5+4*p
    a=-8.5
    path=[(x,y,z),(a,y,z),(a,b,z),(a,b,t),(a,24.5,t),(-4,24.5,t)]
    seg=[]
    span=0
    for i,(left,right) in enumerate(zip(path,path[1:])):
        lo=[min(u,v)-.475 for u,v in zip(left,right)]
        sizes=[abs(u-v)+.95 for u,v in zip(left,right)]
        span+=sum(sizes)-3*.95
        if i==0:lo[2]+=.475;sizes[2]-=.475
        if i==4:sizes[0]-=.475
        seg.append(box(*lo,*sizes))
    return seg[0].multiFuse(seg[1:]).removeSplitter(),span

def hardware():
    # Tolerance study starts at nominal geometry. Body boxes reserve the full
    # footprint bounds, including terminals, of every unmoved component.
    a,_=layout.define('Deployed')
    for g,n,c,s in a.items:
        if g!='Head' or n.startswith('S18 |'): continue
        if n.startswith('Thermal floor'):
            floor=add('Support','Recessed thermal floor','metal',s.cut(box(-52,45,7.4,42,79,2)))
        elif n.startswith('Head downstream wall'):
            for i in range(4):
                s=s.cut(box(-7.2,23.6,33.6+4*i,3.4,1.8,1.8))
            add('Support','Side wall with insulated feedthrough allowance','trim',s)
        else:
            old.append(('Controller',n,c,s))
    add('Support','Dielectric carrier 1.7 mm','signal',box(-51.6,45.4,7.4,41.2,78.2,1.7))
    laminate=add('Board','ClockHead front ECO','pcb',box(-51,46,9.1,40,77,1.6))
    csvout("Pocket.csv","vertical_mm minimum_including_edges_mm remaining_floor_mm depth_mm",[(1.7,round(laminate.distToShape(floor)[0],5),2.4,1.6)])
    prior=next(r for r in json.loads((D.parents[1]/'boards/review/geometry.json').read_text()) if r['id']=='ClockHead')
    for part in prior['parts']:
        name=part['ref']
        if name.startswith('J'): continue
        u,v,w,h=part['box']
        height=2.7 if name=='U3801' else 2.0 if name.startswith(('X','U','R')) or '1206' in part['package'] else 1.4
        add('Board',name+' '+part['value'],'ink' if name[0] in 'XUR' else 'gold',
            box(-51+v-h/2,46+u-w/2,10.7,h,w,height))
    return floor

def leads(floor):
    rows=[]
    levels=11.65
    for r in csv.DictReader((D/'FrontPads.csv').open()):
        ref=r['ref']
        n=int(r['pin'])-1
        name=ref+'.'+r['pin']
        x,y=-51+float(r['v']),46+float(r['u'])
        add('Board',name+' land','gold',box(x-.8,y-1.5,10.7,1.6,3,.06))
        solder=add('Joints',name+' fillet allowance','orange',box(x-.85,y-1.6,10.76,1.7,3.2,1.35))
        sign=-1 if ref=='J3804' else 1
        pts=[(x,y+sign*1.6,levels)]
        span=0
        z=endz=levels
        bend=0
        if ref=='J3801':
            # Nested return bends lead down the bare edge strip of the PCB.
            # Turn up below the wire relief block. Transition to preformed
            # contacts in the 3 mm side-wall channel beside the relay reserve.
            xe=-16+2*n
            ye=43.5+2.5*n
            cy=121.1
            radius=(xe-x)/2
            endz=17.2+1.25*n
            bend=4.5
            m=bend/sqrt(2)
            pts += [(x,cy,z),(((x+xe)/2,cy+radius,z),(xe,cy,z)),
                    (xe,ye+bend,z),((xe,ye+bend-m,z+bend-m),(xe,ye,z+bend)),
                    (xe,ye,endz)]
            metal,span=blade(xe,ye,endz,n)
            add('Insert',name+' insulated stamped path',('red','blue','orange','dark')[n],metal)
        elif ref=='J3804':
            xe,ye=x,41.5
            pts.append((xe,ye,z))
        else:
            xe,ye=x,132
            pts.append((xe,ye,z))
        wire,length=route(pts,(0,sign,0))
        add('Wires',name+' '+r['net'][1:],('red','blue','orange','dark')[n] if ref=='J3801' else ('metal','dark','orange')[n],wire)
        rows.append([name,r['net'][1:],x,y,10.7,xe,ye,endz,round(length,3),bend,round(span,3),
                     round(length+span+1.6,3),round(solder.distToShape(floor)[0],4)])
    csvout('Leads.csv','lead net x y surface_z end_x end_y end_z jacket_mm min_bend_mm insert_path_mm pad_to_boundary_mm fillet_floor_mm',rows)
    for ref,xs,b,x,y,w,d,z in [
        ('J3804',[-39,-35,-31],9,-40.8,42.1,11.6,3.1,13.4),
        ('J3805',[-41,-45],9,-46.8,125,7.6,4,13.4),
        ('J3801',[-16,-14,-12,-10],10.7,-17.8,96,9.6,5,13.5)]:
        base=box(x,y,b,w,d,z-b)
        if ref=='J3801':
            base=base.fuse(box(-10.1,y,9,1.9,d,1.7)).removeSplitter()
        for xc in xs:
            base=base.cut(Part.makeCylinder(.8,d+1,V(xc,y-.5,levels),V(0,1,0)))
        add('Support',ref+' bonded strain relief envelope','seal',base)

def check():
    # Test new against new, and new against every retained controller solid.
    allitems=new+old
    bb=[s.optimalBoundingBox(False,False) for group,name,c,s in allitems]
    pairs=0
    hits=[]
    gaps=[]
    for i,(g,name,c,s) in enumerate(new):
        distance,neighbor=1e9,''
        for j,(h,n,_,t) in enumerate(allitems):
            if i==j: continue
            a,b=bb[i],bb[j]
            depth=min(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-
                      max(getattr(a,k+'Min'),getattr(b,k+'Min')) for k in 'XYZ')
            if j>i and depth>1e-6:
                pairs+=1
                v=s.common(t).Volume
                if v>1e-5:hits.append([name,n,round(v,7)])
            if g in ('Joints','Wires','Insert','Board') and h=='Controller' and depth>=-distance:
                gap=s.distToShape(t)[0]
                if gap<distance:
                    distance,neighbor=gap,n
        if neighbor:gaps.append([g,name,neighbor,round(distance,5)])
    csvout('Interference.csv','added counterpart volume_mm3',hits)
    csvout('Clearance.csv','group part retained_obstacle distance_mm',gaps)
    meta=[(len(old),len(new),len(new)*len(old)+len(new)*(len(new)-1)//2,pairs,len(hits))]
    csvout('Fit.csv','retained added pairs broad_phase_candidates intersections',meta)
    print('Head ECO',meta,hits[:8],flush=True)
    assert not hits

def save():
    Gui.showMainWindow()
    App.ParamGet('User parameter:BaseApp/Preferences/Document').SetInt('CountBackupFiles',0)
    doc=App.newDocument('Head')
    groups={}
    for group,name,color,shape in new+old:
        if group not in groups:
            groups[group]=doc.addObject('App::DocumentObjectGroup',group)
        obj=doc.addObject('Part::Feature','Part')
        groups[group].addObject(obj)
        obj.Label=name
        obj.Shape=shape
        view=obj.ViewObject
        view.ShapeColor=tuple(int(palette[color][i:i+2],16)/255 for i in (0,2,4))
        view.LineWidth=1
        if group=='Controller' or 'thermal floor' in name or 'Side wall' in name:
            view.Visibility=False
    doc.recompute()
    cam=Gui.activeDocument().activeView()
    cam.viewAxonometric()
    cam.fitAll()
    doc.saveAs(str(D/'Head.FCStd'))
    App.closeDocument(doc.Name)
    test=App.openDocument(str(D/'Head.FCStd'))
    test.recompute()
    items=[p for p in test.Objects if p.isDerivedFrom('Part::Feature')]
    assert len(items)==len(new)+len(old)
    assert all(p.Shape.isValid() for p in items)
    print('Reopened',len(items),'solids',flush=True)
    App.closeDocument(test.Name)
if __name__=='__main__':
    floor=hardware()
    leads(floor)
    check()
    save()
