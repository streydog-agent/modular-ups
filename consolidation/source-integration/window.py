"""Diagnostic pickup intersections with 52.5 V held fixed. No setting or head command is approved."""
from common import *
os.environ['OPENBLAS_NUM_THREADS']='1'
sys.path[:0]=[str(ROOT/'studies/coupled-validation'),str(ROOT/'studies/reservoir-ripple')]
import ripple
from ripple import prior,np
from math import sqrt
from functools import lru_cache
import itertools
data=rows(P/'limits/reservoir/Harmonics.csv');base=rows(OUT/'Damping.csv')
r=float(rows(OUT/'Feeder.csv')[2]['total_with_R580_mohm'])
def sample(row,h,l,n):
    rec=data[row-1]
    ids,q,i=prior.active(rec['sources'],int(rec['missing_tap']))
    par=prior.NETWORK[rec['network']]
    phases=None if rec['clock']=='free' else np.round((ids-1)/3,3)
    # Change the head DC voltage in both q and line ripple. Same post power and 88% delivery model.
    info,_=ripple.solve(ids,q*48/h,i,(*par[:2],l,r,*par[4:]),float(rec['kHz']),phases,n=n,mismatch=True,head_V=h)
    return info['local_peak_V'],bool(info['iterations']),info['worst_tap']
@lru_cache(None)
def worst(h,l):
    grid=[sample(i,h,l,512) for i in range(1,len(data)+1)]
    ix=np.argsort([v[0] for v in grid])[-6:]+1
    cand=[(sample(i,h,l,1024)[0],i) for i in ix]
    top,row=max(cand+[(grid[ix[-1]-1][0],ix[-1])])
    if h==48:
        assert abs(grid[ix[-1]-1][0]-float(next(i['local_peak_V'] for i in base if int(i['L_nH'])==l)))<1e-6
    return top,row,sum(i[1] for i in grid),grid[ix[-1]-1][0],sample(row,h,l,1024)[2]
# Reverse exact comparator gain, reference, overdrive and remaining bus error, allowing each to be adverse.
# For nominal pickup T the ideal ratio is T/2.5 - 1. Bottom trim capacitance has to track this.
def level(T,sign):
    return (1+(T/2.5-1)*(1+sign*.0005))*(2.5*(1+sign*.001)+sign*.007+(.005 if sign==1 else 0))+sign*.100
def reverse(value,sign):
    x=(value-sign*.100)/(2.5*(1+sign*.001)+sign*.007+(.005 if sign==1 else 0))
    return 2.5*(1+(x-1)/(1+sign*.0005))
C=557.6e-6;L=81.6e-6;I=27;CX=1e-6
def ceiling(edge,t):
    return reverse(sqrt((52.5-edge)**2-(L*I**2+CX*32**2)/C)-I*t*1e-6/C,+1)
def peak(T,edge,t):
    return sqrt((level(T,+1)+I*t*1e-6/C)**2+(L*I**2+CX*32**2)/C)+edge
actual=50.175
assert abs(level(actual,+1)-50.590)<.001 and abs(level(actual,-1)-49.861)<.001
assert abs(peak(ceiling(.650,2),.65,2)-52.5)<1e-9
write(OUT/'CutBudget.csv','edge_V delay_us installed_early_V installed_late_V installed_peak_V max_nominal_V release',
      [[edge,t,*[round(v,7) for v in (level(actual,-1),level(actual,1),peak(actual,edge,t),ceiling(edge,t))],'HOLD']
       for edge,t in itertools.product((.500,.65,.9,1.5),(1,2,3,5))])
out=[]
for head,bias,l in itertools.product([i*.1 for i in range(470,481)],(0,.05,.1,.2),(20,25,30,40)):
    h=round(head+bias,3)
    mx,row,blocked,raw,tap=worst(h,l)
    low=reverse(mx,-1);high=ceiling(.65,2)
    assert abs(level(low,-1)-mx)<1e-9
    out.append([round(head,2),bias,h,l,row,tap,blocked,*[round(x,7) for x in (raw,mx,low,high,high-low,level(actual,-1)-mx)],
        'empty' if low>=high else 'interval only','inside' if low<actual<=high else 'outside','HOLD'])
write(OUT/'Window.csv','command_V adverse_head_V head_V L_nH row tap blocked first_peak_V refined_envelope_V nominal_open_min_V nominal_closed_max_V width_V installed_margin_V interval installed release',out)
for row in out:
    if row[1]==.1 and row[3]==20:print(row,flush=True)
