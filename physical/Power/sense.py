"""Kelvin pickups and controller current-input filtering."""
from board import *


def install(d):
    harness(d)
    for phase in (1, 2):
        dy = 39.*(phase-1)
        shunt = 'R59' + str(phase)
        pin = f'U580{phase}'
        rc = f'58{phase}'
        phase_id = phase + 4
        # Take an independent track from each small sense land to its
        # own via. Each tap feeds both the INA241 and a protected controller
        # input. Keep the two force lands distinct from both Kelvin paths.
        for side in (0, 1):
            net = f'{"BA"[side]}{phase}_K'
            pad = f'{shunt}.{2+side}'
            r = f'R{rc}{side}'
            v = (36.3 + 4.4*side, 20.05 + .75*side + dy)
            d.via(net, *v)
            if side:
                d.track(net, F, .24, pad, v)
                d.track(net, B, .24, v, (39.8, 21.7+dy))
            else:
                d.track(net, F, .24, pad, (35.55, 20.8+dy), v)
                d.track(net, B, .24, v, (37.2, 20.95+dy), r+'.1')
            # A straight path intersects each filter capacitor pad.
            d.track(None, B, .24, r+'.2', f'{pin}.{1 if side else 8}')
            final = f'R{phase_id}7{2-side}'
            if phase == 1:
                lane = [[(44.35,20.05),(49.2,24.9),(62.8,24.9),(65,27.1)],
                        [(44.25,20.8),(48.95,25.5),(61.4,25.5),(63,27.1)]]
            else:
                lane = [[(44.4,59.05),(48.25,55.2),(58.3,55.2),(65,61.9)],
                        [(44.5,59.8),(48.5,55.8),(56.9,55.8),(63,61.9)]]
            # Keep on one inner layer shielded by PGND, including below
            # the inductor body. Neither trace passes through a switch pour.
            d.track(net, I3, .24, v, *lane[side])
            end = lane[side][-1]
            d.via(net, *end)
            d.track(net, B, .24, end, final+'.1')

        # RC, antiparallel clamps and differential capacitor rows.
        # D512/3 and D612/3 are arranged in opposite orientations.
        def point(x, y):
            return x, (89.-y if phase == 2 else y)

        for side in (0,1):
            name = f'R{phase_id}7{1+side}'
            n = d.n(name+'.2')
            x = 63 + 2*side
            z = 63.4 + 1.2*side
            v = point(z,38.70)
            d.via(n,*v)
            d.track(n, B, .24, name+'.2', point(x,38.3), v)
            lead = 63.75+.5*side
            d.track(n, F, .24, v, point(lead,39.05), point(lead,40.25))
            if side:
                d.track(n, F, .24, point(z,37.275), v)
            else:
                d.track(n, F, .24, point(62.75,37.275), point(z,37.925), v)
        # Two common-mode capacitor returns join on AGND only.
        d.track('AGND', F, .36, f'C{phase_id}22.2', f'C{phase_id}23.2')
        # The space between the pads is intentionally too small for a via.
        v = point(61.6,35.725)
        d.via('AGND', *v)
        d.track('AGND', F, .36, f'C{phase_id}22.2', v)


def harness(d):
    """Both four-terminal export pairs stay on In3 between end vias."""
    pairs = [
        ('SNS_HI','R9670.2','J7819.1',
         [(26.15,87.875),(27.8,86.225),(27.8,37.75),(29.9,35.65),
          (29.9,22.65),(50.7,1.85),(91.3,1.85),(93.8,4.35)]),
        ('SNS_LO','R9670.4','J7820.1',
         [(22.365,83.05),(23.765,84.45),(26.35,84.45),(27.2,83.6),
          (27.2,37.5),(29.3,35.4),(29.3,22.4),(50.45,1.25),
          (93.5,1.25),(96.6,4.35)]),
        ('OUT_KP','R502.2','J7821.1',
         [(110.95,83.73),(110.4,83.18),(110.4,15.35),(99.4,4.35)]),
        ('OUT_KN','R502.4','J7822.1',
         [(112.25,86.27),(112.25,82.),(111.,80.75),(111.,15.1),
          (102.2,6.3),(102.2,4.35)]),
    ]
    for n,shunt,wire,pts in pairs:
        d.via(n,*pts[0])
        d.via(n,*pts[-1])
        d.track(n,F,.24,shunt,pts[0])
        d.track(n,I3,.24,*pts)
        d.track(n,F,.24,pts[-1],wire)
