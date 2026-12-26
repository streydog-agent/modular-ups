"""Goal path, sense windows, gate stress and clamp sensitivities."""
from math import sqrt
from itertools import product
from pathlib import Path
from run import ROOT,STUDIES,read,save

D=Path(__file__).parent


def study():
    old=ROOT/'consolidation/boost'
    boot=read(old/'Bootstrap.csv')
    time=read(old/'Deadtime.csv')
    assert len(boot)==576 and min(float(r['discharge_remaining_ns']) for r in time)>12
    gates=[]
    for c,limit in product((120,220,470),(2,10)):
        cases=[r for r in boot if float(r['Ceff_nF'])==c and float(r['d_leak_mA'])<=limit]
        if cases:
            gates.append(dict(C_nF=c,d_max_mA=limit,cases=len(cases),
                              first_V=min(float(r['V_first_charge_V']) for r in cases),
                              min_V=min(float(r['vmin_V']) for r in cases),
                              low_first=sum(r['first_reaches_7V3']=='0' for r in cases)))
    assert any(r['low_first']>0 for r in gates)
    save(D/'Drive.csv',gates)
    rows=[]
    for start,delay,c,l,esl in product((18.1192076,22.034),(2,5,10),(1,10,470),(54.4,27.2),(1,5)):
        slope=32/l
        pk=sqrt((start+slope*delay)**2+32**2*c/l)
        sense=5.065*pk+esl*slope
        rows.append(dict(start_A=start,delay_us=delay,trapped_uF=c,L_uH=l,shunt_nH=esl,
                    crest_A=pk,room_to_27_A=27-pk,differential_mV=sense,
                    room_to_absolute_mV=300-sense,open_sense_mV=32000,
                    clamp_energy_mJ=.0005*81.6*pk**2))
    save(D/'Short.csv',rows)
    wave=[]
    for v in (24,31.5):
        q=.88*v/48
        delta=q*(1-q)*52.5/(54.4*.1)
        initial=240/(v*.88)-delta/2
        for j in range(101):
            t=j/100
            low=t<1-q
            amp=initial+delta*(t/(1-q) if low else (1-t)/q)
            wave.append(dict(post_V=v,time_us=10*t,ideal_interval='low' if low else 'rectify',
                             winding_A=amp,CSB_minus_CSA_mV=amp*5,
                             D503_A=0 if low else amp))
    save(D/'Commutation.csv',wave)
    evidence=read(STUDIES/'winding/Operating.csv')
    mount=read(STUDIES/'reservoir-ripple/Mounting.csv')
    ovp=read(STUDIES/'local-ovp/Isolation.csv')
    current=next(r for r in ovp if r['mode']=='cut_only' and r['C_uF']=='557.6'
                 and r['L_uH']=='81.6' and r['edge_V']=='0.65' and r['crest_A']=='27')
    integration=[]
    for r in evidence:
        if r['kHz']!='100' or r['L_uH']!='54.4' or r['efficiency']!='0.88':
            continue
        for case in mount:
            if case['series_mohm']!= '12':
                continue
            room=float(current['earliest_V'])-.10-float(case['local_peak_V'])
            integration.append(dict(post_V=r['post_V'],guard=r['guard'],L_nH=case['L_nH'],
                    first=r['first'],goal_room_A=r['goal_room_A'],
                    duty_sweep_nuisance_room_V=room,cutoff_room_V=current['room_V'],
                    blocked=case['blocked'],measured=False))
    save(D/'Integration.csv',integration)
