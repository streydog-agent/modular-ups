"""Matched shunt paths. The two 0603 input resistors reverse pair order."""
from substrate import F,B,I,V3,GND,rect


def shunts(b):
    for x,u,r,c,hi,lo in [(95.2,'U8401',8401,'C8400','TP8401.1','TP8402.1'),
                           (100.8,'U505',530,'C530','TP1203.1','TP1202.1')]:
        positive,negative='R'+str(r)+'.','R'+str(r+1)+'.'
        b.wire(hi,(x-1.4,5.025),(x-.825,5.6),positive+'1',width=.24)
        b.wire(lo,(x+1.4,4.15),(x,5.55),(x,7.375),(x+.825,8.2),negative+'1',width=.24)
        for pin,res,t in ((8,positive,1),(1,negative,-1)):
            # The north resistor straddles the incoming negative lead. Equal
            # sums of horizontal travel at 45 degrees on both complete paths.
            bypass=[(x+1.65,7.625),(x+1.65,9.975)] if t>0 else []
            b.wire(res+'2',*bypass,(x+t*.825,10.8),(x+t*1.3,11.275),f'{u}.{pin}',width=.24)
        b.complete.update(b.net(p) for p in (hi,lo,c+'.1',c+'.2'))
        supply='C'+u[1:]+'.'
        b.wire(u+'.2',u+'.3',u+'.4',width=.33)
        b.drop(u+'.3',(x-2.55,13.825),width=.34)
        b.wire(u+'.7',u+'.6',(x+2.125,13.825),(x+2.45,14.15),(x+2.45,15.875),
               supply+'1',width=.32)
        b.drop(supply+'1',(x+3.2,16.25),width=.34)
        b.drop(supply+'2',(x-.6,16.25),width=.34)
        b.wire(u+'.5',(x+1.30,17.3),width=.18)
        b.branch[b.net(u+'.5')].append((x+1.3,17.3,'F.Cu'))


def limits(b):
    """All four comparator references stay on the front with no stubs on L2."""
    w,d=b.wire,b.drop
    for number,x in ((535,92.2),(539,92.2),(546,95.775),(537,95.775)):
        hi,lo=f'R{number}.',f'R{number+1}.'
        for end in (hi+'1',lo+'2'):
            d(end,(x,b.pos(end)[1]),width=.29)
        w(hi+'2',lo+'1',width=.21)
        b.complete.add(b.net(hi+'2'))
    w('U530.4',(101.9,22.40),(101.35,22.95),(94.0,22.95),'TP1212.1')
    w('R536.1',(94,22.525),(94,22.95))
    w('U530.6',(100.60,19.30),(100.25,18.95),(98.375,18.95),net='MAIN_PK_REF')
    w('TP1213.1','R546.2')
    w('U530.11',(101.90,24.10),(101.35,23.55),(95.875,23.55),'R539.2')
    w('U530.9',(100.6,27.40),(100.25,27.75),(99.775,27.75),'R538.1')
    w('C537.2','R540.2',width=.29)
    w('U531.4',(90.1375,23.8375),'R541.2','C537.1',width=.21)
    b.branch['PACK_SET'].append((*b.pos('C537.1'),'F.Cu'))


def measured(b):
    """Route low-impedance analog lines on L6 over dedicated L5 reference."""
    w,d=b.wire,b.drop
    for x,tp,via in ((96.5,8407,94.45),(102.1,1211,103.95)):
        d(f'TP{tp}.1',(via,17.30),width=.21)
        w((via,17.30),(x,17.30),width=.21,net=b.net(f'TP{tp}.1'))
    for pin,x,y in ((7,99.95,22.2),(5,101.25,22.2),(8,99.95,24.65),(10,101.25,24.65)):
        d(f'U530.{pin}',(x,y),width=.21)
    w((94.45,17.3),(99.35,22.20),(99.95,22.20),(101.25,23.50),(101.25,24.65),
      net='POST_I',layer=B)
    w((103.95,17.3),(102.75,17.3),(101.25,18.80),(101.25,22.2),
      (102.25,23.2),(102.25,24.65),(101.40,25.50),(100.80,25.50),(99.95,24.65),
      net='BR_I',layer=B)
    d('R721.1',(64.225,18.225))
    d('R723.1',(64.225,25.15))
    d('U531.3',(87.0125,23.50))
    w((94.45,17.3),(93.975,17.3),(87.775,23.50),(87.0125,23.50),
      (69.50,23.50),(64.225,18.225),net='POST_I',layer=B)
    w((99.95,24.65),(99.20,23.90),(90.35,23.90),(89.90,24.35),
      (65.025,24.35),(64.225,25.15),net='BR_I',layer=B)
    # The second leg of the command is a filtered feedback measurement.
    d('C537.1',(89.575,27.60))
    w((89.575,27.60),(89.575,29.425),'TP8405.1')
    d('R722.1',(63.35,22.525),(63.35,25.60))
    w((63.35,25.60),(65.35,27.60),(89.575,27.60),net='PACK_SET',layer=B)
    d('R541.1',(90.25,25.375))
    d('R8403.1',(70.975,26.90))
    w('TP8403.1',(70.975,26.90),(71.125,26.75),'U701.18')
    d('R8403.2',(67.225,26.00),width=.32)
    w((90.25,25.375),(89.475,26.15),(76.50,26.15),(75.60,25.25),(72.625,25.25),(70.975,26.9),
      net='PACK_DAC',layer=B)
    b.complete.update(('POST_I','BR_I','PACK_SET','PACK_DAC'))


def filters(b):
    """Continuous front traces from each current RC network to the ADC inputs."""
    d,w=b.drop,b.wire
    for n,x in ((721,70.85),(722,69.25),(723,67.65)):
        d(f'C{n}.2',(x,19.225),width=.30)
    w('R721.2',(65.875,18.55),width=.19)
    w('TP8408.1',(64.175,17.30),(65.425,18.55),(71.2,18.55),(71.65,19),(71.65,20.975),'C721.1',
      (70.85,23.15),(74.30,26.60),(76.8,26.60),(77.5,25.90),'U701.10',width=.19)
    w('R722.2',(65.875,21.00),width=.19)
    w('TP8406.1',(64.675,20.45),(65.225,21.00),(68.475,21.00),'C722.1',
      (69.25,23.9),(71.6,26.25),'U701.17',width=.19)
    w('C723.1',(67.65,22.70),(66.4,23.95),'R723.2',(65.875,24.65),
      (63.95,26.575),(63.95,27.45),(65.25,28.75),'U701.22',width=.19)
    w((63.95,27.45),'TP1224.1',width=.19)
    # The isolated end-sensing RC goes through the one vacant interior site
    # on the top pin bank. The controlled short crossing has no intermediate vias.
    d('U701.11',(77,25.60),width=.18,d=.5,h=.25)
    d('R90101.2','C9012.1',(81.65,14.15),width=.22)
    w((77,25.6),(77,22.625),(81.65,17.975),(81.65,14.15),net='END_ADC',layer=I)
    d('C9012.2',(81.65,12.25),width=.30)
    b.complete.update(('POST_ADC','BR_ADC','SET_ADC','END_ADC'))
    b.block(rect(68.9,23.1,88,27.9),(B,),vias=False)
    b.block(rect(93.6,18.85,102,26.9),(F,B),vias=False)
