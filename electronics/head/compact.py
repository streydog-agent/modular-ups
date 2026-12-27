"""Separate, unselected solid-state + locked J401 service-gap variant for #19.

No net, population, physical permission or live BOM change. A rectangular
placement does not qualify a pad, a current return or a service procedure.
"""
from itertools import combinations,product
from math import sqrt,exp
from capture import read
from fit import HERE,REPORTS,packed,intersects,coordinates

INVERTER=HERE.parent/'dock'
D='MECH_Distribution003'
AC='MECH_Reserved001'
TOLL='IPT015N10N5ATMA1'
DRIVE='LTC7001IMSE#PBF'
CLAMP='5.0SMDJ54CA'
PRE='BSC035N10NS5ATMA1'
BULK='GRM31CR71E225KA88L'


def gauge():
    # All dimensions mm. Front +X, top view in Y/Z. Axial cue points stay
    # on the rear. Position pilots share no power current.
    sites={}
    def add(where,ref,part,kind,x,y,z,w,h,d):
        assert ref not in sites
        sites[ref]=(where,part,kind,coordinates((x,y,z,x+w,y+h,z+d)))
    add(AC,'DC-S','RFQ','power plane',-61.2,51,21,1.6,58,54)
    for i,y in enumerate((68,92)):
        add(AC,'J401.'+str(i+1),'RFQ','force exit and pilot',-73,y-6,40,8,12,16)
    add(AC,'F2401','0324020.MXP','guarded 45 mm axial',-72.8,57.5,21,8,45,9)
    # Existing A/B are never bypassed. D replaces K2401 but moves
    # to the bypass with C replacing K2403. Two polarities, two parallel sites per polarity.
    for j,bank in enumerate('ABDC'):
        offset=90000+j
        y=51.6+28.5*(j%2)
        z=21.5+35*(j//2)
        def name(tag,n):
            if j<2 and tag in ('U','D'):return tag+str(offset+1)
            if j<2 and tag=='C' and n<=3:return tag+str(90000+j*3+n)
            if j<2 and tag=='C' and n==4:return tag+str(98720+j)
            if j<2 and tag=='R' and n<6:return tag+str(90000+j*5+n)
            return bank+'-'+tag+str(n)
        for m in range(4):
            k=m+4*j
            ref='Q'+str(98705+k) if j<2 else bank+'-Q'+str(m+1)
            add(AC,ref,TOLL,'front '+bank,-59.6,y+14*(m%2),22+13*(m//2)+26*(j//2),
                3.15,13.45,11.8)
        add(AC,name('U',1),DRIVE,'rear '+bank,-64.2,y,z,3,13,11)
        add(AC,name('D',1),CLAMP,'rear '+bank,-64.35,y+14,z,3.15,10,7)
        add(AC,name('C',4),BULK,'rear BST',-62.85,y+14,z+7.45,1.65,4.9,2.60)
        for k,sku in enumerate(['GRM21BR71E105KA99L','GRM188R71H104KA93D','GRM21BR71E105KA99L']):
            add(AC,name('C',k+1),sku,'rear bias',-62.85,y+k*4.3,z+11.55,1.65,3.8,2.1)
        for m,val in enumerate(('2R2','10R','10k','1M','2R2','2R2','2R2','2R2')):
            ref=name('R',m+2)
            if j<2 and m>=4:ref='R'+str(98744+j*4+m-4)
            add(AC,ref,val,'rear gate',-62.4,y+14+3.4*(m%4),z+10.7+2.05*(m//4),1.2,3.1,1.6)
    # In this alternative K2403 lives on DC-S, so both source assemblies
    # move with it. Explicitly replace the original stud allocation.
    for k in range(8):
        ref='R'+str(98820+k%4+50*(k//4))
        add(AC,ref,'TNPW120612K4BEEA','K2403 Kelvin',-62.85,74.7+5.5*(k//4),
            41+3.4*(k%4),1.65,4.9,2.6)
    add(D,'DC-P','RFQ','precharge plane',-43,99.5,23.5,1.6,33,36)
    for j in range(2):
        add(D,'R'+str(2401+3*j),'LTO100F20R00FTE3','body plus 8 mm lead allowance',
            -41.4,100,24+17.5*j,5.7,29,16.5)
        add(D,'P-Q'+str(j+1),PRE,'precharge FET',-45.0,100+8*j,24,2.,7.4,7.6)
    add(D,'DC-P plate','RFQ','thermal and insulation',-35.7,99.6,23.75,3,32.8,35.5)
    add(D,'P-U1',DRIVE,'precharge gate',-46,100,32.5,3,13,11)
    add(D,'P-D1',CLAMP,'precharge clamp',-46.15,114,32.5,3.15,10,7)
    for i,sku in enumerate(('1u','100n','1u','2u2')):
        add(D,'P-C'+str(i+1),sku,'precharge bias',-44.65,100+5.5*i,44,1.65,4.9,2.6)
    for i,v in enumerate(('2R2','10R','10k','1M','2R2','2R2')):
        add(D,'P-R'+str(i+1),v,'precharge gate',-44.2,100+3.6*i,47.5,1.2,3.1,1.6)
    assert set(sites)>=set(r['Ref'] for r in read(INVERTER/'Hardware.csv')
                           if r['Location']=='Head' and (r['Package']=='TOLL'
                           or r['MPN'] in (BULK,'RC0603FR-072R2L')))
    return sites


def positions():
    sites=gauge()
    for (k,(_,_,_,a)),(h,(_,_,_,b)) in combinations(sites.items(),2):
        assert not intersects(a,b),(k,h,a,b)
    before=read(HERE/'Cards.csv')
    for mode,convert in [('Deployed',lambda p:p),('Packed',packed)]:
        all_boxes={r['key']:tuple(float(r[f]) for f in 'x0 y0 z0 x1 y1 z1'.split())
                   for r in read(REPORTS/(mode+'.csv')) if r['unit']=='Head'}
        for site,(host,_,_,a) in sites.items():
            b=convert(a)
            assert all(all_boxes[host][i]<=b[i] and all_boxes[host][i+3]>=b[i+3] for i in range(3))
            for k,ob in all_boxes.items():
                if host==k or (host==D and k=='MECH_Reserved006'):continue
                assert not intersects(b,ob),(mode,site,k)
            for part in before:
                if part['Ref'] in sites:continue
                old=tuple(float(part[f]) for f in 'X0 Y0 Z0 X1 Y1 Z1'.split())
                assert not intersects(b,convert(old)),(mode,site,part['Ref'])
    for k,(host,part,note,box) in sorted(sites.items()):
        yield k,part,host,note,*box,*packed(box)


def path():
    # Hot multiplier is a trial. Back-to-back stage 2x two-parallel 1.5 mΩ.
    for scheme,h,r,loop,ac in product(('AC1','E4'),(1.8,2.2),(.5,1.5,3.),(2.,4.,6.),(.88,.895)):
        # r is PER POLE for K2101. 3 mΩ combined K2401 and K2403 in AC1.
        n=2 if scheme=='AC1' else 4
        if scheme=='E4' and r!=.5:continue
        poles=3.+2*r if n==2 else 0.
        devices=1.5*n*h
        series=devices+5.325+.2+poles+loop
        vi=.5*(45.9+sqrt(45.9**2-4*series/ac))
        rms=sqrt(1.5)*450/ac/45.
        yield scheme,h,poles,loop,ac,devices,series,vi,rms,series*rms*rms*.001,(
            'resistance_only' if vi>=45.10 and series<=20 else 'refuse')


def shut():
    # All upstream stages receive independent negative authority. A *single*
    # failed bank is counted as conductive in both directions, even if only
    # one MOSFET shorts. A common high on every driver is a retained failure.
    for scheme,fault in product(('D_upstream','D_on_bypass'),
            ('none','A','B','C','D','P','common','bypass_common')):
        for step in ('dark','discharge','precharge','overlap','run','trip'):
            base=dict(zip('ABCDP',{'dark':'00000','discharge':'00000','precharge':'11011',
                           'overlap':'11111','run':'11110','trip':'00000'}[step]))
            if scheme=='D_on_bypass' and step=='precharge':base['D']='0'
            a,b,c,d,p=[fault in (x,'common') or base[x]=='1' or
                       (fault=='bypass_common' and x in 'CD') for x in 'ABCDP']
            main=a and b and d and c
            pre=a and b and (d or scheme=='D_on_bypass') and p
            if step in ('trip','dark','discharge') and fault!='common':assert not main and not pre
            if fault=='C' and step=='precharge':assert main==(scheme=='D_upstream')
            if scheme=='D_on_bypass' and step=='precharge' and 'common' not in fault:
                assert not main
            yield scheme,step,fault,int(main),int(pre),(
                'failed_bypass' if step=='precharge' and main else
                'uncommanded' if step in ('dark','trip','discharge') and (main or pre) else
                'pre_stuck' if step=='run' and pre else 'ideal_conduction_only')


def charge():
    for cap,load,hold in product((1.2,2.,3.2),(15.,30.),(0.,10.4)):
        # Positive source from zero with no diode or known VCC dynamics.
        # A supply at 10 V into a charged gate is not a charging guarantee.
        seconds=cap*12/(load-hold)
        droop=4*.211/cap
        yield cap,load,hold,seconds,droop,10.-droop,10.+droop


def residual():
    for recharge in (.15,.2,.25,.4):
        # 955.5 ohms + 25 ohm single active branch trial. Carry upstream
        # leakage even after every transistor receives a turn-off command.
        for r,c in product((980.5,1005.5),(7200,10000)):
            target=r*recharge*.001
            v=target+(52.5-target)*exp(-60/(r*c*1.e-6))
            yield recharge,r,c,v,'decay_only' if v<=.4 else 'refuse'


def tables():
    yield 'ServiceGap','ID MPN Host Note X0 Y0 Z0 X1 Y1 Z1 PackX0 PackY0 PackZ0 PackX1 PackY1 PackZ1',positions()
    yield 'DCPath','Scheme Hot Rcontacts_mohm Other_mohm Eta FET_mohm Total_mohm Pin_V RMS_A Heat_W Screen',path()
    yield 'DCStop','Scheme State Fault Main Pre Screen',shut()
    yield 'Pump','BST_uF Pump_uA Hold_uA To12V_s Drop_V From10V_V Needed_V',charge()
    yield 'Recharge','Recharge_mA R_ohm C_uF At60s_V Screen',residual()
