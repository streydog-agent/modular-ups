"""Identify intended metric threads on the round-face index by drawing ID.

Station solids show nominal major diameters. The axial span is that of the
cylinder in the solid, not a promise of usable engagement or drill clearance.
Do not apply a size-only rule to the STEP. For example the guide holes in
MP-029 or the door rivet bore in MP-030 are intentionally smooth.
"""
import sys
from math import dist
from datums import HERE,read
from procurement import save


INSIDE={
    1.6:{9,14,41,43},
    2.:{9,12,14,19,20,21,25,27,28,29,31,32,33,34,35,36,37,41,42,44,46,50,51,
        67,72,73,74,75,76,77,78,97,99,120},
    2.5:{9,12,15,22,32,33,53,61,97},
    3.:{19,54,68,93},
    4.:{35},
    6.:{90},
}
OUTSIDE={1.6:{63,123,124},2.:{65,85,122},2.5:{61},3.:{69,71,83,121},4.:{94},6.:{58,89}}
PITCH={1.6:.35,2.:.40,2.5:.45,3.:.50,4.:.50,6.:.75}


def table(write=False):
    rows=[['Job','Face','Side','ISO','Fit_trial','AX','AY','AZ','BX','BY','BZ','Span_mm','State']]
    for side,design,fit in (('Inside',INSIDE,'6H'),('Outside',OUTSIDE,'6g')):
        found=set()
        for r in read(HERE/'Surfaces.csv'):
            if r['Profile']!='Cyl' or r['Side']!=side or float(r['Arc_deg'])<359.99:continue
            d=float(r['DA'])
            job=int(r['Job'][3:])
            if job not in design.get(d,set()):continue
            found.add((d,job))
            pts=[tuple(float(r[end+q]) for q in 'XYZ') for end in 'AB']
            rows.append([r['Job'],r['Face'],side,f'M{d:g} x {PITCH[d]:.2f}',fit,
                         *pts[0],*pts[1],round(dist(*pts),5),'HOLD'])
        required={(d,j) for d,group in design.items() for j in group}
        assert found==required,(side,found^required)
    for k in (9,14,41):
        assert any(r[0]==f'MP-{k:03d}' and r[3].startswith('M1.6 ') for r in rows)
    save('Threads',rows[:1]+sorted(rows[1:],key=lambda r:(r[0],int(r[1]))),write)
    print('Metric thread envelopes',len(rows)-1,'made jobs',len(set(r[0] for r in rows[1:])))


if __name__=='__main__':
    table('--write' in sys.argv)
