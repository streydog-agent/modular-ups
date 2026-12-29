"""Short phase drive and local supply routes, paired to source or return."""
from board import *


def install(d):
    for phase in (1, 2):
        sy = 32. if phase == 1 else 57.
        c = phase + 4
        suffix = '' if phase == 1 else '2'
        sw = f'SW{phase}'
        ho = f'HO{phase}'
        lo = f'LO{phase}'

        def p(x, y):
            return (x, y if phase==1 else 89-y)

        # Driver breakout. Narrow only at the 0.50 pitch controller.
        a, b, c0 = p(72.25,41.05), p(72.15,42.75), p(72.7,43.5)
        d.via(sw,*a)
        d.via(ho,*b)
        d.via(lo,*c0)
        d.track(sw,F,.24, p(70.75,41.75), p(71.55,41.75), a)
        d.track(sw,F,.45, a, p(73.25,40.05), p(73.75,40.05))
        d.track(ho,F,.27, p(70.75,42.75), b)
        d.track(lo,F,.27, p(70.75,43.75), p(72.45,43.75), c0)
        d.track(f'HB{phase}',F,.24, p(70.75,42.25), p(71.7,42.25), p(72,41.95), p(73.75,41.95))
        d.track(f'HB{phase}',F,.6, p(73.75,41.95), p(75.1,41.95), p(76.25,40.8), p(77.15,40.8))
        d.track('BOOT_R'+suffix,F,.6, p(79.525,40.8), p(82.0875,40.8))

        # In2 faces the uninterrupted In1 PGND reference. Separate Kelvin
        # return to Qx03 S. No thick SW pour extends back to U501.
        s, h, l = (76.25, sy-4.0), p(79.4,33.35), p(81.6,33.35)
        d.via(sw,*s)
        d.via(ho,*h)
        d.via(lo,*l)
        if phase==1:
            d.track(sw,I2,.40, a, (76.25,37.05), s)
            d.track(ho,I2,.40, b, (77.1,37.8), (77.1,35.65), h)
        else:
            d.track(sw,I2,.40, a, (76.25,51.95), s)
            d.track(ho,I2,.40, b, (77.1,51.2), (77.1,53.35), h)
        d.track(lo,I2,.40, c0, p(81.6,34.6), l)
        d.track(sw,F,.5, s, (77.675,sy-4.0))
        d.track(ho,F,.46, h, (79.4,sy))
        d.track(lo,F,.46, l, (81.6,sy))

        # Series gates on top, bleeds directly below. Via between
        # component lands with explicit clearance to each mask opening.
        for name,x,sgn in [('GH'+suffix,77.675,-1),('GL'+suffix,83.325,1)]:
            gy = sy+sgn*1.5
            d.via(name,x,gy)
            d.track(name,F,.46,(x,sy),(x,sy+sgn*2.595))
            d.track(name,B,.36,(x,gy),(x,sy+sgn*2.8375))
        d.track(sw,B,.4,s,(76.9125,sy-4.6625),(77.5,sy-4.6625))
        d.via('PGND',84.75,sy+4.65)
        d.track('PGND',B,.45,(83.5,sy+4.65),(84.75,sy+4.65))

    # Split local VCC and PGND rows connect adjacent controller pins to
    # the 0603 bypasses first, then the 1206 reservoir.
    for n,y,z,pad in [('V10_AUX',44.25,43.725,1),('PGND',44.75,45.275,2)]:
        d.track(n,F,.3,(70.75,y),(73.075,y),(73.6,z))
        d.track(n,F,.65,(73.6,z),(77.55,z),(78.25,z+(-.7 if pad==1 else .7)))
    d.via('PGND',74.75,45.275)
    d.via('PGND',76.8,45.275)

    # The pad-49 mask and paste opening is 4.6 mm square. Holes sit
    # under intact mask in the peripheral 6.5 mm square copper land.
    for i in range(5):
        delta = (i-2)*1.425
        for a in (-2.85,2.85):
            d.via('PGND',66.5+delta,44.5+a)
            if i in (1,3):
                d.via('PGND',66.5+a,44.5+delta)
    d.track('PGND', F, .30, 'U501.18',(69.5,44.75))
    d.track('PGND', B, .48, 'R529.2',(69.825,45.45),(69.35,45.925))
    d.track('AGND', B, .60, 'R529.1',(60.375,44.5),(59.9,44.975))
    d.via('AGND',59.9,44.975)
    d.via('AGND',60.,46.75)
    d.track('AGND', F, .25, 'U501.44',(60.175,45.25),(59.9,44.975))
    d.track('AGND', F, .25, 'U501.46',(60.5,46.25),(60.,46.75))
    d.track('ISETA', F, .24, 'U501.45',(59.575,45.75),'C601.1')
