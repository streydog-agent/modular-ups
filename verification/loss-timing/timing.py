"""Loss-energy bounds. No controller, surviving module, brake or remote-cap credit."""
from itertools import product
from math import pi, sqrt
from numpy import array, sin, cos, inf, argmin, argmax, minimum, maximum
from records import row
from survey import step
from inputs import PRIMARY, RUN

DELAY = (0.,35.,100.,150.,250.,650.,1000.)
# Head and taps need 46 V plus .10 V uncertainty. Additional .020 V covers
# signed P2 drop (16.8 mV at 2.8 A per station and 1 milliohm per pitch).
LOW = 46.120
PIN = 45.100
ARM = .5*11e-6*15.**2*46./(46.-31.5)
CABLE = .5*10e-6*21.9**2
TAIL = 6.*ARM+CABLE


def demand(r,wire,pin=1000.,aux=None):
    # Use less favorable bias efficiency than the run waveform, cap RUN
    # selector loss at 0.50 W. Bound inverter wire and bank losses at crest.
    dc = RUN/.8+PRIMARY+20.+.50 if aux is None else aux
    extra = dc+wire*(pin/45.)**2
    load = pin+extra
    i = load/46.
    return extra,i,load+r*i*i


def margin(c,r,emin,emax,wire,pin=1000.,aux=None,crest=21.90):
    extra,i,p = demand(r,wire,pin,aux)
    # The wire target itself can require more than the tap minimum.
    floor = max(LOW,PIN+wire*pin/45.)
    room = .5*c*(emin**2-(floor+r*i)**2)
    high = 49.635-.20-.10-r*crest
    full = crest*50.
    absorb = .5*c*(high**2-emax**2)-6.*ARM-.5*10.e-6*crest**2
    return dict(low_internal_V=emin,high_internal_V=emax,allowed_head_V=floor,
                outage_A=i,outage_W=p,room_J=room,hard_stop_us=room*1.e6/p,
                hard_stop_150_V=sqrt(emin**2-2.*p*150.e-6/c)-r*i,
                upper_internal_V=high,reject_W=full,net_absorb_J=absorb,
                hard_dump_us=absorb*1.e6/full,
                stop_150='within' if room>=p*150e-6 else 'refuse',
                dump_35='within' if absorb>=full*35e-6 else 'refuse')


def cases():
    for label,c,r,wire in [
            ('prior',.030,.020,.020),('phase_trial',.036,.018,.020),
            ('selected',.039,.016,.020),('long_dock',.039,.016,.039),
            ('shortage',.039,.020,.020),('upper',.058752,.016,.020)]:
        for cans in (6,5,4):
            eff=c*cans/6.
            rr=r*6./cans
            for name,lo,hi,peak,crest in [
                    ('settled',47.45,48.75,1000.,21.9),
                    ('shifted',47.35,48.85,1000.,21.9),
                    ('power_error',47.45,48.75,1022.7272727,21.9),
                    ('branch_ceiling',47.45,48.75,1000.,25.5)]:
                yield row(case=label,active=cans,stress=name,C_mF=eff*1e3,ESR_mohm=rr*1e3,
                          wire_mohm=wire*1e3,pin_W=peak,sum_peak_A=crest,tail_mJ=(6.*ARM+.5*10.e-6*crest**2)*1e3,
                          **margin(eff,rr,lo,hi,wire,peak,crest=crest))


def roll(v,alpha,w,c,r,wire,peak=1000.):
    """Minimum lower bound for every *sampled* loss onset up to the cut.
    At each endpoint integrate the exact incoming sine and bound remaining
    heat by its peak. At/between endpoints charge the maximum power slope.
    Monotone depletion and the right endpoint make the 5 us subcells safe
    if the physical power shape and upper slope have actually been proved.
    """
    extra,imax,p=demand(r,wire,peak)
    a=peak*.5
    base=p-a
    co,si=cos(alpha),sin(alpha)
    low=v*0.+inf
    at=low.copy()
    out={}
    for u in range(0,1001,5):
        dt=u*1.e-6
        t=w*dt
        e=base*dt+a/w*(co*(1.-cos(t))+si*sin(t))
        end=a*(1.+si*cos(t)+co*sin(t))
        pin=minimum(peak,end+min(dt,5.e-6)*a*w)
        current=(pin+extra)/46.
        head=maximum(0.,v*v-2.*e/c)**.5-r*current
        worst=minimum(head-LOW,head-wire*pin/45.-PIN)
        at[worst<low]=u
        low=minimum(low,worst)
        if u in DELAY:
            k=argmin(low)
            out[u]=(low[k],k,at[k])
    return out


def probes(expanded):
    base = dict(duration_us=90000.)
    for name,c,r,kw in [
            ('phase_trial',.036,.018,{}),('selected',.039,.016,{}),
            ('dock_Cin',.039,.016,dict(ac_wire=.039,ac_bulk=3000.,ac_ind=10.)),
            ('phase_stale',.036,.018,dict(transit_us=960.)),
            ('selected_stale',.039,.016,dict(transit_us=960.)),
            ('matched_stale',.040,.015,dict(transit_us=960.)),
            ('small',.030,.020,{}),('missed',.039,.016,dict(skip=1.))]:
        angles=range(0,360,15) if expanded else (0.,45.,90.,285.,315.,330.)
        onset=10. if name=='missed' else 970.
        for phase in angles:
            yield name,c,r,phase,onset,step('AAA','slow',phase,onset,head_bulk=1.e6*c,
                                           selected=(c in (.039,.040)),
                                           test_mass=1.e6*c,head_esr=r,**base,**kw)


def trajectory(model,expanded):
    # A finite grid in angle and loss onset, no worst-case guarantee in
    # the gaps. A deliberately adverse envelope ignores availability of
    # a dock capacitor even where one is present in the pre-fault model.
    group={}
    for name,c,r,phase,onset,(p,d) in probes(expanded):
        y,z=model.run(p,d,spacing=10.)
        assert z['max_res']<1.e-5
        t=y['usec']-p['event_us']
        sel=t>=0.
        v=y['bank'][sel]
        t=t[sel]
        w=2.*pi*p['hz']
        angle=p['ac_phase']+w*t*1.e-6
        lo=argmin(v)
        by_phase=roll(v,angle,w,c,r,p['ac_wire'])
        group.setdefault(name,[]).append((phase,onset,p,t,v,lo,by_phase))
    out=[]
    for name,series in group.items():
        phase,onset,p,t,v,lo,span=min(series,key=lambda q:min(q[4]))
        c,r,wire=p['head_bulk']*1.e-6,p['head_esr'],p['ac_wire']
        upper=max(max(q[4]) for q in series)
        ceiling=margin(c,r,v[lo],upper,wire)
        for u in DELAY:
            a,_,_,at,_,_,trial=min(series,key=lambda q:q[6][u][0])
            delta,j,trough=trial[u]
            out.append(row(case=name,angles=len(series),C_mF=c*1e3,ESR_mohm=r*1e3,
                           wire_mohm=1e3*wire,inverter_uF=p['ac_bulk'],initial_phase_deg=phase,
                           onset_in_frame_us=onset,minimum_at_us=t[lo],**ceiling,
                           stop_us=u,phase_limited_margin_mV=delta*1000.,
                           worst_phase_deg=a,worst_event_us=at[j],critical_delay_us=trough,
                           sine_only='within' if delta>=0. else 'refuse'))
    return out


def recoil():
    for c,r,initial in ((.036,.018,48.75),(.039,.016,48.75),
                        (.039,.016,48.85),(.0325,.0192,48.75),
                        (.026,.024,48.75),(.030,.020,48.75)):
        for i,delay in product((21.9,25.5),(0.,8.,35.,100.,150.,350.,650.,1000.)):
            tail=6.*ARM+.5*10.e-6*i*i
            w=i*50.
            e=tail+w*delay*1.e-6
            charged=sqrt(initial*initial+2.*e/c)
            head=charged+i*r
            high=head+.20+.10
            yield row(C_mF=c*1.e3,ESR_mohm=r*1.e3,start_V=initial,sum_A=i,
                      export_us=delay,drive_W=w,tail_mJ=tail*1e3,total_mJ=e*1e3,
                      bank_V=charged,head_V=head,tap_guarded_V=high,
                      margin_mV=(49.635-high)*1e3,
                      screen='energy_only' if high<49.635 else 'refuse')


def reports(model,expanded=False):
    return {'Timing.csv':list(cases()),'Recoil.csv':list(recoil()),
            ('LossDense.csv' if expanded else 'Loss.csv'):trajectory(model,expanded)}
