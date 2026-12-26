"""R2 periodic D504, individual hybrids, tolerance and rejection intersection."""
import inspect, os, sys
from math import sqrt
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent/p) for p in ('coupled-validation','reservoir-ripple')]
from run import save, read, LIMITS
import ripple as rr
from ripple import np, prior

# Count, C per device in uF, ESR mOhm, per-device loop nH,
# common copper mOhm and nH, one-device sensitivity, branch ceiling mOhm.
TESTS={
 'parallel': (8,120,30,8,2,3,False,100),
 'selected': (8,96,30,8,2,3,False,70),
 'open': (7,96,30,8,2,3,False,70),
 'unbalanced': (7,96,30,8,2,3,True,70),
 'open_100': (7,96,30,8,2,3,False,100),
 'minus25': (7,96,60,8,2,3,False,100),
 'minus55': (7,96,75,8,2,3,False,100),
 'aged_cold': (7,67.2,150,12,4,6,False,100),
 'aged': (7,67.2,60,12,4,6,False,100),
 'long': (8,120,15,16,3,12,True,100),
 'fast': (7,96,20,7,1,1.5,False,70),
 'low_esr': (8,144,10,8,1,8,False,100),
}
def split(s, par, test):
    n,cap,r,l,rc,lc,unequal,_=TESTS[test]
    low=abs(s[0])<1000
    cb=1e-6*np.full(n,float(cap))
    rb=.001*np.full(n,float(r))
    lb=1e-9*np.full(n,float(l))
    if unequal:
        cb[0]=144e-6
        rb[0]/=2
        lb[0]/=2
    # 120 Hz tan delta screen at 20 C. High frequency uses independent ESR.
    if low:rb=(.16 if test=='aged' else .08)/(abs(s[0])*cb)
    z=rb+s[:,None]*lb+1/(s[:,None]*cb)
    za=1/(1/z).sum(axis=1)
    zb=za+.001*rc+1e-9*lc*s
    _,_,cc,rcer=rr.split(s,par,True)
    cc=cc[1:];rcer=rcer[1:]
    lc=1e-9*np.r_[np.array([.55,1,1,1,1,1])*6*par[6],1]
    zc=rcer+s[:,None]*lc+1/(s[:,None]*cc)
    v=1/((1/zc).sum(axis=1)+1/zb)
    frac=np.c_[v[:,None]/zb[:,None]*za[:,None]/z,v[:,None]/zc]
    assert abs(frac.sum(axis=1)-1).max()<1e-9
    return v,frac,np.r_[cb,cc],np.r_[rb,rcer]

# Reuse the solved waveform itself, including complementarity and power checks.
# Replace the APL90-specific weighting and number of shunts in a private function.
def specialize():
    code=inspect.getsource(rr.solve)
    assert code.count('np.zeros((m, 8))')==2
    code=code.replace('np.zeros((m, 8))','np.zeros((m, len(C)))')
    code=code.replace('zl, fl, *_ = split','zl, fl, lc, lr = split')
    code=code[:code.index('    eq = ')] + '''
    nb=len(C)-7
    eta=1. if khz >= 100 else .75
    ac2=np.maximum(amps**2-il**2,0)
    eq=np.sqrt(ac2/eta**2+(il/.15)**2)
    loss=ac2*R+il**2*lr
    # Common-path losses, including branch cancellation.
    shared_hf=acrms(time(im[:,:,:nb].sum(axis=2),np.zeros(m)))
    shared_lf=abs(line*fl[:,:nb].sum(axis=1))/np.sqrt(2)
    shared=(shared_hf**2+shared_lf**2)*.001*TESTS[mismatch][4]
    return dict(peak_V=float(peaks.max()),tap=int(ids[peaks.argmax()]),
        blocked=int(it>0),residual_nW=float(residual*1e9),
        branch_crest_A=float(crest.max()),branch_rms_A=float(rms.max()),
        single_raw_A=float(amps[:,:nb].max()),single_equiv_A=float(eq[:,:nb].max()),
        single_loss_W=float(loss[:,:nb].max()),hybrids_W=float(loss[:,:nb].sum(axis=1).max()),
        ceramic_A=float(amps[:,nb:].max()),shared_W=float(shared.max()))
'''
    namespace={**vars(rr),'split':split,'TESTS':TESTS}
    exec(compile(code,'R2 adaptation of #47 harmonic solver','exec'),namespace)
    return namespace['solve']
solve=specialize()

T=2.5*(1+591/30.9)
def level(t,d,offset=.007):
    return (1+(t/2.5-1)*(1+d*.0005))*(2.5*(1+d*.001)+d*offset+(.005 if d>0 else 0))+d*.100
def reverse(v,d,offset=.007):
    return 2.5*(1+((v-d*.100)/(2.5*(1+d*.001)+d*offset+(.005 if d>0 else 0))-1)/(1+d*.0005))
def limit(c,edge,t,offset=.007,ip=27):
    return reverse(sqrt((52.5-edge)**2-(81.6*ip**2+1*32**2)/c)-ip*t/c,1,offset)
def cut(c,edge,t,offset=.007,ip=27):
    return sqrt((level(T,1,offset)+ip*t/c)**2+(81.6*ip**2+32**2)/c)+edge

def screen():
    data=read(LIMITS/'reservoir/Harmonics.csv')
    assert len(data)==576
    def sample(k,test,points,head):
        row=data[k-1]
        ids,q,i=prior.active(row['sources'],int(row['missing_tap']))
        par=prior.NETWORK[row['network']]
        fmt=(*par[:-1],min(par[-1],TESTS[test][-1]))
        phase=None if row['clock']=='free' else np.round((ids-1)/3,3)
        return solve(ids,q*48/head,i,fmt,float(row['kHz']),phase,n=points,mismatch=test,head_V=head)
    cells=[];details=[];witness=[]
    for test in TESTS:
        for head in [48.02,47.78]:
            coarse={k:sample(k,test,512,head) for k in range(1,577)}
            candidates=set()
            for metric in ['peak_V','branch_crest_A','single_equiv_A','single_loss_W','ceramic_A']:
                candidates.update(sorted(coarse,key=lambda k:coarse[k][metric])[-4:])
            fine={k:sample(k,test,1024,head) for k in sorted(candidates)}
            delta=max(abs(fine[k]['peak_V']-coarse[k]['peak_V']) for k in candidates)
            keys=[i for i in coarse[1] if i not in ('tap','blocked')]
            envelope={m:max(max(v[m] for v in x.values()) for x in [coarse,fine]) for m in keys}
            row=max(coarse,key=lambda k:max(coarse[k]['peak_V'],fine.get(k,coarse[k])['peak_V']))
            d=dict(test=test,head_V=head)
            witness.extend(dict(**d,row=k,**r) for k,r in fine.items())
            f=sum(r['blocked'] for r in coarse.values())
            details.append(dict(**d,worst_row=row,blocked_rows=f,above_2A=sum(r['single_equiv_A']>2 for r in coarse.values()),delta_V=delta,**envelope))
            print(test,head,row,f,round(envelope['peak_V'],4),round(envelope['single_equiv_A'],4),flush=True)
            for off in [.007,.0025]:
                c=7*TESTS[test][1]
                lower=reverse(envelope['peak_V'],-1,off)
                upper=limit(c,.65,2,off)
                cells.append(dict(**d,offset_mV=off*1e3,one_open_uF=c,early_V=level(T,-1,off),late_V=level(T,1,off),
                    nominal_min_V=lower,nominal_max_V=upper,width_V=upper-lower,near_V=level(T,-1,off)-envelope['peak_V'],
                    cut_margin_V=52.5-cut(c,.65,2,off),inside=int(lower<T<=upper)))
    save(D/'Envelope.csv',details);save(D/'Refinement.csv',witness);save(D/'Window.csv',cells)
if __name__=='__main__':screen()
