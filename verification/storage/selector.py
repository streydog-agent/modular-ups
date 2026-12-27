"""Cold, transfer and run-rail storage sensitivities. No hardware controls."""
from itertools import product
from math import exp, log, sqrt
from pathlib import Path
import sys

import bank as b
from inventory import rows

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'start'))
import model as m
sys.path.pop(0)

COMMON = .035
COLD = .120
MAIN = .030
RAMP_A = 12/(10.4*.60)
BASE = m.load('transfer') + 3*.055*5/.8
# Also run a separate stress including revised bleeds and two FS leakage budgets.
ADDER = 52.5**2/(7500*.97) + 52.5*.000704 + 13**2/(3300*.97) + 13*.0006
STRESS = BASE+.50
assert abs(BASE-61.15005) < 1e-6 and ADDER < .5
assert m.MAIN == MAIN and m.RUN_R == .060 and m.BUS_ESR == b.R
assert m.SUPPORT_W == 85 and m.TAU_US == 2214 and m.AUX_BAT == .075


def source():
    s3 = rows(Path(__file__).resolve().parent.parent/'tap/Limits.csv')
    earliest = {k:min(float(r['earliest_A']) for r in s3 if r['key']==k) for k in 'LH'}
    for v, p, same in product((11.,11.5,12.,24.,29.2,31.5),(BASE,STRESS),(False,True)):
        concurrent = RAMP_A if same else 0.
        vin = m.cpl(v-COMMON*(concurrent+m.AUX_BAT),COLD,p/.8)
        load = p/(vin*.8)
        post_i = load + m.AUX_BAT + concurrent
        lv = v-COMMON*post_i-MAIN*concurrent
        hot = .0485/(.0056*1.01) - load - .6
        recognized = 24<=v<=29.2
        yield dict(Vpost=v, pilot='same' if same else 'other', SYS12_W=p, cold_A=load,
                   post_A=post_i, VIN_PRI_V=vin, LV_V=lv if same else None,
                   hot_room_A=hot, low_class_room_A=8.55-post_i-.6-.1*same,
                   high_class_room_A=12.6-post_i-.6-.1*same,
                   S3_low_fault_room_A=earliest['L']-post_i-.6-.1*same,
                   S3_high_fault_room_A=earliest['H']-post_i-.6-.1*same,
                   result='B24_trial' if recognized and hot>0 and lv>=10.4 else 'sensitivity')


def precharge():
    for c, ohm, ma, post in product((.000884,.001,.00116,.0014), (10.,12.),
                                    (12,19,25,35), (11.,24.,29.2,31.5)):
        # All controller, Cincon, bleeder and storage draw is included in idle.
        r = ohm*1.05+COLD+.035
        idle = ma/1000
        tau = r*c
        residual = r*idle+(post-r*idle)*exp(-.1/tau)
        # Use 10 mV instrument error both ways as in the K402 bound.
        nominal = .30-.010
        goal = nominal-.010
        seconds = (tau*log((post-r*idle)/(goal-r*idle)) if r*idle<goal else None)
        # Peak and fault heat use zero cable resistance. Integral over the full
        # pulse includes charged-capacitor and standing-current cross terms.
        ro = ohm*.95
        pk = post/ro+idle
        i2t = post**2*c/(2*ro) + 2*post*c*idle + idle**2*.100
        yield dict(R91106_ohm=ohm, Cin_uF=c*1e6, load_mA=ma, post_V=post, RC_ms=tau*1e3,
                   at_100ms_mV=residual*1000, guaranteed_ms=seconds*1e3 if seconds else None,
                   peak_A=pk, peak_W=pk*pk*ro, I2t_A2s=i2t, resistor_J=i2t*ohm*1.05,
                   stalled_W=post**2/ro, stalled_100ms_J=.1*post**2/ro,
                   result='inside_model' if residual<=goal and post-residual>=9 else 'refuse')


def hold():
    for c, r, us, power in product((.00144,.00192,.0024,.0036),(.020,.035,.050),
                                  (25,50,100),(BASE,STRESS)):
        floor = m.TRUNK_LO+.2
        current = power/floor
        duty = power+r*current**2
        available = c/2*(m.SOURCE_LO**2-(floor+r*current)**2)
        v = sqrt(max(0,m.SOURCE_LO**2-2*duty*us*1e-6/c)) - r*current-.2
        yield dict(Cout_uF=c*1e6, ESR_mohm=r*1e3, gap_us=us, load_W=power,
                   tap_V=v, min_V=m.TRUNK_LO, spare_mV=(v-m.TRUNK_LO)*1000,
                   blackout_us=available*1e6/duty,
                   result='blackout_only' if v>=m.TRUNK_LO else 'refuse')


def one(case, v, cap, us, lag, tau, start, bank, r, amps, series, threshold, duty, dt=2.):
    # Reuse the reviewed midpoint solver, restoring both globals after each case.
    before = m.ESR, m.SHARED
    m.ESR, m.SHARED = r,COMMON
    try:
        q = m.Transfer(post=v-COMMON*RAMP_A, bus=start, capacity=cap, current=amps,
                       delay_us=us, boost_lag_us=lag, boost_tau_us=tau, bank=bank,
                       series=series, threshold=threshold, loop=COLD, watts=duty)
        result = m.transfer(q, step_us=dt)
    finally:
        m.ESR,m.SHARED = before
    return dict(case=case, first_V=v, primary_ESR_mohm=r*1e3, **result)


def cases():
    # Test actual B24 at both limits, existing 181 and a 221 alternative.
    # Include catalog-only ageing corners, additional 80 uF and the screened range.
    for v, c, (lag,tau), (a,rs,th) in product(
            (11.,24.,29.2), (.000432,.00047,.000528,.001,.00116,.0014),
            ((2000,2214),(850,1000)), ((9.,3.465,10.),(11.,3.135,12.))):
        yield ('current_break',v,c,50,lag,tau,48.2,b.MIN,.035,a,rs,th,STRESS)
    for v, c, (lag,tau), start in product(
            (11.,11.5,12.),(.00047,.001),((2000,2214),(850,1000)),(48.2,48.35)):
        yield ('low_voltage',v,c,25 if v==11. else 50,lag,tau,start,b.MIN,.035,
               9.,3.465,10.,STRESS)
    for v,c in product((11.,24.),(.000576,.000884)):
        yield ('inherited',v,c,50,2000,2214,48.2,b.NEW,.020,9.,3.465,10.,BASE)
        yield ('late',v,c,50,10000,2214,48.2,b.MIN,.035,9.,3.465,10.,STRESS)
    for v,c,rs,th in product((11.,24.),(.001,.0014),(3.135,3.465),(10.,12.)):
        yield ('pulse',v,c,25 if v==11 else 50,2000,2214,48.4,b.MAX,.020,
               11.,rs,th,STRESS)


def transfer():
    rows = [one(*q) for q in cases()]
    assert any(r['result']=='input window' for r in rows)
    assert any(r['result']=='bus window' for r in rows)
    assert all(r['result']=='inside' for r in rows if r['case']=='current_break'
               and r['first_V']>=24 and r['Cin_uF']>=470)
    return rows


def extended():
    # Separate, slower Cartesian regression over independently varied endpoints.
    for v,c,initial,r,a,rs,th in product((11.,24.,29.2),(.00047,.001),
                    (48.2,48.4),(.020,.035),(9.,11.),(3.135,3.465),(10.,12.)):
        q = ('grid',v,c,25 if v==11 else 50,2000,2214,initial,b.MIN,r,a,rs,th,STRESS)
        yield one(*q)


def convergence():
    for q in cases():
        if q[1]==24 and q[2] in (.00047,.0014) and q[4]==2000 and q[0]=='current_break':
            coarse,fine = one(*q),one(*q,dt=.5)
            assert coarse['result']==fine['result']=='inside'
            for field, limit in [('min_input_V',.002),('min_bus_V',.002),
                                 ('within_300mV_ms',.010), ('series_J',.005)]:
                change = abs(coarse[field]-fine[field])
                assert change<=limit, (field,change)
                yield dict(first_V=q[1], input_uF=q[2]*1e6, limit_A=q[9], field=field,
                           at_2us=coarse[field], at_500ns=fine[field],
                           difference=change, screen=limit, result='integration_only')


def tables():
    return {'Cold':source(), 'Primary':precharge(), 'Hold':hold(),
            'Transfer':transfer(), 'Convergence':convergence()}
