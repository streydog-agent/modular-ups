"""Face coordinates, adverse return paths and conditional electrical budgets."""
import csv
from itertools import product
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import model as m

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def read(path):
    with (HERE/path).open() as f:
        return list(csv.DictReader(f))


def pin_rows():
    by={r['device']:r for r in read('../timing/Pins.csv')}
    roles={'A':('J9105A','J1801'),'B':('J9105B','J1802'),
           'INV':('J9106','JINV'),'Cap':('J9107','J1803')}
    rows=[]
    for face,(signal,clock) in roles.items():
        def row(pin,y,z,net,part,point):
            rows.append([face,point,pin,y,z,net,part])
        for n,y in enumerate((119,134),1):
            blind=face=='Cap'
            row(f'P{n}',y,29.5,'blind' if blind else ('BUS48','P2')[n-1],
                'dielectric' if blind else ('1327FP','1327G6FP')[n-1]+' / 261G3-LPBK',signal)
        for name in (signal,clock):
            item=by[name]
            pairs=list(zip(item['pin_order'].split(),item['trial_nets'].split(),strict=True))
            assert len(pairs)==(12 if name==signal else 4)
            for i,(pin,net) in enumerate(pairs):
                if name==signal:
                    y,z=146+(i//6)*3,22+(i%6)*3
                    part=('43020-1200 / 43031-0002' if face in ('INV','B') else
                          '43025-1200 / 43030-0002')
                    if net=='NC':
                        part=part.split(' /')[0]+' / empty cavity'
                else:
                    y,z=165.5,24+i*4
                    part='P70-1000045R' if face in ('INV','B') else '2.30 mm land'
                    if net=='NC':
                        part='flush dielectric'
                row(pin,y,z,net,part,name)
    index={(f,pin):net for f,_,pin,_,_,net,_ in rows}
    for i,n in enumerate(('TX_Y','TX_Z'),11):
        assert index['A',f'S{i}']==index['INV',f'S{i}']=='NC'
        assert index['B',f'S{i}']==n
        assert index['Cap',f'S{i}']==index['B',f'C{i-9}']
    assert len(index)==72 and index['Cap','C4']=='NC'
    assert sum(3 if f in 'AB' else 1 for f,*_,p in rows if '43030-' in p)==34
    assert sum(3 if f in 'AB' else 1 for f,*_,p in rows if '43031-' in p)==46
    return rows


def key_trials():
    # Long, mismatched polarizers bear on closed lands before shorter terminals.
    # Key seats are proposals. All inputs include both parts' alignment error.
    rows=[]
    old={r['member']:r for r in read('../../../mechanical/reports/StationFit.csv')}
    for key,datum in (('JA_Key',0.),('JB_Key',86.)):
        r=old[key]
        depth=max(abs(float(r[k])-datum) for k in ('x0','x1'))
        for invert in (False,True):
            hits=0
            for a,b in product((-1.25,1.25),repeat=2):
                y,z=[.5*(float(r[k+'0'])+float(r[k+'1'])) for k in ('y','z')]
                if invert:
                    y,z=m.DEPTH-y,m.HEIGHT-z
                y+=a
                z+=b
                if 78<y<119 and 58<z<78:
                    hits+=1
            assert hits==4
            rows.append([key,'rotated' if invert else 'registered',hits,round(depth-.5,2),
                         'legacy rib hits stop wall'])
    # Wrong roles. An A-side nose occupies the end latch, a B nose the guide.
    # Only a B has two role pockets. Inverter lacks the cap relief.
    send={'A':{190},'B':{109},'INV':{109},'Cap':{190,180}}
    accept={'A':{109},'B':{190,180},'INV':{190},'Cap':{109}}
    for u,v in product(send,repeat=2):
        for inverted in (False,True):
            transform=lambda x: {m.DEPTH-i for i in x} if inverted else x
            ok=send[u]<=transform(accept[v]) and transform(send[v])<=accept[u]
            intended={u,v} in ({'A','B'},{'A','INV'},{'B','Cap'}) and not inverted
            assert ok==intended
            gap=11-.25-2*(4+.25)
            assert gap>0
            rows.append([u+'/'+v,'rotated' if inverted else 'registered',
                         0 if ok else 1,'' if ok else gap,'keyed mate' if ok else 'reject'])
    assert .13-.08>0 and .13+.08<.25 and .40>.13+.08+.12
    assert .13-.30<0 and .13+.30>.25
    assert 2.7<2.9-.14 and 2.9+.14<3.1<2.9+.21
    return rows


def return_trials():
    # Bidirectional injected step with both ends isolated from other sources.
    # 100 mA, 250 mV trial compliance, 25 uV referred error. No circuit credit.
    rows=[]
    for section in ('INV to S01','S01 to S02','S02 to S03','W9601'):
        for label,r,parallel in (('intact',2.,math.inf),('open',math.inf,math.inf),
                                 ('open plus leakage',math.inf,2e8),
                                 ('open plus two grounds',math.inf,2.),
                                 ('open plus C4 bonds',math.inf,120.),
                                 ('burnt crimp',8.,math.inf),('shorted test leads',math.inf,.1)):
            y=1/r+1/parallel
            equivalent=1/y if y else math.inf
            signal=min(250.,.1*equivalent)
            lo=max(0.,signal-.025)
            hi=signal+.025
            apparent=lo>=.05 and hi<=.30
            assert apparent==(label in ('intact','open plus two grounds'))
            rows.append([section,label,0.,0.,lo,hi,
                         'false intact' if apparent and r!=2 else 'intact trial' if apparent else 'deny'])
    return rows


def milliohm(mm,area,t):
    return mm*.017241*(1+.00393*(t-20))/area


def nanohenry(mm,area,spacing):
    # Air, paired round wires. No device ESL or common-mode term.
    return .4*mm*math.acosh(spacing/(2*math.sqrt(area/math.pi)))


def path_rows():
    rows=[]
    for case,t,mate,weld in (('catalog comparison',25,.525,.1),('hot',85,1.1,.35),
                            ('aged',105,2.,.5)):
        for n in range(1,4):
            amps=5.837033*n
            copper=2*milliohm(m.PITCH,5.26,t)
            r=copper+2*(mate+weld)
            loop=nanohenry(m.PITCH,5.26,15)
            rows.append([case,'pitch x'+str(n)+' load',amps,copper,2*(mate+weld),r,loop,
                         amps*r,amps**2*r/1000,amps**2*mate/1000,4-r])
        # Physical perimeter allowance. Include four hot devices, two FEC blocks,
        # two cartridges, branch shunt, one contact and six transitions.
        amps=5.837033
        copper=milliohm(640,2.08,t)
        switch=4*2.3*1.8
        relay=200/15
        parts=5.0575+2*(21+10)+switch+relay+6*weld
        r=copper+parts
        rows.append([case,'export',amps,copper,parts,r,nanohenry(320,2.08,12),
                     r*amps,amps**2*r/1000,relay*amps**2/1000,110-r])
        amps=15.003124
        # Collector approach and paired common link outside F2101/R2101.
        copper=milliohm(2*80,5.26,t)
        r=copper+2*weld
        rows.append([case,'approach',amps,copper,2*weld,r,nanohenry(80,5.26,15),
                     amps*r,amps**2*r/1000,weld*amps**2/1000,1-r])
        for label,contact in (('lean contacts',4.5),('rated drop comparison',200/15)):
            amps=14.018
            # Independent out and back, free cable plus 160 mm routing per side.
            # 1.67 mΩ and 5.4 mΩ are comparison debits, not component maxima.
            copper=milliohm(2*(480+160),5.26,t)
            parts=7.1+.207+1.67+5.4+3*contact+6*weld
            r=copper+parts
            rows.append([case,'dock '+label,amps,copper,parts,r,nanohenry(480,5.26,6)+
                         nanohenry(160,5.26,20),amps*r,amps**2*r/1000,contact*amps**2/1000,60-r])
    return rows


def prospective():
    rows=[]
    source=read('../storage/Prospective.csv')
    for family,ref,each in (('B3','LLS1K682MELB',6.8),('B6','LLS1K103MELC',10.)):
        for location in ('P1 short','collector short','internal can short'):
            for fault in (r for r in source if r['case']==location and float(r['V'])==66):
                peak=float(fault['peak_A'])
                joule=float(fault['bank_J'])*each/6.8
                exposure=float(fault['A2s'])*each/6.8
                rows.append([family,ref,location,66,float(fault['assumed_ESR_ohm'])*1000,
                             float(fault['F211x_ohm'])*1000,peak,joule,exposure,
                             exposure/int(fault['neighbors'])**2,float(fault['max_one_fuse_A'])])
    assert max(r[6] for r in rows if r[2]=='P1 short')>7266
    return rows


def can_rows():
    rows=[]
    for n,stub,pitch,extra in product((3,4),(25,45),(120,145),(2.2,5.,10.)):
        wire=((n-1)*pitch+160+(n+1)*stub)*.001
        propagation=((n-1)*pitch+160+2*stub)/150
        c=wire*40+n*15+(n+1)*extra
        dc=1/(2/118.8+(n+1)/30000)
        nominal=800-2*(120+130+propagation)-12.5-15-1000*10*206e-6
        uncertainty=12.5+200*10*206e-6+15
        setup=137.5-(200-(155-45))-uncertainty
        hold=(400-(210+15))-137.5-uncertainty
        assert hold-10<0
        rows.append([n,pitch,stub,extra,wire,c,100-c,dc,propagation,nominal,setup,hold,
                     2.197*1820*1.002*c*.000001])
    return rows


def clock_rows():
    # A3's own lossless distributed-line experiment, now using B7 dimensions.
    src=(ROOT/'verification/clock-interface/edge.c').read_text()
    for old,new in [('launch = 7.4577','launch = 110.'),('120, launch/180','z, launch/velocity')]:
        assert src.count(old)==1
        src=src.replace(old,new)
    rows=[]
    with TemporaryDirectory() as tmp:
        subprocess.run(['cc','-std=c11','-O2','-x','c','-','-lm','-o','edge'],
                       input=src,text=True,cwd=tmp,check=True)
        for n,pitch,stub in ((3,120,25),(3,145,45),(4,120,25)):
            grid=list(product((108,120,132),(4,12,24),(19,74),(120,0,60),(150,180),(4.7,6)))
            inputs=''.join(f'{n} 190 {pitch} 80 {stub} {z} {c} {r} {rt} {v} {t} .005\n'
                           for z,c,r,rt,v,t in grid)
            data=subprocess.check_output(['./edge'],input=inputs,text=True,cwd=tmp).splitlines()
            for load in (120,0,60):
                group=[list(map(float,line.split())) for p,line in zip(grid,data,strict=True)
                       if p[3]==load]
                span=max(r[3]-r[2] for r in group)
                drift=2*53e-6/(1-53e-6)
                rows.append([n,pitch,stub,load,len(group),span,int(sum(r[-1] for r in group)),
                             52+span+4000*drift,40+10000*drift])
    return rows


def battery_rows():
    # JBAT is the touch-guarded, removable raw pair, ahead of both poles of S0.
    rows=[
        ['JBAT','1','positive jaw fuse','S0.11 and F_START','1327FP / 261G3-LPBK'],
        ['JBAT','2','negative jaw','S0.21 and R9672','1327G6FP / 261G3-LPBK'],
        ['J101','1','S0.12','PORT_P','captive wired lug'],
        ['J101','2','S0.22','PORT_N','captive wired lug'],
    ]
    for n,label in enumerate(('J102','J103')):
        for i,wire in enumerate(('K','J','V','TH','TL'),1):
            rows.append([label,str(i+5*n),('positive','negative')[n]+' clip',
                         wire+('_POS','_NEG')[n],'43020-1000 to 43025-1000'])
    rows_raw=read('../../../electronics/distribution/Pins.csv')
    key={int(r['pin']):r for r in rows_raw if r['ref']=='J9680' and r['project']=='SharedStation'}
    assert len(key)==10
    for i,v in sorted(key.items()):
        rows.append(['J9680',str(i),'profile H only' if i==10 else 'captive profile',
                     v['function'],'XHP-10 to B10B-XH-A'])
    return rows
