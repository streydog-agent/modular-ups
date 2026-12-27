"""Dedicated cold lifting points on the carrier, sleeves and partitions."""
from assemble import V, App, Part, Piece, bounds
from jointparts import block,join,GOLD,TEAL,NAVY,STEEL,ROSE
from loom import X,Y,Z
import carrier as ca

SPAN=400.
DIVIDERS=(67.,247.)
WRAPS=(88.,188.)


def lower_cover(c):
    # Pick tabs only. The complete carry load cannot pass through the lid.
    for unit,base,xx in (('Lid',ca.ROOF,(38.,239.)),('Leaf2',185.25,(27.,252.)),
                         ('Leaf1',154.75,(27.,252.))):
        for j,x in enumerate(xx,1):
            y=119. if unit=='Lid' else 36.
            thick=.70 if unit=='Lid' else .45
            p=ca.rounded(x,y,base,18.,43.,thick,2)
            c.add(unit,'Pull'+str(j),'Tab','Peel tab • independent plate lift',p,ROSE,'Web')
    # Through slots in the empty divider. Cut the rounded throats only
    # after removing the inverter, cords and both intermediate plates.
    k='Tray/K089'
    q=c.parts[k].shape
    for x in DIVIDERS:
        window=ca.soften(block(x-36,121,169,x+36,127,196),Y,9.)
        q=q.cut(window)
    c.fit(k,'Empty tray pull • radius both sides',q,'FR4')


def carrier(c):
    """Two full-width straps take the module weight under its add-on base.

    No new hole or load path through the OEM enclosure or through its
    contacts. Straps remain on the separate carrier during operation.
    """
    def rear(q):
        return Part.makeCompound([q]).mirror(V(0,SPAN/2,0),Y).childShapes()[0]
    def install(key,title,shape,color,grade):
        c.add('Inverter','Handle'+key,'Carrier grip',title,shape,color,grade)
    for i,x in enumerate(WRAPS,1):
        bottom=block(x-6,133.,127.734,x+18,267.,128.75)
        radius=ca.band(x-6,133.,130.50,24,1.75,ca.SHEET,90,True)
        leg=block(x-6,130.234,130.5,x+18,131.25,205.5)
        joint=join(bottom,radius,leg,rear(radius),rear(leg)).removeSplitter()
        for z in (192.,201.):
            b=Part.makeCylinder(1.31,7,V(x+6,126.5,z),Y)
            joint=joint.cut(b).cut(rear(b))
        install('Strap'+str(i),'Continuous insulated underside strap',joint,STEEL,'5052')
        install('Seat'+str(i),'Anti-walk bed below carrier',
                block(x-5.75,134.,128.75,x+17.75,266.,129.),TEAL,'Urethane')
    for side in (1,2):
        def add(k,title,q,color,stock):
            install(k+str(side),title,rear(q) if side==2 else q,color,stock)
        top=ca.soften(block(88,127.2,207.50,200,143.5,216.5),X,3.25)
        for j,x in enumerate(WRAPS,1):
            riser=join(block(x,127.2,187.,x+12,130.234,211.5),
                       block(x,129.,205.5,x+12,141.,210.5))
            for k,z in enumerate((192.,201.),1):
                p=V(x+6,126.75,z)
                axle=join(Part.makeCylinder(1.25,5,p,Y),
                          Part.makeCylinder(2.6,.45,p,Y),
                          Part.makeCylinder(2.6,.65,V(x+6,131.25,z),Y))
                riser=riser.cut(Part.makeCylinder(1.31,6,p,Y))
                add('Stud'+str(j)+str(k),'Captured cold rivet',axle,GOLD,'A4')
            top=top.fuse(riser)
        add('Grip','Grip behind the module • cold use only',top.removeSplitter(),TEAL,'PEEK')


def gauge(parts):
    """A cylindrical hand gauge enters from above and hooks in from +Y or −Y."""
    from fitcheck import Scene
    from assemble import positive
    import packcheck
    scene=Scene({k:p for k,p in parts.items() if p.unit in ('Chest','Tray','BlankAC','Inverter')})
    for i,(x,y) in enumerate(ca.PIVOTS,1):
        k='Tray/Dog'+str(i)
        scene.shapes[k]=ca.dog(x,y,90)
        scene.bb[k]=bounds(scene.shapes[k])
    data=[]
    def trial(k,state,q,empty=False):
        contacts=[]
        a=bounds(q)
        n=0
        for name,b in scene.bb.items():
            if not positive(a,b) or (empty and parts[name].unit in ('Inverter','BlankAC')):
                continue
            n+=1
            if scene.overlap(name,q)>1e-5:
                contacts.append(name)
        assert not contacts,(k,state,contacts)
        data.append([k,state,*a,n,len(contacts)])
    for j in (0,1):
        # Set diameter to 18 mm. The entry slab and tongue slab enclose
        # the entire gauge during each orthogonal leg of the approach.
        def put(state,q):
            if j:
                q=Part.makeCompound([q]).mirror(V(0,SPAN/2,0),Y).childShapes()[0]
            trial('Carrier '+str(j+1),state,q)
        put('vertical',block(108,146,188.25,180,164,251))
        put('hook',block(108,126.75,188.25,180,164,206.25))
        put('seat',Part.makeCylinder(9,72,V(108,135.75,197.25),X))
        x=DIVIDERS[j]
        # Three finger positions. The straight section of each rounded
        # opening admits three separate 21 mm gauges with no load on cables.
        for off in (-22,0,22):
            hole=Part.makeCylinder(10.5,80,V(x+off,84,182.5),Y)
            trial('Tray '+str(j+1),off,hole,True)
    return data
