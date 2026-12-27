"""Reconcile 100 kHz ripple, freewheel and a passive export ceiling.

Preserve the explicit rupture and current-source stresses in ring.py.
This additional replay has no post-rectifier terminal shunt or stray C,
and thus no fast ringing credit. Use linear active-mode taper as a trial
only. There is no switch control circuit or SOA authority in this model.
"""
import ctypes as ct
from pathlib import Path
from functools import lru_cache
import subprocess
import tempfile
import numpy as np
from bridge import P, data
from ripple import spectrum
from records import row
from ring import slope


def compile_model():
    with tempfile.TemporaryDirectory() as directory:
        lib=Path(directory)/'wave.so'
        src=Path(__file__).with_name('wave.c')
        subprocess.run(['gcc','-std=c11','-pedantic','-Wall','-Wextra','-Werror',
                        '-O2','-ffp-contract=off','-shared','-fPIC',str(src),
                        '-lm','-o',str(lib)],check=True)
        fn=ct.CDLL(str(lib)).coupled
    fn.argtypes=[ct.c_int,P,P,P,P]
    fn.restype=ct.c_int
    return fn


@lru_cache(maxsize=64)
def pulses(model,vl,vh,l1,l2,command,skew):
    return spectrum(model,vl,vh,(l1,l2),command,.525,skew)[3]


def waveforms(model,order,initial,load,r,h,angle,tail,eta,skews,delta,onsets,end):
    # Frozen pre-event RLC state. D503 waveform is the high-side fall
    # interval of each phase. Exact interval integral, followed by a
    # causal 50 ns rectangular aperture to test a finite edge.
    period=10.
    size=round(period/h)
    dt=np.arange(size)*h
    pre=np.zeros((size,3))
    t=np.arange(round(end/h))*h
    trans=np.zeros((len(t),3))
    inp={'A':(23.23,11.585,11.,11.,.91),
         'B':(25.73,10.71,11.,10.,.935),
         'C':(28.41,9.858,8.1,11.,.96)}
    ix=np.minimum.outer(np.arange(1,4),np.arange(1,4))
    mains=.0004+.002*ix
    aux=.001*2.8*np.sum(ix,axis=1)
    vl,cmd,l1,l2,eff=np.array([inp[key] for key in order]).T
    if eta:
        eff[:]=eta
    out=np.full(3,5.4)
    for _ in range(8):
        vh=initial+r*(sum(out)-load)+.95+.068*out+mains@out-aux
        out=vl/vh*eff*cmd
    for j in range(3):
        waves=pulses(model,vl[j],vh[j],l1[j],l2[j],cmd[j],skews[j])
        begin=onsets[j]
        for k,(w,L) in enumerate(zip(waves,(l1[j],l2[j]))):
            delay=delta[j]+period*skews[j]/360.*k
            elapsed=(dt-delay)%period
            u=(elapsed-w[6])%period
            down=(vh[j]-vl[j])/L
            def active(q):
                x=np.minimum(w[7],q)
                return x*(w[5]-.5*down*x)
            stop=u+h
            integral=active(stop)-active(u)+active(np.maximum(0.,stop-period))
            before=eff[j]*integral/h
            pre[:,j]+=before
            event=(angle+begin-delay)%period
            i=w[2]+event*vl[j]/L if event<w[6] else max(0.,w[5]-(event-w[6])*down)
            slope_i=(46.-31.5)/11. if tail=='slow' else down
            relative=t-begin
            x=np.clip(relative,0.,i/slope_i)
            x2=np.clip(relative+h,0.,i/slope_i)
            after=(x2-x)*(i-.5*slope_i*(x+x2))/h
            cycles=before[(round(angle/h)+np.arange(len(t)))%size]
            trans[:,j]+=np.where(relative<-h*.1,cycles,after)
    width=max(1,round(.05/h))
    lag=(round(angle/h)-width+np.arange(width))%size
    for j in range(3):
        kernel=np.full(width,1./width)
        trans[:,j]=np.convolve(np.r_[pre[lag,j],trans[:,j]],kernel,'valid')[1:]
        pre[:,j]=np.convolve(np.r_[pre[-width:,j],pre[:,j]],kernel,'valid')[1:]
    assert np.max(abs(pre.mean(axis=0)-out))<.0001
    return t,pre,trans


def periodic(q,h,initial,load,c,r,lh,pitch,link,post,elements):
    # Exact periodic solution for this discrete scheme, holding the mean
    # internal head voltage fixed. Nonzero frequencies include bank motion.
    n=len(q)
    s=(1.-np.exp(-2j*np.pi*np.arange(1,n//2+1)/n))/h
    coeff=np.fft.rfft(q,axis=0)
    a=np.minimum.outer(np.arange(1,4),np.arange(1,4))
    cap,esr,esl=elements.T
    y=1./(esr[None,:]+esl[None,:]*s[:,None]+1./(cap[None,:]*s[:,None]))
    m=.002*a+.0004
    aux=.001*2.8*a.sum(axis=1)
    common=r+lh*s+1./(c*s)
    path=(m+pitch*s[:,None,None]*a+common[:,None,None]+
          (.068+link*s)[:,None,None]*np.eye(3))
    current=np.linalg.solve(np.eye(3)+y.sum(axis=1)[:,None,None]*path,
                            coeff[1:,:,None])[:,:,0]
    node=np.einsum('ijk,ik->ij',path,current)
    cc=node[:,:,None]*y[:,None,:]
    volt=cc/(s[:,None,None]*cap)
    ed=current.sum(axis=1)/(s*c)
    dc=q.mean(axis=0)
    head=initial+r*(sum(dc)-load)
    stem=head+m@dc-aux
    volts=stem+.45+.068*dc
    def full(z,static):
        return static+np.fft.irfft(np.concatenate([np.zeros_like(z[:1]),z]),n=n,axis=0)
    bc=full(current,dc)
    assert np.min(bc)>0.
    vc=full(volt,volts[:,None])
    ic=full(cc,0.)
    assert np.max(abs(bc+ic.sum(axis=2)-q))<1.e-7
    vhead=full(current.sum(axis=1)*common,head)
    tee=full(np.einsum('ijk,ik->ij',m+pitch*s[:,None,None]*a,current)
             +current.sum(axis=1)[:,None]*common[:,None],stem)
    taps=tee+.030*bc+post*(bc-np.roll(bc,1,axis=0))/h
    return np.column_stack([full(ed,initial),bc,vc.reshape(n,12),ic.reshape(n,12)]),vhead,taps


def experiment(model,fn,tag,order='AAA',initial=46.65,demand=24.5,final=2.6,
               h=.010,angles=24,eta=0.,tail='slow',cut=10.,fall=22.,release=20.,
               duration=20.,c=39000.,r=.016,lh=.020,pitch=.120,link=.52,post=.150,
               esl=.015,record=False,sudden=False,delays=(0.,3.33,6.67),
               skews=(175.,185.,175.),gates=(8.,8.,8.)):
    caps=np.array([[557.6,.0365,.060],[31.36,.053,esl],[31.36,.053,esl],
                   [6.,.002,.0005]])
    args=[model,order,initial,demand,r,h]
    shape=[tail,eta,skews,delays,gates,max(65.,release+duration+5.)]
    t,q,_=waveforms(*args,0.,*shape)
    x,head,taps=periodic(q,h,initial,demand,c,r,lh,pitch,link,post,caps)
    j=final+(demand-final)*slope(t,release,duration,0. if sudden else .1)[0]
    target=slope(t,cut,fall,.10)[0]
    compact=np.r_[h,c,r,lh,pitch,link,post,demand,round(cut/h),caps.ravel()]
    # Check the same pulse train before applying any loss, allowing
    # the internal head charge to move for one numerical step. Compare
    # the otherwise periodic solution with bounded mean drift.
    pre_in=np.column_stack([q[[0]],np.array([demand]),np.ones(1)])
    pre_out=np.empty((1,24))
    ret=fn(1,data(compact),data(x[-1]),data(pre_in),data(pre_out))
    check=np.max(abs(pre_out[0,9:12]-taps[0]))
    assert ret==0 and check<2.e-5,check
    worst=[]
    samples=round(10./h)
    assert abs(samples*h-10.)<1e-8
    for n in np.unique(np.round(np.arange(angles)*samples/angles).astype(int)):
        _,_,stim=waveforms(*args,n*h,*shape)
        ins=np.column_stack([stim,j,target])
        out=np.empty((len(t),24))
        ret=fn(len(t),data(compact),data(x[(n-1)%samples]),data(ins),data(out))
        assert ret==0 and np.max(out[:,4:6])<1.e-6
        tee=out[:,6:9]
        local=out[:,12:15]
        tap=out[:,9:12]
        amps=out[:,15:18]
        limits=out[:,21:24]
        taper=(t>=cut)&(t<cut+fall)
        drop=out[:,18:21]
        amps_zero=np.flatnonzero(out[:,3]>.010)
        zero=t[amps_zero[-1]]+h if len(amps_zero) else 0.
        last=np.flatnonzero(stim.sum(axis=1)>.010)
        last_time=t[last[-1]]+h if last.size else 0.
        worst.append((np.min(tap),n,out,stim,dict(
            low_tee_V=np.min(tee),high_tee_V=np.max(tee),low_J104_V=np.min(tap),
            high_J104_V=np.max(tap),low_head_V=min(out[:,1]),high_head_V=max(out[:,1]),
            low_local_V=np.min(local),high_local_V=np.max(local),
            peak_branch_A=np.max(amps),highest_sum_A=max(out[:,3]),
            upper_miss_A=np.max((limits-amps)[taper]),max_drop_V=np.max(drop[taper]),
            highest_switch_mJ=.001*h*np.max(np.sum(np.maximum(0.,drop)*amps,axis=0)),
            last_export_cell_us=zero,last_D503_us=last_time,
            max_KCL_nA=np.max(out[:,4])*1e9,max_KKT_uV=np.max(out[:,5])*1e6)))
    lo,n,y,pulse,metrics=min(worst,key=lambda c:c[0])
    limits={k:(min if k.startswith('low_') else max)(a[4][k] for a in worst) for k in metrics}
    good=min(limits[k] for k in ('low_head_V','low_tee_V','low_J104_V'))>=46.10
    good &= max(limits['high_head_V'],limits['high_tee_V'],limits['high_J104_V'])<=49.535
    good &= limits['high_local_V']<52.40 and limits['last_export_cell_us']<=35.
    good &= limits['last_D503_us']<=35. and max(gates)<=8. and release<=20. and release+duration<=40.
    result=row(case=tag,order=order,phases=angles,h_ns=h*1e3,worst_trigger_us=n*h,
               initial_bank_V=initial,C_mF=c*.001,R_mohm=r*1e3,
               demand_A=demand,remaining_A=final,pre_low_V=min(head),pre_low_J104_V=np.min(taps),
               pre_pp_J104_V=max(np.ptp(taps,axis=0)),gate1_us=gates[0],gate2_us=gates[1],
               gate3_us=gates[2],freewheel=tail,open_us=cut,fall_us=fall,
               dock_open_us=release,dock_fall_us=duration,steady_A=np.sum(q.mean(axis=0)),
               first_periodic_step_uV=check*1e6,**limits,screen='conducting_only' if good else 'refuse')
    trace=[]
    if record:
        low=np.argmin(y[:,9:12])//3
        keep=np.unique(np.clip(np.r_[np.arange(0.,65.,.250)/h,low],0,len(t)-1).astype(int))
        for k in keep:
            trace.append(row(case=tag,phase_us=n*h,t_us=t[k],head_V=y[k,1],bank_V=y[k,0],
                             load_A=y[k,2],sum_A=y[k,3],tee3_V=y[k,8],J104_3_V=y[k,11],
                             local_3_V=y[k,14],A1=y[k,15],A2=y[k,16],A3=y[k,17],
                             D503_3_A=pulse[k,2],limit3_A=y[k,23] if t[k]>=cut else '',
                             switch3_V=y[k,20]))
    return result,trace


def tests(full):
    samples=64 if full else 12
    for key in ('AAA','ABC','CBA','CCC'):
        for state in ('standard','clock','first_loss','brisk','slow_dock'):
            opts=dict(angles=samples,order=key,record=not full and key=='AAA' and
                      state in ('standard','first_loss'))
            if state=='clock':
                opts.update(gates=(0.,0.,0.),tail='normal')
            elif state=='first_loss':
                opts.update(gates=(0.,8.,8.),tail='normal')
            elif state=='brisk':
                opts.update(gates=(8.,8.,0.),duration=8.,tail='normal',sudden=True)
            elif state=='slow_dock':
                opts.update(release=130.,duration=20.)
            yield key+'_'+state,opts
    for name,kwargs in [
            ('early',dict(cut=4.,fall=20.,gates=(0.,0.,0.),tail='normal')),
            ('late',dict(release=25.)),
            ('rapid',dict(fall=1.,cut=5.)),
            ('minimum',dict(initial=46.591)),
            ('lower_hold',dict(initial=46.455)),
            ('late_gate',dict(gates=(26.8,26.8,26.8))),
            ('short',dict(link=.31,post=.150)),
            ('fast_wires',dict(link=.31,pitch=.060,post=.087)),
            ('inverter',dict(initial=48.75,demand=27.6,release=1.,duration=1.)),
            ('early_power',dict(initial=48.75,demand=27.6,release=1.,duration=4.)),
            ('rejection',dict(initial=48.75,demand=2.74,final=2.5)),
            ('large_can',dict(initial=46.71,c=40000.,r=.015)),
            ('stiff',dict(order='CCC',eta=1.)),
            ('large_steel',dict(lh=.050)),
            ('skew',dict(delays=(0.,3.58,6.42))),
            ('free_coincident',dict(delays=(0.,0.,0.),skews=(180.,180.,180.))),
            ('coarse',dict(h=.025)),('fine',dict(h=.005))]:
        yield name,dict(kwargs,angles=samples,record=not full and name in ('early','rapid'))


def reports(model,full=False):
    fn=compile_model()
    totals,logs=[],[]
    for name,kw in tests(full):
        item,trace=experiment(model,fn,name,**kw)
        totals.append(item)
        logs+=trace
    return {'ClearDense.csv':totals} if full else {'Clearance.csv':totals,'Switched.csv':logs}
