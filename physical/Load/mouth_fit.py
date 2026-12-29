"""Aperture, moving gate, dual press and ventilation gauge checks."""
from outlet import *
from clocking import slots,lamps,dcvent

def touch(m,shape,eps=.00001):
    b=bounds(shape)
    hits=[]
    for key,p in m.items.items():
        if positive_overlap(b,bounds(p.shape)):
            h=shape.common(p.shape).Volume
            if h>eps:
                hits.append((key,round(h,6)))
    return hits

def unlocked():
    f=guard()
    p=f.items['GatePin']
    p.shape=shift(p.shape,-1.8*Z)
    return f

def gatecheck():
    f=unlocked()
    assert not deep(f)[1]
    shank=cyl(1.80,(PIN_X,PIVOT.y,PIVOT.z-8.81),-32*Z)
    assert not touch(f,shank)
    for d in (0.,1.,4.,7.,8.5):
        a=gate(d)
        assert not list(a.collisions(f))
    # Whole raised angular sweep. The web at radius >=12 retracts
    # beyond the guard, approaching only the narrow tube and lock pin.
    for d in range(0,181,10):
        a=gate(PULL,d)
        assert not list(a.collisions(f)),d
        assert bounds(a.shape)[2]>15.
    # Failure if the gate is left in front of the in-service opening.
    hit=intersection(gate().items['Gate'].shape,elbow('J9301',INPUT,PLUG_FRAME).shape)
    assert hit>100.
    print('Closed-gate rejection',mm(hit),'mm³')
    for packed in (True,False):
        m=face(packed)
        assert m.check()==([],[])
        assert not deep(m)[1]
        a=gate() if packed else gate(PULL,180.)
        assert not touch(a,shank)
        for y in ([FACE_Y,SPARE] if packed else [SPARE]):
            # Probe each earth, blade and transverse aperture. Include
            # the tip of the T opening as a separate challenged line.
            for dy,dz in [(-8.7122,0.),(3.175,6.35),(3.175,-6.35),(3.175,-11.)]:
                probe=cyl(1.5,(ACF,y+dy,GFCIZ+dz),-30*X)
                assert touch(m,probe),(packed,y,dy,dz)
        if packed:
            assert not list(m.collisions(stowed()))
        assert not touch(m,slots()) and not touch(m,lamps())
    print('Guard gauge and 19 swing poses clear')

def buttons():
    # The pin is in the common lock. An independent spring holds an air
    # gap at rest. Only an intentional press can touch the OEM actuator.
    gap=BACK-KEY_TIP-1.20
    assert .56<gap<.58
    travel=MAX_TRAVEL-gap
    assert 1.6<travel<1.7
    for name,u,color in BUTTONS:
        p=transform_point((u,KEY_Y,-4.30),PLUG_FRAME)
        for press in (0.,gap,MAX_TRAVEL):
            k=keeper(False,name,press)
            body=Model('Button fixture').merge(oem()).merge(face(False))
            body.merge(elbow('J9301',INPUT,PLUG_FRAME))
            key=body.items['NTS_'+name]
            key.shape=shift(key.shape,max(0.,press-gap)*X)
            if press==MAX_TRAVEL:
                other=Model('Fixed')
                other.items={k1:v for k1,v in body.items.items() if k1!='NTS_'+name}
                assert not touch(other,key.shape)
            assert k.check(verbose=False)==([],[])
            bad=list(k.collisions(body))
            assert not bad,bad
            tip=k.items['Key'+name]
            reach=tip.shape.distToShape(key.shape)[0]
            assert abs(reach-max(0.,gap-press))<.0001,(press,reach)
            finger=cyl(8.35,p+press*X,-26*X)
            assert not touch(k,finger)
            assert not touch(body,finger)
    print('Press Ø8.35, initial air',mm(gap),'stroke',mm(MAX_TRAVEL),'button travel',mm(travel))

def inserted(packed):
    return keeper(packed).merge(elbow('J9301',INPUT,PARK_FRAME if packed else PLUG_FRAME))

def pullcheck():
    # After the branch has left the case and J9302 is released.
    for packed in (False,True):
        socket=parkwell() if packed else face(False).merge(oem())
        frame=PARK_FRAME if packed else PLUG_FRAME
        a=inserted(packed)
        assert not deep(a)[1] and not deep(socket)[1]
        for name,u in LOCKS:
            p=transform_point((u,TIE_Y,PLATE_BOTTOM-.02),frame)
            assert not touch(a,cyl(5.5,p,-55.*frame[3]))
        assert a.check(verbose=False)==([],[])
        for d in (0.,1.,4.,8.,12.,16.,20.,22.,26.):
            b=Model('Withdrawal').merge(a,v=-d*frame[3])
            bad=list(b.collisions(socket))
            assert not bad,(d,bad)
            if d==26.:
                assert b.shape.distToShape(socket.shape)[0]>2.
        print('Hold-down and 26 withdrawal clear',socket.name)
    v=slots()
    a=inserted(False)
    mask=a.items['J9301'].shape
    gap=v.distToShape(mask)[0]
    assert abs(gap-.02)<.0001
    assert not touch(a,v)
    assert intersection(shift(mask,.03*Z),v)>0.
    print('Conditional US projected clearance',mm(gap),'shift .03 rejected')

if __name__=='__main__':
    gatecheck()
    buttons()
    pullcheck()
