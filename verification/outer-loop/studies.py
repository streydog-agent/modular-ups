"""Nonlinear replays. A passing arithmetic row still has no operational authority."""
from itertools import permutations, product
from math import pi
import numpy as np
from inputs import trial, handoff, dock88, corner, bank, TRANSFER, PRIMARY
from records import row


def final(arr, n):
    return arr[-n:]


def rolling(signal, n):
    q = np.cumsum(np.r_[0.,signal])
    return (q[n:]-q[:-n])/n


def trace(name,p,y,interval=500):
    rows = []
    t = y['usec']-p['event_us']
    timing = np.arange(-2000., min(t[-1],24000.),interval)
    late = np.arange(25000.,t[-1],5000.)
    ix = np.unique(np.clip(np.searchsorted(t,np.r_[timing,late,
                          t[np.argmin(y['bus'])],t[np.argmax(y['bus'])]]),0,len(t)-1))
    for k in ix:
        idx = np.argmax([bool(p['mask'] & (1<<j)) for j in range(3)])
        rows.append(row(case=name,t_us=t[k],bank_V=y['bank'][k],head_V=y['bus'][k],
                        inverter_V=y['pin'][k],pin_W=y['demand'][k],primary_V=y['primary_pin'][k],
                        feeder_A=y['feeder'][k],export_A=y['source'][k],head_load_A=y['load'][k],
                        rolling_V=y['vavg'][k],request_W=y['request'][k],
                        integral_W=y['integral'][k],first_command_A=y[f'c{idx}'][k],
                        filtered_A=y[f'excitation{idx}'][k],first_actual_A=y[f'current{idx}'][k],
                        first_post_V=y[f'post{idx}'][k],first_HV_V=y[f'local{idx}'][k],
                        first_tap_V=y[f'tap{idx}'][k],clipped=y['curtailed'][k]))
    return rows


def extrema(p,y):
    sel = y['usec'] >= p['event_us']
    n = round(1.e6/p['hz']/(y['usec'][1]-y['usec'][0]))
    keys = [i for i in range(3) if p['mask']&(1<<i)]
    def data(key):
        return np.stack([y[key+str(i)][sel] for i in keys])
    amps = data('battery')
    branch = data('export')
    tees = data('tap')
    # J104.1 BUS_TAP precedes F1101 and Q90009/Q90010. Add the trial
    # low-frequency portion of the branch impedance at each observation.
    volts = tees+.030*branch
    current = data('current')
    end = np.s_[:, -2*n:]
    eta = np.mean((volts*branch)[end],axis=1)/np.mean(((amps-.075)*data('post'))[end],axis=1)
    head = y['bus'][sel]
    mean = rolling(head,n)
    t = y['usec'][sel]-p['event_us']
    outside = np.flatnonzero(abs(mean-48.10)>.100)
    settled = 0. if not outside.size else t[outside[-1]+n-1]*.001
    return dict(head_min_V=min(head),head_max_V=max(head),
                bank_min_V=min(y['bank'][sel]),bank_max_V=max(y['bank'][sel]),
                pin_min_V=min(y['pin'][sel]),wire_min_A=min(y['load_pin'][sel]),
                min_tap_V=np.min(volts),max_tap_V=np.max(volts),
                tee_top_V=np.max(tees),tee_low_V=np.min(tees),
                diff_V=np.max(abs(volts-head)),max_local_V=np.max(data('local')),
                post_min_V=np.min(data('post')),battery_peak_A=np.max(amps),
                peak_phase_A=np.max(data('peak')),phase_max_cycle_RMS=np.max(data('hot')),
                boost_peak_mean_A=np.max(current),branch_peak_A=np.max(branch),
                command_peak_A=np.max(data('c')),excess_over_peak_A=np.max(
                    np.max(current,axis=1)-np.max(data('c'),axis=1)),
                last_post_ac_A=np.max(np.std(amps[end],axis=1)),
                last_post_rise_A=np.max(amps[end]-np.mean(amps[end],axis=1)[:,None]),
                last_branch_ac_A=np.max(np.std(branch[end],axis=1)),
                last_branch_rise_A=np.max(branch[end]-np.mean(branch[end],axis=1)[:,None]),
                steady_rise_V=np.max(np.abs(np.mean(tees[:,-n:]-head[-n:],axis=1))),
                steady_J104_rise_V=np.max(np.abs(np.mean(volts[:,-n:]-head[-n:],axis=1))),
                last_2cycles_pp_V=np.max(np.ptp(volts[end],axis=1)),
                last_head_peak_V=np.max(np.abs(head[-2*n:]-np.mean(head[-2*n:]))),
                last_head_V=mean[-1],last_high_V=np.max(np.mean(volts[:,-n:],axis=1)),
                settled_ms=settled,lowest_final_ratio=np.min(eta),
                held_peak_W=max(y['request'][sel]),limited_ms=sum(y['curtailed'][sel])*
                    (t[1]-t[0])*1e-3)


def run_case(model,name,packed,reason='',detail=False):
    p,d = packed
    y,z = model.run(p,d)
    e = extrema(p,y)
    if z['max_res']>1.e-5:
        raise ArithmeticError((name,z))
    failures = []
    if min(e['head_min_V'],e['min_tap_V'],e['tee_low_V'])<46.10: failures.append('low')
    if e['pin_min_V']<45.10: failures.append('alarm')
    if e['head_max_V']>48.615: failures.append('trip_guard')
    if e['head_max_V']>48.772: failures.append('brake')
    if max(e['max_tap_V'],e['tee_top_V'])>49.535: failures.append('trip')
    if e['max_local_V']>50.10: failures.append('local')
    if e['post_min_V']<24.0: failures.append('sag')
    if e['peak_phase_A']>15. or e['battery_peak_A']>12.553: failures.append('pickup')
    if e['excess_over_peak_A']>.100: failures.append('tracking')
    if e['steady_rise_V']>.190: failures.append('rise')
    if e['last_2cycles_pp_V']>1.1: failures.append('ripple')
    if e['last_high_V']>48.48 or abs(e['last_head_V']-48.10)>.1: failures.append('unsettled')
    if e['settled_ms']>p['rise_us']*.001+100.: failures.append('slow')
    if e['lowest_final_ratio']<.84: failures.append('efficiency')
    if p['skip'] or p['extra_us']+p['transit_us']>=1000.: failures.append('protocol')
    if reason: failures.append(reason)
    result = row(case=name,mode=p['mode'],rise_ms=.001*p['rise_us'],watts_from=p['watts0'],
                 watts_to=p['watts1'],angle_deg=180.*p['ac_phase']/pi,
                 onset_us=p['event_us']%p['frame_us'],head_uF=p['head_bulk'],
                 ESR_mohm=p['head_esr']*1e3,wire_mohm=1e3*p['ac_wire'],
                 wire_uF=p['ac_bulk'],packet_us=p['transit_us']+p['extra_us'],
                 **e,screen=' '.join(failures) or 'averaged_only')
    return result,trace(name,p,y) if detail else []


def handoff_case(model,name,packed,detail=False):
    p,d = packed
    y,z = model.run(p,d,spacing=5.)
    t = y['usec']-p['event_us']
    idx = [i for i in range(3) if p['mask']&(1<<i)][0]
    energized = y[f'bulk{idx}']*y[f'local{idx}']
    forward = y['source']*y['bus']
    early = (t>=0.) & (t<5000.)
    trans = (t>=0.) & (t<=20000.)
    before = (t<0.) & (t>-100000.)
    def threshold(power,target):
        first = np.flatnonzero(early & (power >= target))
        return t[first[0]] if first.size else ''
    # Keep the settled-bias test distinct from the initial 2 ms support test.
    target = p['dc_load'] + 48.5*p['line_bias']+.25
    tm = threshold(energized,target)
    tt = threshold(forward,target)
    first = threshold(energized, .1*target)
    failures = []
    if (min(y['bus'][before])<48.2 or max(y['bus'][before])>48.4):
        failures.append('dwell')
    if tm=='' or tm>2000. or tt=='' or tt>2000.:
        failures.append('late_support')
    if y['verdict'][-1] or y['confirm'][-1]<0.:
        failures.append('selector')
    if max(y['bus'][t>=0.])>48.772 or min(y['bus'][trans])<46.10:
        failures.append('voltage')
    if t[-1]>140000. and abs(y['bus'][-1]-48.10)>.100:
        failures.append('tracking')
    if p['cold_post']<24. or p['pri_esr']>.020 or p['gap']>50.:
        failures.append('outside_EN')
    late = (t>=15000.) & (t<=20000.)
    values = row(case=name,slot=idx+1,Cpri_uF=p['pri_bulk'],Chead_uF=p['head_bulk'],
                 gap_us=p['gap'],preannounce_us=p['ff_lead'],
                 floor_V=min(y['bus'][before]),top_V=max(y['bus'][before]),
                 initial_V=y['bus'][np.flatnonzero(t>=0.)[0]],min_primary_V=z['min_pri'],
                 min_bus_V=min(y['bus'][trans]),max_bus_V=max(y['bus'][t>=0.]),
                 initial_10pct_us=first,requested_support_W=target,
                 crossing_D503_us=tm,crossing_export_us=tt,
                 missing_5ms_mJ=np.sum(np.maximum(0.,target-energized[early]))*.005,
                 max_D503_W=max(energized[trans]),max_export_W=max(forward[trans]),
                 late_min_W=min(forward[late]) if np.any(late) else '',max_pilot_A=max(y[f'battery{idx}']),
                 peak_feed_A=z['max_feed'],series_J=y['res_j'][-1],active_J=y['fet_j'][-1],
                 order_us=y['feed_order'][-1],proof_us=y['gate_ok'][-1],
                 confirm_us=y['confirm'][-1],limit_us=y['limit_us'][-1],
                 end_V=y['bus'][-1],selector_code=y['verdict'][-1],
                 screen=' '.join(failures) or 'averaged_only')
    if z['max_res']>1e-5:
        raise ArithmeticError((name,z))
    return values,trace(name,p,y,250.) if detail else []


def pilots():
    p = dict(event_us=120000.,duration_us=300000.)
    yield 'reference',corner(handoff(**p))
    for mask in (1,2,4):
        yield f'G_S0{mask.bit_length()}',corner(bank(handoff(mask=mask,**p)),'slow')
    yield 'nom_split2',corner(handoff(mask=2,**p))
    yield 'nom_split3',corner(handoff(mask=4,**p))
    yield 'fitted',corner(handoff(**p),'fitted')
    yield 'no_preview',corner(handoff(ff_lead=0.,**p))
    yield '180nF',corner(handoff(command_rc=705.6,**p))
    yield 'early_3ms',corner(handoff(ff_lead=3200.,**p))
    yield 'early_no_load',corner(handoff(line_bias=0.,pilot_floor=0.,**p))
    yield 'low_SYS5',corner(handoff(ctrl_supply=4.75,receiver_error=-.075,
                                     receiver_tau=140.,pri_bulk=470.,**p),'fast')
    yield 'late_gap',corner(handoff(gap=100.,**p))
    yield 'no_feed',corner(handoff(run_limit=0.,duration_us=134000.,event_us=120000.))
    yield 'legacy_post',corner(handoff(cold_post=11.,**p))
    yield 'worn_bypass',corner(handoff(run_path=.13,**p))
    yield 'slow_pilot',corner(handoff(command_rc=1842.4,ff_lead=0.,**p),'slow')
    for age,slot in product(('slow','fast'),(1,2,4)):
        warm = age=='fast'
        yield f'{age}_S0{slot.bit_length()}',corner(handoff(
            mask=slot,pri_bulk=470. if warm else 1000.,run_limit=11. if warm else 9.,
            detect=53.,receiver_tau=140.,receiver_error=-.075 if warm else .075,
            gap=50.,ctrl_supply=4.94 if warm else 5.06,
            precharge=3.135 if warm else 3.465,
            event_us=120260. if not warm else 120030.,duration_us=300000.),age)


def offerings():
    def step(order='ABC', **kw):
        base = dict(mode=3,rise_us=0.,event_us=70000.,duration_us=190000.,
                    ac_phase=11.*pi/6)
        base.update(kw)
        return trial(order,**base)
    yield 'nominal', corner(step()), ''
    for cas,order in (('nom','ABC'),('slow','AAA'),('fast','CCC')):
        yield f'selected_{cas}',corner(bank(step(order)),cas),''
    yield 'G_burst',corner(bank(step('AAA',extra_us=408.,event_us=70010.)),'slow'),''
    yield 'G_missed',corner(bank(step('AAA',skip=1,event_us=70010.)),'slow'),''
    yield 'G_dock',corner(bank(step('AAA',ac_wire=.039,ac_bulk=3000.,ac_ind=10.)),'slow'),''
    yield 'slow', corner(step('AAA'),'slow'), ''
    yield 'fast', corner(step('CCC'),'fast'), ''
    yield 'fitted', corner(step(),'fitted'), ''
    yield 'feedback_FIR', corner(step(mode=0)), ''
    yield 'scheduled', corner(step(mode=1,rise_us=80000.,duration_us=260000.)), ''
    yield 'half_step', corner(step(watts0=225.)), ''
    yield 'G_return_half', corner(bank(step(watts0=450.,watts1=225.))), ''
    yield 'return_half', corner(step(watts0=450.,watts1=225.)), ''
    yield 'bulk30', corner(step(head_bulk=30000.,head_esr=.020,test_mass=30000.),'slow'), ''
    yield 'bulk40', corner(step(head_bulk=40000.,test_mass=40000.),'slow'), ''
    yield 'bulkmax', corner(step(head_bulk=58752.,test_mass=58752.)), ''
    yield 'burst', corner(step(event_us=70010.,extra_us=408.)), ''
    yield 'missed', corner(step(event_us=70010.,skip=1)), ''
    yield '1008us_onset', corner(step(event_us=70010.,transit_us=960.,extra_us=48.)), ''
    yield 'reduced2', corner(step(mask=5,watts1=220.)), 'cold_vacancy'
    yield 'low_efficiency', corner(step('AAA',efficiency=.88)), ''
    yield 'small_bank', corner(step(head_bulk=16000.,test_mass=16000.)), ''
    for wire, c in product((.020,.039),(0.,300.,1000.,3000.,10000.)):
        yield f'pin_{round(wire*1000)}_{int(c)}',corner(step(ac_bulk=c,ac_wire=wire)), ''
    for kind in ('Socket','Budget'):
        for level in ('nom','slow'):
            p = dock88(kind,rise_us=0.,mode=3,event_us=70000.,duration_us=190000.,
                       ac_phase=11.*pi/6)
            yield f'{kind}_{level}',corner(p,level),'88_sensitivity'


def reports(model):
    turns, power, traces = [], [], []
    for name,p in pilots():
        q,v = handoff_case(model,name,p,name in ('reference','fitted','slow_S01','G_S01'))
        turns.append(q)
        traces += v
    for name,p,reason in offerings():
        q,v = run_case(model,name,p,reason,name in ('nominal','slow','fast','feedback_FIR','Socket_nom','selected_slow','selected_fast'))
        power.append(q)
        traces += v
    return {'Handoff.csv':turns, 'Responses.csv':power, 'Traces.csv':traces}
