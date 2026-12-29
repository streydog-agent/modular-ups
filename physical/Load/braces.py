"""Paired anti-tip tools for use on the upright empty case only."""
from branch_shell import *
import handwell

# Coordinates relative to QF, front panel facing the inverter. Two straps
# bear under the rounded return without crossing the tool clips.
EDGE=-367.
CASE=handwell.Frame(V(EDGE,-4.,Z0-handwell.H),Y,-X,Z)
WELL=CASE.at(handwell.axis(0))
PIVOT=V(-419.50,0,-11.70)
S=1.80

def shape():
    profile=[(-436.70,-15.90),(-419.50,-15.90),(-419.50,-11.70),
             (-433.45,-11.70),(-433.70,-4.25),(-404.72,80.),
             (-404.72,86.40),(HOOK_X+.25,86.40),
             (HOOK_X+.25,85.10),(-398.25,85.10),
             (-398.25,90.85),(-408.95,90.85),
             (-408.95,81.00),(-436.70,-4.15)]
    a=prism([V(x,-S*.50,z) for x,z in profile],S*Y)
    for r,points in [(.95,(0,1,2,3,10,11)),(.35,(4,5,6,12,13)),(.19,(7,8,9))]:
        edges=[e for e in a.Edges if abs(e.tangentAt(0).y)>.99 and
               any(hypot(e.CenterOfMass.x-profile[i][0],e.CenterOfMass.z-profile[i][1])<.02
                   for i in points)]
        a=a.makeFillet(r,edges)
    return a

def fitted():
    m=Model('Anti-tip pair','Service tools')
    a=shape()
    for n,y in enumerate(BRACES,1):
        m.add('AntiTip'+str(n),'Handwell to QF stabilizer',shift(a,y*Y),ACCENT,
              'FR4 G10 1.80',CUT,'LD-105',role='brace',
              note='Seal cut edges, dull corners. Stow in the case.')
    return m

def packed():
    m=Model('Braces')
    phi=radians(77.8)
    # Long axis first, stack in Z. Leave air between the two laminates.
    u=V(cos(phi),-sin(phi),0.)
    v=-Z
    w=u.cross(v)
    a=orient(shape(),O,u,v,w)
    p=-V(*bounds(a)[:3])
    for n,(item,y) in enumerate(zip(fitted().items.values(),BRACES)):
        m.items[item.ref]=item.at(basis=(p+(n*(S+.10)+y)*Z,u,v,w))
    return m

def surface():
    skin=bore(block(0.,0.,123.8,424.,355.,125.),
              handwell.axis(0).apply(handwell.hole()),handwell.axis(2).apply(handwell.hole()))
    m=Model('Support')
    m.add('Roof','Cover',CASE.apply(skin))
    m.add('Well','Finger return',WELL.apply(handwell.pocket()))
    m.add('Pad','Floor',WELL.apply(handwell.pad()))
    return m


# Inboard by 11 mm to accept each detached tool. QF datum here is
# relative to the closed case, not relative to the inverter.
SHIFT=11.
TILT=-5.5
NOSE=V(HOOK_X+.25,0,85.10)

def thread(stage,r):
    """Tool pose and branch offset during insertion. r in 0..1 within step."""
    assert 0<=r<=1
    angle=TILT
    off=-SHIFT
    slide=height=0.
    lift=.58
    if stage=='Enter':
        slide=-15.
        height=20.*(1.-r)
    elif stage=='Reach':
        slide=-15.*(1.-r)
    elif stage=='Seat':
        angle=TILT*(1.-r)
        lift*=1.-r
    else:
        assert stage=='Edge'
        angle=lift=0.
        off=-SHIFT*(1.-r)
    rot=App.Rotation(Y,angle)
    delta=rot.multVec(NOSE-PIVOT)-(NOSE-PIVOT)
    p=PIVOT-rot.multVec(PIVOT)+V(off-delta.x+slide,0.,height+lift)
    return ((p,rot.multVec(X),Y,rot.multVec(Z)),off*X)

def fixture(y):
    # Constant sections of the roof, aperture and support across each hook.
    # Each brace passes inside radius tangencies on the long sides.
    skin=block(-463.,y-1.,-.70,-367.,y+1.,.50)
    window=block(-464.15,y-2.,-1.,-415.85,y+2.,1.)
    cheek=block(-419.5,y-1.,-33.55,-416.5,y+1.,-1.75)
    wall=union(cheek,block(-433.,y-1.,-10.75,-419.4,y+1.,-1.75))
    lip=wall.makeFillet(4.30,[e for e in wall.Edges
                    if abs(e.CenterOfMass.x+433.)<.001 and e.BoundBox.YLength>1.99])
    m=Model('Travel surface')
    m.add('Lip','Section',lip)
    m.add('Skin','Section',bore(skin,window))
    # Bench pitch window around the nearest end of QF. No hidden holes.
    outer=block(X0,y-1.,.5,X0+11.,y+1.,Z1)
    eye=block(HOOK_X,y-1.1,83.95,HOOK_X+4.,y+1.1,Z1+1.)
    return m,bore(outer,eye)

def check():
    from collar import cradle
    from plug_lock import parkwell
    from branch_fit import branch
    s=fitted()
    q=branch()
    m=surface()
    assert not list(s.collisions(q))
    assert not list(s.collisions(m))
    assert not list(s.collisions())
    # Nominal contact at upper shelf. Pressure from rotation reaches
    # the toe under the rim and the vertical handwell wall.
    for item in s.items.values():
        assert item.shape.distToShape(m.items['Well'].shape)[0]<1e-5
        assert item.shape.distToShape(q.items['QLid'].shape)[0]<1e-5
    full=Model('Branch on lid').merge(q).merge(parkwell())
    assert not list(full.collisions(m))
    for angle in range(0,121,5):
        a=cradle(float(angle),True)
        assert not list(a.collisions(m))
        assert not list(a.collisions(s))
    for name in ('Enter','Reach','Seat','Edge'):
        if name=='Enter':
            # Actual lower floor and complete rib, both hooks at full width.
            for r in [0.,1.]:
                f,d=thread(name,r)
                a=Model('Tools').merge(s,basis=f)
                bad=list(a.collisions(m))+list(a.collisions(Model('Q').merge(q,v=d)))
                assert not bad,(name,r,bad)
        h,top=fixture(BRACES[0])
        for idx in range(21):
            f,d=thread(name,idx/20.)
            a=shift(orient(shape(),*f),BRACES[0]*Y)
            hits=[intersection(a,g.shape) for g in h.items.values()]
            hits+=[intersection(a,shift(top,d))]
            assert max(hits)<1e-5,(name,idx,hits)
        print('Clear',name)

def exchange(save=False):
    m=packed()
    assert m.check()==([],[])
    assert deep(m)==(2,[])
    p=HERE/'Exchange'/'Braces.step'
    if save:m.shape.exportStep(str(p))
    a=Part.read(str(p))
    print('Readback',vec(bounds(a)),len(a.Solids))
    assert len(a.Solids)==2
    for s,i in zip(a.Solids,m.items.values()):
        s.check(True)
        assert abs(s.Volume-i.shape.Volume)<.001
        assert vec(bounds(i.shape))==vec(bounds(s))
    return m

if __name__=='__main__':
    exchange('--write' in sys.argv)
    check()
