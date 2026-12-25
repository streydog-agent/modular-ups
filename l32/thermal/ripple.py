"""Independent harmonic check of C502 dissipation, with physical gaps and clock dropout."""
from thermal import np, write, CASES, HIGH, POST, CAP
def cases(tag, roster, watts, missing, n):
    ids=np.arange(1,len(roster)+1)
    ids=ids[ids!=missing]
    volts=np.array([POST[roster[i-1]] for i in ids])
    high=np.array([HIGH[roster[i-1]] for i in ids])
    limit=np.array([CAP[roster[i-1]]+.1 for i in ids])
    power=103+watts/.8
    q0=power/(.88*sum(POST[k] for k in roster))
    branch=np.minimum.outer(ids,ids)
    eye=np.eye(len(ids))
    slots=np.rint(1000*((ids-1)*(5 if tag=='C' else 1)%len(roster))/len(roster))*.001
    for mode,f,bulk_R,path_R in [('held',100,.033,.070),('restored',100,.033,.070),
        ('stress',90,.033,.070),('clock_dip',67.5,.033,.180),('low_R',75,.020,.020),('cold',67.5,.095,.180)]:
        # One branch retained its command or all survivors attempt bounded redistribution.
        mean=np.minimum(limit,(q0 if mode=='held' else power/(.88*sum(volts)))) if mode in ('held','restored') else limit
        q=.88*volts/48 if mode in ('held','restored') else .94*high/46
        v=48 if mode in ('held','restored') else 46
        dc=mean*q
        tee=v+(.0004+.00035*branch)@dc
        di=q*(1-q)*(tee+1.75+path_R*dc)/(f*1e3*54.4e-6)
        pk=mean+di/2
        s0=2j*np.pi*np.arange(1,n//2)[:,None]
        s=s0*f*1e3
        e=np.exp(-q*s0)
        source=((pk-(pk-di)*e)/s0-di/q*(1-e)/s0**2)*np.sinc(s0.imag/(2*np.pi)*f*1e3*5e-8)**2
        can=bulk_R+1e-8*s+1/(470e-6*s)
        mlcc=.003+1e-9*s+1/(4.7e-6*s)
        local=1/(2/can+1/mlcc)
        bank=.012+15e-9*s+1/(s*(.006 if tag=='C' else .032/6))
        head=1/(6/bank+1/(bank/14+.002+1e-7*s)) if tag=='C' else bank/6
        z=(.0004+s*22e-9+head)[:,:,None]+(.00035+s*20e-9)[:,:,None]*branch
        drive=source[:,:,None]*eye
        b=np.linalg.solve(z+(local+path_R+s*100e-9)[:,:,None]*eye,local[:,:,None]*drive)
        ic=(drive-b)*(local/can)[:,:,None]
        im=(drive-b)*(local/mlcc)[:,:,None]
        assert np.max(abs(2*ic+im+b-drive))<1e-9
        for strategy in ('locked','free'):
            def phasor(x):
                return np.sum(x*np.exp(-s0*(slots-q))[:,None,:],axis=2,keepdims=True) if strategy=='locked' else x
            def rms(x):
                return np.sum(np.sqrt(2*np.sum(np.abs(phasor(x))**2,axis=0)),axis=1)
            h=phasor(b)
            minbranch=(dc+np.fft.irfft(np.concatenate([np.zeros_like(h[:1]),h]),n=n,axis=0).min(axis=0).sum(axis=1)*n).min()
            cap=max(rms(ic))
            rating=2.86*(1. if f>=100 else .94)
            yield dict(case=tag,lost=missing,mode=mode,clocks=strategy,kHz=f,ESR_mohm=1000*bulk_R,valid=minbranch>0,
                 min_branch_A=minbranch,per_can_Arms=cap,ceramic_Arms=max(rms(im)),margin52_A=rating-1.04*cap,margin55_A=rating-1.1*cap,
                 margin60_A=rating-1.2*cap,per_can55_W=(1.1*cap)**2*bulk_R,matched_limit_share_pct=50*rating/cap)
if __name__=='__main__':
    rows=[]
    for key,(roster,power) in CASES.items():
        for loss in range(len(roster)+1):
            rows+=cases(key,roster,power,loss,1024)
            if not loss:
                coarse=rows[-12:]; fine=list(cases(key,roster,power,loss,2048))
                assert max(abs(x['per_can_Arms']-y['per_can_Arms']) for x,y in zip(coarse,fine))<1e-4
    write('Ripple',rows)
    for clock in ('locked','free'):
        for mode in ['held','restored','stress','clock_dip','low_R','cold']:
            x=[r for r in rows if r['clocks']==clock and r['mode']==mode and r['valid']]
            print(clock,mode,len(x),'per can A, 55% margin, 60% margin, ceramic A, W',
                  *[round(max(r[k] for r in x),4) for k in ['per_can_Arms']],[min(r[k] for r in x) for k in ['margin55_A','margin60_A']],
                  max(r['ceramic_Arms'] for r in x),max(r['per_can55_W'] for r in x))
