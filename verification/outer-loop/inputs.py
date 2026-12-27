"""Conditional stimuli for analysis only. Numbers confer no equipment rating."""
from math import floor, pi, sqrt

RETAINED = (61.9, 10., .022, .001, .25, 95.3, 10., .05, .10, .05)
PROPOSED = (196., .330, .0010, .001, .25, 95.3, 10., .05, .10, .05)
# S4 + T4 + four NC LEDs per station, HeadOV on all three rails.
# Meter absent during transfer, 10 uA disabled switch sensitivity.
HEAD = .10/.80 + .04 + .06/(.8*.8) + .000010*3.40/(.8*.8)
ADDED = (5.*(.055*3+.16+.005*12))/.8 + HEAD + 13.*13./3201. + .0006*13. + .05
TRANSFER = 60.1188+ADDED
METER = .32/(.80*.80)
RUN = 72.9588+ADDED+METER
PRIMARY = 52.5**2/7275.+.000576*52.5+.014
# Synthetic pack data, not an acceptance table. Open V, Rfast, Rpol, tau,
# Rforce, Lleads, recovered upper post, calibrated W/A, L1, L2.
PACKS = dict(
    A=(24.775, .040, .020, 120000., .065, .50, 24.800, 21.5, 10., 10.),
    B=(26.750, .018, .020, 10000., .050, 1.00, 26.800, 23.4, 11., 10.),
    C=(29.010, .006, .007, 50000., .040, 2.00, 29.100, 25.6, 9., 10.),
)
OMEGA = 1./sqrt(9530.*9501.5*.012*.0056)
QUALITY = 1./(OMEGA*(9530.+9501.5)*.0056)


def source(p, index, pack, limit=None):
    a = list(PACKS[pack])
    a[6] = min(11.679, floor(6.3*46000./a[6])/1e3 - .200)
    if limit is not None:
        a[6] = min(limit, a[6])
    names = ('pack', 'fast', 'slow', 'tau', 'force', 'lead', 'cap', 'nominal', 'L1', 'L2')
    p.update({key+str(index): v for key, v in zip(names, a)})


def trial(order='ABC', **kwargs):
    p = dict(
        frame_us=1000., transit_us=600., sense_us=125., event_us=80000.,
        h_us=2., duration_us=260000., mask=7, mode=1,
        rise_us=80000., watts0=0., watts1=450., ac_phase=0., hz=119.8,
        inv_eta=.90, idle_w=12., ac_wire=.020, ac_ind=1., ac_bulk=0., ac_esr=.020,
        head_bulk=36000., head_esr=.018, head_path=.0004, segment=.001,
        aux_per_tap=2.8, dc_load=RUN/.85 + PRIMARY, ext_w=20.,
        pri_bulk=1000., pri_esr=.020, run_path=.070, head_start=48.1,
        meter_error=0., fb_hz=12., zero_hz=2.5, slope=9., ff_lead=2600.,
        ff_scale=.985, adc_lsb=3.*20.06/4096, adc_amp_lsb=3./.040/4096,
        total_tracking=0., command_rc=3920.*.100, local_esr=.020, local_bulk=725.6,
        link_r=.068, link_l=.31, input_esr=.0175, input_bulk=168., efficiency=.935,
        adc_omega=OMEGA, adc_q=QUALITY, offset_a=0., gain_a=1., test_mass=36000., gap=50., cold_post=24., run_limit=9.,
        precharge=3.465, detect=52., gate=350., cross=35., ramp_up=30.,
        final_gate=1200., receiver_tau=100., receiver_error=.075, ctrl_supply=5.,
        pilot_floor=.040, pilot_rise_w=110., pilot_raise_us=4000., line_bias=.040, release_after_us=100000., release_rate=5.,
        extra_us=0., skip=0., stop_us=1.e9, lost=0, retained=0, gate_stop=8., export_stop=35., ac_stop=150.,
        front_stop=12., abort_us=35., drop_idle=0., soft_time=0.)
    for i, name in enumerate(order):
        source(p, i, name)
    p.update(kwargs)
    return p


def handoff(order='ABC', **kwargs):
    p = trial(order, mode=2, mask=1, dc_load=TRANSFER/.80+PRIMARY, ext_w=0.,
              event_us=40000., duration_us=220000., h_us=1., watts0=0., watts1=0.,
              head_start=48.27, ff_scale=1., slope=6., ff_lead=2100.)
    for k in range(3):
        p[f'cap{k}'] = min(115./p[f'nominal{k}'], 5.5)
    p.update(kwargs)
    return p


def corner(p, kind='nom'):
    """Correlated witness vectors. Independent tolerance grids in inner.py."""
    if p['mode'] != 2.:
        # Synthetic three-bin cold feed calibration. Deliberately leave
        # gain mismatch. The receiver needs real independent lower limits.
        eta = {'slow':.92, 'fast':.95}.get(kind,.935)
        for j in range(3):
            r = sum(p[key+str(j)] for key in ('fast','slow','force'))+.0075
            load = .86*p[f'cap{j}']
            p[f'nominal{j}'] = (p[f'pack{j}']-(load+.075)*r)*eta*.973
    if kind == 'nom':
        return p, [PROPOSED]*3
    if kind == 'fitted':
        p.update(command_rc=3920.*.470)
        return p, [RETAINED]*3
    if kind == 'slow':
        a, b, c, e, g = .8, 1.2, 1.1, .985, .93
        v, i, gain, eff, err, inductance = .040, -.05, .995, .910, -.04, 11.
    elif kind == 'fast':
        a, b, c, e, g = 1.2, .8, .9, 1.015, 1.07
        v, i, gain, eff, err, inductance = -.040, .05, 1.005, .960, .04, 8.1
    else:
        raise ValueError(kind)
    p.update(adc_omega=OMEGA*a, offset_a=i, gain_a=gain, meter_error=v,
             efficiency=eff, total_tracking=err, command_rc=b*p['command_rc'])
    for j in range(3):
        p[f'L1{j}'] = p[f'L2{j}'] = inductance
    r, cc, hf, gm, sense, ramp, *tail = PROPOSED
    return p, [(r*e, cc*b, hf*c, gm*a, sense, ramp*g, *tail)]*3


def dock88(style, **kwargs):
    """Separate cost-study topology, using 24.5 V delivered and 25.1 V recovered."""
    p = trial('AAA', ac_wire=.039, ac_bulk=3000., run_path=.130,
              dc_load=46.42/.80, aux_per_tap=2.8)
    force = {'Socket':.14157, 'Budget':.10773}[style]
    for n in range(3):
        p[f'pack{n}'] = 25.06
        p[f'fast{n}'] = .025
        p[f'slow{n}'] = .015
        p[f'force{n}'] = force
        p[f'cap{n}'] = floor(6.*46000./25.1)*.001-.20
    p.update(kwargs)
    return p


def bank(p,chemistry='G',c=39000.,r=.016):
    """Proposed installed upper/lower calibration envelope. No native change.
    G is the 80 V GYC option. P is the 63 V ZS-A departure.
    """
    p.update(head_bulk=c,head_esr=r,test_mass=c)
    if chemistry=='G':
        p.update(input_bulk=62.72,input_esr=.0265,local_bulk=620.32,
                 local_esr=.025,front_stop=8.)
        for j in range(3):
            key='lead'+str(j)
            p[key]=max(.83,p[key])
    else:
        assert chemistry=='P'
    return p
