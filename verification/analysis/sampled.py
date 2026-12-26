"""One-period hybrid Jacobian for a single idealized LM5170 current loop.

The averaged sweep cannot justify stability at zero current. This independent
clocked model retains PWM crossing sensitivity and the zero-current surface.
No clipping, gate delay or residual shunt inductance is included here.
"""
import numpy as np
from itertools import product
from math import exp, log, expm1
from scipy.linalg import expm
from scipy.optimize import brentq
from stage import RIPK, IPK_EARLY


def clocked(v, L, avg, rc=61.9, cc=10, hf=22, gm=.001, r=.025, f=100):
    high = 49.75
    period = 1000/f
    # Time in us. State is i, COMP, C-series voltage, ISETA, 1.
    def dynamics(level, free=True):
        m = np.zeros((5, 5))
        if free:
            m[0, (0, 4)] = [-r/L, level/L]
        m[1] = np.array([-.25*gm, -1/rc-1/5e6, 1/rc, gm, 0])/(hf/1000)
        m[2, 1:3] = np.array([1, -1])/(rc*cc)
        return m

    def integral(i, eq, t):
        return eq*t+(i-eq)*(-expm1(-r*t/L))*L/r

    def triangle(t):
        rest = period-t
        up, down = v/r, (v-high)/r
        ka, kb = exp(-r*t/L), exp(-r*rest/L)
        bottom = max(0., (up*(1-ka)*kb+down*(1-kb))/(1-ka*kb))
        top = ka*bottom+up*(1-ka)
        off = min(rest, L/r*log(1-top/down))
        mean = (integral(bottom, up, t)+integral(top, down, off))/period
        return mean, bottom, top, off

    t = brentq(lambda x: triangle(x)[0]-avg, 1e-5, period-1e-5)
    mean, low, top, off = triangle(t)
    idle = max(0., period-t-off)
    a, b, c = dynamics(v), dynamics(v-high), dynamics(0., False)
    ma, mb, mc = expm(a*t), expm(b*off), expm(c*idle)
    zero = np.eye(5)
    if idle > 1e-7:
        zero[0, 0] = 0
    # For known switching times solve the periodic COMP state and command
    # simultaneously. Include a 1 V offset at the PWM comparator.
    ramp = 1+high*(1-exp(-t/95.3))
    rows = np.vstack(((mc@zero@mb@ma-np.eye(5))[1:3], ma[1]))
    y = np.linalg.solve(rows[:, 1:4], [0, 0, ramp]-rows[:, (0, 4)]@[low, 1.])
    x = np.r_[low, y, 1.]
    peak = ma@x
    assert abs(peak[0]-top)<1e-8
    assert abs(mc@zero@mb@peak-x).max()<1e-8
    slope = high/95.3*exp(-t/95.3)
    diff = slope-(a@peak)[1]
    switch = np.eye(5)-np.outer((b-a)@peak, np.eye(5)[1])/diff
    j = (mc@zero@mb@switch@ma)[:3, :3]
    poles = np.linalg.eigvals(j)
    # A monotone single crossing is needed. Probe separation through the pulse.
    clear = min((expm(a*s)@x)[1]-1-high*(1-exp(-s/95.3)) for s in np.linspace(0, t, 33)[:-1])
    max_gm = gm*max(abs(y[2]-.25*low), abs(y[2]-.25*top))
    return dict(mode='DCM' if idle > 1e-7 else 'CCM', ISETA_V=y[2], peak_A=top,
                on_us=t, off_us=off, idle_us=idle, crossing_slope_V_us=diff,
                single_edge_probe=clear>0 and diff>0, gm_peak_mA=max_gm*1000,
                over_typ_gm=max_gm>.002, clip_margin_A=IPK_EARLY*RIPK-top,
                dominant_abs=max(abs(poles)), decay_ms=-period/1000/log(max(abs(poles))),
                min_real=min(poles.real),
                max_imag=max(abs(poles.imag)), formal_stable=max(abs(poles))<1)


def cases():
    for n, v, scale, name in product((4.7, 10, 15), (12, 24, 28, 31.5), (.81, 1.1),
                                      ('light', 'below', 'above', 'goal')):
        L = n*scale
        boundary = v*(1-v/49.75)*10/(2*L)
        avg = dict(light=.5, below=.97*boundary, above=1.03*boundary, goal=240/(.88*2*v))[name]
        for corner, args in [('typ', {}), ('half_C_high_gm', dict(cc=5, gm=.00132, r=.015))]:
            yield dict(nom_uH=n, eff_uH=L, LV_V=v, demand=name, mean_leg_A=avg, corner=corner,
                       **clocked(v, L, avg, **args))
