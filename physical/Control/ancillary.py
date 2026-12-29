"""Explicit local logic, analog and trip-supervisor connections."""
from substrate import F,B,GND,V3,V5,rect


def supervisors(b):
    w,d=b.wire,b.drop
    for x,y,n,r in ((45.7,27.8,704,760),(56.35,27.8,714,764),(23.7,37.4,736,810)):
        u=f'U{n}.'
        c='C8704.' if n==704 else f'C{n}.'
        w(u+'5',c+'1',width=.33)
        d(c+'1',(x+4.65,y),width=.34)
        d(c+'2',(x+4.65,y-1.55),width=.34)
        d(u+'2',(x-2.5,y),width=.34)
        w(u+'1',u+'6',width=.22)
        b.branch['RAILS_OK'].append((*b.pos(u+'1'),'F.Cu'))
        for j in (0,1):
            hi,lo=f'R{r+2*j}.',f'R{r+2*j+1}.'
            p=u+str(j+3)
            w(p,lo+'1' if not j else hi+'2',width=.22)
            w(hi+'2',lo+'1',width=.22)
            d(lo+'2',(b.pos(lo+'2')[0],y+6.35),width=.31)
            b.complete.add(b.net(p))
        first,last=f'R{r}.1',f'R{r+2}.1'
        w(first,(x-2.5875,y+4.3),(x+.3125,y+4.3),last,width=.19)
        b.branch[b.net(first)].append((*b.pos(first),'F.Cu'))


def logic(b):
    w,d=b.wire,b.drop
    # Each row gives the positive, capacitor-return and IC-return portal.
    for n,pin,gnd,v,g,r in (
        (531,5,2,(91.35,19.05),(87.35,19.05),(89,21.7)),
        (711,20,10,(106.5,9.6625),(104.025,9.95),(113.225,12.8)),
        (1807,5,2,(48.55,11.60),(48.55,15.55),(46.10,12.8)),
        (1850,5,3,(54.0,18.45),(54.0,20.0),(48.5625,21.60)),
        (1855,8,4,(116,20.0),(116,21.55),(109.85,22.65)),
        (1856,8,4,(116,24.0),(116,25.55),(109.85,26.65)),
        (1857,5,3,(60.90,19.05),(59.74,21.75),(55,20.35)),
        (1859,5,2,(61.175,38.68),(62.725,38.68),(55.70,39.9)),
        (1880,14,7,(72.675,59.14),(71.125,59.14),(81.85,54.05)),
        (31003,3,12,(29.925,44.65),(28.375,44.65),(39,45.85)),
        (530,3,12,(103.70,18.25),(99.85,18.25),(102.55,27.95)),
    ):
        c='C8530.' if n==530 else f'C{n}.'
        slim=n in (711,1855,1856,530,1880,31003)
        w(f'U{n}.{pin}',c+'1',width=.265 if slim else .32)
        d(c+'1',v,width=.33)
        d(c+'2',g,width=.33)
        if n==531:
            d('U531.2',(88.70,21.70),(89,21.40),width=.28)
        else:
            d(f'U{n}.{gnd}',r,width=.265 if slim else .32)
    w('J677.1',(54.6,4.6),(55,5.0),'TP8202.1',width=.28)
    b.complete.add('AGND')
    for led,res in ((2601,2611),(2602,2612),(90070,90070),(90071,90071)):
        src=f'R{res}.2'
        w(src,f'K{led}.1',width=.28)
        power=f'R{res}.1'
        x,y=b.pos(power)
        d(power,(x+1.20,y),width=.32)
        b.complete.add(b.net(src))


def handoff(b):
    """Keep the two tee pairs in order from the four contact sets."""
    w,d=b.wire,b.drop
    d('R2607.1',(122.2625,29.20),width=.32)
    w('K2601.4',(119.06,28.925),(119.3375,29.2025),'R2607.2',width=.25)
    b.complete.add('LOAD_LIMIT')
    d('K2601.6',(124.14,28.85))
    d('J2611.1',(110,65))
    d('K2602.6',(134.14,28.85))
    d('J2613.1',(113,65))
    w((124.14,28.85),(122,30.99),(122,46),(110,58),(110,65),layer=B,net='S3_T',width=.25)
    w((134.14,28.85),(131.25,31.74),(124.50,31.74),(122.8,33.44),
      (122.8,46.8),(113,56.6),(113,65),layer=B,net='S4_T',width=.25)
    w('K90071.6',(124.14,45.75),(116,53.89),'J90071.1',width=.24)
    w('K90070.6',(134.14,47.1),(133.0,48.24),(124.01,48.24),(119,53.25),'J90070.1',width=.24)
    b.complete.update(('S3_T','S4_T','S7_T','S8_T'))
