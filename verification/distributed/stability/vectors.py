"""Deterministic command, transient, veto and launch sweeps."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from model import (AGED, FRESH, PROPOSED, HOT, HI, LO, EOL, UPPER, FOUR, B7,
                   TRIAL, BUILT, RESCALE, replace)

def rms(i,axis=0):
    return np.sqrt(np.mean(i**2,axis=axis))

def first(q,t):
    eligible=np.flatnonzero(q)
    return t[eligible[0]] if len(eligible) else ''

def terminal(d,c):
    assert d['err'][-1]<1e-6
    assert np.max(d['q'])<=c.limit and np.min(d['q'])>=0
    delta=np.diff(d['q'],axis=0)
    assert np.all((delta>0).sum(axis=1)<=1)
    assert not np.any((delta>0).any(axis=1)&(delta<0).any(axis=1))
    assert delta.max()<=c.step
    # Independent reconstruction from the final substep (single-step runs).
    if c.dt==10.:
        j=d['source']-d['load']-d['aux']
        assert np.max(abs(np.diff(d['cap'])-j[1:]*10./c.cap))<1e-10
        assert np.max(abs(d['cap']+c.rb*j-d['v']))<1e-6

def launches(engine):
    # Initial voltages are the post-K501, pre-PWM values. Dynamic drop is
    # independently varied from the voltage gap left by passive precharge.
    rows=[]
    for label,base in [('B2',HOT),('cold path',replace(HOT,wire=.020,branch=.050,
                              tank=177.756,bulk=1324.55,fold=.75)),
                       ('cold 80 mOhm',replace(HOT,wire=.020,branch=.080,drop=.25,tank=177.756,
                                             bulk=1324.55,fold=.75)),
                       ('trial',replace(TRIAL,battery=25.9,gain=.99,resistance=0.))]:
        for deficit in (.75,1.35,2.,2.255453,2.65):
            for body in (0.,.85):
                c=replace(base,vstart=base.battery-deficit,pilot=1,event=2248500,
                          duration=50000,body=body,dt=2)
                d=engine.run(c)
                k=d['raw'][:,1].argmax()
                rows.append(dict(case=label,gap_V=deficit,skip_diode_V=body,bank_V=c.vstart,
                    first_us=first(d['pk'][:,1]>0,d['us']),raw_pk_A=d['raw'][k,1],
                    raw_at_us=d['us'][k],ticks_at_peak=d['q'][k,1],
                    leg_pk_A=d['pk'][:,1].max(),branch_pk_A=d['branch'][:,1].max(),
                    post_room_A=12.658513-d['raw'][k,1],branch_room_A=7.330657-d['branch'][:,1].max()))
    assert any(r['gap_V']==2.255453 and r['branch_room_A']<0 and r['post_room_A']<0 for r in rows)
    assert all(r['branch_room_A']>3. for r in rows if r['gap_V']==.75)
    return rows

def duty(engine):
    cases=[
        ('B5 rise',replace(AGED,step=16,spare=0.)),
        ('B5 rise high storage',replace(UPPER,step=16,spare=0.)),
        ('16 ticks trial bank',replace(TRIAL,step=16)),
        ('trial',TRIAL),
        ('trial no buffer',replace(TRIAL,cf=0.)),
        ('no buffer low',replace(TRIAL,cf=0.,battery=25.9,gain=.99,resistance=0.)),
        ('no buffer high',replace(TRIAL,cf=0.,battery=26.8,gain=1.01,resistance=0.)),
        ('held one',replace(TRIAL,hold=153000)),
        ('held no buffer',replace(TRIAL,cf=0.,hold=153000)),
        ('trial at 2 us',replace(TRIAL,dt=2)),
        ('B7 adverse',BUILT),
        ('B7 high',replace(BUILT,battery=26.8,resistance=0.,gain=1.01)),
        ('B7 no buffer',replace(BUILT,cf=0.)),
        ('short no buffer',replace(BUILT,cf=0.,dock=.035,spare=1.45)),
        ('high idle',replace(TRIAL,cf=0.,spare=1.95)),
        ('no FIR',replace(TRIAL,bad=1)),
        ('no LOAD',replace(TRIAL,bad=2)),
        ('no anti-windup',replace(TRIAL,bad=3,small=360)),
        ('saturated',replace(TRIAL,small=360)),
        ('curtailment transient',replace(TRIAL,small=360)),
        ('windup transient',replace(TRIAL,bad=3,small=360)),
        ('420 count cold S01',replace(PROPOSED,small=420)),
        ('weak S01',replace(TRIAL,weak=1)),
        ('low delivery',replace(TRIAL,battery=25.9,gain=.99,resistance=0.)),
        ('high delivery',replace(TRIAL,battery=26.8,gain=1.01,resistance=0.)),
        ('88 percent',replace(TRIAL,eta=.88,battery=25.9,gain=.99,resistance=0.)),
        ('late recovery',replace(HOT,step=300,spare=1.25)),
        ('excess gain',replace(AGED,step=300,kp=360.,ki=2300.,spare=1.25)),
        ('four B5',replace(FOUR,spare=0.)),
        ('four fast',replace(FOUR,step=300)),
        ('clock drift',replace(TRIAL,freq=119.8,lag=1.25,offset=.075)),
        ('input filter',replace(TRIAL,cf=47.,lc=20.,rf=.002,dock=.020,dt=1))
    ]
    rows=[]; curves={}
    for name,src in cases:
        c=replace(src,event=150100,duration=855000,release=650100,angle=np.pi/3.)
        if 'transient' in name:
            c=replace(c,release=270100,duration=520000)
        d=engine.run(c)
        terminal(d,c)
        k=c.event//10
        t=d['us'][k:]-c.event
        v=d['v'][k:]; pin=d['pin'][k:]
        hold=d['us']>c.release
        in_service=(d['us']>550100)&(d['us']<=c.release)
        stop=first(pin<=41.,t)
        end=np.flatnonzero(in_service)
        mean=crest=current=branch=delta=ac=qualified=''
        if len(end)==10000:
            mean=np.mean(d['v'][end])
            crest=max(rms(d['rms'][end]).flat)
            current=rms(d['source'][end])
            branch=max(rms(d['branch'][end]))
            delta=np.ptp(np.sum(d['q'][end],axis=1))
            ac=rms(d['load'][end])
            qualified=max(rms(d['raw'][end]))
        sq=np.cumsum(np.vstack((np.zeros(c.n),d['branch']**2)),axis=0)
        rms10=rms100=''
        if len(sq)>1000:
            rms10=np.sqrt(np.max((sq[1000:]-sq[:-1000])/1000.)+.25**2)
        if len(sq)>10000:
            rms100=np.sqrt(np.max((sq[10000:]-sq[:-10000])/10000.)+.25**2)
        rows.append(dict(case=name,step=c.step,limit=c.limit,buffer_uF=c.cf,
              pin_min_V=pin.min(),alarm_us=first(pin<=45.,t),stop_us=stop,
              bank_min_V=min(v),HV_pk_V=d['hv'][k:].max(),min_post_V=d['post'][k:].min(),
              raw_pk_A=d['raw'][k:].max(),leg_pk_A=d['pk'][k:].max(),
              BR_pk_A=d['branch'][k:].max(),BR_10ms_A=rms10,BR_100ms_A=rms100,settled_bank_V=mean,post_rms_A=qualified,
              leg_rms_A=crest,branch_rms_A=branch,SUM_rms_A=current,LOAD_rms_A=ac,
              ticks_pp=delta,clipped_epochs=d['saturate'][-1],
              integral_abs_W=max(abs(d['integral'])),post_shed_V=max(v[hold[k:]]) if hold.any() else '',
              end_us=t[-1]))
        if name in ('B5 rise','trial','trial no buffer','no anti-windup','saturated','excess gain','windup transient','curtailment transient'):
            curves[name]=(t*.001,pin,d['hv'][k:].max(axis=1),d['q'][k:].sum(axis=1),
                          d['source'][k:],d['integral'][k:],v)
    return rows,curves

def transitions(engine,full):
    # Start from real loaded or idle histories, never force a pulse at pickup.
    cases=[
        ('B5 old',replace(AGED,step=16,spare=0.)),('nominal 6x6800',PROPOSED),
        ('aged 6x6800',replace(AGED,step=300,spare=1.25)),
        ('B7 70 mOhm',replace(B7,step=300,spare=1.25,dock=.070)),
        ('trial',TRIAL),('trial lower',replace(TRIAL,battery=25.9,resistance=0.,gain=.99)),
        ('trial upper',replace(TRIAL,battery=26.8,resistance=0.,gain=1.01)),
        ('no input buffer',replace(TRIAL,cf=0.)),
        ('no buffer lower',replace(TRIAL,cf=0.,battery=25.9,resistance=0.,gain=.99)),
        ('no buffer and 70',replace(TRIAL,cf=0.,dock=.070)),
        ('one held',replace(TRIAL,hold=63000)),
        ('one held no C',replace(TRIAL,hold=63000,cf=0.)),
        ('one held low',replace(TRIAL,hold=63000,battery=25.9,resistance=0.,gain=.99)),('3 mF buffer',replace(TRIAL,cf=3000.)),
        ('8 mF buffer',replace(TRIAL,cf=8000.)),('70 mOhm',replace(TRIAL,dock=.070)),
        ('B7 adverse',BUILT),('B7 adverse low',replace(BUILT,battery=25.9,resistance=0.,gain=.99)),
        ('B7 no buffer',replace(BUILT,cf=0.)),
        ('short no buffer',replace(BUILT,dock=.035,spare=1.45,cf=0.,battery=25.9,resistance=0.,gain=.99)),
        ('short 33',replace(BUILT,dock=.033,cf=0.,battery=25.9,resistance=0.,gain=.99)),
        ('high idle',replace(TRIAL,spare=1.95,cf=0.,battery=25.9,resistance=0.,gain=.99)),
        ('B7 held low',replace(BUILT,battery=25.9,resistance=0.,gain=.99,hold=63000)),
        ('16 ticks',replace(TRIAL,step=16)),('128 ticks',replace(TRIAL,step=128)),
        ('240 ticks',replace(TRIAL,step=240)),('420 ticks',replace(TRIAL,step=420)),
        ('early aperture',replace(TRIAL,sample=1424.85324,tau=864.5,gm=1.2,cc=.8)),
        ('slow aperture',replace(TRIAL,lag=1.25,tau=955.5,gm=.8,cc=1.2,offset=.075)),
        ('high capacitance',replace(TRIAL,cap=UPPER.cap,rb=UPPER.rb)),
        ('5 mOhm',replace(TRIAL,scale=1.,sense=1.,tau=180.,sample=1441.148438)),
        ('untuned COMP',replace(TRIAL,scale=1.))]
    def witness(c):
        d=engine.run(c)
        terminal(d,c)
        sl=slice(c.event//10,None)
        return min(d['pin'][sl]),min(d['v'][sl]),max(d['hv'][sl].flat),max(d['pk'][sl].flat),max(d['raw'][sl].flat)
    rows=[]
    with ThreadPoolExecutor(3) as pool:
        for label,c in cases:
            critical=label in ('trial','no input buffer','trial lower','one held low','no buffer lower')
            special=label in ('short no buffer','high idle','short 33','B7 held low')
            count=32 if full and (critical or special) else 12
            offsets=(0,30,60,90,120,180,370,750,1120,1470) if full and critical else ((30,100,750) if special else (100,850))
            grid=[replace(c,angle=2*np.pi*j/count,event=60000+delay,release=95000,
                          duration=110000) for j in range(count) for delay in offsets]
            x=np.array(list(pool.map(witness,grid)))
            worst=grid[x[:,0].argmin()]
            rows.append(dict(case=label,rise=c.step,spare_V=c.spare,buffer_uF=c.cf,cap_uF=c.cap,
                path_mOhm=c.dock*1000,common_mOhm=c.common*1000,wire_uH=c.lc,angles=count,onsets=len(offsets),min_pin_V=x[:,0].min(),
                min_bank_V=x[:,1].min(),max_HV_V=x[:,2].max(),leg_pk_A=x[:,3].max(),
                post_pk_A=x[:,4].max(),worst_phase_deg=worst.angle*180/np.pi,
                after_apply_us=worst.event-60000,below_alarm=np.sum(x[:,0]<=45),
                below_stop=np.sum(x[:,0]<=41)))
    return rows

def loss(engine,full):
    # Hold the last maximum command into a genuine 450 W load. These points
    # need no reserve beyond 540, so an added increase must be impossible.
    t0=37500
    nominal=replace(TRIAL,prime=1,probe=540,event=t0,duration=t0+34000,
                    gain=.99,battery=25.9,resistance=0.,hard=51.10)
    cases=[]
    for name,code in [('S01',1),('S02 pilot',2),('S03 leader',3),
                       ('clock loss',20),('stale observation',21),('all lost',23)]:
        for shed in (False,True):
            cases.append((name,replace(nominal,fail=code,release=t0 if shed else 99999999)))
    for leg in range(6):
        cases.append((f'S{1+leg//2:02} phase {1+leg%2}',replace(nominal,fail=11+leg)))
    cases.extend([
        ('fast independent guard',replace(nominal,fail=21,release=t0,hard=50.411,
                                         gain=1.01,battery=26.8)),
        ('late local guard',replace(nominal,fail=21,release=t0,hard=51.10,
                                         gain=1.01,battery=26.8)),
        ('expiry 1960',replace(nominal,fail=21,release=t0,clear=1960,hard=0.,
                                         gain=1.01,battery=26.8)),
        ('upper stalled',replace(nominal,fail=21,release=t0,hard=0.,
                                         gain=1.01,battery=26.8)),
        ('no buffer all lost',replace(nominal,fail=23,cf=0.)),
        ('no buffer S02',replace(nominal,fail=2,cf=0.)),
        ('late S03 vote',replace(TRIAL,fail=3,stale=120,event=68880,early=8780,angle=np.pi/3.,
                                 release=68880,duration=74000,clear=1960)),
        ('veto before compare',replace(TRIAL,fail=3,stale=120,event=68880,early=8780,angle=np.pi/3.,
                                 release=68880,duration=74000,clear=80)),
        ('slow mechanical only',replace(nominal,fail=21,release=t0,clear=30000,
                                        duration=t0+32000,hard=0.))])
    def witness(c):
        d=engine.run(c)
        terminal(d,c)
        j=c.event//10
        t=d['us'][j:]-c.event
        slew=np.diff(d['q'][j-1:],axis=0)
        active=(d['leg'][j:].sum(axis=(1,2))>1e-10)
        through=d['branch'][j:].sum(axis=1)>1e-10
        post=d['raw'][j:].sum(axis=1)>1e-10
        end=lambda mask:max(t[mask],default=0.)
        stopped=(d['off'][-1]==7 and not active[-1] and not through[-1] and not post[-1])
        if c.clear!=30000:
            assert stopped and np.all(d['latch'][j:]>=0.)
            assert max(0.,slew.max())==(300 if c.stale>0 and c.clear>120 else 0.)
            assert np.sum(slew>0)<=1 and np.max(d['q'][-1])==0
        starts=d['trip'][-1]
        return [min(d['pin'][j:]),d['v'][j:].max(),d['hv'][j:].max(),end(post),end(through),
                end(active),first(d['pin'][j:]<=41,t),max(0.,slew.max()),
                int(stopped),starts-c.event if starts>=0. else '',d['cap'][j-1],
                sum(d['source'][j:]*d['v'][j:])*1.e-5],d
    rows=[]; charts={}
    with ThreadPoolExecutor(3) as pool:
        for name,c in cases:
            count=32 if full and c.fail<=3 and c.stale<0 else (1 if c.stale>0 else 8)
            points=list(pool.map(witness,[replace(c,angle=c.angle+2*np.pi*j/count) for j in range(count)]))
            if c.stale>0:
                # This appointment really was going to be a +300 on S02.
                twin=engine.run(replace(c,fail=0,event=60100,early=0,release=99999999))
                j=c.event//10
                assert np.array_equal(twin['q'][:j],points[0][1]['q'][:j])
                assert np.array_equal(twin['q'][6900]-twin['q'][6899],[0.,300.,0.])
            x=[r[0] for r in points]
            def worst(j,method=max):
                return method((p[j] for p in x if p[j]!=''),default='')
            shed=c.release==c.event
            idx=np.argmax([p[2] for p in x]) if shed else np.argmin([p[0] for p in x])
            rows.append(dict(fault=name,reject=int(shed),angles=count,hold_us=c.clear,
                highest_start_V=worst(10),pin_min_V=worst(0,min) if not shed else '',
                earliest_41_us=worst(6,min),bus_pk_V=worst(1),HV_pk_V=worst(2),
                earliest_trip_us=worst(9,min),last_post_us=worst(3),last_export_us=worst(4),
                last_winding_us=worst(5),post_vote_rise=worst(7),SUM_J=worst(11),latched_cut=worst(8,min)))
            if name in ('S03 leader','fast independent guard','upper stalled','late S03 vote','veto before compare','stale observation','all lost'):
                d=points[idx][1]; j=c.event//10-20
                charts[name+(' shed' if shed else '')]=((d['us'][j:]-c.event)/1000.,
                    d['v'][j:],d['pin'][j:],d['hv'][j:].max(axis=1),
                    d['raw'][j:].sum(axis=1),d['source'][j:],d['leg'][j:].sum(axis=(1,2)),
                    d['q'][j:,1],d['q'][j:,2])
    return rows,charts
