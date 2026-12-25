"""Revisit the locked operating point with the additional head load and deterministic clock skew."""
import sys
from combined import save,H,CASES,HEAD_AUX_W
sys.path.insert(0,str(H.parent/'protection'))
from waveforms import sample
rows=[]
for tag,(u,w) in CASES.items():
    if tag=='D':continue
    case=(tag,[dict(H=24,M=18,L=12)[j] for j in u],w)
    for skew in (0,257,-257):
        for r in sample(case,aux_W=HEAD_AUX_W,skew_ns=skew,modes=('rated','stress'),slot_only=True):
            if r['correction']!='trim':continue
            rows.append(dict(odd_minus_even_ns=skew,**r))
assert len(rows)==150
save('Skew',rows)
for mode in ('rated','stress'):
    for x in (0,257,-257):
        group=[r for r in rows if r['condition']==mode and r['odd_minus_even_ns']==x]
        assert len(group)==25 and all(r['OR_positive'] for r in group)
        print(mode,x, *(round(max(r[q] for r in group),5) for q in ('peak_A','RMS_bound_A','sense_peak_A','sense_RMS_bound_A','P_avg_bound_W','covariance_bound_W')))
