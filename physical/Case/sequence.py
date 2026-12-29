"""Cold removal space for a stock 150603 cap, fuse and two tethered halves.

The locked and released endpoints use the same wires and one movable clip.
No assumption of a permissible hot disconnection, spring force or bayonet
rotation. Service the whole lead off the installation with both ends free.
"""
from math import tan
from lead import *
from holder import *
from breakout import force,therm,wire
from clamp import jaw

DRAW=39.
ROUTE=115.
R=23.
LAND=3.


def released(draw=DRAW,angle_deg=ROUTE):
    """Bend the protected tail. The whole free lead turns with the reducer."""
    m=Model('Release','Positive clip and holder • isolated')
    for k,p in hardware().items.items():
        loose=k in ('HVKnob','HVBayonet','F101','F101_1','F101_2')
        m.items[k]=p.at(v=(BODY_X-(draw if loose else 0.))*X)
    a=radians(angle_deg)
    f=Bend(ax(BODY_X-draw),-X,TAIL_OD,'ProtectedBend')
    f.line(LAND)
    f.toward(Z,R,angle_deg)
    before=BODY_X-LAND-R*a-SPLICE_X-.5*SPLICE_L
    assert before>2.9,before
    f.line(before+SPLICE_L/2.-BARREL/2.)
    t=Bend(f.p,f.t,TAIL_BARE,'StepJoint')
    t.line(STRIP)
    assert abs(f.length+t.length-(BODY_X-A_END+STRIP))<1.e-7
    supplied(m,f,'FUSED_P')
    supplied(m,t,'FUSED_P',True)
    u=-f.t
    w=u.cross(Y)
    end=Frame(f.p-u*A_END-AZ*w,u,Y,w)
    fixed=Model('Source')
    force(fixed,0,'Deployed')
    fixed.items={k:p for k,p in fixed.items.items() if k in ('SourceLeg','SourceStrip','SourceGuard')}
    m.merge(fixed)
    # Keep the actual Main, step-down and tail straight section with the
    # folded cable. Use the same deployed bow, stripped length and OD.
    main=Model('Electrical')
    force(main,0,'Deployed')
    main.items={k:p for k,p in main.items.items() if k.startswith(('W101_','Step'))}
    m.merge(main,basis=end.basis())
    for key in 'AB':
        b,tip=bypass(key,end)
        wire(m,b,key,0)
        wire(m,tip,key,0,bare=True)
    m.merge(jaw(0))
    return m,end


def bypass(key,end):
    """An exact-length outside service bow for each insulated thermostat wire."""
    run,tip=therm(0,'Deployed',key,0.,0.)
    sign=-1. if key=='A' else 1.
    p=end.move((0.,.80*sign,-1.60))
    t=Bend(p,end.u,1.30,'Service'+key)
    t.line(SLEEVE)
    t.shift(Y*sign,8.,6.50-.80)
    # Project back from the fixed stock arm through its final tangent.
    psi=radians(YAW[0])
    q=run.p-3.*stock(0).u-12.*(X*sin(psi)+Y*(1.-cos(psi)))
    side=q.y-t.p.y
    phi=acos(1.-abs(side)/16.)
    excess=run.length-t.length-3.-12.*psi-16.*(phi-sin(phi))
    a=acos(t.t.x)
    x=q.x-t.p.x
    z=t.p.z-q.z
    radius=(excess-x-z*tan(.5*a))/(a-2.*tan(.5*a))
    straight=(z-radius*(1.-cos(a)))/sin(a)
    tail=x-straight*cos(a)-radius*sin(a)-16.*sin(phi)
    assert min(radius,straight,tail)>0. and radius>=8.,(radius,straight,tail)
    t.line(straight)
    t.toward(end.w,radius,degrees(a))
    t.line(tail)
    t.shift(Y if side>0. else -Y,8.,abs(side))
    t.toward(Y,12.,YAW[0])
    t.line(3.)
    assert (t.p-run.p).Length<1.e-6 and abs(t.length-run.length)<1.e-6
    print('Service',key,'length, main bend, two leads',*[round(k,4) for k in
          (t.length,radius,straight,tail)],flush=True)
    return t,tip


def toolspace():
    # Body and bayonet free to turn in the detached area. The factory
    # interface remains an inferred section. A flashlight or coin is
    # unnecessary in this trial. Pull cap and fuse, keeping axial alignment.
    bound=31.75+1.12+FUSE_X-CAP
    assert DRAW>bound
    assert 6.35+.30<7.50 and 17.50+.30<18.
    assert 30.<bound
    print('Spare draw beyond max link and end stop',round(DRAW-bound,3))
    m,f=released()
    assert not m.strict()
    assert m.check()==([],[])
    # Feed the unplugged sleeve away into free space. A carrier must not
    # stay attached to the Station or constrain this off-bench gesture.
    outer=cyl(6.80,f.p,-f.u*85.)
    hits=[k for k,p in m.items.items() if intersection(outer,p.shape)>1.e-5]
    assert not hits,hits


if __name__=='__main__':
    toolspace()
