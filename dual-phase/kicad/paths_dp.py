# Switch-node and gate-current paths. Keep the high-side bootstrap capacitors next to U501.
for sw,sign,hb,ho,lo,g in [('SW1',1,'HB1','HO1','LO1','D511'),('SW2',-1,'HB2','HO2','LO2','D611')]:
    def m(x,y):return (43+sign*(x-43),y)
    trace(sw,B,.26,m(40.25,19.25),m(40.25,20.025),m(39.745,20.53),m(39.42,20.53),m(38.4,21.55))
    trace(hb,B,.26,m(40.75,19.25),m(40.75,20.16),m(40.3,20.89))
    trace(hb,B,.45,m(40.3,20.89),m(40.3,21.55),m(40.3,22.5),pin(g,1))
    trace(ho,B,.26,m(41.25,19.25),m(41.25,20.32),m(41.25,20.57))
    via(ho,*m(41.25,20.57))
    trace(lo,B,.26,m(42.25,19.25),m(42.25,20.4),m(42.05,20.6))
    via(lo,*m(42.05,20.6))
    trace('BOOT_R' if sign==1 else 'BOOT_R2',B,.42,pin('R511' if sign==1 else 'R621',2),pin(g,2))
trace('V10_AUX',B,.26,(42.75,19.25),(42.75,21.02),(42.225,21.545))
trace('V10_AUX',B,.52,(42.225,21.545),pin('C518',1),(42.225,22.7),(41.525,23.4),pin('C510',1),(41.525,26.35),pin('C527',1))
trace('PGND',B,.26,(43.25,19.25),(43.25,21.02),(43.775,21.545))
trace('PGND',B,.52,(43.775,21.545),pin('C518',2),(43.775,22.7),(44.475,23.4),pin('C510',2),(44.475,25.95),pin('C527',2))
trace('PGND',B,.46,(44.475,25.95),(45.925,25.95),pin('R529',2))
trace('HO1',F,.48,(41.25,20.57),(41.25,22.125),(40.625,22.75),pin('R513',1))
trace('LO1',F,.46,(42.05,20.6),(42.05,21.5),(43.6,23.05),(49,23.05),(49.325,23.375),pin('R512',1))
trace('HO2',S,.46,(44.75,20.57),(45.43,21.3),(56.525,21.3),(57.625,22.65))
via('HO2',57.625,22.65,.7,.3)
trace('HO2',F,.48,(57.625,22.65),pin('R613',1))
trace('LO2',F,.46,(43.95,20.6),(43.95,21.15),(44.47,21.67),(52.9,21.67),(56.2,18.37),(60.46,18.37),(66.325,24.235),pin('R612',1))
trace('SW1',B,.42,(38.4,21.55),(37.3,21.55));via('SW1',37.3,21.55,.7,.3)
trace('SW1',P,.52,(37.3,21.55),(42,26.25),(42,29.4))
trace('SW2',B,.44,(47.6,21.55),(56.48,21.55),(57.53,20.5),(59.55,20.5))
# Tightly coupled, mirror-image conditioned sense pairs across the controller.
for sign,a,bb in [(1,'CSA_PROT','CSB_PROT'),(-1,'CSA2_PROT','CSB2_PROT')]:
    def m(x,y):return (43+sign*(x-43),y)
    trace(a,B,.24,m(38.75,12.25),m(37.3,12.25),m(36.725,11.675),m(35.55,11.675),m(33.94,11.675),m(33.6,11.335),m(31.6,11.335))
    trace(bb,B,.24,m(38.75,12.75),m(37.3,12.75),m(36.825,13.225),m(35.55,13.225),m(33.94,13.225),m(33.6,13.565),m(31.6,13.565))
    trace(a,B,.22,m(35.55,11.675),m(34.775,10.9),m(34.775,10.02))
    trace(bb,B,.22,m(33.6,13.565),(32.05,13.565) if sign==1 else m(33.375,13.79),pin('C523' if sign==1 else 'C623',1))
trace('CSA_PROT',B,.23,(31.6,11.335),(30.24,11.335),pin('R571',2))
trace('CSB_PROT',B,.23,(31.6,13.565),pin('R572',2))
trace('A2_K',F,.24,pin('R592',3),(55.1,10.8),(53.175,8.875),pin('R671',1))
trace('B2_K',F,.24,pin('R592',2),(49.7,10.6),pin('R672',1))
# Controller bulk return and launch on the local star, away from the bypass lands.
# One differential pair enters through the front, the handed pair through the rear.
trace('A1_K',F,.3,pin('R591',3),(27.1,17.2),(27.42,16.88),(27.42,12.68))
trace('B1_K',F,.3,pin('R591',2),(31.9,17.2),(30.6,15.9),(28.75,15.9),(28.85,14.73))
via('A1_K',27.42,12.68);via('B1_K',28.85,14.73)
trace('A1_K',B,.24,(27.42,12.68),(27.32,12.58),(27.32,12.3),(27.87,11.75),pin('R571',1))
trace('B1_K',B,.24,(28.85,14.73),(28.175,14.025),pin('R572',1))
trace('CSA2_PROT',F,.23,pin('R671',2),(51.48,7.225),(51.48,9.4),(53.48,11.4),(53.48,12.42))
trace('CSB2_PROT',F,.23,pin('R672',2),(50.75,7.225),(50.75,9.78),(52.32,11.47),(52.32,12.42))
via('CSA2_PROT',53.48,12.42);via('CSB2_PROT',52.32,12.42)
trace('CSA2_PROT',B,.22,(53.48,12.42),(53.48,11.335))
trace('CSB2_PROT',B,.22,(52.32,12.42),pin('D613',1))
# Committed signal paths, including three hand-adjusted UVLO/OVP/ramp escape vias.
# Coordinates in 50 µm units. The first layer index is B, then F, In3, In2.
# Distinct layer numbers denote a full through via. No blind vias on Power.
for row in (HERE/'Routes.txt').read_text().splitlines():
    n,*pts=row.split()
    a,x,y,c,u,v=map(int,pts)
    if a!=c:
        assert x==u and y==v
        via(n,x/20,y/20)
    else:trace(n,[B,F,S,P][a],.2,(x/20,y/20),(u/20,v/20))
