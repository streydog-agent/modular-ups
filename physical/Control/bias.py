"""Explicit hot loops, capacitor returns, Kelvin feedback taps and feed paths."""
from substrate import (F,G1,P,I,G2,B,GND,V3,V5,VIN,MOUNTS,LAYERS,
                       circ,rect,pt,k)
from placement import BUCKS


def planes(b):
    for h,(x,y) in MOUNTS.items():
        stop=circ(x,y,3.65,48)
        z=k.ZONE(b.pcb)
        z.SetIsRuleArea(True)
        z.SetLayerSet(k.LSET.AllCuMask(6))
        z.SetZoneName(h+' hardware clearance')
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowCopperPour(True)
        path=z.Outline()
        path.NewOutline()
        for a,c in stop:
            v=pt(a,c)
            path.Append(v.x,v.y)
        b.pcb.Add(z)
        b.block(stop,gap=0)
    plane=rect(.55,.55,159.45,69.45)
    for layer,name,net in [(G1,'Front continuous return',GND),
                           (G2,'Rear continuous return',GND),
                           (P,'3V3 station plane',V3),(I,'5V distribution',V5)]:
        b.zone(name,layer,plane,net,gap=.19,neck=.20)
    feed=[(1.3,9.0),(6.9,9.0),(9.5,6.4),(45,6.4),(47,4.4),
          (80.1,4.4),(84.1,5.9),(84.1,10.5),(81.0,10.5),
          (79.2,8.7),(48.2,8.7),(46.7,10.2),(34.7,10.2),
          (34.7,17.75),(25.1,17.75),(25.1,12.0),(13,12.0),
          (13,17.75),(1.3,17.75)]
    b.zone('F740 to both input banks',I,feed,'BUCK_12',priority=4,gap=.30,neck=.35,block=True)
    b.planes.append(('BUCK_12',feed,False))
    for net in (GND,V3,V5):
        b.planes.append((net,plane,False))
    b.planes.append((V5,feed,True))
    # Preserve a clear 5 V path through the mixed layer. Each branch is
    # measured again in the final fill, including actual via clearances.
    for area in [(14,13.4,22,24),(16,18.50,55.3,23.20),
                 (49.5,11.55,59.8,21.7),(19,22,24,66),
                 (20,63.35,131.5,69.4),(121.2,51,131.5,67),
                 (119,11,137,52),(55.25,59,57.65,66)]:
        b.block(rect(*area),(I,),net=V5,gap=.22,vias=False)


def supplies(b):
    w=b.wire
    b.drop('TP760.1',(58.4,15.10))
    b.drop('TP7643.1',(56.45,60.30))
    b.drop('TP1210.1',(27.10,32.2))
    w('J6815.1','F740.1','F1401.1',width=1.15)
    w('F740.1',(86.7,8),(87,7.7),'TP7404.1',width=.35)
    for x in (87.65,88.75):
        w('J6816.1',(x,3.05),(x,5.35),width=.58)
        b.via(GND,x,5.35,.7,.3)
    b.drop('TP7405.1',(90.95,9.05),width=.36)
    for y in (6.45,9.55):
        for x in (82.05,83.15):
            w('F740.2',(x,8),(x,y),width=.57)
            b.via('BUCK_12',x,y,.65,.3)
    for dy in (-.50,.50):
        w('F1401.2',(88.2,11.1+dy),(89.65,11.1+dy),width=.56)
        b.via('FAN12',89.65,11.1+dy,.65,.3)
        w('J1401.1',(157,44+dy),(155,44+dy),width=.65)
        b.via('FAN12',155,44+dy,.65,.3)
        b.drop('J1402.1',(157,47+dy),(155,47+dy),width=.65,d=.65,h=.3)
    w((89.65,11.6),(89.65,7.75),(90.95,6.45),(90.95,2.5),
      (92.425,1.025),(148,1.025),(151.25,4.275),
      (151.25,12.25),(155,16),(155,44.5),net='FAN12',width=.95,layer=B)
    w('TP1401.1','J1401.1',width=.38)
    b.complete.update(('FAN12','BUCK_12'))
    b.branch[VIN].append((*b.pos('F740.1'),'F.Cu'))


def regulator(b,n,x,y):
    """Rotate TI fig 10-85 to put VIN left of SW. Local offsets share one datum."""
    def q(dx,dy):
        return round(x+dx,6),round(y+dy,6)

    def zone(key,pin,loop):
        b.zone(f'U{n} '+key,F,[q(*p) for p in loop],b.net(pin),priority=6,
               gap=.17,neck=.16,block=True)

    def pins(prefix,number):
        return ['']+[prefix+str(number)+'.'+str(i) for i in range(1,12)]

    u=pins('U',n)
    l=pins('L',n)
    c,ci,cj,co,cp,ss=[pins('C',n+i) for i in range(6)]
    ru,rl=[pins('R',n+i) for i in (6,7)]
    en,off=[pins('R',91501+(n-740)*10+i) for i in (0,1)]
    tp=pins('TP',7400+(n-740)//10)
    net=b.net(l[2])
    w=b.wire
    # One straight departure per central terminal, copper widens outside the package.
    w(u[1],q(-.5,-1.45),q(-.775,-1.725),c[1],width=.32)
    w(u[3],q(.5,-1.45),q(.775,-1.725),c[2],width=.32)
    w(u[2],q(0,2.12),width=.32)
    w(q(0,2.12),l[1],width=.94)
    zone('switch',u[2],[(-.16,1.4),(.16,1.4),(.9,2.14),(.9,7.9),
                         (.5,8.3),(-.5,8.3),(-.9,7.9),(-.9,2.14)])
    zone('input',u[1],[(-9.95,-3.75),(-.8,-3.75),(-.25,-3.2),(-.25,-1.88),
                       (-.4,-1.4),(-.6,-1.4),(-1.05,-1.83),(-9.95,-1.83)])
    zone('return',u[3],[(-10,-6.85),(10,-6.85),(10,-4.5),(2.5,-4.5),
                        (1.65,-3.65),(1.65,-2.1),(.6,-1.4),(.4,-1.4),
                        (.25,-1.9),(.25,-3.8),(-.45,-4.5),(-10,-4.5)])
    zone('output',l[2],[(2.85,-3.25),(3.6,-4.0),(9.95,-4.0),(9.95,-1.6),
                        (5.2,-1.6),(4.25,-.65),(4.25,2.8),(4.8,3.35),
                        (4.8,7.95),(4.45,8.3),(2.45,8.3),(2.1,7.95),
                        (2.1,2.1),(2.85,1.35)])
    # The main banks share a short ground bar across both banks of capacitors.
    for dx in (-8.10,-4.50,.75,4.50,8.10):
        b.via(GND,*q(dx,-6.50 if dx!=.75 else -3.95),.65,.30)
    for dx in (-7.1,-4.5,-2.5):
        b.via('BUCK_12',*q(dx,-3.58),.65,.30)
    for dx in (3.9,5.05,8.1):
        b.via(net,*q(dx,-3.6),.65,.30)
    # Return FSEL and AGND independently. The soft-start node ends at its capacitor.
    b.drop(u[11],q(-1.9,.75),q(-2.5,1.35),width=.2)
    b.drop(u[4],q(1.9,.75),q(2.5,1.35),width=.2)
    w(u[9],ss[1],width=.2)
    b.drop(ss[2],q(-5.45,1.05),width=.35)
    b.drop(u[10],q(-2.3,.25),q(-2.5,.45),width=.2)
    w(q(-2.5,.45),q(-2.5,-3.58),layer=B,net='BUCK_12',width=.32)
    w(u[8],q(-2.4,-.75),q(-3,-1.35),q(-6.075,-1.35),en[2],off[1],width=.19)
    b.drop(off[2],q(-9.075,3.1),width=.3)
    if n==740:
        w(en[1],q(-9.075,-2.425),cj[1],width=.28)
    # PG has a dedicated exit on the other side of the VOS connection.
    b.drop(u[7],q(1.9,-.75),q(2.38,-1.23),width=.18)
    if n==750:
        w(q(2.38,-1.23),q(6.10,-1.23),layer=B,net=b.net(u[7]))
        b.branch[b.net(u[7])].append((*q(6.10,-1.23),'B.Cu'))
    # Keep VOS on the component face. FB crosses under the quiet side of L.
    w(u[6],q(2.325,-.25),co[1],width=.2)
    b.drop(u[5],q(2.25,.25),q(2.45,.45),width=.19)
    b.drop(ru[2],q(5.20,1.175),width=.24)
    w(q(2.45,.45),q(4.475,.45),q(5.20,1.175),layer=B,net=b.net(u[5]),width=.19)
    w(ru[2],rl[1],width=.24)
    b.drop(rl[2],q(9.65,2.825),width=.30)
    w(ru[1],q(5.15,2.825),q(4.2,3.775),width=.3)
    if n==750:
        w(tp[1],q(3.31,5.5),width=.36)
    else:
        w(tp[1],q(6.525,5.5),'R91503.1',q(4.05,6.425),width=.32)
        b.drop('R91503.2',q(6.7,4.775),width=.28)
        b.drop('R91601.1',(24.25,17),width=.25)
        w(q(2.38,-1.23),q(5.8,-1.23),q(6.7,-.33),q(6.7,4.775),
          q(8.7,4.775),(24.25,18.225),(24.25,17),net='B5_PG',layer=B,width=.2)
        b.complete.add('B5_PG')
    b.partial[net].add(l[2])
    for key in (ci,cj,co,cp):
        for pin in key[1:3]:
            b.partial[b.net(pin)].add(pin)
    b.complete.update(b.net(u[i]) for i in (2,5,8,9))
    b.block(rect(x-10.15,y-6.90,x+10.1,y+8.45),(F,),vias=True)
    b.block(rect(x-2.95,y-3.95,x+5.55,y+8.55),(B,I),vias=True)


def populate(b):
    planes(b)
    supplies(b)
    for n,x,y in BUCKS:
        regulator(b,n,x,y)


def protected_outputs(b):
    """The supply pin, current set, output and fault signal do not share a via."""
    for i,(x,end) in enumerate(((54.75,'J6801.1'),(66.25,'J6809.1'))):
        u='U'+str(781+i)+'.'
        ci='C'+str(781+i)+'.'
        co='C'+str(785+i)+'.'
        lim='R'+str(785+i)+'.'
        out=b.net(end)
        b.wire(ci+'1',(x-1.1625,12.35),u+'1',width=.44)
        b.drop(ci+'1',(x-3.025,13.6),width=.4)
        b.drop(ci+'2',(x-4.575,13.6),width=.4)
        b.drop(u+'2',(x,13.8),width=.40)
        b.wire(u+'1',(x-.95,14.0),(x-.35,14.6),(x+.35,14.6),
               (x+.95,14.0),u+'3',width=.30)
        b.drop(co+'2',(x-4.75,8.15),width=.40)
        b.wire(u+'5',(x,10.6),(x+.4,11),lim+'1',width=.2)
        b.drop(lim+'2',(x+5.55,11),width=.3)
        b.wire(co+'1',(x-1.1625,9.65),u+'6',width=.44)
        b.drop(u+'6',(x-.95,7.85),width=.45,d=.65,h=.3)
        b.wire((x-.95,7.85),(x-.25,7.15),(x+1.95,7.15),
               f'TP{764+i}.1',width=.25)
        far=b.pos(end)[0]-1.35
        b.drop(end,(far,2.50),width=.58,d=.65,h=.30)
        b.wire((x-.95,7.85),(x+4.40,2.50),(far,2.50),net=out,layer=B,width=.72)
        b.branch[out].append((far,2.5,'B.Cu'))
    b.drop('J6802.1',(71.4,.95),width=.58,d=.65,h=.30)
    b.drop('J671.1',(37.8,.95),width=.50,d=.65,h=.30)
