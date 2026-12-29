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
