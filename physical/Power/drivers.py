"""Bias regulator, coil clamps and the short pulse test driver."""
from board import *


def install(d):
    test(d)
    regulator(d)
    coils(d)


def test(d):
    d.track('V12_LOCAL',F,.48,'U415.1',(27.8625,52.0625),'C415.1')
    d.track('V12_LOCAL',F,.55,'C415.1',(28.225,50.),'C416.1')
    d.via('V12_LOCAL',26.25,50.15)
    d.track('V12_LOCAL',F,.55,(26.25,50.15),(27.1,49.3),'C416.1')
    d.track('PGND',F,.55,'C415.2',(29.775,50.),'C416.2')
    d.via('PGND',31.475,51.7)
    d.track('PGND',F,.55,'C415.2',(31.475,51.7))
    d.via('PGND',30.1375,56.5)
    d.track('PGND',F,.44,'U415.5',(30.1375,56.5))
    d.track('TEST_RISE',F,.36,'R416.1',(26.55,54.),(27.05,54.5),'U415.2')
    d.track('TEST_FALL',F,.36,'R417.1',(26.55,56.),(27.1,55.45),'U415.3')
    d.track('TEST_G',F,.4,(19.325,54.),'R416.2','R417.2')
    d.track('PGND',F,.45,(20.8,56.5),(21.375,55.925),'R418.2')
    d.track('TEST_IN',F,.25,(30.1375,53.55),(33.5,53.55),'R97702.2')
    d.via('PGND',32.45,56.35)
    d.track('PGND',F,.36,(32.45,56.35),(33.475,55.325))


def regulator(d):
    # V10 is distributed from a short front crossbar between boot feeds.
    d.track('V10_AUX',F,.6,(83.9,40.8),(83.9,48.2))
    d.track('V10_AUX',F,.6,'TP8209.1',(83.9,44.5))
    d.track('V10_AUX',F,.75,'C510.1',(83.9,43.025))
    d.via('V10_AUX',83.9,43.025)
    d.via('V10_AUX',84.8,46.8)
    d.track('V10_AUX',F,.65,(83.9,46.8),(84.8,46.8))
    d.track('V10_AUX',B,.4,(83.9,43.025),(83.425,43.5),'R91705.1')
    d.track('V10_AUX',B,.30,'U8201.1',(84.325,45.65),'C91710.1')
    d.track('V10_AUX',B,.65,(83.475,46.8),(84.8,46.8))
    d.track('BG_FB',B,.24,'U8201.2',(84.8,45.),(84.5,44.7),(82.375,44.7),'R91705.2','R91706.1')
    d.via('PGND',84.85,39.)
    d.track('PGND',B,.3,'R91706.2',(84.,40.325),(84.,39.85),(84.85,39.))
    d.track('BIAS_OK',B,.24,'R8206.2',(85.,43.825),'U8201.3')
    d.track('GATE_EN',B,.24,'U8201.4',(87.475,42.3),'R91701.2')
    d.track('GATE_EN',B,.24,'R91701.2',(87.35,41.825),'R91702.1')
    d.track('BG_IN',B,.30,'U8201.6',(87.475,47.275))
    d.track('BG_IN',B,.55,'D8201.1',(90.25,44.5),(87.475,47.275),(87.475,48.025))
    for x,y in [(86.5,43.55),(86.5,46.45),(88.4,45.),(89.65,50.975),(81.75,46.5)]:
        d.via('PGND',x,y)
    d.track('PGND',B,.48,(86.5,43.55),(86.5,46.45))
    d.track('PGND',B,.30,'U8201.7',(88.4,45.))
    d.track('PGND',B,.55,'C91706.2',(89.65,50.975))
    d.track('PGND',B,.55,'C91710.2',(81.75,46.5))


def coils(d):
    d.track('V12_LOCAL',B,.65,'K402.1',(6.35,74.65),'D8101.1')
    d.track('V12_LOCAL',B,.65,'D8101.1',(12.325,74.65),'C8102.1')
    d.track('BYP_K',B,.65,'K402.8','Q8101.3')
    d.track('BYP_K',B,.65,(9.75,68.75),'D8101.2')
    d.track('V12_LOCAL',B,.65,'D8102.1','K501.3',(107.5,55.975),'C8101.1')
    d.track('OUT_K_LOW',B,.65,'D8102.2','K501.4','Q8102.3')
    for i in (0,1):
        q = f'Q810{i+1}'
        t = 'R97701' if not i else 'R90188'
        d.track(f'COIL_G{i}',B,.3,q+'.1',t+'.2')
        x,y = d.point(q+'.2')
        d.track('PGND',B,.4,(x,y),(d.point(f'R811{i}.2')[0],y))
    # The coil and pulse-driver branch has a solid adjacent return plane.
    d.track('V12_LOCAL',B,.6,'D8102.1',(100.75,64.85),(97.75,67.85),
            (97.75,73.75),(95.1,76.4),(36.25,76.4),(31.85,72.),
            (14.975,72.),'C8102.1')
    d.via('V12_LOCAL',22.,72.)
    d.track('V12_LOCAL',I3,.5,(22.,72.),(22.,65.25),(26.25,61.),(26.25,50.15))
