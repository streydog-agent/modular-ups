"""Stress-check the whole XY footprint and placement-height allowance on Control."""
import csv
import json
from pathlib import Path
from screen import rows

D = Path(__file__).resolve().parent
def read(name):
    with (D / name).open() as stream:
        return list(csv.DictReader(stream))

def intersects(left, right):
    return min(min(left[k+3], right[k+3]) - max(left[k], right[k])
               for k in range(3)) > 1e-6

def main():
    parts = {p['ref']: p for b in json.loads((D/'../review/geometry.json').read_text())
             if b['id'] == 'Control' for p in b['parts']}
    # The two sense leads span almost the whole housing height. Test
    # segment bounds, retaining the insulation radius around every bend.
    others = [r for r in read('Inventory.csv') if r['group'] != 'Control' and r['kind']!='pair']
    others += read('SignalRegions.csv')
    others += [r for r in read('TerminalTrials.csv') if 'local edge' in r['trial']]
    log = []
    for row in read('../control/placement.csv'):
        h = float(row['allowance_mm'])
        if not h:
            continue
        ref = row['Ref']
        part = parts[ref]
        assert part['face'] == 'F.Cu'
        x,y,w,d = part['box']
        bounds = [8+x-w/2,25+y-d/2,13.92-h,8+x+w/2,25+y+d/2,13.92]
        conflicts = []
        for other in others:
            box = [float(other[k]) for k in ('x0','y0','z0','x1','y1','z1')]
            if intersects(bounds,box):
                conflicts.append(other.get('case',other.get('reference')))
        log.append([ref,*[round(t,5) for t in bounds],round(bounds[2]-9,5),
                    len(conflicts),' / '.join(conflicts)])
    rows('ControlBounds.csv','ref,x0,y0,z0,x1,y1,z1,floor_gap_mm,box_hits,candidates',log)
    print('Control package bounds checked',len(log),'with candidates',sum(r[8]>0 for r in log))
    assert len(log)==68 and all(r[8]==0 for r in log)

if __name__=='__main__':
    main()
