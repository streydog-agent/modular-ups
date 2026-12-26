"""Independent interconnect, component mapping and mutation checks for DP1."""
from collections import Counter,defaultdict
from copy import deepcopy
import csv
from decimal import Decimal
from math import ceil,dist
from pathlib import Path
import sys

import numpy as np
import pcbnew as k
from scipy.spatial import cKDTree

D = Path(__file__).resolve().parent
K = D.parents[1]/'electronics'
BARRIERS = {'JP602','R535','R546','R8405','R8408'}
BSC = 'BSC035N10NS5ATMA1'
AGP = 'AGP2923-103KL'
CSS = 'CSS4J-4026K-5L00F'


def rows(file):
    with file.open() as f:
        return list(csv.DictReader(f))


def inventory(boards):
    pins,values,xy,dnp = {},{}, {},set()
    for name,board in boards.items():
        dx,dy = (100,50) if name=='Control' else (0,0)
        for fp in board.GetFootprints():
            ref = fp.GetReference()
            assert ref not in pins
            pins[ref] = {}
            values[ref] = fp.GetValue()
            if fp.IsDNP():
                dnp.add(ref)
            for p in fp.Pads():
                pin = p.GetNumber()
                if not pin:
                    continue
                xy.setdefault(ref+'.'+pin,[]).append(tuple(k.ToMM(p.GetPosition())))
                net = p.GetNetname().lstrip('/')
                assert net and pins[ref].setdefault(int(pin),net)==net,(ref,pin)
            if ref in ('Q502','Q503','Q602','Q603'):
                assert len(xy[ref+'.5'])==5
    # These two are excluded from board only. KiCad verify.py checks XML natively.
    for p in rows(K/'Parts.csv'):
        if p['face']=='off board':
            q = p['reference']
            values[q] = p['value']
            pins[q] = {int(x.split('=')[0]):x.split('=')[1].lstrip('/') for x in p['pins'].split()}
        else:
            assert values[p['reference']]==p['value']
    assert len(pins)==544 and sum(map(len,xy.values()))==1478
    return pins,values,dnp,xy


def verify(pins,values,dnp):
    def match(ref,signals,mpn=''):
        assert values[ref].startswith(mpn),(ref,values[ref],mpn)
        assert pins[ref]==dict(enumerate(signals.split(),1)),(ref,pins[ref],signals)
    def on(net):
        return {r for r,v in pins.items() if net in v.values()}
    assert dnp==BARRIERS
    # TI SNVSAQ6D Table 6-1. NC is checked separately.
    expected = ('CSA2_PROT CSB2_PROT - VINX - HV_LOCAL - RAMP2 OVPA UVLO_D COMP2 SS_D '
                'SW2 HB2 HO2 - LO2 PGND V10_AUX LO1 - HO1 HB1 SW1 OVPB COMP1 NFAULT_D '
                'RAMP1 VCCA_D IPK VCCA_D - BRKS BRKG CSB_PROT CSA_PROT IOUT1 IOUT2 EN_PWM '
                'SYNCIN SYNCOUT AGND EN_PWM AGND ISETA AGND OSC_D DT_D PGND')
    match('U501',' '.join(x if x!='-' else f'unconnected-(U501-NC-Pad{i})'
                          for i,x in enumerate(expected.split(),1)),'LM5170QPHPRQ1')
    match('Q561','ISO_GATE ISO_SRC ISO_SRC ISO_SRC BOOST_IN','SQJQ112E')
    match('Q562','ISO_GATE ISO_SRC ISO_SRC ISO_SRC LV_FAST','SQJQ112E')
    match('R561','ISO_GATE ISO_SRC','10k')
    match('J564','ISO_GATE')
    match('J565','ISO_SRC')
    match('D501','LV_FAST PGND')
    match('R501','LV_FAST CSB1 CSA1 L_IN',CSS)
    match('C551','BOOST_IN PGND','2u2')
    assert on('AGND') & on('PGND') & {r for r in pins if r[0] in 'RCLDJ'} == {'R529'}
    match('R529','AGND PGND','0R')
    assert on('CSA1')=={'R501','J567','J579','TP579'}
    assert on('CSB1')=={'R501','J566','J580','TP580'}
    assert on('L_IN')=={'J562','J589','R501','R591','R592','R8211'}
    assert on('LEG_H')=={'Q503','Q603','D503'}
    assert not any(r.startswith('C') for n in ('LV_FAST','L_IN','L1_IN','L2_IN') for r in on(n))
    for ch,base,suffix,other in [(1,'5','','J551'),(2,'6','2','J590')]:
        sw = f'SW{ch}'
        lo,hi = 'GL'+suffix, 'GH'+suffix
        a,b = f'CSA{suffix}_PROT',f'CSB{suffix}_PROT'
        match(f'R59{ch}',f'L_IN B{ch}_K A{ch}_K L{ch}_IN',CSS)
        match(f'J59{ch}',f'L{ch}_IN')
        match(f'L50{ch}',f'L{ch}_IN {sw}',AGP+' 10uH')
        match(other,sw)
        match(f'Q{base}02',f'PGND PGND PGND {lo} {sw}',BSC)
        match(f'Q{base}03',f'{sw} {sw} {sw} {hi} LEG_H',BSC)
        match(f'R{base}12',f'LO{ch} {lo}','2R2')
        match(f'R{base}13',f'HO{ch} {hi}','2R2')
        match(f'R{base}14',f'{lo} PGND','10k')
        match(f'R{base}15',f'{hi} {sw}','10k')
        match('R511' if ch==1 else 'R621',f'V10_AUX BOOT_R{suffix}','3R3')
        match(f'D{base}11',f'HB{ch} BOOT_R{suffix}','DFLS1100Q-7')
        match(f'C{base}12',f'HB{ch} {sw}','470n')
        match(f'D{base}02',f'{sw} PGND')
        match(f'R{base}71',f'A{ch}_K {a}','1R ')
        match(f'R{base}72',f'B{ch}_K {b}','1R ')
        match(f'D{base}12',f'{a} {b}','BAT54')
        match(f'D{base}13',f'{b} {a}','BAT54')
        match(f'C{base}21',f'{a} {b}','100n')
        match(f'C{base}22',f'{a} AGND','100p')
        match(f'C{base}23',f'{b} AGND','100p')
        match(f'R{base}28',f'COMP{ch} COMP_X{suffix}','61R9')
        match(f'C{base}16',f'COMP_X{suffix} AGND','10u')
        match('C517' if ch==1 else 'C520',f'COMP{ch} AGND','22n')
        match('R525' if ch==1 else 'R570',f'VINX RAMP{ch}','95k3')
        match('C513' if ch==1 else 'C519',f'RAMP{ch} AGND','1n')
        match(f'R{base}27',f'IOUT{ch} AGND','9k09')
        match(f'C{base}15',f'IOUT{ch} AGND','10n')
        assert on(f'A{ch}_K')=={f'R59{ch}',f'R{base}71'}
        assert on(f'B{ch}_K')=={f'R59{ch}',f'R{base}72'}
    match('TP638','IOUT2')
    match('D503','LEG_H HV_LOCAL LEG_H','STPS30100ST')
    match('D504','HV_LOCAL OUT_AN HV_LOCAL','STPS30100ST')
    match('C502','CAP_P PGND','APL90A821LH080')
    assert pins['R580'][1]=='HV_LOCAL' and pins['R580'][4]=='CAP_P'
    for i in range(504,510):
        match('C'+str(i),'HV_LOCAL PGND','2u2')
    for i,n in enumerate(('A','B')):
        match(f'U78{i}1',f'FAST_{n} PGND TAP_{n} REF_{n} OVP5_{n}')
        match(f'U78{i}3',f'FAST_{n} HOLD_{n} PGND OVP_{n} OVP5_{n}')
        match(f'U78{i}4',f'CLR_{n}_N OVP_{n} PGND HOLD_{n} OVP5_{n}')
    match('U7821','RET10 G_H G_L PGND PGND OVP_B')
    match('Q7801','PGND PGND PGND DUMP_G DUMP_D',BSC)
    match('R8210','LV_FAST TRIP_P','1R ')
    match('R8211','L_IN TRIP_N','1R ')
    match('U8210','TRIP_N PGND PGND PGND TRIP_I V3V3 PGND TRIP_P','INA241A2')
    match('U8211','FAST_TRIP TRIP_REF TRIP_I PGND POST_AVG POST_REF POST_OC V3V3','TLV9032')
    match('R573','FAST_TRIP TRIP_G','100R')
    match('Q570','TRIP_G AGND NFAULT_D','BSS138W')
    match('R518','IPK AGND','76k8')
    match('R521','SYNCOUT AGND','10k')
    match('R522','BRKS AGND','20k')
    match('R524','BRKG BRKS','20k')
    match('R510','V10_AUX VCCA_D','24R9')
    match('R516','OSC_D AGND','40k2')
    match('R517','DT_D AGND','39k2')
    match('JP602','PWM_DRV EN_PWM')
    match('R607','EN_PWM PGND','10k')
    match('R8309','EN_PWM PGND','47k')
    match('R1801','CLK_TX_S SYNCIN','33R')
    match('U1807','SYNCOUT PGND NFAULT_D DRIVE_OK V3V3 CLK_FB')
    match('U619','CMD_DRV AGND AGND CMD_BUF V3V3 EN_PWM')
    match('R609','CMD_BUF CMD_A','100R')
    match('R611','CMD_A ISETA','9k53')
    match('R610','ISETA AGND','10k')
    for j in ('J552','J563','J554','J561'):
        match(j,'PGND')
    for p in rows(D.parents[1]/'firmware/sync/Pairs.csv'):
        for side in ('Control','Power'):
            match(p[side],p['net'])


def negative(pins,values,dnp):
    tested = []
    for ref,n,wrong in [('U501',29,'AGND'),('U501',43,'AGND'),('R592',2,'A2_K'),
            ('U501',1,'CSA_PROT'),('U501',38,'AGND'),('Q603',4,'GH'),('Q602',5,'SW1'),
            ('Q603',1,'PGND'),('Q502',4,'GH'),('D611',1,'BOOT_R2'),('C612',2,'PGND'),
            ('D503',2,'LEG_H'),('R580',4,'HV_LOCAL'),('R8211',1,'LV_FAST'),
            ('J580',1,'CSA1'),('Q570',3,'EN_PWM'),('C504',1,'LEG_H'),('R529',2,'AGND'),
            ('L502',2,'SW1'),('J575',1,'SYNCOUT'),('R6220',1,'AGND')]:
        x = deepcopy(pins)
        x.setdefault(ref,{})[n] = wrong
        if ref=='R6220':
            x[ref][2]='PGND'  # unintended second reference bond
        try:
            verify(x,values,dnp)
        except AssertionError:
            tested.append(ref+'.'+str(n))
        else:
            raise AssertionError(('mutation missed',ref,n))
    for ref in sorted(BARRIERS):
        try:
            verify(pins,values,dnp-{ref})
        except AssertionError:
            tested.append(ref)
        else:
            raise AssertionError(('barrier missed',ref))
    return tested


def geometry(power,xy):
    length,via = Counter(),Counter()
    trace = defaultdict(list)
    for t in power.GetTracks():
        n = t.GetNetname().lstrip('/')
        if t.GetClass()=='PCB_VIA':
            via[n]+=1
            continue
        l = k.ToMM(t.GetLength())
        length[n]+=l
        a,b = [k.ToMM(pt) for pt in [t.GetStart(),t.GetEnd()]]
        z = {'F.Cu':0.,'B.Cu':1.51}.get(power.GetLayerName(t.GetLayer()))
        if z is not None:
            trace[n].extend(np.linspace((*a,z),(*b,z),ceil(l/.05)+1))
    data = [['path','net_set','aggregate_track_mm','vias','max_nearest_mate_mm','release']]
    for i,tail in ((1,''),(2,'2')):
        lines = [[f'{ab}{i}_K',f'CS{ab}{tail}_PROT'] for ab in 'AB']
        for j,name in enumerate(('CSA','CSB','LO','HO')):
            names = lines[j] if j<2 else [f'{name}{i}','G'+name[0]+tail]
            gap = ''
            if j<2:
                points = [np.vstack([trace[r] for r in group]) for group in lines]
                gap = round(cKDTree(points[1-j]).query(points[j])[0].max(),5)
            data.append([name+str(i),' '.join(names),round(sum(length[r] for r in names),5),
                         sum(via[r] for r in names),gap,'HOLD'])
    for a,b in [('U501.18','R529.2'),('U501.18','C518.2'),('U501.19','C518.1'),
                ('U501.35','C523.1'),('U501.36','C522.1'),('U501.1','C622.1'),
                ('U501.2','C623.1'),('U501.24','Q503.3'),('U501.13','Q603.3')]:
        data.append(['pad centres',a+' '+b,'','',round(dist(xy[a][0],xy[b][0]),5),'HOLD'])
    return data


def main():
    assert __debug__ and sys.argv[1:] in ([],['--write'])
    boards = {n:k.LoadBoard(str(K/n/(n+'.kicad_pcb'))) for n in ('Control','Power')}
    p,v,d,xy = inventory(boards)
    verify(p,v,d)
    bad = negative(p,v,d)
    print('Detected',len(bad),'in-memory faults:',*bad)
    # Power has an extra BSC for the existing dump, excluded from the DP1 bridge line.
    subtotal = Decimal('0')
    for line in rows(D.parent/'magnetics/Cost.csv'):
        if line['basis']!='DP1':
            continue
        n = sum(value.startswith(line['MPN']) and ref!='Q7801' for ref,value in v.items())
        assert n==int(line['per_source']) and 3*n==int(line['kit_need'])
        subtotal += Decimal(line['unit_USD'])*int(line['priced_qty'])
        assert int(line['authorized_qty'])==0
    assert subtotal==Decimal('98.90')
    print('Selected priced population matches native variants. USD',subtotal)
    g = geometry(boards['Power'],xy)
    path = D/'Layout.csv'
    if '--write' in sys.argv:
        with path.open('w') as f:
            csv.writer(f,lineterminator='\n').writerows(g)
    with path.open() as f:
        assert list(csv.reader(f))==[list(map(str,row)) for row in g]
    print('Native pad audit and layout comparison complete. HOLD.')


if __name__=='__main__':
    main()
