"""Optional native solid checks in the occupied static #55 head.

Rebuild the exact FreeCAD swept paths before filtering apparent intersections
from bounding boxes. Use the published Selection input and unchanged baseline
assembly. The #65 movable options and tolerances need separate checks.
"""
import sys
from itertools import combinations
from fit import HERE, intersects
import compact,cards,rails,reservoir,custody,loops


def volumes():
    # Positive containment regions. Include laminate, thermal and wire seats
    # for every item in these three plans before testing unrelated solids.
    out={rails.AUX:(-70,17,12,-11,38.5,40),rails.COIL:(-72,48,12,-57,109,18.75),
         'Meter':(-52.6,97,66.8,-30.4,115.45,70.9)}
    for k,(host,card,sku,role,box) in rails.layouts().items():
        key=host if k!='U90068' else 'Meter'
        assert encloses(out[key],box),k
    # Include the board thickness and consent flex pockets on the top edge.
    ov=cards.layout()[1]
    for i,side in enumerate('AB'):
        a=136.4+11.5*i
        out['S06-'+side]=(-70,a,14,-23,a+10.7,80)
        for ref,(host,_,_,box) in ov.items():
            if host=='S06-'+side:assert encloses(out[host],box),ref
    for ref,(host,_,_,box) in ov.items():
        if host in ('MECH_Bank019','MECH_Distribution003'):
            out['OV1-'+ref]=box
    for ref,(host,_,_,box) in compact.gauge().items():
        # Exact board and part boxes. F2401 and studs near rounded corners
        # need separate tests. No credit merely for the prism extents.
        out['E4-'+ref]=box
    for ref,(*_,box) in reservoir.layout_bank().items():
        out['B-'+ref]=box
    out['HZ']=custody.BOX
    out['HZ-back']=custody.B_BACK
    list(custody.sites())
    out['Loops']=loops.BOX
    list(loops.sites())
    return out


def encloses(a,b):
    return all(a[i]-1e-6<=b[i] and b[i+3]<=a[i+3]+1e-6 for i in range(3))


def hosts():
    yield 'HZ',custody.HOST
    yield 'HZ-back',custody.HOST
    yield 'Loops',loops.HOST
    for k in (rails.AUX,rails.COIL,'Meter'):yield k,k
    for side in 'AB':yield 'S06-'+side,'MECH_Reserved005'
    for k,(host,_,_,_) in cards.layout()[1].items():
        if host in ('MECH_Bank019','MECH_Distribution003'):yield 'OV1-'+k,host
    for k,(host,_,_,_) in compact.gauge().items():yield 'E4-'+k,host
    for k,(host,_,_,_) in reservoir.layout_bank().items():yield 'B-'+k,host


def check():
    sys.path.insert(0,str(HERE.parents[1]/'mechanical/tools'))
    from headloom import Head,prepare,local_context,startup,block,bounds,positive
    old=Head(prepare(local_context(startup.base('Deployed'),'Head'),'Head')[0]).stock
    shapes={k:v.shape for k,v in old.items()}
    corners={k:bounds(s) for k,s in shapes.items()}
    bases=dict(hosts())
    plan=volumes()
    assert set(bases)==set(plan)
    for (u,a),(v,b) in combinations(plan.items(),2):
        if {u[:3],v[:3]}=={'E4-','OV1'}:
            # Alternative K2403 terminal taps move with the bypass.
            if (u[4:] if u.startswith('OV1') else v[4:]) in compact.gauge():continue
        assert not intersects(a,b),(u,v)
    probes=0
    for key,box in sorted(plan.items()):
        body=block(*box)
        host=bases[key]
        assert body.cut(shapes[host]).Volume<.00001,(key,'protrusion')
        for other,shape in shapes.items():
            if host==other or not positive(corners[other],box):continue
            probes+=1
            v=body.common(shape).Volume
            assert v<.00001,(key,other,v)
    print(f'FreeCAD • {len(plan)} allocated regions in {len(old)} installed head solids, '
          f'{probes} additional common-volume tests. HOLD')
