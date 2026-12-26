#!/usr/bin/python3
"""Verify the reopened native export in the actual M01 covers-off and closed assemblies."""
from shapes import *
def rows(path):return list(csv.DictReader(path.open()))
def overlap(a,b):
    x,y=a.BoundBox,b.BoundBox
    if any(min(getattr(x,c+'Max'),getattr(y,c+'Max'))-max(getattr(x,c+'Min'),getattr(y,c+'Min'))<1e-5 for c in 'XYZ'):return 0
    return a.common(b).Volume
def main():
    mech=ROOT.parents[1]/'housings/controller'
    doc=App.openDocument(str(mech/'Assembly.FCStd'))
    items=rows(mech/'Inventory.csv')
    others={e['object']:doc.getObject(e['object']).Shape for e in items if e['group']!='Supervisor'}
    # Omit the mechanical placeholder copy of this board. Use solids read from the
    # KiCad STEP export. A rotation (positive determinant) preserves package chirality.
    step=Part.read(str(ROOT/'Supervisor.step'));assert step.isValid()
    step.rotate(V(0,0,0),V(0,0,1),180)
    step.translate(V(-10,45,88))
    q=step.BoundBox;assert all(abs(a-b)<1.e-4 for a,b in zip([q.XMin,q.XMax,q.YMin,q.YMax,q.ZMin],[-70,-10,45,157,88]))
    solids=list(step.Solids)
    assert all(s.isValid() for s in solids)
    contacts=[]
    for idx,a in enumerate(solids):
        for b in solids[idx+1:]:
            if overlap(a,b)>1.e-5:contacts.append(('STEP',idx,b.BoundBox))
        for desc,b in others.items():
            if overlap(a,b)>1.e-5:contacts.append(('housing',idx,desc))
    locations=[]
    for p in rows(ROOT/'Parts.csv'):
        if p['Compact']=='FIT':locations.append((p['Reference']+' '+p['Value'],float(p['X_mm'])-70,float(p['Y_mm'])+45,float(p['Max_height_mm'])))
    routes=[]
    for p in rows(ARCH/'Ports.csv'):
        x,y=float(p['X_mm'])-70,float(p['Y_mm'])+45
        pin=p['reference']+'.'+p['pin'];probe=p['exit']=='+Z'
        locations.append((pin+' '+p['signal'],x,y,.05 if probe else 1.75))
        z=89.615+(.05 if probe else 1.75)
        sweep=Part.makeCylinder(.55 if probe else .4,28 if probe else 2,V(x,y,z))
        axis={'+Y':(0,1),'-Y':(0,-1),'+X':(1,0),'-X':(-1,0)}.get(p['exit'])
        if axis:
            sweep=sweep.fuse(Part.makeCylinder(.4,2,V(x,y,z+2),V(*axis,0)))
        routes.append((pin,p['exit'],x,y,sweep))
    for x in [-67,-13]:
        for y in [48,154]:routes.append(('M2 Driver','+Z',x,y,Part.makeCylinder(2.4,25,V(x,y,91.6))))
    assert len(solids)==1+len(locations)
    for tag,x,y,h in locations:
        def near(a,b):return abs(a-b)<.001
        at=[s for s in solids if near(s.BoundBox.Center.x,x) and near(s.BoundBox.Center.y,y) and near(s.BoundBox.ZMax,89.615+h)]
        assert len(at)==1,(tag,x,y,h)
        # The mechanical index must place the corresponding terminal or package at the same center.
        match=[e for e in items if e['group']=='Supervisor' and e['label']==tag]
        assert len(match)==1,(tag,match)
        obj=doc.getObject(match[0]['object']).Shape
        assert near(obj.BoundBox.Center.x,x) and near(obj.BoundBox.Center.y,y),(tag,x,y,obj.BoundBox)
    audit=[]
    for i,(ref,d,x,y,shape) in enumerate(routes):
        hits=[];lifted=[]
        for t in items:
            if t['group']=='Supervisor':continue
            if d=='+Z' and (t['group'] in ('Lid','Panel') or t['label'].startswith('F08')):continue
            if overlap(shape,others[t['object']])>1e-5:
                if d=='+Z' and t['label'].startswith(('Top actuator','Isolation key witness')):lifted.append(t['label'])
                else:hits.append(t['label'])
        for n,b in enumerate(solids):
            if overlap(shape,b)>1e-5:hits.append('step'+str(n))
        for name,_,_,_,s in routes[:i]:
            if overlap(shape,s)>1e-5:hits.append(name)
        audit.append([ref,d,x,y,'lid and actuators removed' if d=='+Z' else 'closed','clear' if not hits else '|'.join(hits),'|'.join(lifted)])
        if hits:contacts.append((ref,d,hits))
    write('Access.csv','terminal direction X Y condition nominal obstruction_if_not_lifted',audit)
    write('Fit.csv','metric value',[
        ['STEP solid count',len(solids)],['Reconciled terminal and package centers',len(locations)],
        ['Housing solids groups outside Supervisor',len(others)],['Nominal Z maximum STEP',round(q.ZMax,4)],
        ['Nominal Z maximum jacket sweep',round(max(c.BoundBox.ZMax for _,d,_,_,c in routes if d!='+Z'),4)],
        ['Nominal first departure, driver and SWD gauges',len(audit)],['Intersections over 0.00001 mm3',len(contacts)]])
    print('STEP checked',len(solids),'solids;',len(contacts),'contacts')
    assert not contacts,contacts
if __name__=='__main__':main()
