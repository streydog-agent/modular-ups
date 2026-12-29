"""Check the occupied two-pole breaker and the permanent earth window."""
from branch_shell import *
from branch_leads import through_pe,split,feed,drop,case_mouth,LAND,STOCK
from cord import stowed,deployed
from bond import bond,PEY,EARTH_X,LUG_STRIP,STUD1,STUD2,TAP_X,TAP_Z
from leads import Run

def branch():
    m=Model('SU202')
    for kit in (body(),rail(),bond(),shell(),paths()):
        m.merge(kit)
    return m

def check(m):
    count,errors=deep(m)
    assert not errors,errors
    print(count,'solids passed BOP checks')
    assert m.check()==([],[])
    for i in (0,1):
        a=case_mouth(i)
        for n in ('L','N','PE'):
            b=split(i,n)
            assert abs(a.pos.x-b.x)<1.e-6
            assert (b-a.pos).Length+CORE_D/2<JACKET/2-1.25
    green=through_pe()
    lengths={k:feed(k).length+drop(k).length for k in ('L','N')}
    assert min(green.length-n for n in lengths.values())>250.
    print('Green length between jacket ends',mm(green.length),'L/N trim',
          *[mm(green.length-v) for v in lengths.values()])
    # The two cut residues include conductor strip tails. Section of the
    # uncut earth opened to the pressure seat is not a severance.
    for name in ('OEM_L','OEM_N','LOAD_L','LOAD_N','W90001'):
        p=m.items[name]
        assert len(p.shape.Solids)==1 and p.native.minimum>=12.4
    for i,v in enumerate((O,BRANCH_MOVE)):
        current=Model('Position').merge(m,v=v)
        result=list(current.collisions(deployed() if i else stowed()))
        assert not result,result
    # Straight tool access with clamp, top plate and wires installed
    # last. No pressure screw is accessed through an energized lid.
    reduced=Model('Pole tool check').merge(body()).merge(rail())
    for x in POLE.values():
        for s in (-1,1):
            point=V(x,CY+s*34.2,DIN+49.50)
            tool=cyl(7.5,point-2.18*Z,45*Z)
            assert max(intersection(tool,p.shape) for p in reduced.items.values())<1.e-5
    active=Model('Operated',RET)
    shield(active,28.)
    assert active.check()==([],[])
    fixed=Model('Fixed cover')
    fixed.items={k:p for k,p in m.items.items() if k not in active.items}
    slide=block(CX-11.1,112.25,84.56,CX+11.1,174.25,85.46)
    assert max(intersection(slide,p.shape) for p in fixed.items.values())<.0001
    assert not list(active.collisions(fixed))
    # Longitudinal rail and lid clearances are independent of position.
    clear=cyl(12.,(CX,CY,83.45),24*Z)
    assert max(intersection(clear,p.shape) for p in (*active.items.values(),*fixed.items.values()))<.0001
    # Remove the dead front first. Gauge the complete tool shank above
    # the nut flats or recessed key, with both PE runs in position.
    opened={k:p for k,p in m.items.items() if not (k.startswith(('Guard','QLid','QWell')) or k=='QShutter')}
    for tag,axis,d in [('PERing',STUD1+2.32*Z,11.8),('PEClamp',STUD2+3.8*Z,11.8),
                       ('PESetScrew',V(TAP_X,PEY,85.),7.5)]:
        tool=cyl(d,axis,50*Z)
        for k,p in opened.items():
            if not k.startswith(tag):
                h=intersection(tool,p.shape)
                assert h<.0001,(tag,k,h)
    print('Body check complete. Qualification, grounding, cable fit and heat on HOLD.')

if __name__=='__main__':
    check(branch())
