"""B1/B2 hot ledger, B3 120 Hz reconciliation and independent mathematical bounds."""
import csv
from importlib.util import spec_from_file_location, module_from_spec
from math import ceil, exp, hypot, log, sqrt
import numpy as np
from model import HERE, LO, HI, TRIAL

def table(path):
    with (HERE/path).open() as f:
        return list(csv.DictReader(f))

def bind():
    # Inputs change only by a joint re-review, including the previous failures.
    net={row['Ref']:row for row in table('../../../electronics/Power/Netlist.csv')}
    for ref,value in [('C516','330n'),('C616','330n'),('C517','1n'),('C520','1n'),
                      ('R528','196R'),('R628','196R'),('C601','1n8'),('L501','10uH'),
                      ('L502','10uH'),('R591','5L00'),('R592','5L00'),('U501','42=ISETD')]:
        assert value in str(net[ref])
    assert 'R501' not in net
    cnt={row['Ref']:row for row in table('../../../electronics/Control/Netlist.csv')}
    for ref,value in [('R544','12k0'),('R546','DNP'),('R547','10k0'),
                      ('U535','BR_RMS'),('U536','BR_HOT'),('U530','BR_PEAK')]:
        assert value in str(cnt[ref])
    b=table('../protection/Trials.csv')
    assert abs(float(next(r for r in b if r['profile']=='high' and r['role']=='leader'
                          and r['ticks']=='600')['main_hi_A'])-600*HI/64)<1.e-6
    assert all(float(r['before_RMS_trip_A'])<0 for r in b if r['ticks']=='640')
    ages=table('../network/Ages.csv')
    assert abs(float(ages[0]['max_us'])-1441.148438)<1.e-6
    assert abs(float(ages[0]['lease_outer_us'])-2997.308723)<1.e-6
    assert abs(float(ages[5]['lease_outer_us'])-3797.391131)<1.e-6
    assert [int(r['nominal_ns']) for r in table('../network/Phases.csv')[:6]]==[0,1670,3330,5000,6670,8330]
    assert float(next(r for r in table('../startup/Supply.csv') if r['state']=='ac')['total_W'])==TRIAL.bias
    assert abs(float(table('../storage/Pending.csv')[-1]['tail_J'])-.250831)<2.e-6
    assert min(float(r['early_useful_W']) for r in table('../startup/Burden.csv')
               if r['gain']=='0.015000')<399.
    assert 1568/64==24.5

def dynamic_limits():
    # Compare schedules on the SAME 450 W lossless-appliance step. No preloaded
    # extra source, no curtailment of stationary loads, no efficiency gain assumed.
    for n,t,rate,cap,age,full in [(3,1500,16,600,2997.308723,HI),
                                 (4,2000,16,400,3797.391131,HI),
                                 (3,1500,300,540,3037.313,1.01)]:
        slope=26.8*full*rate/64.
        k=ceil((450-12)/slope)
        ideal=sum(max(0.,438.-j*slope) for j in range(1,k+1))*t*1.e-6
        stale=1514.155958+(n==4)*500.06+(rate==300)*40.01
        pending=26.8*n*(cap*full/64+.60)
        for capacitance,v0 in [(26112.,47.6),(58752.,47.6),(38400.,48.85),(38400.,48.1)]:
            rise=age+284.906
            tail=n*.250831/3
            ch=pending*rise*1e-6+tail
            end=sqrt(v0**2+2*ch*1.e6/capacitance)
            yield dict(n=n,epoch_us=t,rise=rate,cap=cap,upper_step_W=slope,
                       ideal_ramp_ms=n*ceil(cap/rate)*t*.001,ideal_deficit_J=ideal,
                       start_V=v0,C_mF=capacitance/1000.,
                       to_alarm_J=.5*capacitance*1.e-6*(v0**2-45**2),
                       to_stop_J=.5*capacitance*1.e-6*(v0**2-41**2),
                       late_rise_us=stale,late_extra_mJ=slope*stale*.001,
                       lossless_W=pending,through_cut_us=rise,tail_J=tail,
                       max_charging_J=ch,internal_only_V=end)

def bank_launch():
    for can in (6800,10000):
        r=8.49; c=(6*can*1.44+200)*1e-6
        v=26.8; load=.030
        # Full post for resistor stress and matching time. No body-drop credit.
        for t in (3.6,5.4):
            initial=v-r*load
            decay=exp(-t/(r*c))
            drop=initial*decay+r*load
            energy=v*(load*t+c*initial*(1-decay))
            held=.5*c*(v-drop)**2
            dark=load*initial*(t-r*c*(1-decay))
            heat=energy-held-dark
            tmatch=r*c*log(initial/(.280-r*load))
            leakage=6*(3e-6*sqrt(80*can)+v/(22000*.99))+.005
            yield dict(can_uF=can,P1_uF=c*1e6,seconds=t,match_s=tmatch,gap_V=drop,
                       total_dark_mA=leakage*1000.,born_J=energy,stored_J=held,loss_J=heat,
                       dark_J=dark,one_3R9_J=heat*4.095/r,hot_K501_A=(drop+.04)/.080,
                       initial_90ms_V=initial*(1-exp(-.09/(r*c))),
                       drain_to_1V_s=can*1.44e-6*22220*log(66),max_at_66_J=.5*(c-.0002)*66**2)

def static():
    spec=spec_from_file_location('b2',HERE.parent/'protection/check.py')
    b2=module_from_spec(spec)
    spec.loader.exec_module(b2)
    b2.apply_b2()
    b=b2.b1
    from spectrum import bank
    assert abs(b.GAIN_MIN-LO)<1e-12 and abs(b.GAIN_MAX-HI)<1e-12
    cases=[
        ('B2 + B3',600,25.6,26.8,LO,HI,1.,3,.85,.060,1.,450.,60),
        ('B1 640',640,25.6,26.8,LO,HI,1.,3,.85,.060,1.,450.,60),
        ('untrimmed',540,25.9,26.8,LO,HI,1.,3,.91,.060,1.,450.,60),
        ('one weak',540,25.9,26.8,.99,1.01,1.,3,.91,.060,1.,450.,60),
        ('transfer assumption',540,25.9,26.8,.99,1.01,.89,3,.91,.060,1.,450.,60),
        ('candidate',540,25.9,26.8,.99,1.01,1.,3,.91,.060,1.,450.,60),
        ('hot holder',540,25.9,26.8,.99,1.01,1.,3,.91,.060,1.,450.,65),
        ('guarded goal',540,25.9,26.8,.99,1.01,1.,3,.91,.060,1.,458.55,60),
        ('efficiency',540,25.9,26.8,.99,1.01,1.,3,.88,.060,1.,450.,60),
        ('B7 adverse',540,25.9,26.8,.99,1.01,1.,3,.91,.070,1.,450.,60),
        ('70 mOhm',540,25.9,26.8,.99,1.01,1.,3,.91,.070,1.,450.,60),
        ('short dock',540,25.9,26.8,.99,1.01,1.,3,.91,.033,1.,450.,60),
        ('N4 cold',400,25.6,26.8,LO,HI,1.,4,.91,.060,1.,450.,60),
        ('mixed low',540,25.9,26.8,.99,1.01,1.,3,.91,.060,1.,450.,60)]
    original=bank.DCL
    for name,tick,v,rec,lo,hi,trans,n,eff,path,m,power,temp in cases:
        original_parts=tick!=540
        b.PHASE_R=(.005 if original_parts else .001)*1.0275
        b.solve.cache_clear()
        ac=.50 if original_parts else .60
        contact=.010 if original_parts else .010+.110-.0970575
        pr,common=(.002,.0004) if original_parts else (.004,.001)
        if name=='B7 adverse': common=.002
        bank.DCL=original if original_parts else TRIAL.leakage
        part=(.64,.4) if original_parts else (.0064/.0068,.4)
        q=bank.steady([part]*6,path,m,eff,power)
        rms=[]; power_out=[]; top=[]; thermal=[]
        for j in range(n):
            leader=j==n-1
            amp=tick/64 if j or name!='one weak' else 420/64
            a,z=(12.8,14.4) if name=='mixed low' and not j else (v,rec)
            current=amp*hi
            rms.append(hypot(z*current*trans/46.,ac))
            samples=[b.solve(volts,amps,leader,branch_contact=contact,ripple=ac)
                     for volts in (a,z) for amps in (amp*lo,current)]
            power_out.append(min(r['net'] for r in samples))
            top.append(max(r['total'] for r in samples))
            thermal.append(max(samples,key=lambda r:r['loss']))
        seam=sum(rms)
        _,rise=b.temperatures(thermal[-1],seam=seam)
        trunk=common*seam**2+pr*sum(sum(rms[i:])**2 for i in range(n))
        available=sum(power_out)-trunk
        lower=available-q['P']
        if name=='B2 + B3':
            assert abs(lower+3.529)<.001
        if name=='candidate':
            assert lower>0 and seam>13.5 and min(power_out)>182.
        yield dict(case=name,count=n,cap=tick,shunt_mOhm=b.PHASE_R/1.0275*1000.,
                   loaded_V=v,upper_gain=hi,eta_upper=trans,holder_C=temp,
                   aux12_leader_W=b.PRIMARY[True],leader_post_hi_A=top[-1],
                   leader_hot_loss_W=thermal[-1]['loss'],body_at_20_C=20+rise['body'],
                   inlet_to_60_C=60-rise['body'],branch_RMS_upper_A=max(rms),
                   branch_trip_room_A=5.913237-max(rms),holder_room_A=b.holder_limit(temp)-max(rms),
                   SUM_upper_A=seam,SUM_room_A=13.5-seam,source_low_W=sum(power_out),common_mOhm=common*1000,trunk_W=trunk,
                   OEM_W=power,inverter_eta=eff,dock_mOhm=path*1000.,LOAD_rms_A=np.sqrt(np.mean(q['load']**2)),
                   load_wire_W=q['path'],collector_W=q['feed'],bank_W=q['bleed']+q['heat'],
                   controls_W=bank.AUX,required_W=q['P'],headroom_DC_W=lower)
    bank.DCL=original

def guard(duty):
    spec=spec_from_file_location('b2',HERE.parent/'protection/check.py')
    b2=module_from_spec(spec)
    spec.loader.exec_module(b2)
    trials=('trial','trial at 2 us','low delivery','high delivery','clock drift','held one','B7 adverse','B7 high')
    no_buffer=max(r['BR_10ms_A'] for r in duty if r['case'] in
                  ('trial no buffer','no buffer low','no buffer high','held no buffer','B7 no buffer'))
    dynamic=max(r['BR_10ms_A'] for r in duty if r['case'] in trials)
    current=3*hypot(26.8*540/64*1.01/46.,.6)
    for r,residual in [(70600,.0075),(107000,.0075),(109000,.0075),
                       (107000,.004),(107000,.014),(106000,.0025),(106000,.0015),(106500,.0015),(105000,.0015)]:
        gain={k:.05*(1+.0115*k)*(1+.00021*k)*(1+.002*k)*(1+.007*k) for k in (-1,1)}
        trips=list(b2.threshold(r,10000.,0.,2.5,residual,gain))
        # First-order output after an abrupt RMS step. TC does not cover a
        # nonlinear RMS converter, a stale signal, or a thermal trip delay.
        t=-.016*log(1.-3*max(trips)/current) if current>3*max(trips) else None
        yield dict(R546_ohm=r,error_mV=residual*1e3,trip_lo_A=min(trips),trip_hi_A=max(trips),
            BR_10ms_RF_A=dynamic,early_room_A=min(trips)-dynamic,
            no_C_A=no_buffer,no_C_room_A=min(trips)-no_buffer,three_late_A=3*max(trips),
            SUM_room_A=13.5-3*max(trips),trial_unprotected_A=current,
            slow_ms=t*1e3 if t else '',excess_A2s=(current**2-13.5**2)*(t+.00334) if t else '')

def rejection(ripple):
    """Independent upper start, lossless upper stations and no sink credit."""
    from spectrum import bank
    rf=max(row['HV_RF_max_mV'] for row in ripple if row['profile']=='trial')*.001
    top=26.8*(540*1.01/64.+.60)
    original=bank.DCL
    bank.DCL=TRIAL.leakage
    for n,common,path in [(6,.001,.060),(6,.002,.070),(5,.002,.070)]:
        parts=[(.0064/.0068,.4)]*n
        c,r=bank.impedance(parts)
        esr=bank.COMMON+r[0]/n
        q=bank.steady(parts,path,1.,.91,450.)
        # Include the scheduled 47.63 V operating point and independent
        # +/-75 mV sensor error over the nominal 47.60 V cycle.
        high=max(q['cell'][0])+.030+.075
        rpath=TRIAL.branch/3+esr+bank.FSUM+common+TRIAL.pitch*2.
        for v in [high,48.85,50.]:
            current=3*top/v
            dv=rpath*current+.595+rf
            for delay in [284.906,1960.,TRIAL.clear]:
                tail=.250831
                debit=3.*top*delay*1e-6+tail
                end=sqrt(v*v+2.*debit/sum(c))
                max_us=(.5*sum(c)*((51.760183-dv)**2-v*v)-tail)*1.e6/(3.*top)
                yield dict(cans=n,dock_mOhm=path*1000,common_mOhm=common*1000,
                           initial_V=v,power_W=3*top,delay_us=delay,tail_J=tail,added_J=debit,
                           cap_final_V=end,local_path_V=dv,RF_mV=rf*1e3,
                           local_V=end+dv,earliest_OVPA_room_us=max_us-delay)
    bank.DCL=original

def escape(ripple):
    """Independent slow HV_LOCAL witness needed beside nominal appointment expiry."""
    rf=max(row['HV_RF_max_mV'] for row in ripple if row['profile']=='trial')*.001
    power=3*26.8*(540*1.01/64.+.60)
    # Minimum BUS48 voltage at and after a rising persistent witness,
    # including the previous spread in terminal drop. No load credited.
    for name,count,trip,latency,reserve in [
             ('trimmed late',6,51.10,284.906,.100),
             ('5 cans',5,51.10,284.906,.100),
             ('extra 200 us',6,51.10,484.906,.100),
             ('path rise',6,51.10,284.906,.250),
             ('full lease',6,51.10,3322.906,.100),
             ('fixed DAC late',6,52.65,284.906,.100)]:
        c=.0064*count
        energy=power*latency*1.e-6+.250831
        # From dV = dE/(CV) and V>=47 V. Add RF after filtering and
        # independently reserve the post-detection change in IR + L di/dt.
        local=trip+energy/(c*47.)+rf+reserve
        latest=1.e6*((51.760183-trip-rf-reserve)*47*c-.250831)/power
        yield dict(case=name,cans=count,trip_V=trip,sink_floor_V=47.,
                   terminal_rise_V=reserve,rf_mV=rf*1000,latency_us=latency,
                   latest_us=latest,room_us=latest-latency,local_V=local,
                   OVPA_room_mV=(51.760183-local)*1000)

def collector():
    for v in [46.,45.,41.]:
        current=3*hypot(26.8*540/64*1.01/v,.6)
        for nominal in [20,25]:
            yield dict(collector_V=v,class_A=nominal,screen_A=nominal*.75*.90,
                       required_A=current,room_A=nominal*.75*.90-current,
                       path_9m307_W=.009307*current**2,link_7m1_W=.0071*current**2,
                       required_75pct_factor=current/(nominal*.75))
