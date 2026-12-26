"""Run-on energy and removal envelopes. No control outputs."""
from pathlib import Path
from math import sin, sqrt, pi
from itertools import product
import numpy as np
from run import save, read, LIMITS

D = Path(__file__).parent
OMEGA = 2*pi*120


def reference(remaining, cap, esr):
    d = 665.5*(1-remaining/3)
    def bottom(t):
        e = d*t+2*562.5*abs(sin(OMEGA*t/2))/OMEGA
        return sqrt(max(0,47.52**2-2*e/cap))-(d+562.5)*esr/46
    end = .00001
    while bottom(end)>46:
        end += .00001
    start = end-.00001
    for _ in range(36):
        mid = (start+end)/2
        if bottom(mid)>46:
            start = mid
        else:
            end = mid
    return end*1000


def removal(watts, ac, lost, cap, esr, start, stop_us, drive_us=100):
    # Actual removal drops one feed at t=0. No additional pickup permitted.
    # For timing credit also remove every feed immediately (all_off_lag_V).
    left = sum(watts)-watts[lost]
    t = np.arange(0,stop_us+1,5)*1e-6
    phase = np.arange(48)[:,None]*2*pi/48
    short = sum(watts)*t+ac/OMEGA*(np.sin(OMEGA*t+phase)-np.sin(phase))
    state = short-left*np.minimum(t,drive_us*1e-6)
    esr_drop = (ac+sum(watts))*esr/46
    v = np.sqrt(np.maximum(0,start**2-2*state/cap))-esr_drop
    all_off = np.sqrt(np.maximum(0,start**2-2*short/cap))-esr_drop
    j,k = np.unravel_index(np.argmin(v),v.shape)
    return dict(min_V=v[j,k],phase_deg=360*j/48,t_us=t[k]*1e6,
                deficit_J=state[j,k],all_off_lag_V=all_off.min(),
                demand_ok=stop_us<=1000 and all_off.min()>=46)


def rejection(n, cap, esr, start, watts, drive_us, brake_delay, brake=True, step=2):
    # Upper feed envelope with local cap equalization and winding residual.
    # Use a 100 us rectangular run-on surrogate for the full stored increment.
    retained = .5*n*(.0011476*max(0,52.5**2-start**2)+81.6e-6*27**2+1e-6*32**2)
    E = .5*cap*start**2
    dump = 0
    trigger = None
    was_on = False
    high = start
    points = []
    for t in range(0,max(1600,drive_us+1200),step):
        v = sqrt(2*E/cap)
        if v >= 48.9 and trigger is None:
            trigger = t
        if brake and trigger is not None and t-trigger>=brake_delay:
            was_on = True
        if was_on and v<48.4:
            was_on = False
            trigger = None
        source = (watts if t<drive_us else 0)+(retained/.0001 if t<100 else 0)
        absorption = v**2/.75 if was_on else 0
        # Ignore beneficial ESR drop while braking.
        top = v + esr*source/46
        high = max(high,top)
        dump += absorption*step*1e-6
        E += (source-absorption)*step*1e-6
        if t%20==0:
            points.append(dict(t_us=t,capacitor_V=v,upper_V=top,drive_plus_store_W=source,
                               brake_W=absorption,brake_J=dump))
    passive = sqrt(start**2+2*(retained+watts*drive_us*1e-6)/cap)
    assert abs(.5*cap*passive**2-E-dump)<1e-8
    return dict(stores_J=retained,drive_J=watts*drive_us*1e-6,passive_V=passive,
                max_V=high,tap_with_rise_V=high+.2,dump_J=dump,
                timing_ok=drive_us<=100,screen=drive_us<=100 and high+.2<=50 and dump<=100), points


def study():
    refs = read(LIMITS/'reservoir/Removal.csv')
    for r in refs:
        value = reference(int(r['survivors']),float(r['head_mF'])*.001,
                          float(r['head_ESR_mohm'])*.001)
        assert abs(value-float(r['first_46V_screen_ms']))<1e-6
    assert abs(reference(2,.032,.00553)-3.28)<.005
    assert abs(reference(0,.032,.00553)-1.73)<.005
    losses = []
    for cap,esr,start,stop,order,lost in product((.032,.05),(.002,.00553),
                                               (47.52,47.9,48.48),(800,1000,2000,3000),
                                               ('near','far'),range(3)):
        demand = [240.,221.5,204.]
        if order=='far':
            demand.reverse()
        losses.append(dict(head_mF=cap*1e3,mohm=esr*1e3,initial_V=start,load_stop_us=stop,
                           strong=order,lost=lost+1,**removal(demand,562.5,lost,cap,esr,start,stop)))
    assert all(x['demand_ok'] for x in losses if x['load_stop_us']<=1000)
    assert any(x['min_V']<46 for x in losses)
    save(D/'Demand.csv',losses)
    load, traces = [],[]
    for n,esr,start,delay,brake in product((1,3,14,16),(.002,.00553),
                                           (47.9,48.48,48.9),(80,100,300,4000),(False,True)):
        cap = .032 if n<=3 else .120
        injection = min(2944,n*240)
        out, wave = rejection(n,cap,esr,start,injection,delay,20,brake)
        key = dict(sources=n,initial_V=start,mohm=esr*1e3,stop_us=delay,brake=brake)
        load.append(key|out)
        if n in (3,16) and delay==100 and start==48.48 and esr==.00553:
            traces.extend(key|x for x in wave)
            refined, _ = rejection(n,cap,esr,start,injection,delay,20,brake,1)
            assert abs(out['max_V']-refined['max_V'])<.01
    save(D/'Reject.csv',load)
    save(D/'Bus.csv',traces)
    head_paths()



def head_paths():
    # Independent timing-free support envelope. All residual energy into head
    # and adverse ESR on maximum admissible branch pulse concurrently.
    checks=[]
    for n, cap, initial, esr, current, rate in product((1,3,14,16),(.032,.120),
            (47.9,48.48,48.9),(.002,.00553),(8,12,27),(100,300)):
        if (cap == .032)!=(n<=3):
            continue
        store=.5*n*(.0011476*(52.5**2-initial**2)+81.6e-6*27**2+1e-6*32**2)
        inj=min(2944,n*240)*rate*1e-6
        end=sqrt(initial**2+2*(store+inj)/cap)
        budget=50-.2-end
        top=end+.2+esr*n*current
        checks.append(dict(n=n,initial_V=initial,current_each_A=current,stop_us=rate,
                     esr_mohm=1000*esr,stored_J=store,injection_J=inj,ideal_peak_V=end,
                     ESR_max_mohm=1000*budget/n/current,tap_peak_V=top,
                     conditional=top<=50 and rate<=100))
    save(D/'HeadPaths.csv',checks)
