"""Bound local charge until a proven sink or input interruption, independently of head."""
from run import LIMITS, read, save
from pathlib import Path
from math import sqrt
from itertools import product

D = Path(__file__).parent
MIN_C = 557.6e-6
MAX_L = 81.6e-6
MAX_V = 52.5


def pickup(sign):
    ratio = 1+19.07*(1+sign*.0005)
    return ratio*(2.5*(1+sign*.001)+sign*.007)


LATE = pickup(1) + .005*(1+19.07*1.0005) + .100
BRAKE_MAX = 3*1.05/2+.03
I_MIN = 48/BRAKE_MAX


def legacy(v, i, us, post, c, L=MAX_L):
    gate = sqrt(v*v+2*post*i*us*1e-6/c)
    return post+sqrt((gate-post)**2+L*i*i/c)


def study():
    old = read(LIMITS/'reservoir/Rejection.csv')
    for r in old:
        z = [float(r[k]) for k in ['trip_V','crest_A','delay_us','post_V','C502_uF']]
        assert abs(legacy(*z[:-1], z[-1]*1e-6)-float(r['energy_peak_V'])) < 1e-6
    for i, expected in ((27,53.83),(12.6,51.72)):
        assert abs(legacy(51,i,10,31.5,MIN_C)-expected) < .005
    # No credit for active dump after both channels fail. Cx trapped after cutoff.
    rows = []
    for c_uF, L_uH, i, spike, mode in product([557.6,656,820], [54.4,81.6],
                                             [12.6,18.12,27], [.5,.65,1.5],
                                             ['one_dump','cut_only','drive_only','no_stop']):
        c, L = c_uF*1e-6, L_uH*1e-6
        post = 31.5 if mode == 'drive_only' else 0
        cx = 1e-6 if mode == 'cut_only' else 0
        delay = 2 if mode in ('one_dump','cut_only') else 5
        delay_v = i*delay*1e-6/c
        start = LATE + delay_v
        charge = (L*i*i+cx*32**2)/c
        if mode == 'one_dump':
            assert I_MIN > i
            charge = 0
        possible = (MAX_V-spike-post)**2-charge
        latest = (sqrt(max(possible, 0))+post-LATE)*c*1e6/i
        peak = post+sqrt((start-post)**2+charge)+spike
        if mode == 'no_stop':
            latest, peak = '', ''
        rows.append(dict(mode=mode,C_uF=c_uF,L_uH=L_uH,crest_A=i,edge_V=spike,
                         earliest_V=pickup(-1),latest_overdriven_V=LATE,delay_us=delay,
                         last_delay_us=latest,peak_V=peak,room_V=MAX_V-peak if peak else '',
                         result='UNBOUNDED' if not peak else 'NEGATIVE' if peak > MAX_V else 'CONDITIONAL'))
    assert min(r['room_V'] for r in rows if r['mode']=='one_dump' and r['edge_V']==.65) > 0
    assert min(r["room_V"] for r in rows if r["mode"]=="cut_only" and r["edge_V"]==.65)>0
    assert any(r["result"]=='NEGATIVE' and r['mode']=='cut_only' for r in rows)
    save(D/'Isolation.csv',rows)

    pulses = []
    for i, us, c_uF in product((12.6,27),(5,100,1000),(557.6,1147.6)):
        residual = .5*MAX_L*i*i + .5e-6*32**2
        replenished = us*1e-6*31.5*i
        high = .5*c_uF*1e-6*MAX_V**2 + residual + replenished
        rmin = 3*.95/2
        pulses.append(dict(crest_A=i,isolate_us=us,C_uF=c_uF,
                         stored_plus_supply_J=high,source_J=replenished,
                         L_plus_Cx_J=residual,I_dump_max_A=MAX_V/rmin,
                         I_sink_min_at_48V_A=I_MIN,element_peak_W=MAX_V**2/(3*.95),
                         hottest_element_J=high*(1.05/(1.05+.95)),
                         repeated_1Hz_bank_W=high))
    save(D/'Pulse.csv',pulses)
    traces = []
    for t in [0,.5,1,1.5,2,2.5,3,4,5,10,15,20,25,30]:
        v0 = LATE+27*min(t,2)*1e-6/MIN_C
        # Lower bound sink at 48 V, slowest removal uses largest C.
        v = max(48., v0-max(0,t-2)*1e-6*(I_MIN-27)/.0011476)
        traces.append(dict(time_us=t, ideal_V=v, incl_edge_V=v+.65,
                           no_dump_continued_crest_V=LATE+27*t*1e-6/MIN_C+.65))
    save(D/'Transient.csv',traces)
    divider()



def divider():
    # Analyze compensation of a high-value divider for precharge leakage.
    from math import exp
    rows=[]
    for mult,cp,leak in product((1,40),(0,.1,.25,1,5),(.1,2,20)):
        ra=190700*mult
        rb=10000*mult
        ca=100e-12+cp*1e-12
        cb=1907e-12
        tau=(ca+cb)/(1/ra+1/rb)
        dc=rb/(ra+rb)
        hf=ca/(ca+cb)
        # Adverse fast 5 V step at the top of a settled divider.
        step=5*abs(hf/dc-1)*exp(-2e-6/tau)
        input_error=ra*leak*1e-9
        rows.append(dict(scale=mult,extra_top_pF=cp,total_leak_nA=leak,
                    per_station_two_dividers_uA=2*32e6/(ra+rb),
                    tau_us=tau*1e6,step_V=step,bias_equiv_V=input_error,
                    room_of_100mV_V=.100-step-input_error))
    save(D/'Divider.csv',rows)
