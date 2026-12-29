"""Check the A-face lands and the detached fan fasteners against published STEP.

The screw envelope in STEP is common to the slotted MP-121 turned blank.
Only the shop drawing defines its drive. No physical torque is assigned.
"""
import csv
import gzip
from math import cos, pi, radians, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory

import FreeCAD
import Part

V = FreeCAD.Vector
AXIS = V(0,1,0)
SOURCE = Path(__file__).resolve().parents[1]


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def parts(section, name):
    ex = SOURCE/section/'Exchange'
    with TemporaryDirectory() as d:
        file = Path(d)/(name+'.step')
        file.write_bytes(gzip.decompress((ex/(file.name+'.gz')).read_bytes()))
        shapes = Part.read(str(file)).childShapes()
    data = [r for r in rows(ex/(section+'Parts.csv')) if r['Assembly']==name]
    assert len({r['Instance'] for r in data})==len(data)
    return dict(zip((r['Instance'] for r in data),shapes,strict=True))


def blinds(station):
    x = V(1,0,0)
    mask = parts('Load','LoadAdapter')['Mask']
    wall = station['Lid']
    # Removable guard stays on the negative side of A. Aguardrear lifts in Z.
    guard = rows(SOURCE/'Station/Exchange/Parts.csv')
    assert max(float(r['Y1_mm']) for r in guard if r['Assembly']=='Aguard')==168.5
    assert max(float(r['Y1_mm']) for r in guard if r['Assembly']=='Aguardrear')==167.45
    for i,z in enumerate((66,78),1):
        tip = station['APlug'+str(i)]
        centre = V(0,172,z)
        assert abs(tip.BoundBox.XMin-.80)<.0001
        assert abs(mask.BoundBox.XMax-.34)<.0001
        # Former X0 nose has a closed-form intersection with LD-06.
        rejected = Part.makeCylinder(2.25,.8,centre,x)
        crash = rejected.common(mask).Volume
        assert abs(crash-pi*.24*(2.25**2-1.90**2))<.00001
        gap = tip.distToShape(mask)[0]
        assert abs(gap-.46)<.0001 and gap-.10-.10-.10>.159
        # Worst proposed mask opening, smallest nose and coincident offset.
        assert abs((4.48-3.85)*.5-.25-.065)<1e-6
        # Seating plane is X2.20. Measure the actual land around the opening.
        disk = Part.makeCylinder(3.10,.01,centre+2.19*x,x)
        bearing = disk.common(wall).Volume/.01
        assert abs(bearing-13.82652)<.0001 and abs(tip.common(wall).Volume)<.00001
        # A continuous inspection band avoids credit for the truncated rim.
        def land(radius):
            return Part.makeCylinder(radius,.01,centre+2.19*x,x)
        band = land(2.90).cut(land(2.35))
        assert abs(band.common(wall).Volume-band.Volume)<.000001
        assert abs(band.Volume/.01-9.07135)<.0001
        assert 3.08-.05-(4.57-4.48)/2>2.90
        assert abs(tip.distToShape(station['A_Body'])[0]-.4)<.0001
        # A positive X displacement simulates a retaining film under the flange.
        trial = tip.copy()
        trial.translate(.10*x)
        assert abs(trial.common(wall).Volume)<.00001
        # Both other A faces see the same adjacent B assembly at -126 pitch.
        # Straight axial separation only increases the gaps at these four seats.
        gaps = []
        for key in ('Lid','RoleMount1','RoleMount2','B_Body'):
            neighbour = station[key].copy()
            neighbour.translate(-126*x)
            gaps.append(tip.distToShape(neighbour)[0])
        assert min(gaps)>1.64 and abs(gaps[0]-1.80)<.0001
        print(f'MP-064 {i}  old clash {crash:.6f} mm³, revised {gap:.3f} mm, '
              f'flange land {bearing:.4f} mm², B gaps {[round(g,4) for g in gaps]}')


def counterhold(centre, outward):
    # First half of an AF5.60 pocket opens into a parallel-sided throat.
    t = outward.cross(AXIS)
    b = 5.60/sqrt(3)
    path = [(-1.5,-4.5),(18,-4.5),(18,4.5),(-1.5,4.5),
            (-1.5,b),(0,b),(2.8,b/2),(2.8,-b/2),(0,-b),(-1.5,-b)]
    points = [centre+outward*r+t*h for r,h in path]
    return Part.Face(Part.makePolygon(points+[points[0]])).extrude(2*AXIS)


def inspect():
    model = parts('Station','Station')
    blinds(model)
    fan = model['B1401']
    for i in range(4):
        nut, bolt = (model[role+str(i)] for role in ('FanNut','FanBolt'))
        p = bolt.BoundBox.Center
        centre = V(p.x,195.60,p.z)
        outward = (centre-V(64,195.60,27)).normalize()
        turn = nut.copy()
        turn.rotate(centre,AXIS,30)
        crash = turn.common(fan).Volume
        socket = Part.makeCylinder(3.75,2,centre,AXIS)
        ring = socket.cut(Part.makeCylinder(3.25,2,centre,AXIS))
        foul = ring.common(fan).Volume
        assert crash>.001 and foul>.001
        # Slice through the middle to exclude the intentional end bearing.
        band = Part.makeBox(12,1,12,V(p.x-6,196.1,p.z-6))
        closest = nut.common(band).distToShape(fan.common(band))[0]
        assert .277<closest<.278
        # Even 4 degrees can foul with the full hole float. Independently
        # check a smaller projected error at the axis of the near flat.
        worst = nut.copy()
        worst.rotate(centre,AXIS,4)
        worst.translate(-.25*outward)
        assert worst.common(fan).Volume>.001
        trial = nut.copy()
        trial.rotate(centre,AXIS,2)
        trial.translate(-.10*outward)
        gap = trial.common(band).distToShape(fan.common(band))[0]
        assert abs(gap-((16*sqrt(2)-.10)*cos(radians(2))-2.75-19.6))<.0001
        assert gap-.05>.11
        assert abs(nut.BoundBox.YMin-bolt.BoundBox.YMin-.14)<.001
        jaw = counterhold(centre,outward)
        for obstacle in (nut,bolt,fan,model['B1401Impeller'],model['Rear']):
            assert jaw.distToShape(obstacle)[0]>.049
        # The full swept rectangle bounds the counterhold on withdrawal.
        # Its opening only widens relative to the fixed nut and screw.
        side = outward.cross(AXIS)
        pts = [centre+r*outward+h*side for r,h in
               [(-1.5,-4.5),(30,-4.5),(30,4.5),(-1.5,4.5),(-1.5,-4.5)]]
        sweep = Part.Face(Part.makePolygon(pts)).extrude(2*AXIS)
        assert sweep.distToShape(fan)[0]>.199
        print(f'B1401 nut {i}  radial clearance {closest:.4f} mm, '
              f'30° overlap {crash:.5f} mm³, socket overlap {foul:.5f} mm³, '
              f'trial margin {gap-.05:.4f} mm')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions')
    inspect()
