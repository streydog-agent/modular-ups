"""Solid power landings and returns. All thermal barrels are ordinary PTH."""
from board import *
import math


def reserve(d, x, y, radius, name):
    # Insulated washer area. Circumscribe a regular 24-gon round the washer.
    r = radius / math.cos(math.pi/24)
    points = [(round(x+r*math.cos(i*math.pi/12),6), round(y+r*math.sin(i*math.pi/12),6))
              for i in range(24)]
    keepout(d,points,name)


def keepout(d,points,name,*,pads=False):
    area = pcb.ZONE(d.board)
    area.SetIsRuleArea(True)
    area.SetZoneName(name)
    layers = pcb.LSET()
    for layer in CU:
        layers.AddLayer(layer)
    area.SetLayerSet(layers)
    area.SetDoNotAllowTracks(True)
    area.SetDoNotAllowVias(True)
    area.SetDoNotAllowPads(pads)
    area.SetDoNotAllowFootprints(False)
    area.SetDoNotAllowCopperPour(True)
    outline = area.Outline()
    outline.NewOutline()
    for x, y in points:
        outline.Append(mm(x),mm(y))
    d.board.Add(area)
    d.blocks.append(('', [F,B,I2,I3], points, .15, True))


def plate(d, net, layers, pts, *, priority=10, gap=.35, neck=.50, protect=True, vias=False, label=''):
    for layer in layers:
        d.polygon(net, layer, pts, gap=gap, priority=priority, neck=neck,
                  name=label or net, block=protect, vias=vias)


def matrix(d, net, xs, ys, size=.75, drill=.35):
    for x in xs:
        for y in ys:
            d.via(net,x,y,size,drill)


def base(d):
    for ref,(x,y) in MOUNTS.items():
        reserve(d,x,y,3.65,ref+' washer')
    reserve(d,102.9,14.4,3.80,'U9652 post')
    reserve(d,150.1,40.6,3.80,'U9652 post')
    # Omron G9EJH-1-P-E, p4. The 3 × 6 underside metal is 9 mm toward
    # the contact end. Blank all six layers with an extra 1 mm, including
    # chamfers tangent to the 1 mm corner arcs. The two 3 mm contact
    # lands flank the keepout, so a square-cornered rectangle would clip.
    k=d.f['K501']
    assert abs(k.GetOrientationDegrees())==180 and not k.IsFlipped()
    x,y=xy(k.GetPosition())
    gap=2**.5-1
    keepout(d,[(x+9+a,y+b) for a,b in [
        (-1.5-gap,-4.),(1.5+gap,-4.),(2.5,-3.-gap),(2.5,3.+gap),
        (1.5+gap,4.),(-1.5-gap,4.),(-2.5,3.+gap),(-2.5,-3.-gap)]],
        'K501 charged metal / Omron G9EJH p4',pads=True)
    full = rect(.5,.5,159.5,99.5)
    plate(d, 'PGND', [I1,I4], full, priority=1, gap=.30, neck=.30,
          protect=False, label='PGND return')
    plate(d, 'PGND', [F,I2,I3,B], full, priority=1, gap=.32, neck=.38,
          protect=False, label='PGND spreader')
    agnd = [(47.,6.),(48.,5.),(64.,5.),(66.,7.),(66.,16.),
            (61.5,20.5),(61.5,29.5),(63.,31.),(68.5,31.),
            (72.,34.5),(72.,54.5),(68.5,58.),(52.,58.),
            (48.,54.),(48.,34.),(51.,31.),(55.,31.),(57.5,28.5),
            (57.5,20.5),(55.,18.),(48.,18.),(47.,17.)]
    plate(d,'AGND',[I2],agnd,priority=4,gap=.30,neck=.35)
    d.rails.append(('AGND',agnd))


def jaw(d):
    # Main current enters R9670 in line with its wide pad. Its two Kelvin
    # lands are independently routed. No thermal spokes on force contacts.
    land = [(19.,85.),(20.,84.),(25.5,84.),(27.,85.5),(27.,98.),
            (26.,99.),(19.,99.),(18.,98.),(18.,90.),(19.,89.)]
    plate(d,'PORT_P',[F,I2,I3,B],land,priority=15)
    matrix(d,'PORT_P',[19.5,26.5],[90.+1.3*k for k in range(7)])
    matrix(d,'PORT_P',[21.2],[85.4,86.5,87.6,88.7],.80,.40)
    matrix(d,'PORT_P',[22.6,23.9],[89.35])
    matrix(d,'PGND',[11.5,18.4],[90.+1.3*k for k in range(7)])
    matrix(d,'PGND',[13.,14.3,15.6,16.9],[89.1])
    supply = [(20.5,66.),(21.5,65.),(26.,65.),(27.,66.),(27.,80.),
              (28.,81.),(30.,81.),(31.25,82.25),(31.25,84.5),(30.,85.75),
              (26.5,85.75),(24.75,84.),(20.5,84.),(19.5,83.),(19.5,67.)]
    plate(d,'BAT_F',[F,I2,I3],supply,priority=16)
    matrix(d,'BAT_F',[23.25,24.55,25.85],[78.3,79.6])
    matrix(d,'BAT_F',[26.1],[80.3,81.4,82.5,83.6],.80,.40)
    # Keep the shunt Kelvin pair on its own In3 strip. The contact end
    # also uses the back face to reach both rows of the force bank.
    plate(d,'BAT_F',[B],[(19.5,74.),(20.25,73.25),(26.25,73.25),
          (27.,74.),(27.,83.25),(26.25,84.),(20.25,84.),(19.5,83.25)],priority=16)
    matrix(d,'BAT_F',[23.,26.45],[75.6,76.9])
    # A low current branch after the battery shunt feeds the input
    # precharge pair. Its thermal drain is on the reverse side.
    plate(d,'BAT_F',[I2],[(18.,31.),(26.,31.),(28.,33.),(28.,38.),
          (24.,42.),(24.,67.),(20.,71.),(18.,69.)],priority=16)
    plate(d,'BAT_F',[B],[(21.3,31.),(26.,31.),(28.,33.),(28.,38.),
          (24.,42.),(20.,42.),(20.,39.),(21.3,37.7)],priority=16)
    matrix(d,'BAT_F',[20.75,22.05],[40.35,41.65])

    after = [(28.,65.),(32.,65.),(34.5,67.5),(34.5,75.75),(35.5,76.75),
             (44.75,76.75),(45.5,77.5),(45.5,83.),(46.5,84.),
             (46.5,92.),(45.5,93.),(34.,93.),(31.5,90.5),(31.5,81.9),
             (27.5,77.9),(27.5,65.5)]
    plate(d,'LV_IN',[F,I2,I3],after,priority=17)
    matrix(d,'LV_IN',[31.55],[75.6,76.9])
    matrix(d,'LV_IN',[29.1,30.4],[74.45,78.05])
    matrix(d,'LV_IN',[36.25,45.75],[85.,86.3,87.6,88.9])
    matrix(d,'LV_IN',[38.,39.3,40.6,41.9,43.2,44.5],[84.75])
    # Top-side soak resistor R414 returns to this relay's output only.
    pre = [(1.,32.),(9.5,32.),(13.,35.5),(13.,61.5),
           (16.,64.5),(16.,68.),(14.,68.),(9.,63.),(9.,40.),
           (8.,39.),(1.,39.)]
    plate(d,'LV_IN',[I3],pre,priority=17)
    plate(d,'LV_IN',[B],[(12.5,64.),(28.25,64.),(31.5,67.25),
          (31.5,70.5),(29.,70.5),(25.,66.5),(12.5,66.5)],priority=17)
    matrix(d,'LV_IN',[13.,14.35,15.7],[65.25])
    matrix(d,'LV_IN',[3.,4.5,6.,7.5],[38.4])
    plate(d,'LV_IN',[F],[(1.,32.),(9.5,32.),(10.5,33.),
          (10.5,38.),(9.5,39.),(1.,39.)],priority=17)

    d.via('BAT_F',31.,82.15)
    d.track('BAT_F',B,.24,(31.,82.15),(31.30,82.45),'R312.1')
    matrix(d,'L_IN',[28.6,29.8],[45.1])
    d.track('L_IN',B,.24,(29.8,45.1),'R315.1')

    # Removable test connection JP401 stays open on both sides. Pad 2
    # feeds the split phases and the two local surge clamps.
    cut = [(43.,63.),(47.,67.),(47.,75.),(49.,77.),(53.,77.),
           (53.,84.),(48.,84.),(46.,82.),(46.,77.),(45.,76.),(36.5,76.),
           (35.5,75.),(35.5,68.),(34.,66.5),(29.,66.5),(28.5,66.),(28.5,62.)]
    trunk = [(21.,20.),(30.,11.),(30.,8.5),(31.,7.5),(37.,7.5),
             (38.,8.5),(38.,29.),(40.,31.),(40.,60.)] + cut + [
             (24.,62.),(23.,61.),(23.,58.75),(24.25,57.5),(33.5,57.5),
             (34.5,56.5),(34.5,48.),(33.25,46.75),(24.25,46.75),
             (20.,51.),(1.,51.),(1.,45.),(20.,45.),(21.,44.)]
    plate(d,'L_IN',[F],trunk,priority=20,neck=.65)
    backbone = [(27.,21.),(30.,18.),(40.,18.),(40.,60.)] + cut + [
                (26.,59.5),(26.,44.),(22.,40.),(22.,26.)]
    plate(d,'L_IN',[I3],backbone,priority=20)
    inner = [(30.,9.),(38.,9.),(40.,11.),(40.,60.)] + cut + [
             (26.,59.5),(26.,42.),(29.,39.),(29.,10.)]
    plate(d,'L_IN',[I2],inner,priority=20)
    matrix(d,'L_IN',[36.25,45.75],[70.,71.3,72.6,73.9])
    matrix(d,'L_IN',[41.25,42.55,43.85],[68.75])
    matrix(d,'L_IN',[38.,39.3,40.6,41.9,43.2,44.5],[75.4])
    for y in [24.85,63.85]:
        matrix(d,'L_IN',[31.1,32.4],[y-1.95,y-.65,y+.65,y+1.95])
    matrix(d,'L_IN',[32.,33.3,34.6,35.9],[14.5])
    matrix(d,'PGND',[41.,42.3,43.6,44.9],[14.5])
    matrix(d,'L_IN',[47.5,48.8,50.1,51.4],[77.5])
    matrix(d,'PGND',[56.5,57.8,59.1,60.4],[77.5])
    matrix(d,'PGND',[29.975],[62.35])
    d.track('PGND',F,.75,'C551.2',(29.975,62.35))
    matrix(d,'L_IN',[32.95],[32.5,33.8,35.1,36.4,37.7,39.,40.3,42.9,44.2,45.5])
    matrix(d,'PGND',[16.5,17.8,19.1],[40.5])
    matrix(d,'PGND',[20.25,21.55],[31.7])
    matrix(d,'PGND',[20.8],[55.2,56.5,57.8,59.1])
    test = [(1.,57.),(10.,57.),(14.,53.),(17.,53.),(18.,54.),
            (18.,58.),(16.,60.),(16.,63.),(15.,64.),(1.,64.)]
    plate(d,'TEST_D',[F],test,priority=21)


def phase_bus(d):
    # Each shunt's downstream force pad and plated inductor blade.
    # In3 is reserved here for the two separate Kelvin connections.
    for k,y in [(1,24.85),(2,63.85)]:
        n = f'L{k}_IN'
        leg = [(40.35,y-3.05),(41.,y-3.70),(47.,y-3.70),(48.5,y-5.20),
               (56.,y-5.2),(57.,y-4.2),(57.,y+2.2),(55.,y+4.2),
               (41.35,y+4.2),(40.35,y+3.2)]
        plate(d,n,[F,I2],leg,priority=21)
        matrix(d,n,[44.6],[y-1.95,y-.65,y+.65,y+1.95])
        matrix(d,n,[45.9],[y-.65,y+.65,y+1.95])

    # F.Cu compact commutation islands, with drain spreaders limited to
    # the immediate opposite face. No switch polygon under the controller.
    sw1 = [(65.05,26.),(66.05,25.),(70.,25.),(74.,21.),(74.,18.),(79.,18.),
           (79.,23.),(78.6,23.4),(78.6,28.6),(76.65,28.6),(76.65,33.),
           (77.3,33.65),(82.35,33.65),(82.35,39.15),(81.75,39.75),
           (76.85,39.75),(70.50,33.40),(70.50,30.15),(69.95,29.60),
           (65.90,29.60),(65.05,28.75)]
    sw2 = [(65.05,64.5),(66.05,63.5),(69.35,63.5),(71.,61.85),
           (71.,56.9),(73.,54.9),(73.,51.),(74.,50.),(78.55,50.),(78.55,53.55),
           (76.65,53.55),(76.65,58.15),(77.4,58.9),(82.4,58.9),
           (82.4,64.6),(81.8,65.2),(80.,65.2),(79.,66.2),(79.,71.),
           (74.,71.),(71.,68.),(65.55,68.),(65.05,67.5)]
    for name,shape,y in [('SW1',sw1,39.45),('SW2',sw2,64.55)]:
        plate(d,name,[F],shape,priority=22,neck=.5,vias=True)
        # Limiting the rear side to this rectangle preserves space for
        # the controller RC filters. In1 and In4 remain PGND.
        plate(d,name,[B],rect(77.7,y-4.9,82.4,y+.75),priority=22,vias=True)
        matrix(d,name,[78.25,79.35,80.45,81.55],[y],.65,.30)

    # High side drains and their three adjacent 1210 bypass capacitors per leg.
    hv1 = [(78.7,23.4),(79.7,22.4),(93.8,22.4),(96.,24.6),(96.,30.5),
           (95.,31.5),(84.,31.5),(83.,30.5),(78.7,30.5)]
    hv2 = [(78.7,49.9),(79.2,49.4),(86.,49.4),(89.,52.4),(100.,52.4),
           (101.,53.4),(130.,53.4),(131.,54.4),(131.,64.4),(129.,66.4),
           (90.,66.4),(88.,64.4),(88.,61.),(96.,61.),(96.,57.),
           (95.2,56.2),(84.,56.2),(83.,55.2),(78.7,55.2)]
    plate(d,'HV_LOCAL',[F],hv1,priority=23)
    plate(d,'HV_LOCAL',[F],hv2,priority=23)
    core = [(78.7,23.4),(79.7,22.4),(93.8,22.4),(97.,25.6),
            (97.,47.),(103.,53.),(129.,53.),(131.,55.),(131.,64.),
            (128.25,66.75),(90.,66.75),(84.,60.75),(84.,56.5),
            (78.7,56.5),(78.7,49.4),(80.,48.1),(83.,48.1),
            (85.,46.1),(85.,33.75),(82.5,31.25),(78.7,31.25)]
    plate(d,'HV_LOCAL',[I2],core,priority=23,neck=.55)

    # Adjacent high-side drain vias, PGND source vias and DC bypasses.
    for y in [32.,57.]:
        matrix(d,'HV_LOCAL',[79.5,80.8,82.1,83.4,84.7,86.0],[y-7.45],.65,.30)
        matrix(d,'HV_LOCAL',[79.5,80.8,82.1] if y==32 else [80.5,82.9,84.1],[y-1.50],.65,.30)
        plate(d,'HV_LOCAL',[B],rect(78.8,y-7.75,84.5,y-1.),priority=23)
        matrix(d,'PGND',[84.85],[y+3.35,y+5.95])
        matrix(d,'PGND',[86.35,87.65,88.95],[y+3.4])
    matrix(d,'HV_LOCAL',[85.25,86.55,87.85,89.15,90.45,94.35],[28.9])
    matrix(d,'HV_LOCAL',[86.35,87.65,88.95,90.25,91.55,92.85,94.15],[53.8])
    matrix(d,'PGND',[80.95,85.15],[19.,20.3,21.6,67.2,68.5,69.8])
    matrix(d,'PGND',[87.5,93.5],[14.,15.3,16.6,17.9])
    matrix(d,'PGND',[89.,95.],[70.5,71.8,73.1,74.4])

    # Damped storage branch. K501 positive and the damping resistors
    # remain on HV_LOCAL. Only the two 10 mΩ parts reach CAP_P.
    hv3 = [(95.,64.),(103.,64.),(103.,77.),(99.,81.),(99.,85.),
           (98.,86.),(91.,86.),(90.,85.),(90.,77.),(91.,76.),
           (94.,76.),(95.,75.)]
    plate(d,'HV_LOCAL',[F,I2],hv3,priority=23)
    matrix(d,'HV_LOCAL',[94.1,95.4],[77.5,78.8,80.1,81.4,82.7,84.])
    cp = [(78.,77.),(79.,76.),(88.,76.),(89.,77.),(89.,85.),
          (88.,86.),(79.,86.),(78.,85.)]
    plate(d,'CAP_P',[F,I2],cp,priority=24)
    matrix(d,'CAP_P',[83.8,85.1],[77.5,78.8,80.1,81.4,82.7,84.])
    matrix(d,'PGND',[77.75,82.25],[89.,90.5,92.])


def output(d):
    # HV_LOCAL precharge tap from K501.1 and quiet takeoff to divider.
    plate(d,'HV_LOCAL',[B],[(126.25,55.),(131.,55.),(138.,62.),(138.,74.),
          (133.,74.),(130.,71.),(130.,68.),(126.25,64.25)],priority=23)
    d.via('HV_LOCAL',92.55,19.7)
    d.track('HV_LOCAL',B,.24,'R318.1',(92.55,19.1375),(92.55,19.7))
    d.track('HV_LOCAL',I2,.35,(92.55,19.7),(92.55,24.))
    d.track('HV_LOCAL',F,.25,'U501.6',(66.25,49.75),(65.85,50.15))
    d.via('HV_LOCAL',65.85,50.15)
    d.track('HV_LOCAL',F,.24,(65.85,51.3),(65.85,50.15))
    d.track('HV_LOCAL',I3,.35,(65.85,50.15),(65.85,49.7),(66.45,49.1),(79.05,49.1),(79.5,49.55))
    # Shunt and harness. Paired K501 holes carry the switched rail into
    # both force layers. Keep the two independent Kelvin toes accessible.
    switched = [(113.,79.),(124.,68.),(130.,68.),(134.,72.),(134.,79.),
                (125.,88.),(114.,88.),(113.,87.)]
    plate(d,'OUT_AN',[F,I2],switched,priority=25)
    plate(d,'OUT_AN',[F],[(128.,74.),(137.,74.),(140.,77.),(140.,84.5),
          (141.,85.5),(149.,85.5),(152.5,82.),(159.,82.),
          (159.,88.),(139.,88.),(134.,83.),(128.,83.)],priority=25)
    matrix(d,'OUT_AN',[114.4,115.7,117.],[79.9,81.2,82.5])
    plate(d,'RES_MID',[F],rect(150.,60.,159.,76.),priority=26)
    plate(d,'RES_HI',[F],rect(150.,48.,159.,55.5),priority=26)
    plate(d,'RES_HI',[B],[(151.,53.),(158.,53.),(158.,68.),(152.1,73.9),
          (145.75,73.9),(145.75,67.),(151.,61.75)],priority=26)
    matrix(d,'RES_HI',[152.25,153.75,155.25,156.75],[54.5])
    plate(d,'OUT_F',[F],[(101.5,84.),(103.5,82.),(110.5,82.),(111.,82.5),
          (111.,87.),(108.,90.),(108.,98.),(107.,99.),(102.,99.),
          (101.,98.),(101.,84.5)],priority=27)
    plate(d,'OUT_F',[I2],rect(101.5,82.,111.,88.7),priority=27)
    matrix(d,'OUT_F',[104.,105.3,106.6],[83.,84.3,85.6,86.9,88.2])
    # P1 feed-through on the opposite side of the branch terminals.
    # J7842 is only the unfused local branch. It must never join P1 here.
    plate(d,'P1',[I2],[(92.,90.),(93.,89.),(122.,89.),(123.,90.),
          (123.,98.),(122.,99.),(93.,99.),(92.,98.)],priority=28)
    # Continue on both sides of the AUX_B track on the reverse face.
    # Each strip reaches the connector's own barrel row independently.
    plate(d,'P1',[B],[(92.25,89.75),(93.,89.),(118.5,89.),
          (119.25,89.75),(119.25,91.25),(118.,92.5),
          (93.,92.5),(92.25,91.75)],priority=28)
    plate(d,'P1',[B],[(92.25,97.5),(92.75,97.),(122.25,97.),
          (122.75,97.5),(122.75,98.5),(122.,99.25),(93.,99.25),
          (92.25,98.5)],priority=28)
    for x in [96.,119.]:
        plate(d,'P1',[F],rect(x-3.85,89.,x+3.85,99.),priority=28)
        for edge in [x-3.15,x+3.3]:
            matrix(d,'P1',[edge],[90.,91.3,97.,98.3])
        matrix(d,'P1',[x-1.95,x-.65,x+.65,x+1.95],[98.85])
        matrix(d,'P1',[x-1.95,x-.65] if x==119. else [x-1.95,x-.65,x+.65,x+1.95],[89.15])
    plate(d,'P1',[F],rect(108.2,91.,111.7,98.),priority=28)
    matrix(d,'P1',[109.,110.4],[92.,97.])
    # A failed force bank must not divert export through a solitary
    # divider via. Take R321 from the connector's own outer via row.
    d.track('P1',B,.24,'R321.1',(121.25,93.6125),(122.3,92.5625),(122.3,91.3))
    matrix(d,'PGND',[124.6],[90.,91.3])
    matrix(d,'PGND',[124.6,131.4],[97.,98.3])
    matrix(d,'PGND',[126.,127.3],[89.])
    matrix(d,'PGND',[126.,127.3,128.6,129.9],[98.85])


def bias_power(d):
    # Two independently fused feeds. The P1 feeder runs above the pack
    # feeder. Through via rows leave a clear slot for pack current on In3.
    battery = [(27.25,86.6),(30.75,86.6),(31.,86.85),(31.,92.),
               (30.5,92.5),(27.25,92.5)]
    plate(d,'AUX_B',[F],battery,priority=29)
    matrix(d,'AUX_B',[27.75,28.85,29.95],[89.65],.65,.30)
    wire = [(27.15,88.75),(31.75,88.75),(35.,92.),(132.,92.),
            (134.75,89.25),(134.75,29.),(139.25,29.),(139.25,92.),
            (134.75,96.5),(32.,96.5),(27.15,91.65)]
    plate(d,'AUX_B',[I3],wire,priority=29,neck=.5)
    plate(d,'AUX_B',[B],[(39.,93.),(116.,93.),(117.75,94.75),(130.,94.75),
          (134.,90.75),(134.,95.),(132.5,96.5),(39.,96.5)],priority=29,neck=.5)
    matrix(d,'AUX_B',[40.,41.5,70.,71.5,85.,86.5,131.2,132.7],[94.5])
    plate(d,'AUX_B',[B],rect(133.5,29.,138.,35.8),priority=29)
    matrix(d,'AUX_B',[134.9,136.2,137.5],[30.,35.])
    plate(d,'AUX_P',[F],rect(112.5,91.,115.5,96.5),priority=30)
    matrix(d,'AUX_P',[113.2,114.5],[92.])
    plate(d,'AUX_P',[I3],[(112.5,88.5),(117.,84.),(127.,84.),
          (130.65,80.35),(130.65,37.5),(134.1,37.5),
          (134.1,83.5),(129.6,88.),(118.,88.),(115.5,90.5),
          (115.5,92.5),(112.5,92.5)],priority=30)
    plate(d,'AUX_P',[B],rect(132.5,37.5,137.5,42.5),priority=30)
    matrix(d,'AUX_P',[133.5],[38.7,40.,41.3])

    # The two steering diodes converge at the local CQB50W8 input.
    feed = [(140.,29.),(148.,29.),(154.,35.),(154.,39.),(146.5,46.5),
            (148.,48.),(148.,66.5),(147.,67.5),(144.5,67.5),
            (143.5,66.5),(143.5,46.5),(140.,43.)]
    plate(d,'BRICK_IN',[B,F,I2],feed,priority=31)
    matrix(d,'BRICK_IN',[144.6,145.9],[31.,32.3,33.6,34.9,36.2,37.5,38.8,40.1,41.4])

    # Independent secondary return plane via the two PGND output holes.
    # Wide Vin and Vout plates are kept separate around the fastening posts.
    output = [(83.5,4.),(86.75,4.),(93.,10.25),(93.,17.),
              (103.75,27.75),(103.75,44.5),(109.,49.75),(109.,62.),
              (105.,62.),(105.,53.),(98.,46.),(90.,46.),
              (88.5,44.5),(88.5,33.),(95.,33.),(95.,27.),
              (82.5,14.5),(82.5,5.)]
    plate(d,'V12_LOCAL',[I3],output,priority=32)
    plate(d,'V12_LOCAL',[F],[(84.1,.6),(86.7,.6),(86.7,7.),
          (84.1,7.)],priority=32)
    matrix(d,'V12_LOCAL',[84.75,86.05],[5.,6.3])
    matrix(d,'PGND',[87.65,88.95],[5.,6.3])
    plate(d,'V12_LOCAL',[F],[(95.,29.),(102.,29.),(103.,30.),
          (103.,42.),(107.,46.),(107.,51.5),(104.,51.5),(104.,48.),
          (101.,45.),(90.,45.),(89.,44.),(89.,40.),
          (94.,40.),(94.,30.)],priority=32)
    matrix(d,'V12_LOCAL',[100.6,101.9],[42.75,44.05])
    plate(d,'V12_LOCAL',[B],rect(96.5,42.,103.,46.75),priority=32)
    matrix(d,'PGND',[91.15],[35.45,36.75,38.05])
    matrix(d,'PGND',[98.8,100.1],[47.8,51.5])


def install(d):
    base(d)
    jaw(d)
    phase_bus(d)
    output(d)
    bias_power(d)
