"""Vector review views from the transfer evidence. No CAD connectivity here."""
from html import escape

INK='#132f49'
DIM='#425c70'
COLD='#9b3c19'
RUN='#006965'
RET='#234db0'
RED='#9c263c'
GREY='#e8eff6'

class Page:
    def __init__(self,w,h,name):
        self.lines=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">',
                    '<title>'+escape(name)+'</title>',
                    '<style>text {font-family:DejaVu Sans,Arial,sans-serif} path{stroke-linecap:round;stroke-linejoin:round}</style>',
                    f'<rect width="{w}" height="{h}" fill="white"/>']
    def txt(self,x,y,label,size=17,color=INK,weight=400,anchor='start'):
        self.lines.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(label)}</text>')
    def rect(self,x,y,w,h,fill=GREY,stroke='none'):
        self.lines.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
    def line(self,d,color=INK,width=4):
        self.lines.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"/>')
    def dot(self,x,y,color=INK,r=5):
        self.lines.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>')
    def term(self,x,y,ref,caption,color,w=120):
        self.rect(x-w/2,y-30,w,60,'white',color)
        self.txt(x,y-4,ref,17,INK,700,'middle')
        self.txt(x,y+18,caption,15,color,400,'middle')
    def pin(self,x,y,tag):
        self.dot(x,y,INK,13)
        self.txt(x,y+5,tag,14,'white',700,'middle')
    def body(self):
        return '\n'.join(self.lines+['</svg>',''])


def overview():
    a=Page(1860,1280,'T4 power and fault paths')
    t=a.txt
    t(42,51,'T4   |   One isolated 12 V converter, two selectable primary sources',32,INK,700)
    t(42,83,'SharedHead  •  ColdSwitch and CarrierFeed  •  probe map for design review only',19,DIM)
    a.rect(1525,20,290,63,'#fbeded')
    t(1670,58,'HOLD   /   0 units   /   0 J',20,RED,700,'middle')
    t(42,135,'01   COLD     /     First keyed H post, 24–29.2 V',22,COLD,700)
    t(42,166,'Moving J91005 mates to J9671 only while held. S4 raw and manual cutoffs remain upstream.',16,DIM)
    a.line('M60 240 H1460',COLD)
    a.line('M60 411 H1460',RET)
    a.line('M994 240 V152 H1220 V240',COLD)
    for x in (994,1220):
        a.dot(x,240,COLD)
    a.term(1107,152,'Q91106','cold bypass',COLD,160)
    for x,r,d,w in [(125,'J91005.1','START_P',130),(310,'R91101','5.6 mΩ',124),
            (492,'Q91109','LM5069 pass',144),(718,'Q91101','D → S',128),
            (905,'Q91102','S → D',128),(1107,'R91106','12 Ω',158)]:
        a.term(x,240,r,d,COLD,w)
    t(391,202,'HOT_SENSE',15,COLD,700,'middle')
    t(619,201,'COLD_IN',15,COLD,700,'middle')
    t(814,289,'CPLUS_SS',16,DIM,700,'middle')
    t(991,284,'C_PRE',15,COLD,700,'middle')
    for x,r,d in ((125,'J91005.2','START_N'),(718,'Q91103','D → S'),(905,'Q91104','S → D')):
        a.term(x,411,r,d,RET,130)
    t(824,462,'CMINUS_SS',16,DIM,700,'middle')
    a.line('M220 240 V411',COLD)
    a.term(220,330,'C91102','220 nF',COLD,120)
    a.dot(220,411,RET)
    a.line('M410 285 V411',COLD)
    a.term(410,330,'Q91120','R91121 tail',COLD,143)
    # The two raw shunts both attach upstream of R91101.
    a.line('M410 298 V285 H220 V240',COLD)
    a.dot(220,240,COLD)
    a.dot(410,411,RET)
    t(518,338,'No shared return',16,DIM,700)
    for x,ref,label in [(1270,'C91001','A–D + C91002'),(1394,'R91002','7.5 kΩ')]:
        a.line(f'M{x} 240 V411',INK)
        a.term(x,325,ref,label,INK,117)
        a.dot(x,240,COLD)
        a.dot(x,411,RET)
    t(1310,201,'VIN_PRI',16,COLD,700,'middle')
    t(1242,457,'PRI_RET',16,RET,700,'middle')
    a.rect(1460,160,188,340,'#edf4fb',INK)
    for y,s,f,w in [(201,'U91001',22,700),(227,'= U2501',17,400),(274,'Cincon',19,700),
                    (303,'CQB100W8-',18,400),(325,'36S12N',18,400),(369,'pin 2 sink',16,700),
                    (397,'R2504 absent',16,700),(452,'pin 6 open',16,400)]:
        t(1554,y,s,f,INK,w,'middle')
    t(1471,248,'1',15,INK,700)
    t(1471,418,'3',15,INK,700)
    t(1601,248,'7/8',15,INK,700)
    t(1601,418,'4/5',15,INK,700)
    a.line('M1648 240 H1812',RUN)
    a.line('M1648 411 H1812',RET)
    a.line('M1738 240 V411',INK)
    a.term(1738,325,'C91003 A/B','C91004 • R91003',INK,162)
    t(1738,216,'RUN12',17,RUN,700,'middle')
    t(1738,440,'HEAD_RET_SHARED',16,RET,700,'middle')
    t(1738,472,'to U91000',16,DIM,400,'middle')
    a.pin(204,240,'1')
    a.pin(1169,411,'2')
    t(42,507,'02   RUN     /     First synchronized pilot holds 48.2–48.4 V for 100 ms',22,RUN,700)
    t(42,537,'K2501 makes behind two off poles. Its normally closed pilot returns via 21–22 to the private cold side.',16,DIM)
    a.line('M1332 397 V425','white',13)
    a.line('M60 635 H1332 V240',RUN)
    a.dot(1332,240,COLD)
    a.line('M60 789 H1410 V411',RET)
    a.dot(1410,411,RET)
    a.line('M1131 635 V556 H1305 V635',RUN)
    a.dot(1131,635,RUN)
    a.dot(1305,635,RUN)
    a.term(1218,556,'Q91206','shaped gate',RUN,140)
    for x,r,d,w in [(110,'P1','BUS48',98),(250,'F2101 • R2101','#60 collector',154),
         (418,'F2501','15 A',110),(548,'K2501','11–14',110),(678,'R2501','2 mΩ',108),
         (807,'Q91209','LTC4286',114),(940,'Q91201','D → S',113),
         (1074,'Q91202','S → D',108),(1218,'R91206','3.3 Ω',136)]:
        a.term(x,635,r,d,RUN,w)
    t(328,587,'BUS48_HEAD',15,RUN,700,'middle')
    t(485,684,'RUN_F',15,DIM,700,'middle')
    t(611,584,'RUN_SW',15,DIM,700,'middle')
    t(745,684,'RUN_DS',15,DIM,700,'middle')
    t(873,584,'RUN_IN',15,RUN,700,'middle')
    t(1008,684,'RPLUS_SS',16,DIM,700,'middle')
    t(1130,702,'R_PRE',15,DIM,700,'middle')
    a.term(172,789,'P2 • NT91001','HEAD_RET_SHARED',RET,220)
    for x,r,d in ((940,'Q91203','D → S'),(1074,'Q91204','S → D')):
        a.term(x,789,r,d,RET,113)
    t(1008,842,'RMINUS_SS',16,DIM,700,'middle')
    t(318,764,'Permanent P2 through the head and all taps.',17,RET,700)
    t(318,818,'Only this input branch opens its local return pair.',16,DIM)
    a.pin(344,635,'3')
    a.pin(680,603,'4')
    a.pin(1325,635,'5')
    a.rect(1454,546,362,302,'#f1f5fa')
    t(1475,578,'Differential probes',19,INK,700)
    for i,label in enumerate(('J91005.1 to .2, dock current','U91001.1 to .3, C91001 energy',
                'R2101.3 to P2, head voltage','R2501.2 to .4, branch current',
                'Probe 3 minus probe 2, DELTA')):
        a.pin(1485,613+i*42,str(i+1))
        t(1510,619+i*42,label,16)
    t(1474,827,'Use isolated channels at all times.',15,RED,700)
    for x,heading,notes in [(42,'Private START_N logic',(
            'U91101 → Q91109 • opening fault latch',
            'U91102 → C_RAW5 • local linear bias',
            'U91370 → U91362 • tested first edge',
            'U91300 / 20 / 40 → cold P / N / bypass',
            'U91371 → EN_DRIVE_N • remote sink',
            'U91372 → SRC_N • launch request',
            'C_ZERO from U91380 / U91381')),
        (646,'Interlock and isolation',(
            'T91390 / 91 • pulse test before admission',
            'U91373 → COLD_OPEN and N_PROOF',
            'U91373 ← LOCK_COLD • latched until reset',
            'U91230 → EN_DRIVE_N • overlap only at pin 2',
            'U91240 → U91241 • isolated voltage monitor',
            'U91468 → R_VALID_INT • qualified latch',
            'U91469 → H_HEAD_TRAIN • S4 release')),
        (1250,'SYS5 logic on shared return',(
            'U91480 → U91463 • arm and break edge',
            'U91280 / 83 • overlap and stall timers',
            'U91400 / 20 / 40 → run P / N / bypass',
            'U91011 drives Q91209 even at bypass',
            'U91260 / 61 • signed current and ΔV vetoes',
            'U93002 • clock, request and fresh M1_CLEAR',
            'No recovery to cold on loss of proof'))]:
        a.rect(x,882,566,292,'#eff5f8')
        t(x+23,920,heading,21,INK,700)
        for i,label in enumerate(notes):
            t(x+23,955+i*29,label,17,DIM)
    t(42,1216,'D → S labels follow the lead from its source connector to the primary. Each isolated VSSS returns only to the local FET source.',17,INK,700)
    t(42,1251,'R91199, R91299 and R2504 remain absent. Open inputs and the stationary relay require independent verification. See TransferPins.csv for every terminal.',17,RED,700)
    return a.body()


def traces(samples):
    a=Page(1320,910,'T4 primary recharge after the commanded break')
    t=a.txt
    t(42,49,'Primary recharge after commanding the break',29,INK,700)
    t(42,83,'Numerical examples  •  62.25 W on RUN12  •  50 µs primary hold  •  85 W pilot  •  no hardware permission',18,DIM)
    paths=(('nominal','Nominal 26.4 V • 720 µF',RUN),
           ('slow_H','Slow gate 24 V • 1,000 µF',COLD),
           ('failed_bypass','Shunt lost • stop on expiry',RED))
    for i,(key,caption,col) in enumerate(paths):
        x=45+i*416
        a.line(f'M{x} 123 h35',col,5)
        t(x+48,129,caption,17,col,700)
    def x(t): return 185+t/12000*1080
    for i,(field,label,lo,hi) in enumerate((('primary_V','Primary (V)',20,50),
            ('bus_V','Head (V)',46,49), ('feeder_A','R2501 (A)',0,12),
            ('R91206_W','R91206 (W)',0,200))):
        top=166+i*163
        def y(v): return top+125*(hi-v)/(hi-lo)
        a.rect(185,top,1080,125,'#f4f7fa')
        t(21,top+68,label,16,INK,700)
        for n in (lo,(lo+hi)/2,hi):
            a.line(f'M185 {y(n)} H1265','#c4d5dc',1)
            t(174,y(n)+5,f'{n:g}',15,DIM,400,'end')
        for ms in range(0,13,2):
            a.line(f'M{x(ms*1000.)} {top} v125','#c4d5dc',1)
            if i==3:
                t(x(ms*1000),top+151,str(ms),16,DIM,400,'middle')
        for key,_,col in paths:
            data=[r for r in samples if r['case']==key and r['t_us']<=12000]
            line='M'+' L'.join(f'{x(r["t_us"]):.2f} {y(r[field]):.2f}'for r in data)
            a.line(line,col,2.5)
            for r in data:
                if r['event'] in ('confirm','step expiry'):
                    a.dot(x(r['t_us']),y(r[field]),col,5.5)
    t(718,840,'Time after release of the cold switches (ms)',17,INK,700,'middle')
    t(43,885,'Dots mark proof or refusal. The solver assumes bounded current acquisition. The red run stops at the hardware deadline.',17,DIM)
    return a.body()


def floorplan(rows):
    a=Page(1680,1300,'T4 package reservations in head coordinates')
    t=a.txt
    t(40,53,'CS_Beam and run riser   /   package reservations',31,INK,700)
    t(40,89,'Direct +Y and +Z views in head coordinates. Axes point to increasing X and Z or Y. Opposite faces are unmirrored.',18,DIM)
    groups=[('BeamFront',43,172),('BeamRear',43,744),('RiserBase',1020,354),('RiserTop',1365,354)]
    for label,x,y in groups:
        beam=label.startswith('Beam')
        W,H=(66,39) if beam else (20,48)
        size=13
        t(x,y-18,label,22,INK,700)
        a.rect(x,y,W*size,H*size,'#ecf1f6','#c9d6df')
        for step in range(5,H,5):
            a.line(f'M{x} {y+step*size} h{W*size}','white',1.2)
        for step in range(5,W,5):
            a.line(f'M{x+step*size} {y} v{H*size}','white',1.2)
        for r in rows:
            if r['host']!=label:
                continue
            ref=r['ref']
            z='Z' if beam else 'Y'
            x0=x+(r['X0']+(73 if beam else 28))*size
            y0=y+((82 if beam else 132)-r[z+'1'])*size
            w=(r['X1']-r['X0'])*size
            h=(r[z+'1']-r[z+'0'])*size
            col=(RED if ref in ('R91199','R91299') else
                 COLD if ref.startswith(('Q','D')) else
                 RUN if ref[0]=='U' else '#54708a')
            a.rect(round(x0+.5,2),round(y0+.5,2),round(w-1,2),round(h-1,2),col)
            if w>=47 and h>=14:
                t(round(x0+w/2,2),round(y0+h/2+4,2),ref,10,'white',700,'middle')
            else:
                x1,y1=round(x0+w/2,2),round(y0+h/2,2)
                fs=round(min(9,max(w,h)/4.9),2)
                angle=-90 if h>w else 0
                a.lines.append(f'<text transform="translate({x1} {y1}) rotate({angle})" text-anchor="middle" y="{fs*.33:.2f}" font-size="{fs}" fill="white">{ref}</text>')
    t(1020,180,'166 + 106 on the beam',23,INK,700)
    t(1020,212,'74 + 34 on the riser',23,INK,700)
    t(1020,253,'The pale grid is 5 mm. Blank space includes',18,DIM)
    t(1020,282,'obstacles, cutouts, clock, tails and launch pads.',18,DIM)
    for i,(col,label) in enumerate(((RUN,'ICs'),(COLD,'FETs and diodes'),('#54708a','Passives'),(RED,'Inhibits'))):
        x=1020+285*(i%2); y=1035+40*(i//2)
        a.dot(x+10,y-7,col,9)
        t(x+32,y,label,18,INK,700)
    t(1020,1135,'R2504 lands counted by the mechanical model.',17,DIM)
    t(1020,1166,'External cans, converter, K2501, F2501, both',17,DIM)
    t(1020,1197,'pulse resistors and test transformers omitted.',17,DIM)
    t(1020,1247,'No routing, dielectric or thermal qualification.',18,RED,700)
    return a.body()
