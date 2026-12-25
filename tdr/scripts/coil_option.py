"""Check the red coil with reversed axial progression in a separate test copy."""
import sys,csv
sys.path.insert(0,'../chain/source')
import harness as h
from base import *
from pathlib import Path
def split(e,i,n):
    l=e.FirstParameter;d=(e.LastParameter-l)/n
    return e.Curve.toShape(l+d*i,l+d*(i+1))
source=Path('../chain/source/harness.py').read_text()
s=source.replace('3.5 if pos else 17.25);z1=z0+7.25','10.75 if pos else 17.25);z1=z0+(-7.25 if pos else 7.25)').replace('z0+3.625*','z0+(-3.625 if pos else 3.625)*')
assert s!=source
Path('build').mkdir(exist_ok=True)
copy=Path('build/trial_harness.py')
copy.write_text(s)
sys.path.insert(0,'build')
import trial_harness as trial
with open('decisions/Coil_option.csv','w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['Path','Pole','Entry to late turn mm','Min nonadjacent gap mm','Min sampled radius mm','Length incl boot mm'])
    for gen in (h,trial):
        for side in (-1,1):
            edges=gen._stored(side,0)
            e,c,line,t=edges
            p=[e]+[split(c,i,12) for i in range(12)]+[line,t]
            dist=min(a.distToShape(b)[0] for j,a in enumerate(p) for b in p[:max(0,j-1)])
            w.writerow([gen.__name__,side,min(e.distToShape(b)[0] for b in p[10:13]),dist-6.5,h._min_r(edges),sum(x.Length for x in edges)+(24 if side<0 else 7)])
import layout
layout.harness=trial
a,k,items=layout.build('Packed')
n,hits=a.check(items)
with open('decisions/Coil_option_fit.txt','w') as f:
    print('Separate exploratory route. Packed inter-feature candidates',n,'overlaps',hits,file=f)
    print('The path length changes. Deployed reach, positive retention, tolerances and actual cable qualification remain open.',file=f)
print(n,hits)
