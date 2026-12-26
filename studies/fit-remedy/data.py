"""FM01 frozen geometry and counts, separate from the K01 release tree."""
from pathlib import Path
import hashlib,sys,csv,math,collections
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'inert-evidence'))
from plan import digest,read,csv_bytes
BASE='studies/kit-tolerances/'
REQUIRED=['compact-kit/'+pose+ext for pose in ('Packed','Deployed') for ext in ('.csv','.FCStd')]
REQUIRED += ['compact-kit/Roles.csv','reviews/architecture/README.md',
             'housings/controller/Inventory.csv','manufacturing/purchasing/Gaps.csv',
             'manufacturing/mechanical/Order.csv','manufacturing/kit-hardware/Parts.csv',
             'studies/thermal-design/README.md','studies/source-wiring/README.md',
             *['consolidation/interfaces/'+f+'.csv' for f in ('Parts','Envelopes','Pins','Packing')],
             *[BASE+f+'.csv' for f in ('Overlays','CaseBudget','Shelf','Coverage','Pockets','PocketOCC','Guard','Redline')],
             *['studies/inert-evidence/'+f+'.py' for f in ('native','plan','plate')]]
def pin():
    return csv_bytes('file sha256',[(f,digest(ROOT/f)) for f in sorted(REQUIRED)])
def confirm():
    if pin()!=(HERE/'Inputs.csv').read_bytes():raise SystemExit('Baseline changed. Re-review FM01.')
def save(name,columns,rows):
    (HERE/(name+'.csv')).write_bytes(csv_bytes(columns,rows))
def vec(p,names):
    return tuple(float(p[k]) for k in names.split())
def bounds(p):
    return vec(p,'x0 y0 z0 x1 y1 z1')
def inside(a,b):
    return all(b[i]-1e-6<=a[i] and a[i+3]<=b[i+3]+1e-6 for i in range(3))
def intersects(a,b):
    return all(min(a[i+3],b[i+3])>max(a[i],b[i])+1e-6 for i in range(3))
def end(x,d):
    return tuple(x)+tuple(round(a+b,6) for a,b in zip(x,d))
pins=read('consolidation/interfaces/Pins.csv')
envelopes=read('consolidation/interfaces/Envelopes.csv')
