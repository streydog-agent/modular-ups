"""B3 bank, individual fuse currents, black start and live AC loss. SI units."""
import csv
from math import pi, sqrt, exp, log
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
C_LV=177.756e-6
C_HV=(1131.6+174.72+13.21*1.38)*1e-6
C402=1.38e-6
VPOST=26.8
SET=47.6
AUX=27.923746
DCL=3*sqrt(6800*80)*1e-6
RB=22000*.99
FSUM=.0071+.000207+.002
R_CAN=.021+.004
COMMON=.0005
LFEED=20e-9
F=120
# C fraction, loss tangent at 120 Hz. Separate branch wires and resistance.
LIFE={'fresh':(.8,.20),'nominal':(1.,.20),'shelf':(.68,.30),'endurance':(.64,.4),
      'upper':(1.44,.4),'new upper':(1.20,.2),'low ESR':(1.44,.05)}
BANKS={name:[part]*6 for name,part in LIFE.items()}
BANKS['one aged high C']=[LIFE['low ESR']]+5*[LIFE['endurance']]
BANKS['one open']=5*[LIFE['endurance']]
BANKS['last low Z']= [LIFE['low ESR']]+4*[LIFE['endurance']]
BANKS['only two']=2*[LIFE['endurance']]


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def b2():
    source=read(HERE.parent/'protection/Trials.csv')
    a,b=[r for r in source if r['profile']=='high' and r['ticks']=='600']
    net=float(a['output_min_W'])+2*float(b['output_min_W'])
    branch=float(a['branch_RMS_hi_A'])
    trunk=(14*.002+9*.0004)*branch**2
    return net,branch,trunk


def impedance(parts):
    c=np.array([x*.0068 for x,_ in parts])
    r=np.array([df for _,df in parts])/(2*pi*F*c)+R_CAN
    return c,r


def audit():
    # Repeat the original pending loss comparison before changing a parameter.
    loss=read(HERE.parent/'network/Loss.csv')
    b1=read(HERE.parent/'limits/Pending.csv')
    b2rows=read(HERE.parent/'protection/Expiry.csv')
    uv=read(ROOT/'electronics/Power/Guard.csv')[0]
    old=float(b1[-1]['residual_J'])
    assert abs(old-.205478)<1e-6
    age=float(next(row for row in loss if row['n']=='3')['age_us'])
    rows=[]
    for ticks in [600,640]:
        inp=next(r for r in loss if r['n']=='3' and int(r['counts'])==ticks)
        power=float(inp['lossless_W'])
        proxy=float(uv['Low'])
        expiry=next(r for r in b2rows if int(r['ticks'])==ticks and r['initial_V']=='48.000000'
                     and r['extra_inhibit_us'].startswith('284.'))
        assert age<=2998 and abs(power-float(expiry['export_W']))<1.e-6
        ext=float(expiry['extra_inhibit_us'])
        for label,n,c,tank in (('B2',6,.8,137.04e-6),('life LV',6,.8,C_LV),
                     ('plus MID',6,.8,C_LV+C402),('endurance',6,.64,C_LV+C402),
                     ('one open',5,.64,C_LV+C402),('three open',3,.64,C_LV+C402)):
            tail=old+1.5*(tank-137.04e-6)*VPOST**2
            cap=n*c*.0068
            duration=(2998+ext)*1e-6
            energy=duration*power+tail
            for v in (SET,48.,50.):
                end=sqrt(v*v+2*energy/cap)
                room=(.5*cap*((proxy-1.55)**2-v*v)-tail)*1e6/power-1e6*duration
                if label=='B2' and v==48.:
                    assert abs(room-float(expiry['relative_ms'])*1000)<.01
                    assert abs(end+1.55-float(expiry['local_proxy_V']))<1e-6
                rows.append(dict(ticks=ticks,case=label,bank_uF=cap*1e6,effective_uF_station=tank*1e6,
                    W=power,age_us=age,extra_us=ext,total_us=duration*1e6,tail_J=tail,energy_J=energy,
                    start_V=v,cap_end_V=end,local_old_drop_V=end+1.55,old_OV_room_us=room))
    return rows


def steady(parts, path=.033, modulation=1., eta=.85, ac=450., n=512):
    """Solve periodic current and voltage by spectral integration, including non-identical cans."""
    c,r=impedance(parts)
    w=2j*pi*F*np.arange(1,n//2+1)
    y=1./(r[:,None]+1/(w*c[:,None])+w*120.e-9)
    z=1/y.sum(axis=0)+COMMON+w*LFEED
    ripple=ac/eta*(1+modulation*np.sin(2*pi*np.arange(n)/n))
    bus=np.full(n,SET)
    power=ac/eta+AUX
    def time(coef):
        return np.fft.irfft(np.insert(coef,0,0.,axis=-1),n=n)
    for _ in range(60):
        disc=bus**2-4*path*ripple
        assert disc.min()>0.
        pin=(bus+np.sqrt(disc))*.5
        load=ripple/pin
        src=2*power/(bus+np.sqrt(bus**2+4*FSUM*power))
        drain=len(parts)*(DCL+bus/RB)
        net=src-load-AUX/bus-drain
        ac_i=np.fft.rfft(net)[1:]
        v=SET+time(ac_i*z)
        if max(abs(v-bus))<1.e-10 and abs(np.mean(net))<1.e-10:
            break
        power-=SET*np.mean(net)
        bus=v
    else:
        raise ArithmeticError('no periodic solution')
    share=time(ac_i*y/y.sum(axis=0))
    assert max(abs(share.sum(axis=0)-net))<1.e-8
    copper=float(np.mean(np.sum(r[:,None]*share**2,axis=0)+COMMON*net**2))
    pfeed=FSUM*np.mean(src**2)
    pwire=path*np.mean(load**2)
    bleed=np.mean(bus*drain)
    err=power-(ac/eta+pfeed+pwire+copper+bleed+AUX)
    assert abs(err)<1.e-7
    # Each branch's internal capacitor voltage is an integral of just its current.
    cells=SET+time(ac_i*y/y.sum(axis=0)/(w*c[:,None]))
    return dict(c=c,r=r,current=share,cell=cells,net=net,bus=bus,pin=pin,src=src,
                load=load,P=power,feed=pfeed,path=pwire,bleed=bleed,heat=copper,err=err)


def ripple():
    source,branch,trunk=b2()
    rms=lambda x:np.sqrt(np.mean(x*x,axis=-1))
    rows=[]
    for name,parts in BANKS.items():
        for mod,path,eff,ac in [(1.,.033,.85,450.),(1.,.060,.85,450.),(.75,.033,.85,450.),
                                (1.,.033,.91,450.),(1.,.060,.80,450.),(1.,.033,.85,458.55)]:
            q=steady(parts,path,mod,eff,ac)
            a=q['current']
            hottest=max(rms(a))
            rows.append(dict(case=name,load_W=ac,mod=mod,ohm=path,eta=eff,count=len(parts),C_mF=sum(q['c'])*1e3,
                 Vbank_low=min(q['bus']),Vbank_high=max(q['bus']),pin_low=min(q['pin']),pin_high=max(q['pin']),
                 load_pk_A=max(q['load']),F2401_rms_A=rms(q['load']),F2101_rms_A=rms(q['src']),
                 bank_rms_A=rms(q['net']),one_can_rms_A=hottest,one_can_pk_A=np.max(abs(a)),
                 one_can_heat_W=max((q['r']-R_CAN)*rms(a)**2),link_hot_W=.021*hottest**2,
                 wire_W=q['path'],sum_W=q['feed'],dcl_and_drain_W=q['bleed'],bank_loss_W=q['heat'],
                 bank_total_W=q['heat']+q['bleed'],post_trunk_W=q['P'],net_DC_W=source-trunk-q['P'],
                 residual_uW=q['err']*1.e6))
    return rows


def loss(parts, remove, path, mod, eff, dt=5.e-6):
    """Vectorize over 128 fault angles. Equal branches. Remove 1, 2 or all 3 sources."""
    base=steady(parts,path,mod,eff,n=128)
    cells=base['cell'][0].copy()
    assert max(base['r'])==min(base['r'])
    res=base['r'][0]/len(parts)+COMMON
    c=sum(base['c'])
    src=base['P']*(3-remove)/3.
    angles=np.arange(len(cells))*2*pi/len(cells)
    pred={45.:None,41.:None,40.:None,39.:None}
    samples={}
    curve=[]
    def flow(t,u):
        ap=450/eff*(1.+mod*np.sin(angles+2*pi*F*t))
        bus=u
        watts=src if t<.003282905943 else 0.
        for _ in range(5):
            pin=.5*(bus+np.sqrt(bus*bus-4*path*ap))
            amps=2*watts/(bus+np.sqrt(bus*bus+4*FSUM*watts))
            sink=ap/pin+AUX/bus+len(parts)*(DCL+bus/RB)
            net=amps-sink
            bus=u+res*net
        return net/c, bus, pin
    for i in range(int(.035/dt)+1):
        t=i*dt
        d,b,pin=flow(t,cells)
        for key,val in pred.items():
            if val is None and pin.min()<=key:
                pred[key]=(t*1e3,int(pin.argmin())*360./len(cells))
        if i%20==0: curve.append((t*1000,min(pin),min(b)))
        for target in (.0015,.002998,.003283,.005):
            if abs(t-target)<dt/2:
                samples[target]=min(pin)
        if pred[39.]: break  # do not extrapolate continued AC below the shutdown band
        cells+=dt*flow(t+.5*dt,cells+.5*dt*d)[0]
    assert pred[39.]
    return samples,pred,curve


def sag():
    rows=[]
    curves=[]
    for name,path,mod,n in [
        ('nominal',.033,1.,3),('fresh',.060,1.,3),('endurance',.033,1.,3),
        ('endurance',.060,1.,3),('endurance',.033,.75,3),('endurance',.060,1.,1),
        ('endurance',.060,1.,2),('one open',.060,1.,3),('one open',.060,1.,1)]:
        sample,threshold,curve=loss(BANKS[name],n,path,mod,.85)
        if name=='endurance' and n==3 and mod==1. and path==.06:
            fine=loss(BANKS[name],n,path,mod,.85,2.5e-6)[1]
            assert max(abs(threshold[k][0]-fine[k][0]) for k in fine) <=.006
            curves=curve
        rows.append(dict(case=name,removed=n,path_ohm=path,mod=mod,
            **{f'low_pin_{round(key*1e6)}us_V':sample.get(key,'') for key in (.0015,.002998,.003283,.005)},
            **{f'first_below_{int(k)}V_ms':v[0] for k,v in threshold.items()},
            angle_41V_deg=threshold[41][1]))
    return rows,curves


def discharge():
    rows=[]
    for r in (15000,22000,33000):
        for n,drains,feed in ((1,1,0.),(6,6,0.),(6,5,0.),(1,1,10e-6),
                               (1,1,50e-6),(1,0,0.),(6,6,.020)):
            cap=n*.009792
            v=66.
            req=r*1.01/drains if drains else None
            asym=feed*req if drains else None
            def when(goal):
                return -req*cap*log((goal-asym)/(v-asym)) if drains and asym<goal else ''
            rows.append(dict(ohm=r,cans=n,active_drains=drains,backfeed_uA=1e6*feed,
                   hold_J=.5*cap*v*v,each_W_at_66=v*v/(r*.99),each_W_at_80=80**2/(r*.99),
                   standing_48_W=48**2/(r*.99)*drains,dark_DCL_plus_26p8_mA=(n*DCL+drains*26.8/(r*.99))*1000,
                   asymptote_V=asym if drains else '',to_5_s=when(5.),to_1_s=when(1.),to_0p4_s=when(.4),
                   after_15min_V=asym+(v-asym)*exp(-900/(req*cap)) if drains else v))
    return rows


def shorts():
    # One faulted branch can receive current from all of its healthy neighbors.
    tests=[('internal can short',5,1),('collector short',6,0),('P1 short',6,0),
           ('dock short',6,0),('isolated last can',1,0)]
    for label,n,through in tests:
        for v in (47.6,55.,66.):
            for link,esr in ((.0105,.010),(.021,.0543),(.008,.005)):
                contact={'P1 short':.00355+.0002+.002 if link<.021 else FSUM,'dock short':.033}.get(label,0.)
                r=(esr+link+.004)/n+through*(link+.004)+contact+COMMON
                c=.009792*n
                peak=v/r
                # The collector itself may carry full current. A source link
                # experiences only its own contribution with equal parts.
                link_pk=peak if contact or through else peak/n
                a2s=c*v*v/(2*r)
                yield dict(case=label,neighbors=n,V=v,assumed_ESR_ohm=esr,F211x_ohm=link,loop_ohm=r,
                           peak_A=peak,bank_J=.5*c*v*v,A2s=a2s,each_source_F211x_A2s=a2s/n**2,
                           receiving_fuse_A2s=a2s if through or contact else '',
                           nominal_melt_A2s=206 if through else 631 if contact else '',
                           max_one_fuse_A=link_pk,fuse_ten_kA_margin=10000-link_pk)
