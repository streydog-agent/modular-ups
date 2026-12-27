"""Short-time backfeed sensitivities. No reverse permission or clamp qualification."""
from itertools import product
from math import pi
import numpy as np
from scipy.linalg import expm
from records import row
from ripple import spectrum

T = np.r_[np.arange(0.,2.,.025),np.arange(2.,25.,.1),np.arange(25.,350.01,.5)]


def stop_dynamics(model, pack, command, lead, c, r, esl, duration, samples=64):
    """States are four currents and three capacitor voltages relative to pack.
    KCL holds at the common load node. Active input current ramps down over
    duration, after which the open (stuck-conducting barrier) response is free.
    Take microseconds, microhenries, microfarads, V, A, ohms.
    """
    vs, rp, force=pack
    wires = rp+force
    lb = np.array([lead,esl,esl,.002])
    rb = np.array([wires,r,r,.005])
    cb = np.array([c,c,1.])
    shunt = 1./np.sum(1./lb)
    h, sign = 1./lb,np.array([-1.,1.,1.,1.])
    def dx(x,d):
        q = (-rb*x[:4] - np.r_[0.,x[4:]])*h
        node = shunt*(-d-np.dot(q,sign))
        return np.r_[q+sign*node*h,x[1:4]/cb],node
    a=np.column_stack([dx(x,0.)[0] for x in np.eye(7)])
    b=dx(np.zeros(7),1.)[0]
    # Initial ripple from both individual phase waveforms at each phase of
    # the master. Capacitor admittances and cable KVL match the transient.
    v=vs-wires*command
    s,low,_,waves=spectrum(model,v,49.5,(8.1,11.),command,.525,175.)
    u=np.exp(s[:,None]*10.*np.arange(samples)[None,:]/samples)
    z=rb[:,None]+lb[:,None]*s
    z[1:]+=1./(cb[:,None]*s)
    ac=-low/np.sum(1./z,axis=0)
    coeff=sign[:,None]*ac/z
    expect=sum(w[3] for w in waves)
    initial=np.zeros((7,samples))
    initial[:4] = 2.*(coeff@u).real
    initial[4:] = 2.*((coeff[1:]/(cb[:,None]*s))@u).real
    initial[0]+=expect
    initial[4:]-=wires*expect
    # Keep the exact triangular current at the release phase. Assign the
    # Fourier truncation residual to the highest-bandwidth ceramic.
    before=np.zeros(samples)
    for w,angle,l in zip(waves,(0.,175.),(8.1,11.)):
        tau=(10.*np.arange(samples)/samples-angle*10./360.)%10.
        before+=np.where(tau<w[6],w[2]+v*tau/l,
                         np.maximum(0.,w[5]+(v-49.5)*(tau-w[6])/l))
    error=-sign@initial[:4]-before
    initial[3]+=error
    delta=-before/duration
    aug=np.zeros((8,8))
    aug[:7,:7]=a
    aug[:7,7]=b
    state=np.vstack([initial,delta])
    # Exact propagation at the ramp boundary. Keep the singular KCL mode
    # intact. Matrix powers below apply only to output observations.
    end=(expm(duration*aug)@state)[:7]
    if np.max(abs(sign@end[:4]))>1.e-8:
        raise ArithmeticError('end KCL')
    def observe(times,matrix,start,within):
        w,v=np.linalg.eig(matrix)
        if within:
            # The augmented zero eigenvalue can be defective. Direct
            # propagation on the very short ramp is inexpensive.
            return np.stack([expm(q*matrix)[:7]@start for q in times])
        fields=np.einsum('ik,tk,kj->tij',v,np.exp(times[:,None]*w),np.linalg.inv(v))
        return (fields.real@start).real
    ramp=T<duration
    out=np.concatenate([observe(T[ramp],aug,state,True),observe(T[~ramp]-duration,a,end,False)])
    i=out[:,0]
    q=(-rb[None,:,None]*out[:,:4]-np.pad(out[:,4:],((0,0),(1,0),(0,0))))*h[None,:,None]
    node=vs+shunt*(-delta*ramp[:,None]-np.sum(q*sign[None,:,None],axis=1))
    if np.max(abs(np.sum(out[~ramp,:4]*sign[None,:,None],axis=1)))>1e-6:
        raise ArithmeticError('KCL drift')
    return i,node,before,max(abs(error))


def reverse_rows(model):
    # Lower and upper corners are independent experiments. No polarization,
    # front MOSFET ideal diode regulation, limiter or TVS gives protection here.
    for label,pack,peak in [('A',(24.8,.04,.065),11.485),
                            ('C',(29.1,.006,.04),9.758),
                            ('low_R',(24.8,.003,.030),11.485)]:
        for lead in (.50,.83,1.,2.):
            for shape,c,r,esl in [('aged',84.,.035,.050),('fresh',150.,.017,.020),
                                  ('cold_low_R',84.,.012,.020),
                                  ('G_hot',31.36,.053,.050),('G_cold',31.36,.026,.020)]:
                for current in (.040,.50,2.25,5.5,peak):
                    if shape not in ('aged','G_hot','G_cold') and current not in (.040,peak):
                        continue
                    for fall in (.20,2.) if current==peak else (.20,):
                        i,node,load,err=stop_dynamics(model,pack,current,lead,c,r,esl,fall)
                        rev=np.maximum(-i,0.)
                        energy=rev*(pack[0]-pack[1]*i)
                        def integ(a):
                            return np.cumsum((a[:-1]+a[1:])*np.diff(T)[:,None]/2.,axis=0)
                        q,total=integ(rev),integ(energy)
                        idx=np.flatnonzero(np.min(i,axis=1)<-1.e-7)
                        z=T[max(idx[0]-1,0)] if idx.size else ''
                        def upto(t):
                            return float(np.max(q[np.searchsorted(T,t)-1]))
                        yield row(pack=label,Voc=pack[0],R_mohm=1000.*sum(pack[1:]),
                                  cable_uH=lead,pair=shape,each_C_uF=c,
                                  each_total_nH=1.e3*esl,each_mohm=1.e3*r,
                                  target_A=current,off_ramp_us=fall,angles=i.shape[1],
                                  min_initial_A=min(i[0]),min_load_A=min(load),KCL_correction_A=err,
                                  max_node_V=np.max(node),first_negative_cell_us=z,
                                  reverse_A=np.max(rev),max_uC_at_2us=upto(2.),
                                  max_uC_at_4us=upto(4.),max_uC_at_6us=upto(6.),max_uC_at_8us=upto(8.),
                                  max_uC_at_12us=upto(12.),
                                  max_uC_at_20us=upto(20.),max_uC_at_50us=upto(50.),
                                  max_uC_at_350us=np.max(q[-1]),max_mJ_at_350us=np.max(total[-1])*.001,
                                  screen='reverse' if idx.size else 'finite_grid_only')


def clamp():
    for side,v,i,l,lo,hi in [('LV',29.1,17.,2.,35.,55.),('LV',31.5,17.,2.,35.,55.),
                              ('LV',31.5,17.,10.,35.,55.),('HV',49.635,7.30,.85,55.,72.),
                              ('INV',49.635,22.23,10.,55.,72.)]:
        for vclamp in (lo,hi):
            magnetic=.5*l*i*i
            dt=l*i/(vclamp-v)
            energy=magnetic*vclamp/(vclamp-v)
            yield row(location=side,drive_V=v,crest_A=i,loop_uH=l,actual_clamp_V=vclamp,
                      flux_mJ=magnetic*.001,to_zero_us=dt,
                      absorber_mJ=energy*.001,peak_kW=1e-3*i*vclamp,
                      remaining_to_35_us=35.-dt,remaining_to_150_us=150.-dt,
                      screen='constant_sink_only')


def reports(model):
    return {'Backfeed.csv':list(reverse_rows(model)),'Clamps.csv':list(clamp())}
