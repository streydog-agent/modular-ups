"""Fault overlays on #50. Hardware response times are stimuli, never proofs."""
from csv import DictReader
from itertools import permutations, product
import numpy as np
from bridge import ROOT
from inputs import handoff, corner, bank
from survey import step
from records import row
from timing import ARM, CABLE


def _trace(label,y,p):
    rel=y['usec']-p['stop_us']
    indices=np.unique(np.clip(np.searchsorted(rel,np.r_[-100.,-10.,-1.,0.,1.,4.,5.,8.,10.,
        12.,15.,20.,27.,34.,35.,40.,50.,75.,99.,100.,125.,149.,150.,160.,200.,
        250.,350.,500.,650.,750.,990.,1000.,1500.,2000.,3000.]),0,len(rel)-1))
    for k in indices:
        slot=next(i for i in range(3) if p['mask']&(1<<i))
        yield row(case=label,relative_us=rel[k],t_after_load_us=y['usec'][k]-p['event_us'],
                  cap_V=y['bank'][k],head_V=y['bus'][k],tap1_V=y['tap0'][k],
                  tap2_V=y['tap1'][k],tap3_V=y['tap2'][k],
                  local_V=y[f'local{slot}'][k],post_A=y[f'battery{slot}'][k],
                  cycle_mean_A=y[f'current{slot}'][k],export1_A=y['export0'][k],
                  export2_A=y['export1'][k],export3_A=y['export2'][k],
                  source_A=y['source'][k],dock_A=y['load_pin'][k],load_A=y['load'][k],
                  inverter_V=y['pin'][k] if y['pin'][k]>0. else '',
                  selector_A=y['feeder'][k],primary_V=y['primary_pin'][k],
                  primary_order_us=y['feed_order'][k])


def replay(model,label,order,packed,detail=False):
    p,d=packed
    y,z=model.run(p,d,spacing=1.)
    t=y['usec']-p['stop_us']
    assert z['max_res']<1.e-5
    j=np.searchsorted(t,0.)
    select=t>=0.
    def stack(name):
        return np.stack([y[name+str(i)][select] for i in range(3) if p['mask']&(1<<i)])
    def dead(v):
        last=np.flatnonzero((t>=0.)&(abs(v)>.010))
        if not last.size:
            return 0.
        if last[-1]+1==len(t):
            return ''
        return t[last[-1]+1]
    drive=y['source'][select]
    bus=y['bus'][select]
    inputs=y['load'][select]
    pin=y['pin'][select]
    high=np.max(stack('local'))
    positive=pin>0.
    first=0.
    if not np.any(positive):
        first=''
    else:
        first=min(pin[positive])
    c=p['head_bulk']*1e-6
    trap=.5*c*(y['bank'][-1]**2-y['bank'][j-1]**2)
    # Backward Euler gives this exact discrete capacitor work correction.
    ic=drive-inputs
    h=1e-6*p['h_us']
    check=h*np.sum(ic*bus-(p['head_esr']+.5*h/c)*ic**2)
    err=abs(check-trap)
    assert p['h_us']==1. and err<2e-6, (label,err)
    src=dead(y['source'])
    withdrawal=dead(y['load_pin'])
    pack=dead(sum(np.abs(y['battery'+str(k)]) for k in range(3)))
    j104=stack('tap')+.030*stack('export')
    low=min(np.min(bus),np.min(stack('tap')),np.min(j104))
    fail=[]
    if low<46.10: fail.append('undervoltage')
    if first!='' and first<45.10: fail.append('pin')
    if max(np.max(stack('tap')),np.max(j104))>49.535: fail.append('overvoltage')
    if high>=52.40: fail.append('local')
    if src=='' or src>35.: fail.append('slow_export')
    if pack=='' or pack>8.: fail.append('slow_front')
    if withdrawal=='' or withdrawal>150.: fail.append('slow_DC')
    if np.min(stack('battery'))<-.01: fail.append('reverse')
    removed=''.join(q for i,q in enumerate(order) if p['lost']&(1<<i))
    result=row(case=label,order=order,removed_slots=p['lost'],removed=removed or 'none',
               battery_only=int(p['retained']),
               onset_us=t[j]+p['stop_us']-p['event_us'],C_mF=.001*p['head_bulk'],
               ESR_mohm=1.e3*p['head_esr'],gate_us=p['gate_stop'],
               set_export_us=p['export_stop'],set_DC_us=p['ac_stop'],
               before_V=y['bus'][j-1],before_bank_V=y['bank'][j-1],
               before_W=y['demand'][j-1],before_A=y['source'][j-1],
               bus_min_V=min(bus),bus_max_V=max(bus),tap_min_V=np.min(stack('tap')),
               tap_max_V=np.max(stack('tap')),max_J104_V=np.max(j104),min_J104_V=np.min(j104),
               local_max_V=high,pin_min_V=first,
               post_min_A=np.min(stack('battery')),post_peak_A=np.max(stack('battery')),
               front_zero_cell_us=pack,source_zero_cell_us=src,dock_zero_cell_us=withdrawal,
               drive_mJ=h*1e3*np.sum(drive*bus),load_mJ=h*1e3*np.sum(inputs*bus),
               bank_delta_mJ=trap*1e3,discrete_KCL_uJ=err*1e6,
               trapped_locals_J=.5*p['local_bulk']*1.e-6*np.sum(stack('down')[:,-1]**2),
               screen=' '.join(fail) or 'averaged_only')
    return result,list(_trace(label,y,p)) if detail else []


def lost_cases(model):
    rows,traces=[],[]
    for perm in permutations('ABC'):
        order=''.join(perm)
        for slot,case in product((1,2,4),('steady','step')):
            # Step at 970 us in a frame, near angle zero. Steady trial
            # starts from the prior loaded state and uses an input crest.
            if case=='steady':
                phase,dt,initial=90.,0.,450.
            else:
                phase,dt,initial=0.,3010.,0.
            onset=60970.+dt
            p,d=step(order,'nom',phase,970.,selected=True,head_bulk=39000.,head_esr=.016,
                     test_mass=39000.,watts0=initial,lost=slot,stop_us=onset,
                     duration_us=onset+550.,h_us=1.)
            label=f'{order}_S0{slot.bit_length()}_{case}'
            result,trace=replay(model,label,order,(p,d),order=='ABC' and case=='step')
            rows.append(result)
            traces+=trace
            p.update(retained=1)
            result,trace=replay(model,label+'_LV',order,(p,d),order=='ABC' and case=='step')
            rows.append(result)
            traces+=trace
    for kind,order in (('slow','AAA'),('fast','CCC')):
        for tag,cmd in [
                ('all',dict(lost=7)),('clock',dict(lost=0)),
                ('near',dict(lost=7,ac_stop=650.)),('legacy',dict(lost=7,ac_stop=1000.)),
                ('no_front',dict(lost=1,front_stop=1000.)),
                ('gates_only',dict(lost=1,export_stop=1.e6)),
                ('weak',dict(lost=7,head_bulk=30000.,test_mass=30000.,head_esr=.020)),
                ('wire',dict(lost=7,ac_bulk=3000.,ac_wire=.039,ac_ind=10.)),
                ('XO',dict(lost=0,gate_stop=31.,front_stop=35.,export_stop=41.)),
                ('blind',dict(lost=0,gate_stop=1000.,front_stop=1000.,export_stop=1000.,ac_stop=1000.))]:
            # Locate each true internal minimum. The conservative head-only
            # comparison in timing.py includes loss at other phases.
            p,d=step(order,kind,0.,970.,selected=True,head_bulk=39000.,head_esr=.016,
                     test_mass=39000.,duration_us=80000.,h_us=1.)
            p.update(cmd)
            y,_=model.run(p,d,spacing=5.)
            t=y['usec'][np.argmin(y['bank'])]
            p.update(stop_us=t,duration_us=t+1400.)
            result,trace=replay(model,f'{order}_{tag}',order,(p,d),
                                tag in ('all','legacy','gates_only','wire'))
            rows.append(result)
            traces+=trace
    return rows,traces


def reject(model,expanded=False):
    """Report mean-loop release without hardware, then overlay two trials.
    1. A true removal interlock is visible immediately.
    2. A voltage latch sees a later rise from a silent AC load change.
    """
    totals=[]
    traces=[]
    rows=[]
    angles=range(0,360,15 if expanded else 60)
    for order,kind in (('ABC','nom'),('AAA','slow'),('CCC','fast')):
        for shift in (10.,970.):
            runs=[]
            for phase in angles:
                p,d=step(order,kind,phase,shift,selected=True,head_bulk=39000.,head_esr=.016,
                         test_mass=39000.,h_us=1.,watts0=450.,watts1=0.,duration_us=90000.)
                y,z=model.run(p,d,spacing=5.)
                assert z['max_res']<1.e-5
                t=y['usec']-p['event_us']
                sel=t>=0.
                start=y['bus'][sel][0]
                crossings=np.flatnonzero(sel&(y['bus']>=48.855))
                stop=t[crossings[0]] if crossings.size else -1.
                high=np.max(y['bus'][sel])
                local=max(np.max(y['local'+str(i)][sel]) for i in range(3))
                taps=max(np.max(y['tap'+str(i)][sel]) for i in range(3))
                runs.append((high,phase,stop,local,taps,start))
            high,phase,stop,local,taps,start=max(runs)
            times=[q[2] for q in runs if q[2]>=0.]
            totals.append(row(order=order,control_corner=kind,onset_us=shift,angles=len(runs),
                              worst_deg=phase,first_head_V=start,worst_head_V=high,
                              worst_local_V=max(q[3] for q in runs),worst_tap_V=max(q[4] for q in runs),
                              crossings=len(times),earliest_us=min(times) if times else '',
                              latest_us=max(times) if times else '',time_worst_us=stop if stop>=0. else '',
                              screen='brake_possible' if high>=48.7715 else 'averaged_only'))
            for sense in ('visible','crossing'):
                if sense=='crossing' and stop<0.:
                    continue
                origin=60000.+shift+(stop if sense=='crossing' else 0.)
                # Immediate load removal at the AC interface, represented by
                # 12 W idle until the branch is isolated. DC cut gives zero.
                p,d=step(order,kind,phase,shift,selected=True,head_bulk=39000.,head_esr=.016,
                         test_mass=39000.,h_us=1.,watts0=450.,watts1=0.,
                         duration_us=origin+500.,stop_us=origin)
                label=f'rejection_{order}_{int(shift)}_{sense}'
                item,trace=replay(model,label,order,(p,d),order=='CCC' and shift>900.)
                rows.append(item)
                traces+=trace
    return totals,rows,traces


def starters(model,appointment=False):
    rows=[]
    traces=[]
    for slot in (1,2,4):
        breaker=120200. if appointment else 40000.
        p,d=corner(bank(handoff(mask=slot,event_us=breaker,duration_us=breaker+25000.,
                    receiver_tau=140. if appointment else 100.,detect=53. if appointment else 52.,
                    ctrl_supply=5.06 if appointment else 5.,
                    pilot_raise_us=6000. if appointment else 4000.)),'slow' if appointment else 'nom')
        if appointment:
            p['meter_error']=.020
        y,_=model.run(p,d)
        order,proved,confirm=[y[name][-1] for name in ('feed_order','gate_ok','confirm')]
        assert confirmed(order,proved,confirm)
        when=[('regulated',-5000.),('dwell',-1100.),('prior',-10.),('gap',25.),
              ('RUN_rise',53.),('series',700.),('bypass',order+360.),
              ('proof',proved-10.),('confirm',confirm-10.),('held',confirm+800.)]
        for fail,mask in [('starter',1)] + ([('pilot',slot)] if slot!=1 else []):
            for name,dt in when:
                target=breaker+dt
                q=dict(p,stop_us=target,lost=mask,duration_us=target+4000.)
                data,diag=model.run(q,d,spacing=1.)
                t=data['usec']-target
                sel=t>=0.
                jj=np.searchsorted(t,0.)
                def zero(signal):
                    last=np.flatnonzero(sel & (signal>.010))
                    return t[last[-1]]+1. if last.size else 0.
                def uv():
                    first=np.flatnonzero(sel&(data['primary_pin']<9.))
                    return t[first[0]] if first.size else ''
                supply='raw' if dt<0. else ('open' if dt<50. else 'RUN')
                handed=(dt>confirm)
                rows.append(row(case=name,loss=fail,pilot_slot=slot.bit_length(),mask=mask,
                                lost_after_break_us=dt,pre_state=supply,
                                arm_proved=int(handed),primary_before_V=data['primary_pin'][jj-1],
                                primary_150us_V=data['primary_pin'][jj+150],
                                threshold_9V_us=uv(),bus_min_V=min(data['bus'][sel]),
                                bus_max_V=max(data['bus'][sel]),tap_min_V=min(data['tap2'][sel]),
                                max_feed_A=max(data['feeder'][sel]),max_export_A=max(data['source'][sel]),
                                feeder_zero_us=zero(data['feeder']),source_zero_us=zero(data['source']),
                                resistor_J=data['res_j'][-1],bypass_J=data['fet_j'][-1],
                                interpretation='unexpected_loss_lock' if dt<0. or fail=='pilot'
                                else 'raw_open_expected_battery_removal_locks'))
                if slot in (1,2) and name in ('prior','bypass') and fail=='starter':
                    lead='appt_' if appointment else ''
                    traces+=list(_trace(f'{lead}S0{slot.bit_length()}_{name}_raw',data,q))
                assert diag['max_res']<1e-5 and zero(data['source'])<=35. and zero(data['feeder'])<=35.
    return rows,traces


def confirmed(order,proved,confirm):
    return 50.<order<proved<confirm<16343.


def clocks():
    def mark(fault,value,basis):
        valid=value!=''
        t=value*.001 if valid else 0.
        return row(fault=fault,source=basis,logic_us=t if valid else '',
                   to_gate_8_us=8.-t if valid else '',to_front_G8_us=8.-t if valid else '',
                   to_dock_start_20_us=20.-t if valid else '',to_front_12_us=12.-t if valid else '',
                   to_export_35_us=35.-t if valid else '',to_DC_150_us=150.-t if valid else '',
                   trial='logic_only' if valid and t<8. else 'extra_path_required')
    with (ROOT/'firmware/sync/Incidents.csv').open() as f:
        for item in DictReader(f):
            q=int(item['logic_only_to_PWM_DRV_low_ns'])
            yield mark(item['incident'],q,'logic_sim')
    for fault in ('coherent_forgery','arc_on_reference','muted_both_legs',
                  'coincident_missing_power','valid_return_wrong_gate_phase'):
        yield mark(fault,'','unbounded')


def reports(model):
    lost,trace=lost_cases(model)
    rejects,overlay,extra=reject(model)
    raw,st=starters(model)
    selected,selected_log=starters(model,True)
    return {'Appointed.csv':selected,'Removal.csv':lost+overlay,'Rejection.csv':rejects,'Starter.csv':raw,
            'Clock.csv':list(clocks()),'Traces.csv':trace+extra+st+selected_log}
