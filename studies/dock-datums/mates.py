"""Shared interface, controlled adverse cases and inert coupon. Run after both assemblies."""
from core import *
import build, dock, inverter, bank, tempfile
from joint import interface
from base import Assembly
CI=D.parent/'dock-interface'

def shifted(s,x=0,y=0,z=0):
    t=s.copy()
    t.translate(V(x,y,z))
    return t

def unit(name):
    doc=App.openDocument(str(ROOT/'housings'/name/'Assembly.FCStd'))
    rows=[]
    for g in doc.Objects:
        if hasattr(g,'Group'):
            for p in g.Group:
                if not p.Name.startswith('MECH_'):continue
                c='blue' if g.Name in ('Connector','Wiring') else 'seal' if 'seal' in p.Label else 'trim'
                rows.append((g.Name,p.Label,c,p.Shape.copy()))
    App.closeDocument(doc.Name)
    return rows

def matrix():
    src=unit('source')
    head=unit('controller')
    tail=[(g,n,'case',s) for g,n,s in load('consolidation/tail/Tail.FCStd')]
    assert src and head and tail
    ca=Assembly(); cb=Assembly(); small=Assembly(); large=Assembly()
    dock.cover_a(ca);dock.cover_b(cb)
    inverter.build(small,False)
    inverter.build(large,True);bank.pod(large)
    cases=[]
    cached={}
    def measure(q):
        if id(q) not in cached:cached[id(q)]=bounds(q)
        return cached[id(q)]
    def mate(label,left,right,x=0):
        one=[(n,q,measure(q)) for _,n,_,q in left]
        two=[(n,shifted(q,x),[v+x if j in (0,3) else v for j,v in enumerate(measure(q))]) for _,n,_,q in right]
        pairs=checks=0
        hits=[]
        for n,s,b in two:
            for m,t,f in one:
                pairs+=1
                if not positive(b,f):continue
                checks+=1
                v=s.common(t).Volume
                if v>1e-5:hits.append(f'{m} + {n} ({v:.4f})')
        cases.append([label,x,pairs,checks,len(hits),' | '.join(hits),'HOLD'])
    pitch=P['source_pitch']
    mate('J106 to J105A',head,src)
    mate('J105B to J105A',src,src,pitch)
    mate('J105B to J107',src,tail,pitch)
    mate('A transit guard',ca.items,src)
    mate('B transit guard',head,cb.items)
    mate('Source B spare guard',src,cb.items,pitch)
    mate('Compact at head',head,small.items,-P['head_width'])
    mate('Expansion at head incl pod',head,large.items,-P['head_width'])
    mate('Absent inverter / clear shutter',head,[('Go','X-80 shutter plane','ink',box(-81,0,0,1,284,112))])
    output(D/'Mates.csv','joint right_translation_X pairs narrow hits collisions_mm3 release',cases)
    print('MATES',cases,flush=True)
    return src,tail,ca.items,cb.items

def presentation(pieces,path,controls):
    doc=App.newDocument('Interface')
    build.set_controls(doc,controls)
    groups={}
    ids=[]
    for group,n,c,s,ctrl in pieces:
        p=build.add_object(doc,groups,group,n,c,s)
        if ctrl:
            k,axis,factor=ctrl
            build.expression(p,axis,k,factor)
            ids.append((p.Name,axis,factor,k))
    def test(d):
        for cell,(name,_) in enumerate(controls,2):
            targets=[row for row in ids if row[-1]==name]
            assert targets
            def pos(key,ax):return getattr(d.getObject(key).Placement.Base,ax.lower())
            z=[pos(key,ax) for key,ax,_,_ in targets]
            d.Motion.set('B'+str(cell),'2.5 mm')
            d.recompute()
            for (key,ax,factor,_),old in zip(targets,z):assert abs(pos(key,ax)-old-2.5*factor)<1e-4
    return build.save(doc,path,compound([p[3] for p in pieces]),trial=test)

def displays(src,tail,ca,cb):
    m=Kit('source')
    interface(m)
    pieces=[]
    for g,n,c,s in m.items():
        a=bounds(s)[0]<40
        ctrl=('Separate','X',1) if a else ('HookOpening','Y',-1 if n.startswith('D19') else 1) if n.startswith(('D19','D20')) else None
        pieces.append(('FixedA' if a else 'FloatingB',n,c,s if a else shifted(s,-86),ctrl))
    result=[presentation(pieces,D/'Master',[('HookOpening','Show hooks lifted away from keeper. Inspection pose only.'),('Separate','Opening between stops. Set hooks open before translation.')])]
    # Real M01 shells and closure solids in a two-source line. No live copper, cards or leads.
    pieces=[('Plate','Fixture base','case',box(-42,-22,-8,332,218,8),None)]
    shell=[p for p in src if p[0] in ('Dock','Frame','Base','Connector','Cooler','Fan','Fasteners','Panel') and not p[1].startswith(('S26','S16'))]
    for k in (0,1):
        for group,n,c,s in shell:
            if n.startswith(('D19','D20')):
                if k==0:ctrl=('HookOpening','Y',-1 if n.startswith('D19') else 1)
                else:ctrl=('TailHook','Y',-1 if n.startswith('D19') else 1)
            else:ctrl=None
            pieces.append(('First' if k==0 else 'Second',n,c,shifted(s,86*k),ctrl))
    for _,n,c,s in ca:pieces.append(('Aguard',n,c,s,None))
    for _,n,c,s in tail:pieces.append(('CodedTail',n,c,shifted(s,172),('TailGap','X',1)))
    for _,n,c,s in cb:pieces.append(('Bguard',n,c,shifted(s,254),None))
    pieces.append(('Stand','B cradle','trim',box(258,8,0,8,157,10),None))
    result.append(presentation(pieces,CI/'Coupon',[('HookOpening','Simulated lift at first seam'),('TailHook','Simulated lift at coded end'),('TailGap','Open coded tail plane after lifting hooks')]))
    output(D/'Reopen.csv','item FCStd_solids STEP_solids FCStd_mm3 STEP_mm3 centroid_delta_mm check release',result)
    # Vary a named radial clearance. Manufacture neither coupon.
    lines=[]
    for value in (.30,.18):
        P['pilot_clearance']=value
        alt=Kit('source')
        interface(alt)
        l=alt.lines['D13']
        with tempfile.TemporaryDirectory() as td:
            result=build.native_part(l,Path(td))
        lines.append([value,2*(P['guides_y_z_r'][0][2]+value),round(value-2*P['guide_location']-2*P['guide_radius']-P['support_error'],4),*result[1:]])
    P['pilot_clearance']=.30
    output(D/'Variation.csv','pilot_clearance bore_diameter residual_mm FCStd_solids STEP_solids FCStd_mm3 STEP_mm3 centroid_delta_mm check release',lines)

def stacks():
    m=Kit('source');interface(m)
    gasket=m.lines['D17'].shapes[0]
    seated=2*(P['body_offset']-P['land_depth'])
    area=gasket.Volume/seated
    rows=[]
    for direction in (-1,1):
        delta=2*(P['stop_tolerance']+P['land_tolerance'])
        gap=seated+direction*delta-(P['axial_wear'] if direction<0 else 0)
        free=P['gasket_free']-direction*P['gasket_tolerance']
        load=area*P['seal_pressure_high_MPa' if direction<0 else 'seal_pressure_low_MPa']
        for n in (1,2):
            limit=n*P['max_latch_N']
            # 70 N for springs and entry friction, 35 N cable reaction. Assumptions only.
            total=load+70+35
            rows.append([direction,n,round(gap,3),round(free,3),round(100*(1-gap/free),2),round(area,2),round(load,2),round(total,2),limit,round(limit-total,2),'REJECT' if n==1 or limit<total else 'TARGET ONLY','HOLD'])
    output(D/'Seal.csv','stack latches seated_mm free_mm squeeze_pct area_mm2 seal_N total_N assumed_available_N residual_N rule release',rows)
    # Wrong orientation or partial opening. Evaluate pilots against actual sleeve / receiving wall.
    p=shifted(m.lines['D11'].shapes[0],-P['source_pitch'])
    s=m.lines['D13'].shapes[0]
    wall=box(4,15,9,2,143.5,88)
    tests=[]
    for name,dx,dy,dz,turn in [('nominal',0,0,0,False),('partial',1.5,0,0,False),('off axis',0,.45,0,False),('upside down',0,0,0,True)]:
        q=shifted(m.lines['D14'].shapes[0] if turn else s,dx,dy,dz)
        if turn:q.rotate(V(0,87,54),V(1,0,0),180)
        hit=p.common(q).Volume+p.common(wall).Volume
        tests.append([name,dx,dy,dz,round(hit,4),round(p.distToShape(q)[0],4),
            'REJECT - missing proof' if name!='nominal' else 'Geometric target only','HOLD'])
    output(D/'Pilot.csv','case gap_mm lateral_mm vertical_mm interference_mm3 nearest_sleeve_mm decision release',tests)
    # Two actually modeled hook positions. A rigid seated hook cannot slide across a keeper.
    hook=shifted(m.lines['D19'].shapes[0],-86)
    keep=m.lines['D18'].shapes[0]
    paths=[]
    for opening in [0,2.5]:
        for gap in [0,.5,2,5,7.5,12,16]:
            h=shifted(hook,0,-opening)
            k=shifted(keep,gap)
            paths.append([opening,gap,round(h.common(k).Volume,5),round(h.distToShape(k)[0],5),'HOLD'])
    output(D/'Hook.csv','opening_Y gap_X interference_mm3 minimum_mm release',paths)

if __name__=='__main__':
    stacks()
    args=matrix()
    build.begin()
    displays(*args)
