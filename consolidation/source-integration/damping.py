"""Re-evaluate the nonlinear D504 screen on actual DC-extracted damping, preserving all prior rows."""
from common import *
os.environ['OPENBLAS_NUM_THREADS']='1'
sys.path[:0]=[str(ROOT/'studies/coupled-validation'),str(ROOT/'studies/reservoir-ripple')]
import ripple
from ripple import prior,np
feed=rows(OUT/'Feeder.csv');r=float(feed[2]['total_with_R580_mohm'])
assert 13<r<16
original=rows(P/'limits/reservoir/Harmonics.csv')
assert len(original)==576
summ=[];table=[]
for l in (20,25,30,40):
    samples=[]
    for num,s in enumerate(original,1):
        ids,q,avg=prior.active(s['sources'],int(s['missing_tap']))
        par=prior.NETWORK[s['network']]
        phases=None if s['clock']=='free' else np.round((ids-1)/3,3)
        design=(*par[:2],l,r,*par[4:])
        info,parts=ripple.solve(ids,q,avg,design,float(s['kHz']),phases,n=512,mismatch=True)
        block=int(info['iterations']>0);v=info['local_peak_V']
        result=[info['equiv_A'],parts[0,0],parts[0,0]**2*.01,parts[0,1],parts[1:7,0].max(),info['crest_A'],v]
        samples.append([block,int(v>49.961),*result])
        table.append((l,r,num,block,*[round(i,7) for i in result],'HOLD'))
    arr=np.array(samples)
    summ.append([l,r,len(samples),*[int(x) for x in arr[:,:2].sum(axis=0)],*[round(x,7) for x in arr[:,2:].max(axis=0)],'HOLD'])
    print(summ[-1],flush=True)
cols='equiv_A raw_A strip_W polymer_W ceramic_A crest_A local_peak_V release'
write(OUT/'Damping.csv','L_nH external_mohm cases blocked at_or_above_49p961 '+cols,summ)
write(OUT/'Ripple.csv','L_nH external_mohm row blocked '+cols,table)
