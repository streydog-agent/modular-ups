"""A removable former for the 31 second bends. This tool never remains installed."""
from math import sqrt
from itertools import groupby
import sys
from kitstep import loaded
from terminals import HERE, read, WIRE
from pieces import prepare
from parking import power
from shop import record
from solid import Part, V, X, Y, Z, bounds, block
import boards

FILE = HERE/'Former.step'
EDGE = 52.90
XF = 16.80
ZB = 40.
RUN = 92.
SHIFT = .60


def arc_die(start, finish, r, xd=0., zd=0.):
    """Face at Y=start. Arc from west to crown with tangent straight skirt."""
    center = V(XF+xd,start,EDGE-r+zd)
    a = center-r*X
    b = center+r*Z
    p = V(a.x,start,ZB+zd)
    e = V(b.x,start,ZB+zd)
    arc = Part.Arc(a,center+r/sqrt(2)*(-X+Z),b).toShape()
    wire = Part.Wire([Part.makeLine(p,a),arc,Part.makeLine(b,e),Part.makeLine(e,p)])
    tool = Part.Face(wire).extrude((finish-start)*Y)
    assert tool.isValid() and len(tool.Solids)==1
    return tool


def schedule():
    cuts={r['Piece']:r for r in read(HERE/'Cuts.csv')}
    upper=[r for r in read(HERE/'Forms.csv') if r['Piece'].startswith('B')
           and r['Piece'][1:].isdigit() and r['R_mm'] and float(r['Z0'])>39. and
           r['Surface']=='Jacket']
    assert len(upper)==31
    for i,r in enumerate(upper):
        k=r['Piece']
        assert k=='B'+str(i+1).zfill(2)
        gauge=int(cuts[k]['AWG'])
        wire=WIRE[gauge]
        y=55.+i*2.8
        radius=12.50-wire.od/2.
        assert radius>=wire.min_rad-wire.od/2.
        assert float(r['R_mm'])==12.5 and float(r['Turn_deg'])==90.
        for field,v in (('X0',4.30),('Y0',y),('Z0',EDGE-radius),
                        ('CX',XF),('CY',y),('CZ',EDGE-radius),('Z1',EDGE+.5*wire.od)):
            assert abs(float(r[field])-v)<1.e-6,(k,field,v)
        yield [k,r['ID'],gauge,wire.od,round(y,2),round(y-1.4,2),round(y+1.4,2),
               round(XF-radius,4),round(EDGE-radius,4),round(radius,4),'HOLD']


def intersects(a,b):
    if a.BoundBox.intersect(b.BoundBox):
        return abs(a.common(b).Volume)
    return 0.


def proof(loom,write):
    _,items,_=prepare()
    park,_=power(items,loom)
    rows=list(schedule())
    record('Former','Run ID AWG OD_mm Y StartY EndY WestX CenterZ Radius State',rows,write)
    profiles=[]
    for radius, grouped in groupby(rows,key=lambda r:r[9]):
        group=list(grouped)
        profiles.append(arc_die(group[0][5],group[-1][6],radius))
    die=profiles[0]
    for q in profiles[1:]:
        die=die.fuse(q)
    die=die.fuse(block(10.5,140.40,41.,16.5,215.,47.)).removeSplitter()
    assert len(die.Solids)==1
    die.check(True)
    # Probe actual formed and parked jackets. Tangency is required, not preload.
    fixed={k:v for k,v in park.items() if not k.endswith('_Upright') or k[:3] not in {r[0] for r in rows}}
    for board in ('Power','Control'):
        fixed.update({k:r.shape for k,r in boards.board_budget(board).items.items()})
    gauges=(max(r[9] for r in rows),min(r[9] for r in rows))
    broad=block(XF-gauges[0],53.6,ZB-SHIFT,XF+SHIFT,215.+RUN,EDGE)
    for k,body in fixed.items():
        assert intersects(broad,body)<.00001,k
    # A single fixed cross section contains every profile during axial travel.
    # All share the upper tangent. The largest radius gives the westernmost
    # x at every z. The handle is internal to this cross section.
    envelope=arc_die(53.6,215.+RUN,gauges[0],SHIFT,-SHIFT)
    displaced=die.copy()
    displaced.translate(SHIFT*(X-Z))
    assert abs(displaced.cut(envelope).Volume)<.00001
    clearance=1.e9
    for r in rows:
        k=r[0]
        for wire in (loom[k+'_Jacket'],park[k+'_Upright']):
            assert intersects(die,wire)<.00001,k
            assert die.distToShape(wire)[0]<.00001,k
            assert intersects(envelope,wire)<.00001,k
            clearance=min(clearance,envelope.distToShape(wire)[0])
    assert clearance>.23
    # A single largest-radius tool intrudes into B19. Preserve this failure.
    wrong=arc_die(104.,106.8,gauges[0])
    overlap=intersects(wrong,loom['B19_Jacket'])
    assert overlap>.1
    # A preformed stripped toe rotates in the bend plane while the upper
    # 90° jacket arc wraps onto the die. At bend angle t, an unwound point
    # lying d east and h (<=0) above the final outer tangent has
    # x-XF = -(R+h)cos t + (R*(pi/2-t)+d)sin t <= d+abs(h)
    # z-Zc =  (R+h)sin t + (R*(pi/2-t)+d)cos t >= R+h.
    # Each point that is still on the straight before joining the bend
    # stays west of XF. The section ahead of the bend always stays above
    # its final minimum. Reserve full OD laterally in both cases.
    from dressing import Screen, test_iron, directions
    motions={r['Piece']:r for r in read(HERE/'Irons.csv') if r['Pin'].startswith('Control.')}
    screen=Screen({'Former':die})
    approaches=list(directions())
    formed=read(HERE/'Forms.csv')
    for row in rows:
        k,mark,g,od,y=row[:5]
        east=max(float(r['X1']) for r in formed if r['Piece']==k)
        south,north=y-od/2.,y+od/2.
        metal=WIRE[g].metal
        h=.10+od/2.-.08-metal/2.
        side=block(4.3-od/2.,south,row[8]-od/2.,XF+od/2.,north,76.)
        toe=block(XF+od/2.,south,52.88,east+h+metal/2.,north,76.)
        assert XF+od/2.<18. and east+h+metal/2.>18.4+od/2.
        assert h>0. and od<2.8
        for key,body in fixed.items():
            for test in (side,toe):
                clash=intersects(test,body)
                assert clash<.00001,(k,key,clash)
        r=motions[k]
        assert int(r['Step'])<=31
        tip=V([float(r[j]) for j in 'XYZ'])
        hit,gauge=test_iron(tip,approaches[int(r['DirectionIndex'])],g,screen,())
        assert not hit,k
    print('31 preformed toes, 31 crown tools with former on its stop.')
    if write:
        die.exportStep(str(FILE))
        FILE.write_text('\n'.join(s.rstrip() for s in FILE.read_text().splitlines())+'\n')
    actual=Part.read(str(FILE))
    assert len(actual.Solids)==1 and actual.isValid()
    actual.Solids[0].check(True)
    assert abs(actual.Volume-die.Volume)<.0001
    assert abs(actual.cut(die).Volume)+abs(die.cut(actual).Volume)<.00001
    print('Removable former,',len(profiles),'sections. Axial clearance',round(clearance,5),
          'mm. Single-size intrusion',round(overlap,5),'mm3. Volume',round(actual.Volume,4))


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--write'])
    proof(loaded(),bool(sys.argv[1:]))
