"""Defined corner families. Every row describes a finite comparison."""
from itertools import permutations, product
from math import pi
from inputs import trial, corner, bank, handoff
from studies import run_case, handoff_case
from records import row


def step(order, kind, phase, delay, **kw):
    opts = dict(mode=3,rise_us=0.,event_us=60000.+delay,duration_us=170000.+delay,
                ac_phase=phase*pi/180.)
    opts.update(kw)
    selected=opts.pop('selected',False)
    p=trial(order,**opts)
    if selected:
        bank(p,'G',opts.get('head_bulk',39000.),opts.get('head_esr',.016))
    return corner(p,kind)


def grid(expanded):
    for order,kind in (('ABC','nom'),('AAA','slow'),('CCC','fast')):
        for angle,offset in product(range(0,360,15 if expanded else 60),
                                    (0.,220.,480.,740.,860.,920.,970.) if expanded else (0.,890.)):
            yield f'{order}_{kind}',order,kind,angle,offset,{}
            yield f'G_{order}_{kind}',order,kind,angle,offset,dict(selected=True)
    for order in permutations('ABC'):
        for angle in (45,135,225,315) if expanded else (330,):
            yield 'order',''.join(order),'nom',angle,920.,{}
    for kind,c in product(('slow','fast'),(0.,300.,1000.,3000.,10000.)):
        for angle in range(0,360,45) if expanded else (30,330):
            yield f'wire_{kind}','ABC',kind,angle,900.,dict(ac_wire=.039,ac_bulk=c)
    for aspect,change in [('G_40',dict(selected=True,head_bulk=40000.,head_esr=.015)),
                           ('G_58',dict(selected=True,head_bulk=58752.)),
                           ('G_missed',dict(selected=True,skip=1)),
                           ('G_1008us',dict(selected=True,extra_us=408.)),
                           ('hot',dict(hz=120.2,ac_ind=10.,ac_bulk=3000.,link_l=.52)),
                           ('stale',dict(transit_us=960.)),
                           ('small',dict(head_bulk=30000.,test_mass=30000.,head_esr=.020)),
                           ('split',dict(watts0=225.)),
                           ('small_step',dict(watts1=50.)),
                           ('half',dict(watts1=225.)),
                           ('actual_fitted',{})]:
        for angle in range(0,360,30) if expanded else (0,330):
            yield aspect,'AAA','fitted' if aspect=='actual_fitted' else 'slow',angle,10. if aspect in ('G_missed','G_1008us') else 0.,change


def scenario(item):
    label,order,kind,angle,offset,kw = item
    return step(order,kind,angle,offset,**kw)


def campaign(model,expanded=False):
    results = {}
    witnesses = {}
    for item in grid(expanded):
        label,order,kind,phase,offset,kw = item
        p,d = scenario(item)
        y,_ = run_case(model,label,(p,d))
        results.setdefault(label,[]).append((item,y))
        if not expanded:
            continue
        if label not in witnesses or y['head_min_V']<witnesses[label][1]['head_min_V']:
            witnesses[label] = (item,y)
    summary = []
    for label,items in results.items():
        def low(key):
            return min(x[key] for _,x in items)
        def high(key):
            return max(x[key] for _,x in items)
        least = min(items,key=lambda q:q[1]['head_min_V'])
        maximum = max(items,key=lambda q:q[1]['head_max_V'])
        bad = [q['screen'] for _,q in items if q['screen']!='averaged_only']
        summary.append(row(case=label,runs=len(items),order_low=least[0][1],
                           angle_low=least[0][3],onset_low_us=least[0][4],
                           wire_low_uF=least[1]['wire_uF'],angle_high=maximum[0][3],
                           onset_high_us=maximum[0][4],minimum_V=low('head_min_V'),
                           low_tee_V=low('tee_low_V'),low_J104_V=low('min_tap_V'),
                           max_tee_V=high('tee_top_V'),steady_rise_V=high('steady_rise_V'),
                           steady_J104_rise_V=high('steady_J104_rise_V'),
                           internal_min_V=low('bank_min_V'),pin_minimum_V=low('pin_min_V'),
                           maximum_V=high('head_max_V'),max_HV_V=high('max_local_V'),
                           highest_tap_V=high('max_tap_V'),max_post_A=high('battery_peak_A'),
                           phase_A=high('peak_phase_A'),branch_A=high('branch_peak_A'),
                           RMS_post_A=high('last_post_ac_A'),rise_post_A=high('last_post_rise_A'),
                           RMS_branch_A=high('last_branch_ac_A'),rise_branch_A=high('last_branch_rise_A'),
                           head_deviation_V=high('last_head_peak_V'),
                           worst_pp_V=high('last_2cycles_pp_V'),latest_ms=high('settled_ms'),
                           smallest_post_V=low('post_min_V'),failures=len(bad),
                           reasons=' '.join(sorted(set(' '.join(bad).split()))) or 'averaged_only'))
    return summary,witnesses


def preview(model):
    # Fixed 1 kHz transmission bins. Sweep the selector edge inside the
    # frame, including the discontinuity where its forecast arrives a
    # frame earlier. No credit for any late or additional AC command.
    for kind,mask in product(('slow','fast'),(1,2,4)):
        hot=kind=='fast'
        for phase in (0.,25.,50.,51.,80.,200.,400.,600.,800.,975.,999.):
            lead=2100.
            tag=f'{kind}_S0{mask.bit_length()}_{int(phase)}'
            p=bank(handoff(mask=mask,pri_bulk=470. if hot else 1000.,run_limit=11. if hot else 9.,
                    ctrl_supply=4.94 if hot else 5.06,precharge=3.135 if hot else 3.465,
                    receiver_tau=140.,receiver_error=-.075 if hot else .075,detect=53.,
                    event_us=120000.+phase,duration_us=145000.+phase,ff_lead=lead))
            item,_=handoff_case(model,tag,corner(p,kind))
            item['edge_inside_frame_us']=phase
            item['issued_lead_us']=phase+1000.*((lead-50.-phase)//1000.)
            item['effective_lead_us']=item['issued_lead_us']-600.
            yield item


def sustained(model):
    """First crossing can be followed by a second deficit during bypass.
    Test a deterministic transfer appointment against both measurements.
    No credit for future consumption until all hardware guards have passed.
    """
    import numpy as np
    rows=[]
    traces=[]
    for group in ('early','appointment','late','missed'):
        if group=='appointment':
            cases=product((1,2,4),('slow','fast'),(200.,350.,500.),
                          (39000.,58752.),(500.,650.))
        else:
            cases=product((1,2,4),('slow','fast'),(50.,51.,800.),(39000.,),(600.,))
        for mask,kind,phase,cap,lag in cases:
            hot=kind=='fast'
            old=group=='early'
            raise_us=4000. if old else 6000.
            event=120000.+phase
            p=bank(handoff(mask=mask,pri_bulk=470. if hot else 1000.,run_limit=11. if hot else 9.,
                      ctrl_supply=4.94 if hot else 5.06,precharge=3.135 if hot else 3.465,
                      receiver_tau=140.,receiver_error=-.075 if hot else .075,detect=53.,
                      event_us=event,duration_us=event+22000.,
                      ff_lead=0. if group=='late' else 2100.,
                      transit_us=lag,pilot_raise_us=raise_us),c=cap)
            p,d=corner(p,kind)
            if not old:
                p['meter_error']*=.50
            if group=='missed':
                # Skip the first ordinary frame during transfer. Loss of
                # the scheduled preview itself is the separate late case.
                p['skip']=1.
            y,z=model.run(p,d,spacing=1.)
            assert z['max_res']<1.e-5
            slot=mask.bit_length()
            t=y['usec']-event
            before=(t>=-100000.)&(t<0.)
            late=(t>=2000.)&(t<20000.)
            arm=y['readback'][before]
            bus=y['bus'][before]
            allowed=min(min(arm)-48.20,48.40-max(arm))-.020
            adc=max(abs(arm-bus))
            pin=y[f'local{slot-1}']*y[f'bulk{slot-1}']
            delivered=y['source']*y['bus']
            load=p['dc_load']+48.5*p['line_bias']+.25
            def last(signal):
                return max(t[(t>=0.)&(t<20000.)&(signal<load)],default=-1.)+1.
            a,b=last(pin),last(delivered)
            faults=[]
            if max(a,b)>2000.:
                faults.append('support')
            if adc>.040 or allowed<.040:
                faults.append('armed_dwell')
            if y['verdict'][-1]!=0 or y['confirm'][-1]<0.:
                faults.append('selector')
            if group in ('missed','late'):
                faults.append('appointment')
            choice=f'{group}_{kind}_{slot}_{int(phase)}_{int(cap)}_{int(lag)}'
            rows.append(row(case=choice,group=group,corner=kind,pilot=slot,
                 C_mF=.001*cap,edge_in_frame_us=phase,transit_us=lag,boost_us=raise_us,
                 residual_offset_V=p['meter_error'],arm_low_V=min(arm),arm_high_V=max(arm),
                 dwell_low_V=min(bus),dwell_high_V=max(bus),max_sample_delta_V=adc,
                 extra_after_20mV_HF_V=allowed,support_W=load,sustained_D503_us=a,
                 sustained_BUS_us=b,min_D503_2_20ms_W=min(pin[late]),min_BUS_2_20ms_W=min(delivered[late]),
                 min_bus_V=min(y['bus'][t>=0]),post_A=max(y[f'battery{slot-1}']),
                 series_J=y['res_j'][-1],active_J=y['fet_j'][-1],
                 proof_us=y['gate_ok'][-1],confirm_us=y['confirm'][-1],
                 selector_code=y['verdict'][-1],screen=' '.join(faults) or 'averaged_only'))
            if choice in ('early_fast_1_50_39000_600','appointment_slow_1_200_39000_650',
                          'appointment_fast_1_500_39000_500','late_slow_1_800_39000_600'):
                for j in np.searchsorted(t,np.r_[np.arange(-1700.,5600.,50.),
                                  np.arange(5600.,20001.,500.)]):
                    traces.append(row(case=choice,t_us=t[j],head_V=y['bus'][j],
                              readback_V=y['readback'][j],request_W=y['request'][j],
                              D503_W=pin[j],BUS_W=delivered[j],feeder_A=y['feeder'][j],
                              bypass_A=y['feeder'][j]-y['series'][j],primary_V=y['primary_pin'][j]))
    return rows,traces
