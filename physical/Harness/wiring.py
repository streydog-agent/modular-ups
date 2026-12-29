"""One station, from fixed connector to fixed connector, no detachable jaw stock."""
import numpy as np
from terminals import NET, NETS, WIRE, FAN, F20, OLDER, X, Y, Z
from preparations import End, prepared
from stations import run, basic
from forming import Axis


def straight(a, b):
    return Axis(a.p, a.t).line((b.p-a.p) @ a.t)


def terminal(pin, p, d, method, strip, straight=1.5, inside=0.):
    return End(pin, np.array(p, dtype=float), d, straight, strip, method, inside)


def branch():
    # Separate J104 pins. The narrow link is captive between the socket pods
    # and the front rail. The return test point sits on the intact W9603 wire.
    for mark, pin, x in [('W9515', 'FH501.2', 26.50), ('W9516', 'FH1101.1', 51.50)]:
        eye = terminal('J104.1', (x, 64.60, 77.5), -Y, 'LINK', 4.80, .35)
        yield run(mark, 'BUS_TAP', 14, pin, eye, straight)
    for n, y, k, mark in [('P1', 119., 'J7844', 'TAP1'), ('P2', 134., 'J554', 'W9603')]:
        weld = terminal('W9601.'+n, (70.60, y, 70.30), X, 'TEE', 10.)
        yield run(mark, n, 14, weld, 'Power.'+k+'.1')


# Seven individually terminated wires on one insulated strip.
WET = [
    ('Control.J7642.1', 24, 64., 1),
    ('S9685.1', 24, 67., 1),
    ('S9402.1', 24, 70., 1),
    ('S9400.11', 22, 73., 1),
    ('S9401.1', 24, 64., -1),
    ('S9407.1', 24, 67., -1),
    ('S9404.1', 24, 70., -1)
]


def panel():
    for i, (pin, awg, z, sign) in enumerate(WET):
        slot = terminal('Wet.'+str(i+1), (83.60, 38.0+sign*5.0, z), sign*Y, 'WET', 3.75)
        yield run('WET'+str(i+1), 'WET', awg, pin, slot)


def direct():
    for group, ends in NETS.items():
        if len(ends) != 2 or group.startswith(('JBAT_', 'BR_')) and group != 'BR_CLEAR':
            continue
        a, b = sorted(ends)
        if a.startswith(('Control.', 'Power.')):
            a, b = b, a
        if group.startswith('RH_'):
            stock = 18 if group.startswith('RH_R415') else 20
        elif group in ('MOTOR', 'MOTOR_N'):
            stock = FAN
        elif group in ('PANEL_N', 'INPUT_LOSS'):
            stock = 22
        elif group == 'LOCAL_NC':
            # This link joins one field tail from STOP .12 and one moulded
            # thermostat tail. Keep the larger occupied envelope until spliced.
            b = prepared(b, F20)
            a = prepared(a, WIRE[22])
            stock = F20
        elif a.startswith('TS'):
            stock = F20
        else:
            stock = int(OLDER[group]['AWG'])
        yield run(group, group, stock, a, b)


def all_wires():
    yield from basic()
    yield from branch()
    yield from panel()
    yield from direct()
    yield from signals()
    yield from key_sensor()
    yield from park()


def trunk(a, b):
    """Seam conductors. S bends leave the through strands intact at the tap."""
    from stations import shift
    axis = shift(Axis(a.p, X).line(5.), Z, 8., 2.50)
    axis.line(b.p[0]+a.p[0]-2.*axis.p[0])
    return shift(axis, -Z, 8., 2.50).line(5.)


def signal_lap(point, d, toward):
    """The free jacket centres are 1.80 apart. The parallel solder lap is 4.0."""
    from stations import shift
    return shift(Axis(point, d).line(.60), toward, 1.32, 1.11).line(4.)


def signals():
    for i, group, land in ((1, 'CANH', 'J7403'), (2, 'CANL', 'J7402'),
                           (3, 'LOAD_EN', 'J2611'), (4, 'LOAD_RET', 'J2613'),
                           (8, 'INTERLOCK_R', 'J90071')):
        n = 'S'+str(i)
        spine = run(n, group, 24, 'JA9105.'+n, 'JB9105.'+n, trunk)
        yield spine
        z = spine.a.p[2]+2.50
        p = np.array([69., 150.80 if i == 8 else 144.20, z])
        core = signal_lap(p, -X, -Y if i == 8 else Y)
        yield run(n+'T', group, 24, terminal(n+'.Tap', p, X, 'SPLIT', core.l, 2.),
                  'Control.'+land+'.1')


def key_sensor():
    group = 'INTERLOCK_B'
    # Two virtual tangent stations on one unbroken S7 insulated core.
    # Cut once through S7A, the straight window and S7B.
    mid0 = terminal('S7.WinA', (88.90, 107., 64.80), -Y, 'THROUGH', 0., .8)
    mid1 = terminal('S7.WinB', (88.90, 119., 64.80), Y, 'THROUGH', 0., .8)
    yield run('S7A', group, 24, 'S90071.1', mid0)
    yield run('S7B', group, 24, mid1, 'JB9105.S7')
    p = np.array([87.10, 118.55, 64.80])
    core = signal_lap(p, -Y, X)
    yield run('S7T', group, 24, terminal('S7.Tap', p, Y, 'SPLIT', core.l, 2.),
              'Control.J90070.1')


def park():
    for i, z in ((3, 21.), (4, 22.40)):
        name = 'PARK_'+str(i)
        stop = terminal('FanSeal.'+str(i), (93., 198., z), -X, 'PARK', 0.)
        yield run(name, name, FAN, 'B1401.'+str(i), stop, straight)
