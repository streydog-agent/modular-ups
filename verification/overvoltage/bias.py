"""Current, retention and dark-start challenges. SI except mA, kΩ and µs."""
from itertools import product
from math import exp,log

from commerce import read
from records import row


def logic(witness=False,go=False,edge=False,fired=False):
    # Maximum chosen local logic voltage 5.1 V. Both GO pulldowns
    # are fitted. Charge 65 uA independently for each comparator.
    v = 5.1
    return {'comparators':7.*.065, 'datum':.0026+3.01/.999*(1./143.+1./107.6),
            'logic':3.*.002+2.*.010+.0007, 'timer':.200,
            'bleed':v/99., 'WITNESS':witness*v/9.9, 'EDGE':edge*v/9.9,
            'GO':2.*go*v/(.99*47.), 'PULSE':fired*v/9.9,
            'flags':2.*fired*v/(.99*47.)}


def budget():
    modes = {'idle':logic(), 'armed':logic(1,1), 'edge':logic(1,1,1),
             'shot':logic(1,0,0,1), 'simultaneous':logic(1,1,1,1)}
    rows = []
    for mode,items in modes.items():
        rows.append(row(mode=mode,**items,per_side_mA=sum(items.values())))
    return rows


def bias():
    loads,hold,feed = [],[],[]
    modes = {q['mode']:q['per_side_mA'] for q in budget()}
    low_bleed = 1./99.
    # Fused branch overhead (one side). No credit for a deasserted FLT.
    standby = .390+5.176/.999/44.8+5.176*(low_bleed+1./209.79)
    for name,mode,active,led,uvlo,pk in [
        ('disarmed','idle',0,0,0,0), ('proof','idle',0,1,0,0),
        ('standby','idle',0,1,1,1), ('running','armed',1,1,1,1),
        ('arming_edge','edge',1,1,1,1), ('shot','shot',0,1,1,0)]:
        for extra in (0.,1.):
            keep = modes[mode]+extra
            # R90169 and R90203 are on their isolated loads. Only LED
            # currents are at V5. Fail a low or shorted LED separately.
            amps = led*(5.176-.9)/(560.*.95)*1.e3
            five = 7.*amps+2.*(standby+keep)
            # PK1 and PK2 burdens go to #44, included once as a separate
            # output because its actual rail and driver are still unresolved.
            pkl = pk*2.*5.30/9.9
            # V3V3 fault readback pulls and 7 DISCHG_CTRL bleeds.
            low = active*2.*3.4/9.9+led*7.*3.4/99.
            # Allocate 0.50 mA static for each gated UCC (curve only).
            # VDR also supplies an on-gate pulldown during the shot.
            ret = 2.*(.5+12.88/99.+12.88/479.52+(mode=='shot')*12.88/9.9)
            # Local EN and controller functions external to B1 excluded.
            # Gate pull resistance sees ~1 of the two devices per pair.
            # Both UCC inputs have default internal bias in addition to LO.
            v = 11.5
            veto = 2.*.5+2.*v/421.578
            veto += active*v*(2./17.82+1./4.653+2./9.9+2./100.+2./100.)
            u501 = .020+uvlo*(10.-.020)
            gates = active*(4.*87.*.100+2.*v/9.9+.100)
            switches = veto+u501+gates
            branch = five*5.176/800.+low*3.4/640.+ret*12.88/1000.+switches*v/800.
            # Unmodified U501 and gate charge may already be in SYS10V5.
            # Subtract only the 4 x 5 mA x 5 V LED credit explicitly in #50
            # when reporting the conservative station-to-kit sensitivity.
            increment = 3.*(branch-.100/.8)
            loads.append(row(mode=name,extra_mA_each=extra,LED_mA_each=amps,
                             VKEEP_mA_each=keep,P4_mA=five,PK_mA_separate=pkl,
                             V3V3_mA=low,RET10_mA=ret,veto_aux_mA=veto,
                             U501_mA=u501,MOS_and_HB_mA=gates,V10_AUX_mA=switches,
                             SYS12_station_W=branch,kit_plus_W=increment))
    # Capacitance and leakage are measured requirements, not catalog minima.
    # R charges account for both 120-ohm parts with 1% tolerance.
    for mode,raw,cap,drop,extra in product(('armed','edge'),(4.517,4.738,5.),
                                         (4.,8.),(.35,.65,.77),(0.,.25,1.)):
        steady = modes['armed']+extra
        initial = raw-.010-drop-.2424*steady
        extra_edge = ((modes['edge']-modes['armed'])*10./(cap*1.e3)
                      if mode=='edge' else 0.)
        after = initial-extra_edge-(modes['simultaneous']+extra+.1)*25./(1.e3*cap)
        dwell = initial-3.5525-.225
        # Losing the source during the 25-us requirement and simultaneous
        # asserted inputs. Body-diode bypass or reverse charge is a refusal.
        hold.append(row(mode=mode,in_V=raw,C_uF=cap,Vf_V=drop,extra_mA=extra,
                        steady_mA=steady,charged_V=initial,
                        supervisor_release_margin_V=dwell,after_25us_V=after,
                        screen='retention_only' if dwell>0. and after>=3.7 else 'refuse'))
    for cap,raw,delay in product((1.,3.,5.),(10.152,10.652,12.88),(25.,100.,500.)):
        base = .5+12.88/99.
        charged = raw-.77-.2424*base
        after = charged-(87.+delay*(base+.1)+13.4*12.88/9.9)/(cap*1.e3)
        feed.append(row(RET10=raw,C_uF=cap,delay_us=delay,initial_V=charged,
                        VDR_after_V=after,charge_nC=87.,margin_V=after-6.,
                        screen='retention_only' if after>=6. else 'refuse'))
    return {'Logic.csv':budget(),'Rails.csv':loads,'Retention.csv':hold,'DriveHold.csv':feed}


def peaks():
    high,open_bias = [],[]
    for name,raw,cap,initial,limit in [
            ('VKEEP',52.5,8.,5.10,5.5), ('VKEEP_small',52.5,4.,5.10,5.5),
            ('VKEEP_hot',52.5,8.,5.40,5.5), ('VDR',52.5,3.,12.88,18.)]:
        r = 240.*.99
        bound = r*cap*log((raw-initial)/(raw-limit))
        for delay in (6.,10.,20.,100.):
            end = raw-(raw-initial)*exp(-delay/(r*cap))
            i = (raw-initial)/r
            high.append(row(feed=name,start_V=initial,at_fault_V=raw,min_C_uF=cap,
                            wait_us=delay,limit_us=bound,end_V=end,max_V=limit,
                            peak_mA=i*1.e3,one_120R_W=i*i*r*.5,
                            screen='voltage_only' if end<=limit else 'refuse'))
    # A floating HV node can still source the unpowered TLV3201 clamp.
    # Solve the unloaded equilibrium with just the local 100-k drain.
    for v,clamp in product((29.2,50.1,52.5),(0.,.35,.5)):
        into = max(0.,(v-clamp)/315.-clamp/20.)
        rest = into/(1./315.+1./20.+1./100.)
        open_bias.append(row(HV_LOCAL=v,step_V=clamp,possible_uA=into*1.e3,
                             unloaded_V=rest,screen='dark_bias_unproved'))
    ramp = []
    for name,v,total,cap,iq in [('logic',5.176,240.,36.,2.8),
                               ('shot',12.88,240.,21.,.7)]:
        peak = 1.e3*v/(.99*total)
        seconds = cap*1.e-6*total*1.01
        ramp.append(row(feed=name,raw_V=v,C_uF=cap,no_drop_peak_mA=peak,
                        including_load_mA=peak+iq,two_branches_mA=2.*(peak+iq),
                        one_120R_W=.5*v*v/(total*.99),charge_ms_99=seconds*log(100.)*1.e3,
                        cap_J=.5*cap*1.e-6*v*v,
                        ideal_RC_A2s=(peak*.001)**2*seconds/2.,screen='surge_only'))
    return {'Feeder.csv':high,'Dark.csv':open_bias,'Inrush.csv':ramp}


def stacks(loads):
    out = []
    from math import sqrt
    for q in read('verification/outer-loop/Stack.csv'):
        if q['case'] not in ('unity','stronger','stronger_U405'):
            continue
        for op in loads:
            if op['mode']!='running':
                continue
            extra = op['kit_plus_W']
            path = .001*float(q['path_mohm'])
            def primary(add):
                aux = ((float(q['SYS12_W'])+add)/float(q['aux_floor'])+
                       52.5**2/7275.+.000576*52.5+.014)
                return 92.*aux/(46.+sqrt(46.**2-4.*path*aux))
            available = float(q['spare_W'])-primary(extra)+primary(0.)
            out.append(row(load=q['case'],extra_mA_each=op['extra_mA_each'],
                           prior_SYS12_W=float(q['SYS12_W']),add_SYS12_W=extra,
                           revised_SYS12_W=float(q['SYS12_W'])+extra,
                           spare_before_W=float(q['spare_W']),spare_after_W=available,
                           screen='capacity_only' if available>=0. else 'refuse'))
    return out

def leakage():
    rows = []
    # One pilot, both other branches isolated. See #50 pilot.py and
    # storage/sequence.py. The old two 8 M arms and six NC outputs
    # are already counted. The seventh NC belongs to Control C551.
    prior = read('verification/outer-loop/Tail.csv')
    c0 = float(next(q['max_pilot_C_mF'] for q in read('verification/outer-loop/Leakage.csv')
                    if q['case']=='matched'))*1000.
    for item in prior:
        if item['option']!='proposed' or item['loading'] not in ('matched','named_DCL','all_rated'):
            continue
        v = float(item['post_V'])
        before = float(item['known_mA'])
        for model in ('B1','A1','A2','A3'):
            plus = int(model=='A2')
            x_add = 6*int(model in ('A2','A3'))
            c = c0+plus*87.36+x_add*2.2*1.38
            for label,leak,probe,guard,g in [
                    ('network',0.,0.,0.,100.),('screen',2.,1000.,20.,100.),
                    ('meter',2.,10.,20.,100.),('tighter_G',2.,1000.,20.,80.),
                    ('hot_FETs',100.,1000.,20.,100.),
                    ('stuck_local',2.,1000.,20.+1.e6*v/8200.,100.),
                    ('permanent_330k',2.,1000.,20.+1.e6*v/330000.,100.)]:
                # Unknown semiconductor paths and guard leak get a separately
                # labeled trial allocation. No cancellation or backfeed credit.
                assumed = 100. if item['loading']=='matched' else 224.
                per = g if item['loading']=='matched' else assumed
                change = (4+plus)*per-4*assumed
                div = 2.*v*(1000./(335.*.999)-1./8.)
                extra_nc = 10.*(1+plus)
                fets = (4+2*int(model=='B1'))*leak
                inst = (7+plus)*v/(probe+.047) if probe else 0.
                sum_ma = before+(change+extra_nc+div+fets+inst+guard)*.001
                target = 23.3*sum_ma
                time = (23.3*c*1.e-6*log((v*1.e3-target)/(90.-target))+.100
                        if target<90. else None)
                duration = (time+2.+.5*c*1.e-6*(48.4**2-(v-4.5)**2)/(24.-.04*48.4)
                            if time else None)
                okay = bool(duration and duration<=20. and v<=29.2 and sum_ma<=3.75)
                rows.append(row(model=model,case=label,pilot=item['loading'],post_V=v,
                                old_mA=before,pilot_uF=c,G_each_uA=per,G_change_uA=change,
                                divider_uA=div,extra_NC_uA=extra_nc,
                                FETs_uA=fets,probe_Mohm=probe or '',probe_uA=inst,
                                additional_uA=guard,total_mA=sum_ma,
                                room_uA=1000.*(3.75-sum_ma),tail_mV=target,
                                dwell_end_s=time or '',total_s=duration or '',
                                screen='RC_only' if okay else 'refuse'))
    return rows


def drains():
    rows = []
    # Every NC, one group detached at a time. A failed-contact case
    # explicitly leaves the physical package without a bleed.
    for ref,c,v,r,k in [
            ('C502',1131.6,52.5,8200.,'K90007'),
            ('C504_509_524',13.21*1.38,52.5,8200.,'K90012'),
            ('C551',2.2*1.38,31.5,6600.,'K99420'),
            ('C552',87.36,31.5,6600.,'K99430'),
            ('C553',87.36,31.5,6600.,'K99440'),
            ('C554',87.36,52.5,8200.,'K99450'),
            ('C555',87.36,52.5,8200.,'K99460')]:
        for mode,feed,rise,delay in [
                ('ideal',0.,0.,.1),('picked',10.,.005,.1),
                ('rebound',10.,.010,.1),('backfeed',100.,.005,.1),
                ('coil_lag',10.,.005,10.),('open',0.,0.,60.)]:
            rhi = r*1.03+50.
            # A failed delay never gets a time or test-point credit.
            floor = feed*1.e-6*rhi
            tau = c*1.e-6*rhi
            end = floor+(v-floor)*exp(-(60.-delay)/tau)
            rebound = (v-end)*rise+end
            time = (delay+tau*log((v-floor)/(.4-floor))
                    if floor<.4 and mode!='open' else None)
            peak = v*v/(r*.97)
            rows.append(row(ref=ref,k=k,case=mode,cap_uF=c,start_V=v,
                            start_mJ=.0005*c*v*v,Rmax_ohm=rhi,
                            one_body_W=peak/(2 if r==6600. else 1),feed_uA=feed,
                            delay_s=delay,to400_s=time or '',at60_V=end,after_rebound_V=rebound,
                            screen='decay_only' if time and time<60. and rebound<=.5 else 'refuse'))
    return rows


def reports():
    a = bias()
    return {**a,**peaks(),**concurrent(a['Rails.csv']),'Impact.csv':stacks(a['Rails.csv']),
            'Pilot.csv':leakage(),'Drains.csv':drains()}


def concurrent(loads):
    # Carry #50 exact accounting for #2 at three identical A posts. Check
    # import against the locked stack before assigning any local delta.
    from math import floor,sqrt
    by_name = {x['load']:x for x in read('verification/shared/Demand.csv')}
    control = float(by_name['Control R1 incl U8103']['SYS10V5'])
    ov = sum(float(by_name['OVP5_'+c]['SYS5']) for c in 'AB')
    assert control==1.05 and ov==.4
    results, allocation = [],[]
    one, = [q for q in loads if q['mode']=='running' and q['extra_mA_each']==0.]
    overlap = one['V10_AUX_mA']*11.5/1000.
    five_guards = (one['P4_mA']-7.*one['LED_mA_each'])*5.176/1000.
    assert overlap<control and five_guards<ov
    # Keep all surplus within its existing reservation. No savings for
    # absent station hardware and no credit against a different rail.
    updated = one['kit_plus_W']-3.*(overlap+five_guards)/.8
    for rail,previous,used in [('U501_and_drive',control,overlap),
                              ('two_guard_feeds',ov,five_guards),
                              ('drain_LEDs',.100,7.*one['LED_mA_each']*5.176/1.e3),
                              ('V3V3',0.,one['V3V3_mA']*3.4/1.e3),
                              ('RET10',0.,one['RET10_mA']*12.88/1.e3)]:
        eff = dict(V3V3=.64,RET10=1.).get(rail,.8)
        allocation.append(row(rail=rail,previous_W=previous,screen_W=used,
                              inside_W=previous-used,fit_only=max(0.,previous-used),
                              extra_kit_SYS12_W=3.*max(0.,used-previous)/eff))
    assert abs(sum(q['extra_kit_SYS12_W'] for q in allocation)-updated)<1.e-7
    for c in read('verification/outer-loop/Stack.csv'):
        if c['case'] not in ('unity','stronger_U405','stronger','stronger_weak_inverter'):
            continue
        for change,sys,after,charge5 in [
                ('prior',0.,0.,0.),('upper',one['kit_plus_W'],0.,0.),
                ('B1',updated,0.,0.),('B1_plus_PK',updated,0.,one['PK_mA_separate']),
                ('M1',updated,.033,5.75),('M1_upper',one['kit_plus_W'],.033,5.75),
                ('M1_19',updated,.019,5.75),('M1_30',updated,.030,5.75),
                ('M1_37',updated,.037,5.75)]:
            added = sys+charge5*5.176*3./800.
            watts = float(c['SYS12_W'])+added
            cmd = float(c['request_A'])-after
            boost,bias,inverter = (float(c[k]) for k in ('boost_floor','aux_floor','inv_floor'))
            out = 3.*floor((cmd-.10)*24.*boost*1.e3+1.e-8)*.001-1.860673
            path = float(c['path_mohm'])*.001
            wire = float(c['wire_mohm'])*.001
            aux = watts/bias+52.5**2/7275.+.000576*52.5+.014
            pin = (46.+sqrt(46.**2-4.*path*aux))*.5
            inv = float(c['AC_W'])/inverter
            need = 46.*aux/pin+20.+inv+1.5*wire*(inv/45.)**2
            spare = .90*out-need
            if change=='prior':
                assert abs(spare-float(c['spare_W']))<1.e-5
            results.append(row(case=c['case'],method=change,station_5_mA=charge5,
                               extra_post_mA=after*1.e3,request_A=cmd,
                               main_plus_M1_A=cmd+after,total_with_raw_A=cmd+after+.075,
                               additional_SYS12_W=added,SYS12_W=watts,
                               capacity_W=.90*out,demand_W=need,spare_W=spare,
                               screen='capacity_only' if spare>=0. else 'refuse'))
    return {'Overlap.csv':allocation,'Concurrent.csv':results}
