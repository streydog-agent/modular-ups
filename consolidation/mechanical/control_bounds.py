"""Stress-test complete XY footprint and height limits on both sides of Control."""
import csv
import json
from math import sqrt
from pathlib import Path
from screen import rows

D=Path(__file__).resolve().parent
def read(name):
    with (D / name).open() as stream:return list(csv.DictReader(stream))

def separation(left,right):
    delta=[max(left[k]-right[k+3],right[k]-left[k+3]) for k in range(3)]
    return max(delta) if max(delta)<0 else sqrt(sum(max(0,d)**2 for d in delta))

def main():
    parts={p['ref']:p for b in json.loads((D/'../review/geometry.json').read_text())
            if b['id']=='Control' for p in b['parts']}
    # Each spanning wire is checked as individual segment bounds including
    # insulation. A whole-wire bounding box fills unoccupied space.
    inventory=read('Inventory.csv')
    others=[r for r in inventory if r['group']!='Control' and r['kind'] not in ('pair','signal')]
    others+=read('SignalRegions.csv')
    others+=[r for r in read('TerminalTrials.csv') if 'local edge' in r['trial']]
    tests=[(o.get('case',o.get('reference')),[float(o[k]) for k in ('x0','y0','z0','x1','y1','z1')])
           for o in others]
    hardware={r['reference'].split()[0]:r for r in inventory
              if r['group']=='Control' and r['kind']=='component'}
    log=[];back=[]
    placements=read('../control/placement.csv')
    assert set(parts)=={r['Ref'] for r in placements}
    for row in placements:
        h=float(row['allowance_mm'])
        ref=row['Ref'];part=parts[ref]
        if not h or ref.startswith('TP'):continue
        x,y,w,d=part['box']
        front=part['face']=='F.Cu'
        bottom,top=(13.92-h,13.92) if front else (15.6,15.6+h)
        bounds=[8+x-w/2,25+y-d/2,bottom,8+x+w/2,25+y+d/2,top]
        option=ref.startswith('JP') and 'DNP' in part['value']
        assert option or ref in hardware,(ref,'missing body')
        if not front and not option:
            actual=[float(hardware[ref][k]) for k in ('x0','y0','z0','x1','y1','z1')]
            assert all(bounds[k]<=actual[k]+1e-4 and bounds[k+3]>=actual[k+3]-1e-4
                       for k in range(3)),(ref,actual,bounds)
            assert abs(actual[-1]-top)<1e-4
        gaps=sorted((separation(bounds,box),item) for item,box in tests)
        conflicts=[item for gap,item in gaps if gap<-1e-6]
        gap,nearest=gaps[0]
        log.append([ref,*[round(t,5) for t in bounds],round(bottom-9,5),len(conflicts),
                    ' / '.join(conflicts),part['face'],h,nearest,round(gap,5),
                    round(gap-.5,5),'DNP' if option else 'body','HOLD'])
        if not front:back.append(ref)
    assert {r[0] for r in log if r[-2]=='body'}==set(hardware)
    rows('ControlBounds.csv','ref,x0,y0,z0,x1,y1,z1,floor_gap_mm,box_hits,candidates,face,allowance_mm,nearest_external_box,external_gap_mm,after_0.5_mm,scope,release',log)
    print('Control package bounds checked',len(log),'including',len(back),'rear, candidates',sum(r[8]>0 for r in log))
    assert all(r[8]==0 for r in log),[r for r in log if r[8]]

if __name__=='__main__':main()
