"""Current-interruption waveforms on a coupled three-station trunk.

The imposed port currents must be demonstrated by hardware. Exact linear
state propagation with first-order interpolation at each waveform sample.
"""
from math import pi
import numpy as np
from scipy.signal import lfilter, lsim
from records import row


def slope(t,opening,length,smooth):
    # The requested shape is a linear current ramp with a raised-cosine
    # slope transition at each end, or an abrupt linear slope for stress.
    x=np.clip(t-opening,0.,length)
    a=smooth*length
    if not a:
        return 1.-x/length,-((x>0.)&(x<length)).astype(float)/length
    z=np.minimum(x,length-x)
    start=z<a
    w=pi/a
    first=.5*(z-np.sin(w*z)/w)
    area=np.where(start,first,z-a*.5)/(length-a)
    rate=np.where(start,.5*(1.-np.cos(w*z)),1.)/(length-a)
    return np.where(x<=length*.5,1.-area,area),-rate


def matrices(c,r,section,post,ct,ch,lh):
    # Time us, L uH, C uF. s = trunk injections referred to each local tee,
    # b = J104.1 → F1101 → Q90009/10 → tee, x = tee, y = J104.1 / J104.2.
    # V_B is internal common bank. Positive current into BUS48. Auxiliary
    # return currents are frozen across this short interval.
    g=np.minimum.outer(np.arange(1,4),np.arange(1,4))
    rt=.0004+.002*g
    lt=section*g+lh
    vaux=.001*g@np.full(3,2.8)
    l_inv=np.linalg.inv(lt)
    def rhs(x,u):
        s,b,tap,branch=np.split(x[:12],4)
        emissions=u[:3]
        j,dj,bias=u[3:]
        k=np.sum(s)-j
        ds=l_inv@(tap-x[12]-r*k+lh*dj-rt@s+vaux*bias)
        db=(branch-tap-.030*b)/post
        return np.r_[ds,db,(b-s)/ct,(emissions-b)/ch,k/c]
    a=np.column_stack([rhs(x,np.zeros(6)) for x in np.eye(13)])
    b=np.column_stack([rhs(np.zeros(13),x) for x in np.eye(6)])
    return a,b,rt,vaux


def propagate(a,b,ports,t,initial,validate):
    # Exact first-order hold in each eigenmode. Handle the slow and
    # charge-conservation modes by series rather than divided differences.
    poles,modes=np.linalg.eig(a)
    h=t[1]-t[0]
    initial_mode=np.linalg.solve(modes,initial)
    rhs=ports@np.linalg.solve(modes,b).T
    for n,p in enumerate(poles):
        z=p*h
        if abs(z)<1e-4:
            f0=h*(1.+z*(.5+z*(1./6.+z/24.)))
            f1=h*(.5+z*(1./6.+z*(1./24.+z/120.)))
        else:
            f0=h*np.expm1(z)/z
            f1=(f0-h)/z
        drive=np.r_[initial_mode[n],(f0-f1)*rhs[:-1,n]+f1*rhs[1:,n]]
        rhs[:,n]=lfilter([1.],[1.,-np.exp(z)],drive)
    x=rhs@modes.T
    assert np.max(abs(x.imag))<1.e-5
    if validate:
        _,check,_=lsim((a,b,np.eye(13),np.zeros((13,6))),ports,t,initial,interp=True)
        assert np.max(abs(x.real-check))<1e-4
    return x.real


def evolve(tag,initial,current,demand,cut,fall,release,wire_fall,c=.039,r=.016,
           section=.09,post=.112,ct=.001,ch=.001,lh=.020,smooth=.10,
           h=.002,stop=200.,final=2.6,record=False,wire_smooth=None,missing=None):
    c*=1.e6
    a,b,rt,aux=matrices(c,r,section,post,ct,ch,lh)
    poles=np.linalg.eigvals(a)
    assert max(poles.real)<1.e-7
    t=np.linspace(0.,stop,round(stop/h)+1)
    current=np.broadcast_to(current,(3,))
    profile,deriv=slope(t,cut,fall,smooth)
    if wire_smooth is None:
        wire_smooth=smooth
    wire,dwire=slope(t,release,wire_fall,wire_smooth)
    sources=profile[:,None]*current
    rates=deriv*np.sum(current)
    if missing is not None:
        handle,duration=missing
        sudden,rate=slope(t,0.,duration,.10)
        sources[:,handle]=sudden*current[handle]
        rates+=(rate-deriv)*current[handle]
    j=final+(demand-final)*wire
    dj=(demand-final)*dwire
    ports=np.column_stack([sources,j,dj,np.ones_like(t)])
    head0=initial+r*(np.sum(current)-demand)
    tap=head0+rt@current-aux
    init=np.r_[current,current,tap,tap+.030*current,initial]
    x=propagate(a,b,ports,t,init,tag=="step_floor")
    injection=x[:,:3].sum(axis=1)
    slope_total=x@np.sum(a[:3],axis=0)+ports@np.sum(b[:3],axis=0)
    head=x[:,12]+r*(injection-j)+lh*(slope_total-dj)
    tee,branch=x[:,8],x[:,11]
    end=cut+fall
    active=t<=end
    observed=t<=release+wire_fall
    critical=t<=max(end,release+wire_fall)
    def after(values,dt):
        return values[round(dt/h)]
    k=np.argmax(abs(tee-head))
    def maxring(values,mode):
        # Compare residual movement around the slow internal bank.
        delta=values-x[:,12]-mode
        select=t>=max(end,release+wire_fall)
        keys=np.flatnonzero(select & (abs(delta)>.010))
        return t[keys[-1]] if keys.size else max(end,release+wire_fall)
    result=row(case=tag,h_ns=h*1.e3,C_mF=c*.001,ESR_mohm=r*1000.,
               wire_nH=section*1e3,post_nH=post*1e3,tee_pF=ct*1.e6,
               J104_pF=ch*1.e6,head_nH=lh*1000.,shape=smooth,DC_shape=wire_smooth,
               broken_slot=missing[0]+1 if missing else '',broken_us=missing[1] if missing else '',
               open_us=cut,fall_us=fall,dock_open_us=release,dock_fall_us=wire_fall,
               initial_A=np.sum(current),initial_load_A=demand,initial_bank_V=initial,
               initial_head_V=head0,initial_tee_V=tee[0],initial_J104_V=branch[0],
               peak_source_slew_Aus=np.max(-rates),peak_dock_slew_Aus=max(abs(dj)),
               fastest_MHz=max(abs(poles.imag))/(2.*pi),
               head_min_V=min(head[critical]),head_max_V=max(head),
               low_tee_V=min(tee[critical]),high_tee_V=max(tee),
               low_J104_connected_V=min(branch[active]),high_J104_connected_V=max(branch[active]),
               low_all_taps_V=np.min(x[critical,6:12]),high_all_taps_V=np.max(x[:,6:12]),
               peak_diff_us=t[k],peak_diff_V=tee[k]-head[k],
               trigger_to_mid_tee_V=after(tee,cut+.5*fall),
               at_cut_tee_V=after(tee,end),at_cut_J104_V=after(branch,end),
               at_150_tee_V=after(tee,150.),end_tee_V=tee[-1],
               ring_last_10mV_us=maxring(tee,-final*r-aux[2]),
               after_wave_max_AC_A=np.max(abs(injection[t>=end+1.])),
               front_load_floor_V=min(head[observed]),
               screen='linear_only' if np.min(x[critical,6:12])>46.10 and
                      np.max(x[:,6:12])<49.535 else 'refuse')
    traces=[]
    if record:
        # Save landmarks and extrema. The full 1–2 ns integrations run offline.
        samples=np.r_[0.,cut,cut+fall*.1,cut+fall*.5,end,end+.02,end+.5,
                      release,release+wire_fall*.5,release+wire_fall,
                      4.,8.,10.,20.,32.,35.,40.,60.,100.,149.,150.,151.,175.,stop,t[k]]
        for w in (head,tee,branch,injection):
            samples=np.r_[samples,t[np.argmin(w)],t[np.argmax(w)]]
        for ix in np.unique(np.clip(np.round(samples/h).astype(int),0,len(t)-1)):
            traces.append(row(case=tag,from_trigger_us=t[ix],source_A=np.sum(sources[ix]),
                              sum_A=injection[ix],load_A=j[ix],head_V=head[ix],bank_V=x[ix,12],
                              tee_1_V=x[ix,6],tee_2_V=x[ix,7],tee_3_V=tee[ix],
                              branch_3_if_still_connected_V=branch[ix],
                              dsource_Aus=rates[ix],dload_Aus=dj[ix]))
    return result,traces


def experiments():
    for tag,start,src,sink,final,opt in [
            ('step_floor',46.680,5.5,24.50,2.6,{}),
            ('step_crest',46.680,7.3,24.50,2.6,{}),
            ('wider',46.71,7.3,24.5,2.6,dict(c=.040,r=.015)),
            ('normal',47.45,7.3,24.5,2.6,{}),
            ('threshold',48.855-.016*(21.9-2.6),7.3,2.6,2.6,{}),
            ('hidden',48.855,7.3,2.6,2.6,{}),
            ('hot_5',48.855,7.3,2.6,2.6,dict(c=.0325,r=.0192)),
            ('stale',46.60,5.5,24.50,2.6,{}),
            ('segment',46.68,5.5,24.5,2.6,dict(post=.150,section=.12)),
            ('broad',46.68,5.5,24.50,2.6,dict(post=.087,section=.055)),
            ('few_pF',46.68,5.5,24.50,2.6,dict(ch=.0002,ct=.0002)),
            ('extra_C',46.68,5.5,24.5,2.6,dict(ch=.047,ct=.047))]:
        yield (tag,start,src,sink,10.,25.,130.,20.),dict(opt,final=final,record=tag in
                            ('step_floor','threshold','segment'))
    for opening in (10.,12.):
        for duration in (22.,23.):
            for pickup in (10.,20.):
                key=f'brisk_{int(opening)}_{int(duration)}_{int(pickup)}'
                yield (key,46.68,7.3,24.5,opening,duration,pickup,20.),dict(
                       section=.120,post=.150,record=key=='brisk_10_22_20')
    yield ('brisk_lower',46.65,7.3,24.5,10.,22.,20.,20.),dict(section=.120,post=.150)
    yield ('brisk_stale',46.60,7.3,24.5,10.,22.,20.,20.),dict(section=.120,post=.150)
    yield ('brisk_early',46.68,7.3,24.5,4.,20.,20.,20.),dict(section=.120,post=.150)
    yield ('brisk_late',46.68,7.3,24.5,10.,22.,25.,20.),dict(section=.120,post=.150)
    yield ('brisk_40',46.71,7.3,24.5,10.,22.,20.,20.),dict(
          section=.120,post=.150,c=.040,r=.015)
    for duration in (1.,4.,8.,15.,20.,25.):
        yield (f'fast_{int(duration)}',46.68,5.5,24.5,35.-duration,duration,130.,20.),{}
        yield (f'linear_{int(duration)}',46.68,5.5,24.5,35.-duration,duration,130.,20.),dict(smooth=0.)
    # Distinct abrupt removal from a loaded head at a crest. The source
    # trigger can be blind at the AC zero crossing. 25 A stresses the switch.
    for duration in (1.,4.,20.):
        yield (f'dock_{int(duration)}',48.75,7.30,27.6,10.,25.,1.,duration),dict(record=True)
    for label,start,j in [('trough',46.68,24.5),('high',48.75,27.6)]:
        for duration in (1.,4.,8.,20.):
            for sf in (0.,.10):
                key=f'{label}_dock_{int(duration)}_{int(sf*100)}'
                yield (key,start,7.3,j,10.,22.,20.,duration),dict(
                    section=.120,post=.150,wire_smooth=sf)
    for slot in range(3):
        for duration in (.25,1.,4.,12.):
            key=f'rupture_{slot+1}_{duration:g}'
            yield (key,46.68,7.3,24.5,10.,22.,20.,20.),dict(
                section=.120,post=.150,missing=(slot,duration),record=slot==2 and duration==1.)
    for duration in (20.,25.):
        yield (f'fine_{int(duration)}',46.68,5.5,24.5,35.-duration,duration,130.,20.),dict(h=.001)


def reports():
    lines,logs=[],[]
    for args,opt in experiments():
        line,log=evolve(*args,**opt)
        lines.append(line)
        logs+=log
    return {'Trunk.csv':lines,'Ring.csv':logs}
