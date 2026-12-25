"""Area and contact screens for retaining the two routed floorplans on a rigid card."""
from pathlib import Path
from math import pi
import csv, json

D=Path(__file__).resolve().parent
def rows(name,fields,data):
    with (D/name).open('w') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(fields.split(','))
        out.writerows(data)

def check(boards):
    byid={b['id']:b for b in boards}
    def area(b):
        q=b['outline']
        return .5*abs(sum(x*w-y*v for (x,y),(v,w) in zip(q,q[1:]+q[:1])))
    needed=sum(area(byid[name]) for name in ('Power','Control'))
    # Bounds of nominal cavity, no allowance for wall thickness variation or insertion.
    X,Y,Z=80-6,164.5-15,97-9
    # At x within 28..58, L501 rounded envelope contains an interior rectangle.
    # The four protected tees include at least their 10 mm diameter circular core.
    # The data bundle is disjoint from all four and the magnet.
    central=(31-2*1.3)*(58-2*1.3)+pi*(4*5**2+5.5**2)
    # At the sides only charge an inscribed rectangular part of J105, radius 4.
    side=(90-2*4)*(64-2*4)
    data=[]
    for normal,max_area,omit,reason in (
        ('Z',X*Y,0,'Full floor to roof projection'),
        ('Y',X*Z,0,'Full cross-section normal to the long axis'),
        ('X from 6 to 28 or 58 to 80',Y*Z,side,'Fixed or floating dock rear'),
        ('X from 28 to 58',Y*Z,central,'Magnet plus four feedthroughs and pilot bundle')):
        data.append([normal,reason,*(round(t,4) for t in (max_area,omit,max_area-omit,needed,needed-(max_area-omit))),needed<=max_area-omit])
    rows('OneBoard.csv','normal,assumption,gross_mm2,mandatory_void_mm2,upper_bound_mm2,unchanged_layouts_mm2,shortfall_mm2,unchanged_areas_fit',data)
    return data

if __name__=='__main__':
    for r in check(json.loads((D/'../review/geometry.json').read_text())):print(*r)
