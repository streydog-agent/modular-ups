"""DP1 neutral-line probes in station mm. Inputs from mechanical/tools/hardware.py.

Numbers are also present here to permit detached arithmetic with --standalone.
The native check validates lengths, widths, resistance, pads and blade positions.
"""
from math import ceil, exp, hypot, pi
import csv
import numpy as np

RHO = 1.724e-8*(1+.00393*80)
# For the four branches: board x/y, first bend x, blade x/y, measured length.
ENDS = {
    'J591': (58.6, 120., 55.07, 55.27, 156.755, 62.58701),
    'J551': (59.15, 128., 59.15, 60.5, 140.245, 35.99970),
    'J592': (14., 120., 18.50, 21.465, 140.245, 47.06913),
    'J590': (14.47, 128., 14.47, 16.235, 156.755, 52.55255),
}
COMMON_MM = 144.20512
PAIRS = [('L501', 'J591', 'J551'), ('L502', 'J592', 'J590')]


def link_data(j):
    if j == 'J589':
        length, dx, dy, web = COMMON_MM, 6.3, 8.3, 0.
    else:
        cx, cy, tx, x, y, length = ENDS[j]
        dx, dy, web = tx-cx, 3.8, x-tx
    # Width projected normal to current on an oblique panel. Separately
    # estimate the incremental effect of web skew between the two bends.
    fac = hypot(dx, dy)/dy
    extra = hypot(dx, dy)*(fac-1)
    scale = RHO*1e6/(3.2*.30)
    arc = hypot(15, web)
    return length, 3.2/fac, (length+extra)*scale, arc*(arc/15-1)*scale


def validate(directory):
    def by(file, field):
        with (directory/file).open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == len(set(p[field] for p in rows))
        return {p[field]:p for p in rows}
    mech = by('Formed.csv','start')
    ends = by('Terminations.csv','pad')
    expected = {'J589': ('L_IN', 'J562')}
    for ref, left, right in PAIRS:
        expected[left] = ('L'+ref[-1]+'_IN', ref+'.1')
        expected[right] = ('SW'+ref[-1], ref+'.2')
    assert set(ends) == set(ENDS) and set(mech) == set(expected)
    for j, (net, end) in expected.items():
        p = mech[j]
        assert (p['net'], p['end'], p['status']) == (net, end, 'HOLD')
        mm, neck, hot, _ = link_data(j)
        values = (mm, 3.2, .30, 1.30, round(neck,4))
        keys = 'length_mm width_mm thickness_mm radius_mm min_width_mm'
        assert tuple(float(p[k]) for k in keys.split()) == values, (j,p,values)
        # Independent rounding to 5 decimals in mm and 6 in mOhm.
        assert abs(float(p['hot_Cu_mOhm'])-hot) <= .5e-6+5e-6*RHO*1e6/(3.2*.3)
        if j != 'J589':
            cx, cy, tx, x, y, _ = ENDS[j]
            assert tuple(float(ends[j][k]) for k in
                         ('station_X','station_Y','blade_X','blade_Y')) == (cx,cy,x,y)


def line(j, step):
    """Discretize two 1.30 mm bends and the intervening formed web.
    Use the same end convention as hardware.py, stopping at blade centre.
    """
    cx, cy, tx, x, y, length = ENDS[j]
    shunt = j in ('J591','J592')
    p = [np.array([cx, cy-(2.6 if shunt else 1.85), 88.50])]
    exact = 0.
    def add(pt):
        nonlocal exact
        delta = np.array(pt)-p[-1]
        n = ceil(np.linalg.norm(delta)/step)
        exact += np.linalg.norm(delta)
        p.extend(p[-1]+np.arange(1,n+1)[:,None]*delta/n)
    def corner(a, b, c):
        nonlocal exact
        n = ceil(1.3*pi/2/step)
        angle = np.linspace(0,pi/2,n+1)[1:]
        p.extend(np.column_stack((np.full(n,a), b+1.3*np.sin(angle), c+1.3*np.cos(angle))))
        exact += 1.3*pi/2
    if shunt:
        add((cx,cy+1.8,88.5))
        add((tx,125.6,88.5))
    add((tx,131.8,88.5))
    corner(tx,131.8,87.2)
    add((tx,133.1,84.))
    add((x,133.1,69.))
    add((x,133.1,66.84))
    # Same quarter circle turned from -z to +y.
    n = ceil(1.3*pi/2/step)
    angle = np.linspace(0,pi/2,n+1)[1:]
    p.extend(np.column_stack((np.full(n,x), 134.4-1.3*np.cos(angle), 66.84-1.3*np.sin(angle))))
    exact += 1.3*pi/2
    add((x,y,65.54))
    assert abs(exact-length) < .000006, (j,exact,length)
    p = np.array(p)
    return (p[:-1]+p[1:])/2, np.diff(p, axis=0)


def partial(a,b):
    """nH, midpoint Neumann integral, self softened to straight-strip GMD."""
    u, du = a
    v, dv = b
    g = 3.5*exp(-1.5) if a is b else 0.
    dist = np.sqrt(np.sum((u[:,None,:]-v[None,:,:])**2,axis=2)+g*g)
    return .1*np.sum((du@dv.T)/dist)


def probe(left,right,step):
    u, v = line(left,step), line(right,step)
    a,b,m = partial(u,u),partial(v,v),partial(u,v)
    return a,b,m,a+b-2*m


def straps():
    for name, left, right in PAIRS:
        lin, _, rl, wl = link_data(left)
        sw, _, rs, ws = link_data(right)
        r = rl+rs+wl+ws
        a,b,m,loop = probe(left,right,.125)
        delta = abs(loop-probe(left,right,.25)[3])
        assert delta < .01 and a*b > m*m
        for gap in (.15, .5, 2.):
            pf = 8.854e-3*3*sw*3.2/gap
            yield dict(link=name, LV_length_mm=lin, SW_length_mm=sw,
                       formed_mOhm=rl+rs, web_increment_mOhm=wl+ws, R100_mOhm=r,
                       left_for_PCB_and_joints_mOhm=4-r,
                       link_7A_W=.049*r, skin100k_mm=1000*np.sqrt(RHO/(pi*1e5*4e-7*pi)),
                       LV_partial_nH=a, SW_partial_nH=b, opposite_mutual_nH=m,
                       pair_nH=loop, grid_delta_nH=delta, delta_uH_percent=100*loop/8100,
                       mutual_32V_mV=m*32/8.1, overlap_gap_mm=gap, overlap_pF=pf,
                       induced_52V_20ns_mA=pf*52/20, energy_loss_100k_W=pf*52**2*1e-7)
