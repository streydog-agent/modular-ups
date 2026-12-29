"""Travel box, carrying shelf and closure. External doubler lies below Z zero."""
from datum import *
import locks,handwell,spines,pillows,parking,fieldkit,tapes

ROOT=-1.60


def corner(z,height):
    return roundrect(0,0,z,L,D,height,2.4)


def skin():
    """Folded and corner welded. Trim corners after the four bends."""
    shape=block(0.,0.,0.,L,D,H-METAL)
    shape=shape.makeFillet(2.40,[e for e in shape.Edges if e.BoundBox.ZMax<.1])
    cavity=block(METAL,METAL,METAL,L-METAL,D-METAL,H)
    cavity=cavity.makeFillet(1.20,[e for e in cavity.Edges if e.BoundBox.ZMax<1.3])
    return bore(shape,cavity)


def bowl():
    m=Model('Base','Lower tray')
    shape=locks.positions(m,skin(),'Base')
    m.add('Pan','Lower well • 1.2 folded 5052',shape,INK,CASE,FORM,'CK-Pan')
    plate=roundrect(3.,3.,ROOT,L-6.,D-6.,1.50,4.)
    adhesive=roundrect(3.,3.,-.10,L-6.,D-6.,.10,4.)
    m.add('Stiffener','Belly • external load plate',plate,SKIRT,CASE,LASER,'CK-Runner')
    m.add('Bond','Belly • structural bond',adhesive,SEAL,'structural epoxy film','bond','CK-Bond')
    for n,(a,b) in enumerate(((2.50,208.10),(209.10,D-2.50))):
        liner=roundrect(2.5,a,METAL,L-5.,b-a,.5,2.)
        if n==0:
            liner=parking.apply(m,liner)
        m.add('Foot'+str(n),'Floor • dielectric abrasion liner',liner,
              '94B0B3',PC,'die cut','CK-Bed-'+str(n))
    plate=prism([(x,208.10,z) for x,z in ((2.6,1.2),(L-2.6,1.2),(L-1.2,2.6),
                (L-1.2,89.15),(1.2,89.15),(1.2,2.6))],Y)
    m.add('Split','Central load web • welded to base',plate,INK,CASE,LASER,'CK-Split')
    pillows.support(m,False)
    pillows.edge_strips(m)
    m.merge(fieldkit.field())
    return m


def lid():
    m=Model('Roof','Closure')
    shape=locks.positions(m,corner(H-METAL,METAL),'Roof')
    for i in handwell.CENTRES:
        shape=bore(shape,handwell.axis(i).apply(handwell.hole()))
    m.add('Skin','Lift-off closure • two grip windows',shape,LID,CASE,LASER,'CK-Roof')
    return m


def shelf():
    m=Model('Shelf','Carrying cassette')
    m.add('Sheet','Shelf • structural diaphragm',spines.floor(),AL,CASE,LASER,'CK-Shelf')
    spines.ribs(m)
    locks.positions(m,None,'Shelf')
    handwell.install(m)
    spines.liner(m)
    pillows.support(m,True)
    return m


if __name__=='__main__':
    kit=Model('Shell')
    for make in (bowl,shelf,lid):
        m=make()
        assert not m.strict()
        assert m.check()==([],[])
        trouble=list(m.collisions(kit))
        assert not trouble,trouble
        kit.merge(m,prefix=m.name+'_')
    print('Envelope',dim(kit.shape),flush=True)
