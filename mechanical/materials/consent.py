"""Independent LV consent keys above the two separated S06 spaces."""
from dataclasses import replace
from assemble import V,Part,Piece,pose,apply,bounds
from loom import X,Y,Z,Loom
from jointparts import block,join,BRASS,STEEL,GOLD,NAVY,TEAL,ARCTIC,BLUE,ROSE,GRAPHITE
import carrier as ca
from fixtures import proxy

KEYS=(('A','S90013',-55.,136.4,138.7),('B','S90014',-25.,147.9,150.2))
SHIFT=.83


def build(run,down=()):
    """Place the complete key mechanism in the deployed head reference.

    The sealed actuator travels with the lid. The contact and all traces
    stay on a single mechanical support spanning both chassis side rails.
    """
    out={}
    def add(k,title,q,color,code):
        p=proxy('Head','Consent_'+k,q,title,color,code,'NO membrane and independent flex')
        assert p.uid not in out
        out[p.uid]=p
    def host(k,q,title):
        src=run['Head/'+k]
        assert q.isValid() and 0<q.Volume<src.shape.Volume
        out[src.uid]=replace(src,shape=q,title=title)
    lid=run['Head/MECH_Lid'].shape
    plate=run['Head/MECH_Panel022'].shape
    device=run['Head/MECH_Reserved005'].shape
    harness=Loom()
    # Rigid mechanical bridge, insulated and fixed at each end. Clear
    # the protruding supervisor terminal on the right. No force on a PCB.
    rail=block(-72.82,140.50,91.90,-7.18,148.50,93.90)
    rail=rail.cut(block(-13.2,140.,91.5,-10.8,143.0,94.))
    add('Saddle','Insulated actuator bridge • H03 to H04',rail,STEEL,'6061')
    for j,(x,u) in enumerate([(-73.,-72.82),(-7.18,-7.)],1):
        add('Bond'+str(j),'Support lap • 0.18',block(x,140.5,91.90,u,148.5,93.90),
            TEAL,'Epoxy')
    for tag,k,x,y0,card in KEYS:
        move=SHIFT if tag in down else 0.
        y=144.5
        compression=max(0.,move-.30)
        def part(name,title,q,color,stock):
            add(k+name,k+' • '+title,q,color,stock)
        # Seat the actuators on the structural roof. Keep identification
        # and membrane procurement areas separate from the original HMI.
        lid=lid.cut(ca.disk(x,y,98,2.55,7))
        plate=plate.cut(ca.rounded(x-4.25,y-4.25,103,8.50,8.50,3,1.5))
        guard=ca.rounded(x-4.,y-4.,104.,8.,8.,5.,1.55)
        guard=guard.cut(ca.disk(x,y,103.,3.18,7))
        part('Bezel','Guard higher than key',guard,NAVY,'PEEK')
        part('Seal','Sealed membrane and wiper allowance',
             join(ca.ring(x,y,99,2.55,1.15,5),ca.ring(x,y,104,3.18,1.15,.22)),
             TEAL,'VMQ')
        part('Push','No conductor to operator',
             join(ca.disk(x,y,98.25-move,1.15,7.40),ca.disk(x,y,105.35-move,2.92,2.85)),
             TEAL if tag=='A' else ROSE,'PEEK')
        # Both switch bodies and their LV flex stay on the frame. This
        # is an RFQ gauge with internal air and working, isolated points.
        housing=ca.rounded(x-3.6,140.85,94.10,7.2,7.3,2.95,.60)
        housing=housing.cut(block(x-2.75,141.40,94.52,x+2.75,147.70,96.65))
        housing=housing.cut(ca.disk(x,y,96.35,1.15,1.15))
        housing=housing.cut(block(x-1.10,147.45,94.60,x+1.10,148.50,94.80))
        part('Body','Momentary dry NO contact shell',housing,BLUE,'PPS')
        part('Backing','Fully bonded insulating seat',
             block(x-3.25,141.20,93.90,x+3.25,147.80,94.1),ARCTIC,'Epoxy')
        shaft=join(ca.disk(x,y,96.15-compression,.98,1.80),
                   ca.disk(x,y,96.10-compression,1.75,.38))
        part('Stem','Independent insulated dome',shaft,GRAPHITE,'PEEK')
        part('Bridge','Gold jumper inside the dry switch',
             block(x-1.35,y-.65,95.90-compression,x+1.35,y+.65,96.10-compression),
             GOLD,'Au')
        # Separate terminals return to the throw on the same channel.
        # Geometric contact dwell is 0.18 at 0.83 depression.
        pts=[(148.15,94.70),(160.20,94.70),(160.20,84.70),(card+1.35,84.70),
             (card+1.35,76.20)]
        def route(t,xc,w,h,net):
            name=k+t
            harness.sweep(name,net,k,'Guardian '+tag,[(xc,v,z) for v,z in pts],2.1,w,h,X)
            return harness.parts[name]
        jacket=route('Flex',x,2.20,.20,'Jacket')
        for sign,idx,net in ((-1,'1','Guarded CTRL_3V3'),(1,'2','CONSENT_'+tag)):
            xx=x+sign*.52
            foil=route('Trace'+idx,xx,.40,.035,net)
            jacket=jacket.cut(foil)
            part('Trace'+idx,idx+' • '+net,foil,BRASS,'Cu')
            terminal=ca.disk(xx,y,94.62,.28,.93-max(0.,compression-.35))
            lead=block(xx-.20,144.35,94.6825,xx+.20,148.15,94.7175).cut(terminal)
            part('Lead'+idx,'Individual switch tail '+idx,lead,GOLD,'Au')
            part('Point'+idx,'NO spring '+idx,terminal,GOLD,'Au')
            foot=block(xx-.20,card+1.20,75.65,xx+.20,card+1.50,76.20)
            part('Terminal'+idx,'Card edge '+idx,foot,GOLD,'Cu')
        part('Flex','Direct strain-relieved pair • 2.2 × 0.20',jacket,TEAL,'Polyimide')
        part('Anchor','Stationary tail clamp on front surface',
             block(x-1.70,card+1.50,75.5,x+1.70,card+2.60,80.),ARCTIC,'FR4')
        # .10 terminal clearance including the solder annulus.
        box=block(-70.,y0,14.,-23.,y0+10.7,80.)
        assert abs(box.cut(device).Volume)<1e-5
        device=device.cut(box)
        core=block(-70.,card,14.,-23.,card+1.2,80.)
        cut=block(x-1.70,card+1.20,75.,x+1.70,card+2.60,81.)
        area=box.cut(core).cut(cut)
        part('Card','S06 '+tag+' • 1.20 substrate',core,TEAL,'FR4')
        part('Field','Remaining S06 '+tag+' board faces',area,ARCTIC,'Reserve')
        chase=block(x-1.7,card+1.2,80.,x+1.70,161.,87.3)
        device=device.cut(chase)
    host('MECH_Lid',lid,'Insulated S90013 and S90014 plunger seals')
    host('MECH_Panel022',plate,'ID band between the two independent keys')
    host('MECH_Reserved005',device,'Residual S06 allowance after independent assemblies')
    return out,harness


def install(members,packed):
    if not packed:
        return members
    transform=pose('Head',True).multiply(pose('Head',False).inverse())
    return {k:replace(p,shape=apply(p.shape,transform)) for k,p in members.items()}


def proof(run,emit):
    import packcheck
    cases=[]
    for pressed in [(),('A',),('B',),('A','B')]:
        out,h=build(run,pressed)
        # Full installed check elsewhere, isolate each working mechanism
        # here including the other key and the bridge/bond interface.
        moving={k for k in out if k.endswith(('Stem','Push','Point1','Point2','Bridge'))}
        counts,failed=packcheck.audit(out,moving,'Consent '+' '.join(pressed))
        assert not failed,failed
        for tag,key,x,y,card in KEYS:
            def q(s):
                return out['Head/Consent_'+key+s].shape
            gap=q('Stem').distToShape(q('Push'))[0]
            g=[]
            for j in ('1','2'):
                v=q('Bridge').distToShape(q('Point'+j))[0]
                assert abs(v-(0. if tag in pressed else .35))<1e-5,(tag,j,v)
                g.append(round(v,6))
                for a,b in [('Trace'+j,'Lead'+j),('Lead'+j,'Point'+j),('Trace'+j,'Terminal'+j),
                            ('Terminal'+j,'Card'),('Terminal'+j,'Anchor')]:
                    assert q(a).distToShape(q(b))[0]<1e-5,(tag,a,b)
            assert abs(gap-(0. if tag in pressed else .30))<1e-5
            cases.append([' '.join(pressed) or 'none',key,x,144.5,round(gap,6),*g,counts[-1]])
    emit('Consent','pressed ref centre_x centre_y shaft_mm point1_mm point2_mm conflicts',cases)
    emit('ConsentFlex','member net length_mm radius_mm width_mm thickness_mm',[
        [k,h.links[k][0],round(d,6),r,w,t] for k,(d,r,w,t) in sorted(h.routes.items())])
    emit('ConsentPath','member node x y z bend_mm',
         [[k,n,round(x,6),round(y,6),round(z,6),a] for k,n,x,y,z,a in h.vertices])


def primitive(doc,p):
    if p.key.startswith('Consent_') and p.key.endswith(('Point1','Point2')):
        from assemble import App
        a,b,c,u,v,w=bounds(p.shape)
        o=doc.addObject('Part::Cylinder','Point')
        o.Radius=.28
        o.Height=w-c
        o.Placement=App.Placement(V((a+u)/2,(b+v)/2,c),App.Rotation())
        return o


def controls(doc,sheet,objects):
    for j,(label,v) in enumerate([
            ('Key A travel • 0 to 0.83 mm','0 mm'),('Key B travel • 0 to 0.83 mm','0 mm'),
            ('A stem','=B7 > 0.30 mm ? B7 - 0.30 mm : 0 mm'),
            ('B stem','=B8 > 0.30 mm ? B8 - 0.30 mm : 0 mm'),
            ('A contact','=B9 > 0.35 mm ? B9 - 0.35 mm : 0 mm'),
            ('B contact','=B10 > 0.35 mm ? B10 - 0.35 mm : 0 mm')],7):
        sheet.set('A'+str(j),label)
        sheet.set('B'+str(j),v)
    sheet.setStyle('A7:B8','bold','add')
    doc.recompute()
    for n,(_,k,*_) in enumerate(KEYS):
        for target,cell in (('Push',7),('Stem',9),('Bridge',9)):
            p=objects['Head/Consent_'+k+target]
            p.setExpression('Placement.Base.z',f'{p.Placement.Base.z} mm - Review.B{cell+n}')
        for j in ('1','2'):
            p=objects['Head/Consent_'+k+'Point'+j]
            p.setExpression('Height',f'0.93 mm - Review.B{11+n}')


def check(doc,objects):
    for left,right in ((.3,0),(.65,.83),(.83,0),(0,.83),(0,0)):
        doc.Review.set('B7',f'{left:g} mm')
        doc.Review.set('B8',f'{right:g} mm')
        doc.recompute()
        for (tag,k,*_),travel in zip(KEYS,(left,right)):
            def q(s):
                return objects['Head/Consent_'+k+s].Shape
            assert abs(q('Push').distToShape(q('Stem'))[0]-max(0.,.30-travel))<1e-5
            for j in ('1','2'):
                assert abs(q('Point'+j).distToShape(q('Bridge'))[0]-min(.35,max(0.,.65-travel)))<1e-5
                assert abs(q('Point'+j).common(q('Bridge')).Volume)<1e-5
