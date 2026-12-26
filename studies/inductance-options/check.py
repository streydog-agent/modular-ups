"""Independent offline option screen, no live equipment or design changes."""
import argparse
import csv
import io
from decimal import Decimal
from functools import lru_cache
from itertools import product
from math import ceil, exp, hypot, sqrt
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
# All inductances in µH, f in kHz unless annotated. No selected hot grade.
F_LOW = 100000 * (1 - 53e-6) / 1005
SPAN = 53.25
R_SH = .005065
IPK_EARLY = .0385 * 24.375e-6 * 68100 * .999 / R_SH
IPK_LATE = .06225 * 25.625e-6 * 68100 * 1.001 / .004935


def crossing(vals, curves):
    # First downward crossing; linearly interpolate neighboring samples.
    crosses = (vals[:, :-1] >= 0) & (vals[:, 1:] < 0)
    ix = np.nonzero(crosses.any(axis=1))[0]
    j = np.argmax(crosses[ix], axis=1)
    y = vals[ix, j]
    r = y / (y - vals[ix, j + 1])
    return [v[ix, j] + r * (v[ix, j + 1] - v[ix, j]) for v in curves], len(ix)


@lru_cache(maxsize=None)
def loop(l, fs_khz, rcomp=536., rramp_k=95.3, ccomp=4.7):
    """Fixed-HV CCM model following consolidation/boost/evaluate.py."""
    fs = fs_khz * 1000
    hz = np.geomspace(1, fs / 2, 2048)
    s = 2j * np.pi * hz
    source = np.maximum.reduce([
        abs(1 / (1 / (r+s*ll) + 1 / (esr+1/(s*c))))
        for r, ll, c, esr in product((.01,.05,.1), (.5e-6,2e-6,5e-6),
                                      (376e-6,470e-6), (.005,.020))
    ])
    corners = list(product((.015,.025,.060), (.8,1.,1.2), (.50,1.,1.2), (0.,.5,1.),
                           (0.,1.), (-1,0,1)))
    r, gain, capscale, delay, extra, shunt = np.array(corners).T[:, :, None]
    z = r + s * l * 1e-6
    zc = 1 / (1/(rcomp+1/(s*ccomp*1e-6*capscale)) + s*3.3e-9 + 1/5e6)
    sense = (1 + s * (1+shunt)*1e-9/.005) / (1+s*(2.098+s*100e-9)*100e-9*(1-.2*shunt))
    kff = 1/(fs * rramp_k * 1e-6)
    tf = .00025 * gain * zc * sense * np.exp(-s*(50e-9 + delay/fs)) / (kff*z)
    tf /= ((1+s/(2*np.pi*10e6)) * (1+s/(2*np.pi*4e6)) * (1+s*extra/(2*np.pi*20e3)))
    db = 20*np.log10(abs(tf))
    phase = np.rad2deg(np.unwrap(np.angle(tf), axis=1))
    assert np.all(np.sum(np.diff((db >= 0).astype(int), axis=1) != 0, axis=1) == 1)
    (fc, pm), n = crossing(db, [np.broadcast_to(hz, db.shape), phase+180])
    (minus_gm,), ng = crossing(phase+180, [db])
    assert n == len(corners) and ng
    ratio = np.max(source / abs(z*(1+tf)))
    return dict(cases=n, finite_GM=ng, min_PM_deg=pm.min(), min_GM_dB=-minus_gm.max(),
                max_source_ratio=ratio, max_unity_Hz=fc.max())


def force(l, tight=False, aged=False):
    esl, tap = (5, .5) if tight else (10, 1)
    drift = .0275 if aged else .013
    err_mv = .15 + esl * 32/l
    low = 3135 * 10*.9965/(10*.9965+11*1.0035) - 10
    high = 3465 * 10*1.0035/(10*1.0035+11*.9965) + 10
    return ((low/(20*1.001)-err_mv) / (5*(1+drift)+tap),
            (high/(20*.999)+err_mv) / (5*(1-drift)))


def fault(l, start, delay=5, cap=1):
    return hypot(start+32*delay/l, 32*sqrt(cap/l))


def half_pp(l, f=F_LOW, span=SPAN):
    return span*1000/(8*l*f)


def stacks():
    for n, series, tol in [(k, 'A', .1) for k in range(3,7)] + [(6,'S',.1),(6,'S',.2)]:
        agp = series == 'A'
        name = series + str(n) + ('-feed' if tol == .2 else '')
        nom = n * (10 if agp else 6.8)
        dcr = n * (2.60 if agp else 2.05)
        # Conservative copper proxy: treat the published 25 °C maximum as if at 20 °C.
        hot = dcr*(1+.00393*80)
        eff = nom*(1-tol)*.90
        cost = 3*n*Decimal('9.55' if agp else '5.45')
        yield dict(case=name, bodies_station=n, bodies_kit=3*n, USD_kit=cost,
                   USD_left_at_294=Decimal('294.32')-cost, USD_left_at_200=Decimal('200.19')-cost,
                   nominal_uH=nom, tolerance_pct=tol*100, zero_min_uH=nom*(1-tol),
                   zero_max_uH=nom*(1+tol), trial_uH=eff,
                   dcr25_max_mohm=dcr, proxy100_mohm=hot, joints_room20_mohm=17.8-dcr,
                   joints_room100_mohm=23.4-hot, dc100_12A_W=.144*hot,
                   bodies_g=n*(37 if agp else 29.7), X_mm=2*(27.43 if agp else 27.94),
                   Y_mm=27.55 if agp else 27.94, Z_mm=ceil(n/2)*(16.97 if agp else 15.36))


def options():
    for r in stacks():
        yield r['case'], r['trial_uH']
    yield 'A5-grade', 45.
    yield 'C01-floor', 54.4


def protection():
    for name,l in options():
        early, late = force(l)
        tight, _ = force(l, True)
        e_age, l_age = force(l, aged=True)
        slope = 32/l
        peak100 = 240/(24*.88) + half_pp(l,100,52.5)
        yield dict(case=name, L_uH=l, A_per_us=slope, U8211_wide_A=early,
                   U8211_tight_A=tight, U8211_late_A=late, aged_wide_A=e_age,
                   U501_low_A=IPK_EARLY, U501_high_A=IPK_LATE, pk24_100k_52p5_A=peak100,
                   pk24_slow_53p25_A=240/(24*.88)+half_pp(l),
                   max_wide_mean_A=early-half_pp(l), max_tight_mean_A=min(tight,IPK_EARLY)-half_pp(l),
                   from_U8211_5us_A=fault(l,late), aged_U8211_5us_A=fault(l,l_age),
                   from_20A_5us_A=fault(l,20), from_IPK_5us_A=fault(l,IPK_LATE),
                   from_IPK_2us_A=fault(l,IPK_LATE,2), from_U8211_470uF_A=fault(l,late,cap=470),
                   max_delay_20A_us=(sqrt(27**2-1024/l)-20)/slope,
                   bypass_one_A=fault(.8*l,20) if name=='A5-grade' else '')


def need(v, watts, fixed):
    # Mirror dispatch/allocate.py for three equally loaded paths. No admission here.
    # Use integer µW, mV and mA with the same conservative rounding at every step.
    vlow = round(v*1000)
    vhigh = min(vlow + vlow//60, 31500) if vlow<=31500 else vlow
    def calc(ma):
        high = (ma+100)*vhigh  # upper efficiency 1
        # Three spans plus a head span carry 1, 2, 3, 3 source equivalents.
        loss = ceil(23*400*high**2/(46e6)**2)
        low = 3*(max(0,ma-100)*vlow*880//1000)-loss
        ac = max(0, 4*(low-max(45000000,ceil(low/10))-round(1e6*fixed))//5)
        return ac, loss, high
    lo, hi = 0, 35000
    while lo+1 < hi:
        mid = (lo+hi)//2
        if calc(mid)[0] >= watts*1e6:
            hi = mid
        else:
            lo = mid
    ac,loss,p = calc(hi)
    assert ac>=watts*1e6>calc(lo)[0]
    return hi/1000, loss/1e6, p/46e6


def dispatch():
    for v, watts, fixed in product((10.4,12,18,24,28,31.5,32),(100,200,300,450),(103,116.9115)):
        cmd, loss, branch = need(v,watts,fixed)
        high = cmd+.1
        for name,l in options():
            half = half_pp(l)
            pk = high + half
            rms = hypot(high, half/sqrt(3))
            yield dict(post_V=v, boundary_only=v==32, AC_W=watts, fixed_W=fixed,
                       wire_W=loss, mean_export_upper_A=branch,
                       case=name, L_uH=l, mean_request_A=cmd, high_mean_A=high,
                       high_post_A=high+.8, high_peak_A=pk, rms_A=rms,
                       command_room_A=11.665-cmd, R501_room_W=.70-rms**2*R_SH,
                       assumed_12A_room_A=12-rms, U501_room_A=IPK_EARLY-pk,
                       U8211_wide_room_A=force(l)[0]-pk, U8211_tight_room_A=force(l,True)[0]-pk,
                       aged_wide_room_A=force(l,aged=True)[0]-pk,
                       ripple_RMS_A=half/sqrt(3), ripple_crest_A=half, authorized_W=0)


def clocks():
    for f in (90,100,110,125,135,150,165):
        t = (1-31.5/46)*1000/f-.3456
        boot = 8.825*(1-exp(-t/(4.3*.22)))
        # Switching-only proxy at fixed crest from thermal-design/heat.py.
        rising = f*1000*(.5*52.5*12.553*60e-9 + 52.5*1218e-9 + 1.1*12.553*345.6e-9)
        for l in (40.5,45.,54.4):
            yield dict(kHz=f, L_uH=l, max_pp_A=2*half_pp(l,f), ticks=100000/f,
                       pk24_53p25_A=240/(24*.88)+half_pp(l,f),
                       pk24_52p5_A=240/(24*.88)+half_pp(l,f,52.5),
                       gate_mA=.306*f, boot_first_V=boot, switches_W=rising,
                       osc_scaling_kohm=4000/f, ramp_eq14_kohm=9600/f,
                       duty_max=1-(250+172.8)*1e-6*f, existing_reference=f==100)


def loops():
    trials = [(name,l,536.,95.3,100) for name,l in options()]
    trials += [('A5-grade-high',55.,536.,95.3,100), ('A5-retuned',40.5,487.,95.3,100),
               ('A5-faster',40.5,536.,64.,150)]
    for name,l,rc,rr,fs in trials:
        for f in (fs*.9,fs,fs*1.1):
            yield dict(case=name, L_uH=l, R528_ohm=rc, R525_kohm=rr, kHz=f, **loop(l,f,rc,rr))


def main():
    p = argparse.ArgumentParser()
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--write',action='store_true')
    mode.add_argument('--check',action='store_true',help='default')
    args = p.parse_args()
    assert abs(force(54.4)[0]-11.1728053)<1e-6
    assert abs(force(54.4,True)[0]-12.7051645)<1e-6
    assert abs(fault(54.4,force(54.4)[1])-21.5026349)<1e-6
    assert abs(IPK_EARLY-12.6048739)<1e-6 and abs(IPK_LATE-22.0341987)<1e-6
    assert need(24,450,103)[0]==11.777 and need(24,300,116.9115)[0]==8.730
    assert abs(loop(54.4,110)['min_PM_deg']-56.2507187)<1e-5
    assert abs(loop(54.4,90)['max_source_ratio']-.7859576)<1e-5
    assert loop(40.5,100)['min_PM_deg']<50<loop(45.,110)['min_PM_deg']
    assert [row['USD_kit'] for row in stacks()][:5] == list(map(Decimal,['85.95','114.60','143.25','171.90','98.10']))
    for filename, generate in [('Stacks',stacks),('Protection',protection),('Dispatch',dispatch),
                               ('Clock',clocks),('Loop',loops)]:
        rows = list(generate())
        out = io.StringIO()
        wr = csv.DictWriter(out, fieldnames=list(rows[0])+['release'], lineterminator='\n')
        wr.writeheader()
        for row in rows:
            wr.writerow({k: round(float(v),6) if isinstance(v,(float,np.floating)) else v
                         for k,v in row.items()} | {'release':'HOLD'})
        file = HERE / (filename+'.csv')
        if args.write:
            file.write_text(out.getvalue(),encoding='utf-8')
        assert file.read_text(encoding='utf-8')==out.getvalue(), file
        print(filename,len(rows),'HOLD')


if __name__ == '__main__':
    main()
