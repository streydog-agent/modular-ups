"""Copper at the clock transceiver, passive pass-through and CAN tap."""
from substrate import F,B,G1,G2,GND,V3,V5,rect


def links(b):
    w=b.wire
    # Both active pass-throughs touch a receive pin directly. This avoids
    # tees or via stubs. Continue through adjacent SOIC gaps to the far dock.
    for pin,port,t in [(12,2,-1),(11,3,1)]:
        x0,x1,x2=145+t*1.27,145+t*.30,145+t*.635
        w(f'J1801.{port}',(x0,10.9),(x1,11.87),(x1,28.25),(x2,28.585),
          f'U1801.{pin}',(x2,32.5),(x0,33.135),(x0,37.45),(x1,38.42),
          (x1,56.35),(x0,57.32),f'J1802.{port}',width=.16)
    # C1 and C4 remain floating with respect to this assembly. Move both
    # outside the digital lines, on the opposite face and beyond two planes.
    for pin,x0,x1 in [(1,141.19,138.80),(4,148.81,150.40)]:
        a,c=f'J1801.{pin}',f'J1802.{pin}'
        b.drop(a,(x0,11.1))
        b.drop(c,(x0,57.9))
        w((x0,11.1),(x1,11.1+abs(x1-x0)),(x1,57.9-abs(x1-x0)),(x0,57.9),net=b.net(a),layer=B)
    # Keep both fanouts within one pad pitch of the SOIC. The differing
    # lengths of the horizontal legs account for changes in pair spacing.
    w('U1801.10',(146.905,31.45),(148.005,32.55),(149.78,32.55),
      (152.60,35.37),(152.60,51.4),(151.50,52.5),'J7412.1',width=.16)
    w('U1801.9',(148.175,31.625),(148.5,31.95),(150.75,31.95),
      (153.20,34.4),(153.20,51.4),(154.30,52.5),'J7411.1',width=.16)
    w('U1801.14','U1801.13','C1801.1',width=.42)
    b.drop('C1801.1',(143.095,26.65),width=.38)
    b.drop('C1801.2',(141.545,26.65),width=.38)
    for i in (3,6,7):
        pin=f'U1801.{i}'
        b.drop(pin,(b.pos(pin)[0],37.25),width=.35)
    w('U1801.2',(143.095,36.525),(142.620,37),'TP1805.1')
    for j,r in enumerate((1878,1877)):
        x=145.635+j*1.27
        y=40.5+j*2
        a,c=f'U1801.{4+j}',f'R{r}.1'
        b.drop(a,(x,37.25))
        b.drop(c,(143.8,y))
        w((x,37.25),(x,y-x+143.8),(143.8,y),layer=B,net=b.net(a))
        b.drop(f'R{r}.2',(139.8,y),width=.26)
        b.branch[b.net(a)].append((*b.pos(c),'F.Cu'))
    b.branch['CLK_RX'].append((*b.pos('TP1805.1'),'F.Cu'))
    b.complete.update(('CLK_A','CLK_B','CLK_R_ISO','REF_TEST','TX_Y','TX_Z'))
    b.block(rect(143.2,10.3,146.8,58.7),(F,),vias=True)
    b.block(rect(151.65,33.6,154.6,54.1),(F,),vias=True)


def can(b):
    for c,p,t in [(6,'J7402.1',-1),(7,'J7403.1',1)]:
        a=126+t*.635
        b.wire(f'U707.{c}',(a,64.25),(126+t*1.4,65.015),p,width=.16)
    b.wire('U707.3','C8707.1',width=.38)
    b.drop('C8707.1',(126.6,54.575),width=.38)
    b.drop('C8707.2',(126.6,53.025),width=.38)
    b.drop('U707.2',(126.635,58.40),width=.38)
    b.drop('U707.8',(127.905,63.4),width=.38)
    b.wire('U707.5','C718.1',width=.36)
    b.drop('C718.1',(122.275,60.2),width=.36)
    b.drop('C718.2',(120.725,60.2),width=.36)
    b.complete.update(('CANH','CANL'))
    b.block(rect(124.1,62.65,127.9,66.2),(F,),vias=True)


def turnaround(b):
    """Route driven clocks by hand over the two solid returns."""
    w,d=b.wire,b.drop
    # The control lines break out in order. Reverse order between the two
    # interleaved banks by crossing only on opposite sides of both planes.
    d('U1802.69',(100,35.75),(99.75,36.0),(99.75,37.65),width=.19)
    d('U1802.68',(100.5,36.85),width=.19)
    d('U1802.7',(100,47.15),width=.16)
    for net,start,end,elbow,tp in (
        ('CLK_D',(99.75,37.65),(115.95,37.65),[(119.55,41.25),(135.35,41.25)],1807),
        ('CLK_DE',(100.5,36.85),(116.15,36.85),[(118.50,39.20),(136.50,39.20)],1806),
        ('CLK_RX',(100,47.15),(118.60,36.75),[(136.50,36.75),(136.75,37)],1805)):
        rear=[(102.05,47.15),(110.80,38.40),(116.95,38.40)] if net=='CLK_RX' else []
        w(start,*rear,end,net=net,layer=B,width=.19)
        b.via(net,*end)
        w(end,*elbow,f'TP{tp}.1',width=.19)
        b.complete.add(net)
    w('TP1806.1',(138.3,40.2),(138.95,39.55),(141.675,39.55),'R1878.1',width=.19)
    w('TP1807.1',(138.30,43.4),(138.45,43.55),(141.575,43.55),'R1877.1',width=.19)
    b.via(GND,117.45,35.75)
    b.via(GND,116.35,39.35)
    d('U1807.6',(47.05,10.90),width=.21)
    d('TP1941.1',(47.05,16.75),width=.21)
    d('U1802.8',(100.5,48.40),width=.19,d=.50)
    w((47.05,10.90),(47.05,16.75),(47.05,27.00),(68.45,48.40),(100.5,48.40),layer=B,net='CLK_FB',width=.20)
    b.complete.add('CLK_FB')
