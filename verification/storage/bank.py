"""Compact head energy checks. SI internally. Pure offline arithmetic."""
from itertools import product
from math import hypot, pi, sqrt, tanh

F = 119.8
W = 2*pi*F
A = 450/.90
FLOOR = 46.
ERR = .1
H = 6*.0068
NEW = H*.8
MIN = 6*.005
MAX = H*1.2*1.2
R = .020
LOCAL = .000820*1.2*1.15 + 13.21e-6*1.2*1.15
WIRE = .020*(2*A/45)**2
BIAS = 92.731394
OTHER = 20.
SPARE = 686.702327 - (BIAS+OTHER+A+.020*1.5*(A/45)**2)
PLOSS = BIAS + OTHER + 2*A + WIRE
IPEAK = 3*(6.3+1)
PLEG = IPEAK*50
LEAK = 3*sqrt(6800*80)*1e-6
L_J = .5*11e-6*15**2*2
# Additional source work while freewheeling, if the post is still connected.
LEG_TAIL = L_J*46/(46-31.5)


def elements():
    # A C floor plus scalar ESR at 120 Hz is not a full complex impedance limit.
    for case, c, df, path in (
            ('new_low', NEW/6, .20, .010), ('nominal', H/6, .20, .010),
            ('shelf_low', NEW*.85/6, .30, .010),
            ('endurance_low', NEW*.8/6, .40, .010),
            ('retire', MIN/6, .40, .010), ('excess_link', MIN/6, .40, .015),
            ('upper', MAX/6, .40, .010)):
        bare = df/(W*c)
        total = .0005+(bare+path)/6
        ok = total <= R and MIN/6 <= c <= MAX/6
        yield dict(case=case, can_uF=c*1e6, DF=df, can_mohm=bare*1e3,
                   branch_extra_mohm=path*1e3, common_mohm=.5, installed_mohm=total*1e3,
                   six_mF=c*6000, result='scalar_only' if ok else 'refuse')


def ripple():
    # Sinusoidal approximation with wire power upper envelope and second harmonic.
    for pf, c, r in product((1., .8), (NEW*.8, MIN, NEW, H, MAX), (.002, R, .025)):
        cap = A/pf
        peak_wire = .020*(A*(1+1/pf)/45)**2
        a = (cap + 2*.020*A*cap/45**2)/FLOOR
        b = .020*(cap/45)**2/2/FLOOR
        p = 2*a*hypot(1/(W*c), r)
        h = 2*b*hypot(1/(2*W*c), r)
        rms = hypot(a,b)/sqrt(2)
        # At 119.8 Hz assume installed non-inductive effective C and tan delta <=.48.
        # Im(Yk) >= w*Ck/(1+.48^2). For all six in [5,9.792] mF use the worst ratio.
        ratio = (1+.48**2)*MAX/(MAX+5*MIN)
        can = a/sqrt(2)*ratio + b/sqrt(2)  # all second harmonic in one can
        # Charge the lowest catalog coefficient, 0.88, to the whole 50 Hz+ spectrum.
        room = sqrt(max(0., (.88*5.27)**2-can**2))
        ok = c >= MIN and pf == 1. and r <= R and p+h <= 1.10
        yield dict(PF=pf, VA=450/pf, C_mF=c*1e3, ESR_mohm=r*1e3, wire_crest_W=peak_wire,
                   fundamental_Apk=a, second_Apk=b, ripple_Arms=rms, bank_W=rms*rms*r,
                   fundamental_Vpp=p, second_Vpp=h, head_room_mV=(1.10-p-h)*1000,
                   sum_Vpp=2*(a*(1/(W*c)+r)+b*(1/(2*W*c)+r)),
                   one_can_max_Arms=can if c>=MIN else None,
                   one_can_extra_Arms=room if c>=MIN else None,
                   result='sine_only' if ok else 'refuse')


def step(c, r, lag, tau, increment):
    """A sufficient all-phase aligned-load condition. See README for the bound."""
    d = increment/450
    start = 48.-ERR
    guard = FLOOR+ERR
    # Source after its transient must cover wire peak and bank heating until recovery.
    heat = r*((2*A+WIRE)/FLOOR)**2
    extra = WIRE+heat
    k = c*guard*r/FLOOR
    available = c/2*(start**2-guard**2)
    angular = d*A/W+hypot(A/W,k*A)
    step_area = (d*A+extra)*(lag+max(tau,k))
    quadratic = c/2*(r*(2*A+extra)/FLOOR)**2
    need = angular+step_area+quadratic
    return dict(step_W=increment, C_mF=c*1e3, ESR_mohm=r*1e3, lag_us=lag*1e6,
                tau_us=tau*1e6, guard_V=guard, min_initial_center_V=start,
                extra_peak_W=extra, angular_J=angular, response_J=step_area,
                square_J=quadratic, available_J=available, need_J=need,
                margin_J=available-need,
                lag_ceiling_us=1e6*((available-angular-quadratic)/(d*A+extra)-max(tau,k)),
                result='inside_model' if available>=need else 'refuse')


def steps():
    for c, r, (lag, tau), load in product((NEW*.8, MIN, NEW, MAX), (.020, .025),
            ((.00085, .001), (.002, .002214), (.010, .002214)), (100, 225, 450)):
        yield step(c, r, lag, tau, load)


def pwm():
    for nf, f in product((470,220,180,150), (10000, 50000, 100000)):
        hi = 3920*1.001*nf*1.20*1e-9
        lo = 3920*.999*nf*.8*1e-9
        # Symmetric maximum, one half the peak-to-peak of an ideal PWM and one pole.
        ripple = 11.6797*tanh(1/(4*f*lo))/2
        yield dict(C8223_nF=nf, PWM_Hz=f, RC_lo_us=lo*1e6, RC_hi_us=hi*1e6,
                   tau_room_us=(.001-hi)*1e6, ripple_pk_mA=ripple*1e3,
                   tracking_room_mA=(.1-ripple)*1e3,
                   result='RC_only' if hi < .001 and ripple < .1 else 'refuse')


def rejection():
    for n, top, bottom, cable_uH in product((6,5,4), (48.75,48.85), (47.45,47.35), (0,10)):
        c = MIN*n/6
        # Upper installed impedance must still be independently bounded after a loss.
        r = R*6/n
        amps = PLOSS/FLOOR
        stop = c/2*(bottom**2-(FLOOR+ERR+amps*r)**2)
        us = stop/(PLOSS+r*amps**2)*1e6
        target = 49.635-.2-ERR-IPEAK*r
        absorb = c/2*(target**2-top**2)
        tail = 3*LEG_TAIL + .5*cable_uH*1e-6*IPEAK**2
        dump_us = 1e6*(absorb-tail)/PLEG
        yield dict(available_cans=n, C_mF=c*1e3, ESR_mohm=r*1e3,
                   trough_V=bottom, crest_V=top, cable_uH=cable_uH, stop_W=PLOSS+r*amps**2,
                   stop_J=stop, stop_us=us, dump_upper_V=target, dump_J=absorb,
                   tail_J=tail, dump_us=dump_us,
                   result='settled_only' if n==6 and us>=1000 and dump_us>=100 else 'refuse')


def recovery():
    # Charge from the 46 V floor. Spare after transient grant is available only
    # averaged over whole periods, so count complete periods and exact end phase.
    for c, inv, target in product((MIN,MAX), (0.,.002,.005), (47.52,48.,48.1,48.2)):
        total = c + 3*LOCAL + .0014 + inv
        net = SPARE
        # Use min 10 complete periods of 119.8 Hz after 5 tau. Grant 10% reserve only.
        seconds = 10/F
        grant = .10*686.702327
        need = total/2*(target**2-46**2)
        # A successful phase-bounded step has a much smaller known deficit
        # than an arbitrary 46 V initial state. Other stores get no credit.
        # Separately charge them from 45 to 52.5 V, a deliberately wide trial.
        step_need = (step(c,R,.00085,.001,450)['need_J'] +
                     c/2*max(0,target**2-47.90**2) +
                     (total-c)/2*(52.5**2-45**2))
        yield dict(head_mF=c*1000, inverter_mF=inv*1000, all_mF=total*1e3,
                   target_V=target, full_available_W=net, reserve_W=grant,
                   full_cycles=10, window_ms=seconds*1000, demand_J=need,
                   grant_J=grant*seconds, slack_J=grant*seconds-need,
                   phase_step_J=step_need, phase_slack_J=grant*seconds-step_need,
                   result='average_only' if grant*seconds>=need else 'refuse')


def inventory():
    # Exact reachability of head cans, one-sided export from station cuts.
    for mask, stations in product(range(64),range(8)):
        n = mask.bit_count()
        k = stations.bit_count()
        c = MAX*n/6
        stranded = MAX-c
        def energy(cap):
            return cap*52.5**2/2
        yield dict(cans_654321=f'{mask:06b}', export_321=f'{stations:03b}',
                   reachable_head_mF=c*1000, stranded_head_mF=stranded*1000,
                   head_J=energy(c), trapped_J=energy(stranded), export_only_J=energy(LOCAL*k),
                   cut_local_J=energy(LOCAL*(3-k)), charge_credit_mF=n*MIN/6*1000,
                   result='all_links_only' if mask==63 and stations==7 else 'inhibit')


def identity():
    for n in range(7):
        lo = n*MIN/6
        hi = n*MAX/6
        old_hi = n*.0068*1.2
        yield dict(links=n, new_low_mF=n*.0068*.8*1000, new_high_mF=old_hi*1000,
                   aged_low_mF=lo*1000, aged_high_mF=hi*1000,
                   overlaps_six=hi>=MIN, head_J=hi*52.5**2/2,
                   trapped_J=(MAX-hi)*52.5**2/2, result='identity_required')


def faults():
    for c, name in ((MAX/6,'isolated_can'),(MAX*5/6,'other_five'),
                    (MAX,'six'), (LOCAL,'local'), (.0014,'selector'), (.0036,'output')):
        for r in (.002,.005,.010,.020):
            v = 13 if name=='output' else 52.5
            yield dict(store=name, mF=c*1000, V=v, R_mohm=r*1000, initial_A=v/r,
                       J=c*v*v/2, RC_us=c*r*1e6, I2t_A2s=c*v*v/(2*r),
                       result='ideal_RC_only')


def tables():
    assert step(MIN,R,.00085,.001,450)['margin_J']>.17
    assert step(MIN,R,.002,.002214,450)['margin_J']<0
    assert step(NEW*.8,R,.00085,.001,450)['margin_J']<0
    assert all(a['result']=='scalar_only' for a in elements() if a['case']=='retire')
    assert MIN < NEW and MAX > .055 and LEAK*6 > .013
    assert 68 < SPARE < 71
    return {'Elements':elements(), 'Ripple':ripple(), 'Step':steps(), 'PWM':pwm(),
            'Extinction':rejection(), 'Recovery':recovery(), 'Reach':inventory(),
            'Identity':identity(), 'Fault':faults()}
