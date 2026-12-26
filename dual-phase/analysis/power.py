"""DC power-balance estimates, independent head arithmetic and cold roster checks."""
from math import sqrt, ceil, floor
from itertools import product
from functools import lru_cache
from stage import (pair, wave, filtered, ISAT, RHIGH, TEST_V, CMD, FIXED, AC450,
                   TRIP_LOW, RIPK, IPK_EARLY, FSLOW, FFAST)

DT = .1728
RCOIL = .0026*(1+.00393*80)
RSHUNT = RHIGH/1000


def dead_loss(x):
    """Body diode conducts during the first and last part of delivery.
    The trailing interval in DCM approaches zero. This is a timing probe.
    """
    b = x.off*x.T
    t = min(DT, b/2)
    # Area of both equal-duration edges on a linear decreasing pulse
    return 1.1*(x.lo+x.hi)*t/x.T


def loaded(v, p, n, worn, heavy, common=0.):
    """Refer LV losses to the common stiff input and HV losses to export.
    Solve the DC and triangle simultaneously, assuming branch export p/48.
    """
    j = p/48
    rpre, rnext, rout = ((.05482, .02385, .16806) if worn else (.02282, .01585, .07806))
    # Allocations for common and local copper and interconnects are proxies.
    rshared = .01012+.00243+.001+RSHUNT+common
    rleg = .004
    rac, core, rmos, qout, qrr = ((5, 2., .0094, 121, 244) if heavy else
                                  (1, 0., .007, 91, 122))
    hv_local = 48+.475+j*(.006+rout)
    i, a, h = p/(.88*v), v, hv_local+.475
    for _ in range(80):
        legs = pair(a, h, .81*n, i)
        lv, hv = wave(legs), wave(legs, True)
        x = legs[0]
        # Solve loaded raw voltage including upstream local fan/coil bias.
        u = v-rpre*(i+.075)
        if u <= sqrt(4*rpre*5.16/.8):
            return None
        raw = (u+sqrt(u*u-4*rpre*5.16/.8))/2
        iaux = .075+5.16/(.8*raw)
        pre = rpre*(i+iaux)**2+rnext*i*i
        boost = raw-rnext*i
        copper = RCOIL*(x.mean**2+rac*(x.ms-x.mean**2))
        shared = rshared*lv.ms
        local = (rleg+RSHUNT)*x.ms
        ql = rmos*x.ms*x.on/x.span
        qh = rmos*x.ms*x.off/x.span + dead_loss(x)
        # Deliberately charge the full high-side channel loss as well as
        # body-diode loss. Qoss and Qrr are test-point probes.
        sw = 52.5*1e-4*(.5*60*x.hi+2*qout+qrr)
        lv_loss = shared+2*(local+copper+core+ql+qh+sw)
        guard = .475*j+.006*hv.ms+(1.4 if heavy else 0)
        branch = .475*j+.006*j*j+(1.4 if heavy else 0)
        cap = .638 if heavy else 0.
        hv_loss = guard+branch+rout*j*j+cap
        a_new, h_new = boost-lv_loss/i, 48+hv_loss/j
        if a_new <= 0:
            return None
        i_new = j*h_new/a_new
        if max(abs(i_new-i), abs(a_new-a), abs(h_new-h)) < 1e-9:
            break
        i, a, h = i_new, a_new, h_new
    else:
        return None
    post = (i+iaux)*v
    assert abs(post-p-(pre+iaux*raw+lv_loss+hv_loss)) < 1e-6
    assert abs(hv.avg-j) < 1e-7
    return dict(Iboost_A=i, nominal_command_room_A=CMD-i, aux_A=iaux, Ipost_A=i+iaux,
                Vboost_V=boost, effective_input_V=a, effective_high_V=h, HVlocal_V=hv_local,
                mode=x.mode, peak_leg_A=x.hi, rms_leg_A=sqrt(x.ms), peak_R501_A=lv.peak,
                rms_R501_A=lv.rms, avg_D503_A=hv.avg, rms_D503_A=hv.rms, peak_D503_A=hv.peak,
                post_W=post, DC_eta_incl_local_aux=p/post, upstream_W=pre, aux_W=iaux*raw,
                LV_loss_W=lv_loss, HV_loss_W=hv_loss, common_path_W=shared,
                R501_W=RSHUNT*lv.ms, phase_shunt_W=RSHUNT*x.ms, coil_each_W=copper+core,
                low_FET_cond_each_W=ql, high_FET_cond_each_W=qh, switch_each_W=sw,
                D503_W=guard, D504_W=branch, Rtheta_coil100C_K_W=40/(copper+core),
                Rtheta_if_all_sw_low125C_K_W=65/(ql+sw),
                Rtheta_D503_125C_K_W=65/guard, Rtheta_D504_125C_K_W=65/branch)


def thermal():
    for n, v, p, worn, heavy in product(ISAT, TEST_V, ((100/.8+FIXED+45)/3, 150, AC450, 240, AC450/.9),
                                         (False, True), (False, True)):
        out = loaded(v, p, n, worn, heavy)
        hdr = dict(nom_uH=n, post_V=v, DC_target_W=p, contact='worn' if worn else 'clean',
                   stress='high' if heavy else 'base')
        if out is None:
            yield dict(**hdr, status='no solution')
        else:
            yield dict(**hdr, status='demand only', **out)


def head(posts, ma, reserve=True):
    """Aggregate upper recovery current for losses, lower power for demand."""
    heat = rise = upper = lower = 0
    for v, i in reversed(list(zip(posts, ma))):
        if v and i:
            upper += min(v+v//60, 31500)*(i+100)
            lower += v*max(0, i-100)*880//1000
        rise += 400*upper
        heat += 400*upper*upper
    rise = ceil((rise+400*upper)/46e6)+10000
    wire = ceil((heat+400*upper*upper)/(46e6)**2)
    floor_W = max(0, lower-wire)/1e6
    reserve_W = max(45, ceil(max(0, lower-wire)/10)/1e6) if reserve else 0
    return dict(lower_W=floor_W, upper_W=upper/1e6, rise_mV=rise/1000, wire_W=wire/1e6,
                reserve_W=reserve_W, AC_W=max(0, .8*(floor_W-reserve_W-FIXED)))


def demand_ma(v, watts, reserve):
    low, high = 0, 36000
    while low+1 < high:
        mid = (low+high)//2
        if head([v]*3, [mid]*3, reserve)['AC_W'] < watts:
            low = mid
        else:
            high = mid
    assert head([v]*3, [high]*3, reserve)['AC_W'] >= watts
    return high


@lru_cache(None)
def grade(v, ma, matched):
    """Finite operating corners, DP1. Candidate measurements, never an authorization."""
    bs = (9, 9.3) if matched else (8.1, 11)
    total = (ma+100)/1000
    readings = []
    for a, b, shift, bias, voltage, f in product(
            bs, bs, (175, 180, 185), (-.05, .05), (v/1000-2.5, v/1000-1.25, min(31.5, v/1000*61/60)),
            (FSLOW, FFAST)):
        legs = pair(voltage, 49.75, a, total, f, shift=shift, share=bias, L2=b)
        lv = wave(legs)
        leg = max(filtered([x], RHIGH, 1.2, .18)[0] for x in legs)
        pickup = max(filtered(legs, RHIGH+.05, n, .002)[0] for n in (0, 1))
        readings.append((leg, pickup, lv.peak, lv.rms, max(x.hi for x in legs),
                         max(sqrt(x.ms) for x in legs), wave(legs, True).ac))
    leg, pickup, peak, rms, crest, phase, cap = map(max, zip(*readings))
    return dict(phase_margin_mV=IPK_EARLY*RIPK*RHIGH-leg, sum_margin_mV=TRIP_LOW-pickup,
                R501_crest_A=peak, R501_rms_A=rms, phase_crest_A=crest,
                phase_rms_A=phase, Cac_lumped_A=cap)


def equal():
    for v, watts, reserve, matched in product((12000, 18000, 24000, 27000, 28000, 30000, 31500),
                                                (100, 200, 300, 450), (False, True), (False, True)):
        ma = demand_ma(v, watts, reserve)
        export = min(v+v//60, 31500)*(ma+100)/46e6
        yield dict(post_V=v/1000, AC_target_W=watts, reserve=reserve, paired_grade=matched,
                   required_request_A=ma/1000, post_upper_mean_A=(ma+900)/1000,
                   branch_upper_mean_A=export, command_margin_A=CMD-ma/1000,
                   **head([v]*3, [ma]*3, reserve), **grade(v, ma, matched))


# Synthetic upper-current fixtures. Preserve mean/RMS/crest and independent
# user limits. When a user selects zero, only a proved cold vacancy is modeled.
PACK = {
    # mV, verified post allowance mA, user (None = use qualified), floor mV, high mOhm
    'L': (12000, 9200, 8000, 11000, 120),
    'M': (18000, 13000, 9000, 16400, 120),
    'H': (24000, 14000, None, 21800, 120),
    'X': (28000, 14000, None, 25000, 120),
    'Y': (30000, 14000, None, 28000, 100),
}


def limit(k):
    if k == '-':
        return 0, 0, 'isolated'
    v, allowance, user, floor_mv, resistance = PACK[k]
    high = min(v+v//60, 31500)
    sag = max(0, (v-max(10400, floor_mv)-200)*1000//resistance)
    available = dict(pack=allowance-900, sag=sag-900, command=floor(1000*CMD),
                     export=6500*46000//high-100, post_path=12500-900,
                     boost=11500-100)
    if user is not None:
        available['user'] = user-900
    # Cold illustrative 0.1 A grid, not executable setpoints. Keep first
    # violation as a stop rather than assuming peak ripple is monotone.
    stop = min(available, key=available.get)
    q = 0
    for ma in range(100, min(available.values())+1, 100):
        m = grade(v, ma, True)
        if min(m['phase_margin_mV'], m['sum_margin_mV']) <= 0:
            stop = 'pickup'
            break
        if m['R501_crest_A'] > 15 or m['R501_rms_A'] > 12.7:
            stop = 'boost wave'
            break
        q = ma
    return v, q, stop


def mixed():
    limits = {k:limit(k) for k in (*PACK, '-')}
    for roster in ('HHH', 'HML', 'LMH', 'HXY', 'XXX', 'YYY', '-XY', 'H-Y', 'HX-', 'X--'):
        v, ma, stop = zip(*(limits[k] for k in roster))
        result = head(v, ma)
        yield dict(roster=roster, assumed_grade='paired', hypothetical_mA='/'.join(map(str, ma)),
                   controlling='/'.join(stop), **result, headroom_450_W=result['AC_W']-450,
                   qualified_W=0)


def formed():
    from formed import PAIRS, link_data
    # Add J589 to the proxy common path. Retain 4 mOhm per branch, which
    # includes the two corresponding links. Joints are a separate sensitivity.
    common = link_data('J589')[2]
    r1, r2 = [sum(sum(link_data(j)[2:]) for j in (a,b)) for _, a,b in PAIRS]
    for v, watts in product((24, 28), ((100/.8+FIXED+45)/3, AC450, 240, AC450/.9)):
        result = loaded(v, watts, 10, False, True, common/1000)
        i, j = result['rms_R501_A'], result['rms_leg_A']
        yield dict(post_V=v, target_W=watts, added_mOhm=common,
                   J589_W=common*i*i/1000, L501_links_W=r1*j*j/1000, L502_links_W=r2*j*j/1000,
                   ten_joints_100uOhm_W=.0001*(2*i*i+8*j*j), **result)
