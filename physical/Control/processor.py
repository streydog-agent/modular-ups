"""Pin-first processor fanout. Critical traces remain on the component face."""
from substrate import F,G1,P,I,G2,B,GND,V3,V5,rect


def cpu(b):
    w,d=b.wire,b.drop
    w('X701.3','U701.5',width=.19)
    w('X701.1','X701.4','C717.1',width=.36)
    d('C717.1',(85.35,17.825),width=.36)
    d('C717.2',(85.35,16.275),width=.36)
    d('X701.2',(78.85,16.175),width=.36)
    b.complete.add('OSC_IN')
    b.block(rect(79.46,16.95,80.54,22.75),(F,))
    w('U701.1','C713.1',width=.27)
    d('C713.1',(83.18,21.775),width=.35)
    d('C713.2',(82,19.05),width=.35)
    w('U701.16',(74.5,23.825),'C702.1',width=.27)
    d('C702.1',(71.5,22.725),width=.35)
    d('C702.2',(72.45,19.05),width=.35)
    w('U701.32',(71.625,33.75),'C703.1',width=.27)
    d('C703.1',(70.475,36.10),width=.35)
    d('C703.2',(68.925,36.10),width=.35)
    w('U701.48','C704.1',width=.27)
    d('C704.1',(83.25,37.825),width=.35)
    d('C704.2',(83.25,39.375),width=.35)
    w('U701.64','C705.1',width=.27)
    d('C705.1',(86.225,25),width=.35)
    d('C705.2',(87.775,25),width=.35)
    d('C706.1',(86.05,29.75),width=.35)
    d('C706.2',(87.95,29.75),width=.35)
    w('C705.1',(86.225,28.225),'C706.1',width=.35)
    for i,x,y in ((15,75,25.90),(27,74.30,31.25),(31,74.30,33.25),
                  (47,81.5,33.95),(63,82.175,26.75)):
        d('U701.'+str(i),(x,y),width=.27)
    # The two reference pins get separate local 100 nF capacitors fed from a
    # common post-bead bus, with the two larger capacitors upstream.
    w('U701.28',(70.475,31.75),width=.24)
    w('U701.29',(71.425,32.25),'C709.1',width=.24)
    w('C709.1','C707.1',width=.36)
    w('FB701.2',(63.4375,32.35),(70.475,32.35),width=.31)
    w('C708.1','C710.1',width=.40)
    d('FB701.1',(61.8125,33.6),width=.40)
    d('C707.2',(68.925,30.25),width=.35)
    d('C709.2',(68.05,34.075),width=.35)
    d('C708.2',(65.15,29.9),width=.35)
    d('C710.2',(63.90,33.45),width=.35)
    b.complete.add('VDDA')
    b.block(rect(63.1,30.96,70.9,33.7),(F,),vias=True)


def voltage(b):
    w,d=b.wire,b.drop
    for i,(key,pin) in enumerate(((26,14),(25,13),(24,12),(22,9))):
        land,tp,cap,r='J75'+str(key)+'.1','TP75'+str(key)+'.1','C75'+str(key)+'.','R85'+str(key)+'.'
        end=f'U701.{pin}'
        net=b.net(land)
        x,y=b.pos(cap+'1')
        xt,yt=b.pos(tp)
        # Uniform pitch keeps divider, guard and RF filter together.
        d(r+'2',(x,15.05),width=.28)
        d(cap+'2',(x,19.05),width=.28)
        w(tp,(xt,10.0),(x,10+abs(xt-x)),r+'1',width=.20)
        w(r+'1',(x-.80,13.025),(x-.80,y-.80),cap+'1',
          (b.pos(end)[0],y+abs(b.pos(end)[0]-x)),end,width=.19)
        if key==26:
            d(land,(81.45,2.5))
            d(tp,(xt,7.2))
            w((81.45,2.5),(79.65,4.3),(74.5,4.3),(xt,6.2),(xt,7.2),
              net=net,layer=B)
        if key==25:
            w(land,(77,4.75),(xt,6.57),tp)
        if key==24:
            d(land,(74.2,5.6))
            d(tp,(xt,7.2))
            w((74.2,5.6),(76.16,5.6),(xt,7.2),net=net,layer=B)
        if key==22:
            d(land,(91,3.40),(89.85,4.55))
            d(tp,(xt,7.2))
            w((89.85,4.55),(82.99,4.55),(xt,7.2),net=net,layer=B)
        b.complete.add(net)
    b.block(rect(73.03,7.9,79.26,22.80),(F,),vias=True)



def fpga(b):
    w,d=b.wire,b.drop
    w('X1801.3','U1802.3',width=.19)
    w('X1801.1','X1801.4','C1804.1',width=.36)
    d('X1801.2',(98,55.75),width=.36)
    d('C1804.1',(92.60,52.825),width=.36)
    d('C1804.2',(92.60,54.375),width=.36)
    b.block(rect(97.55,50.82,98.45,53.4),(F,))
    b.complete.add('XO_100M')
    w('U1806.3','C1806.1',width=.32)
    d('U1806.1',(101.00,55.55),width=.32)
    d('C1806.1',(107.65,56.20),width=.35)
    d('C1806.2',(107.65,54.65),width=.35)
    for j,(pin,dx,dy) in enumerate((
            (5,1.025,0),(11,1.20,0),(23,1.20,0),
            (26,0,1.20),(46,0,1.14),(50,0,-1.20),
            (55,1.20,0),(73,-1.20,0),
            (80,0,-1.20),(93,0,1.20),(100,0,1.20),
            (0,-1.20,0),(0,0,-1.33)),8301):
        n=1805 if j==8313 else j
        p,g=f'C{n}.1',f'C{n}.2'
        if pin:
            elbow=[(99,50.875)] if pin==5 else []
            w(f'U1802.{pin}',*elbow,p,width=.27)
        for name in (p,g):
            x,y=b.pos(name)
            d(name,(x+dx,y+dy),width=.35)
    for pin,x,y in ((6,99.5,47.75),(22,107.5,47.9),(33,109,44.5),(44,109,39),
                    (56,106.5,36.1),(79,97,37.5),(92,97,44)):
        d(f'U1802.{pin}',(x,y),width=.27,d=.50 if pin==6 else .55)
    # Offset the last 0.1 mm beneath the PGND annulus at pin 72. Leave a
    # straight F.Cu exit for K1_NO without narrowing the return to pin 73.
    d('U1802.72',(98.5,36.12),(98.4,36.22),width=.27)
