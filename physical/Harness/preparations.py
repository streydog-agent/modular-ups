"""Jacket tangent and cut debit from each physical termination.

p is the start of the freely routed jacket, t points away from the part.
inside counts insulated length behind p. The strip counts bare length only.
Proposed dimensions are fit inputs pending the supplier and process checks.
"""
from dataclasses import dataclass
from math import pi
import numpy as np
from forming import Axis, unit
from terminals import ANCHOR, NET, PADS, X, Y, Z, F20, FAN


@dataclass(frozen=True)
class End:
    pin: str
    p: np.ndarray
    t: np.ndarray
    straight: float
    strip: float
    method: str
    inside: float = 0.
    taper: float = 0.

    @property
    def debit(self):
        return self.strip + self.inside


RAMPS = {'Control.'+j+'.1' for j in ('J7617', 'J31200', 'J7650', 'J7527', 'J7528')}


def ramp(name, stock):
    """Exposed solder toe. Lift the jacket over the first resistor bank."""
    pos = ANCHOR[name][0]
    assert stock.awg == 24
    return (Axis(pos+.85*X+(stock.metal/2+.08)*Z, -X)
            .line(1.65).arc(Z, 1.45, np.deg2rad(38.)).line(.90))


def rise(name, stock):
    """Preform before tinning, with an axial jacket grip above the copper foot."""
    pos, d = ANCHOR[name]
    r = stock.metal*.5
    if name.startswith('Control.'):
        if name in ('Control.J7411.1', 'Control.J7412.1'):
            d = X  # pad is 2 along X, not Y
        edge, reach, radius, height = .85, 1.90, (1.32 if stock.awg == 22 else 1.20), 2.50
    elif '.R' in name:
        edge, reach, radius, height = 3.40, 3.25, (2.5 if stock.awg == 18 else 2.), 4.30
    else:
        d = -X  # keep both uprights clear of TS9413
        edge, reach, radius, height = 3.50, 3.50, 3.25, 5.60
    run = edge + reach - radius
    z0 = r+.08
    return (Axis(pos-edge*d+z0*Z, d).line(run).arc(Z, radius, pi/2)
            .line(height-z0-radius))


def lug(name):
    """Bare tail from far side of an Omron D3 eye to the insulated tangent."""
    pos, d = ANCHOR[name]
    ref = name.split('.')[0]
    eye = pos - d*1.10
    if ref in ('S90071', 'S90072'):
        # Run inboard. The B NO eye steers forward, away from the vent column.
        t = -X if ref == 'S90071' else X
        if name == 'S90071.3':
            t = unit(t-.65*Y)
        return Axis(eye-.78*t, t).line(2.10)
    side = X
    if ref in ('S9671', 'S9673'):
        side = -Z
    if ref in ('S9402', 'S9403', 'S9406', 'S9407', 'S9408'):
        side = Y
    return Axis(eye-.85*side, side).line(1.35).arc(d, .9, pi/2).line(1.05)


def lap(name, stock):
    """Tin after forming. Offset the bare toe down to a thin solder bond."""
    p, d = ANCHOR[name]
    # The two high-current feeds have transverse feet. The other laps
    # lie along X, with a short lead-in above the board edge.
    if name in ('Power.J7840.1', 'Power.J7841.1'):
        x = 114.15 if '7840' in name else 109.80
        d = Y
        tip = np.array([x, p[1]-2.25, p[2]])
        height, land, radius = 2.44, 6.10, 4.25
    else:
        tail = 1.55 if stock.awg == 18 else .85
        tip = p-tail*d
        height, land = .10+stock.od/2, 2.10+tail
        radius = {18: 2.25, 22: 1.45, 24: 1.20, 26: 1.00}[stock.awg]
    z0 = stock.metal*.5+.08
    angle = np.arccos(1.-(height-z0)/(2.*radius))
    flat = land - 2.*radius*np.sin(angle)
    assert flat >= (2.1 if stock.awg == 10 else 1.60)
    a = Axis(tip+z0*Z, d).line(flat).arc(Z, radius, angle)
    a.arc(d*np.sin(angle)-Z*np.cos(angle), radius, angle)
    assert abs(a.p[2]-p[2]-height) < .000001
    return a


def prepared(name, stock):
    p, d = ANCHOR[name]
    awg = stock.awg
    if name in PADS:
        if name in ('Power.J7840.1', 'Power.J7841.1') or p[0] == 20.50:
            a = lap(name, stock)
            post = awg == 10
            return End(name, a.p, a.t, 4. if post else 1.45, a.l,
                       'POST' if post else 'LAP', taper=0. if post else 3.)
        if name in RAMPS:
            a = ramp(name, stock)
            return End(name, a.p, a.t, 1.70, a.l, 'RAMP')
        a = rise(name, stock)
        return End(name, a.p, a.t, 3.5 if name.startswith('Control.') else 4.5, a.l, 'RISE')
    if name.startswith('JBAT2') or name.endswith(('.P1', '.P2')):
        return End(name, p, d, 1.40, 5.50, 'PP', 3.70)
    if name.startswith(('JA9105.S', 'J102.', 'J103.', 'JB9105.S')):
        assert awg == 24
        male = name.startswith('JB')
        return End(name, p, d, 2., 2.70, 'PIN' if male else 'SOCKET', 3.8 if male else 3.72)
    if name.startswith(('J1801.', 'J1802.')):
        return End(name, p+.5*d, d, 2.5, 2.70, 'CUP')
    if name.startswith('TS'):
        assert stock is F20
        return End(name, p, d, 2. if name == 'TS414.2' else 5., 0., 'F20', taper=3.)
    if name.startswith('B1401.'):
        assert stock is FAN
        return End(name, p, d, 6.30, 0., 'FAN', taper=6.65)
    if name.startswith('RT1401.'):
        # The bead tails enter a parallel sleeved splice. See sensor drawing.
        return End(name, p+7.65*Y+7.20*Z, Z, 2., 4., 'NTC')
    if name.startswith('S9400.'):
        assert awg == 22
        return End(name, p, d, .70, 6.50, 'STOP', taper=2.)
    if name.startswith('S9672.'):
        return End(name, p+.55*X+.70*d, d, 1.80, 3., 'BLADE')
    if name.startswith('S'):
        a = lug(name)
        return End(name, a.p, a.t, 1.80, a.l, 'EYE', taper=1.)
    if name.startswith('R'):
        return End(name, p+2.55*d, d, .82, 2.55, 'RH', 1.30)
    if name.startswith('FH'):
        # The deeper solder lug is FH501.1 but FH1101.2. Use the lower gland
        # correction registered with Station. The side tab is at 10 degrees.
        if p[2] == 67.:
            return End(name, p+4.2*d-1.45*Z, d, .45, 5.8, 'DEEP', 1.5, 3.)
        return End(name, p+8.7*d, d, .35, side_exit(name).l, 'SIDE', 1.5, 3.)
    raise KeyError((name, NET.get(name)))


def side_exit(pin):
    """Tinned upper lap and two reverse bends. Match the gland at Y62.20."""
    x = ANCHOR[pin][0][0]
    alpha = np.deg2rad(10.)
    t = np.cos(alpha)*Y+np.sin(alpha)*Z
    n = np.sin(alpha)*Y-np.cos(alpha)*Z
    z0 = 77.5+1.42/np.cos(alpha)-3.*np.tan(alpha)
    r, b = 4.12643944645, .663605239747
    a = Axis([x, 52., z0], t).line(4.40/np.cos(alpha)).arc(n, r, alpha+b)
    a.arc(np.sin(b)*Y+np.cos(b)*Z, r, b)
    assert np.linalg.norm(a.p-[x, 62.2, 77.5]) < 1e-6
    return a
