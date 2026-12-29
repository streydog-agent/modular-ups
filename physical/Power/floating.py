"""The two switched resistor branches. Only the matching source is local zero."""
from board import *
from plates import keepout, plate, matrix


def install(d):
    for i in (0,1):
        letter = 'AB'[i]

        def p(x,y):
            return (159.2-x,106.-y) if i else (x,y)

        def route(n,width,*pts):
            d.track(n,B,width,*(p(*point) for point in pts))

        def via(n,x,y):
            d.via(n,*p(x,y))

        def local(n,width,*pts):
            route(letter+'_'+n,width,*pts)

        def pour(n,l,points):
            plate(d,letter+'_'+n,[l],[p(*pt) for pt in points],
                  priority=40,gap=.4,neck=.3)

        # No copper of any kind under the moulded DWZ body. This is
        # functional isolation. It confers no equipment safety rating.
        keepout(d,[p(*q) for q in rect(10.4,20.95,18.1,27.05)],
                f'U{90137+i} body')
        route('V3V3',.5,(3.,23.375),(8.8,23.375))
        route('PGND',.5,(3.,21.825),(6.95,21.825),(7.22,22.095),(8.8,22.095))
        via('PGND',10.25,19.5)
        route('PGND',.48,(8.8,22.095),(8.8,20.95),(10.25,19.5))
        route('PX'+letter,.25,(8.8,24.635),(6.965,24.635),(5.6,26.))
        local('EN',.25,(8.8,25.905),(8.8,29.575),(10.45,31.225),(11.05,31.225))

        # Primary bypasses are parallel. The stacked secondary bank has
        # a clear middle channel for VDDM, without any signal transition.
        local('SRC',.55,(19.7,22.095),(19.7,19.4),(21.,19.4),
              (23.525,16.875),(23.525,16.))
        local('MID',.4,(19.7,23.365),(20.75,23.365),(21.6,22.515),
              (21.6,20.15),(22.375,19.375),(29.375,19.375))
        local('MID',.7,(29.375,16.),(29.375,22.75))
        local('HIGH',.5,(19.7,24.635),(22.7,24.635),(23.525,23.81),(23.525,22.75))
        local('DRV',.4,(19.7,25.905),(19.7,28.175),(18.7,29.175),(16.2,29.175))
        local('G1',.4,(18.7,30.825),(18.7,33.675))
        local('G1',.4,(18.7,33.095),(20.375,33.095))
        local('G2',.35,(16.2,30.825),(17.35,31.975),(17.35,34.175),
              (16.2,35.325),(14.62,36.905))
        # Kelvin return between U90137/8.5 and the matching common sources.
        # The two groups never share a conductor or thermal stitching via.
        for x,y in [(19.7,19.4),(21.,19.4),(14.15,32.05),(15.35,32.05),
                    (17.55,35.75),(17.55,37.05),(19.35,37.85),(20.65,37.85)]:
            via(letter+'_SRC',x,y)
        pour('SRC',B,[(13.75,31.75),(15.9,31.75),(16.8,32.65),
             (16.8,34.25),(15.55,35.5),(15.55,36.1),(13.75,36.1)])
        pour('SRC',B,[(17.,35.25),(18.05,34.2),(21.15,34.2),(21.15,38.3),(17.,38.3)])
        pour('SRC',I2 if i else I3,[(18.6,18.65),(21.75,18.65),(21.75,38.5),
             (16.25,38.5),(13.55,35.8),(13.55,31.25),(18.6,26.2)])

    # Input chassis precharge resistor return. The output mirror lands
    # on R503 and R504, included with the relay and shunt in plates.py.
    plate(d,'PRE_R',[F],[(1.,20.),(10.,20.),(10.,26.),(6.,30.),
          (6.,31.5),(1.,31.5)],priority=41)
    plate(d,'PRE_R',[B],[(1.5,29.5),(6.,29.5),(9.,32.5),(13.5,32.5),
          (13.5,38.),(7.,38.),(1.5,32.5)],priority=41)
    matrix(d,'PRE_R',[2.25,3.55,4.85],[30.5])
