"""Independent trip windows and converter-side absorption after export loss."""
from itertools import product
from math import pi,sqrt
import numpy as np
from records import row
from scipy.signal import lsim

# C uF, installed R, loop ESL uH. Illustrative high-side alternatives.
ELEMENTS={
    'ceramic':(6.,.002,.0005),
    'stock':(557.6,.0365,.060),
    'intact':(557.6,.0315,.045),
    'P':(84.,.035,.015),
    'G':(31.36,.053,.015),
}
CIRCUITS={
    'both_links': ('intact',),
    'one_link':('stock',),
    'R580_open':(),
    'open_plus_P':('P','P'),
    'open_plus_G':('G','G'),
    'R581_open_P':('stock','P','P'),
    'R581_open_G':('stock','G','G'),
    'open_plus_one_P':('P',),
    'open_plus_one_G':('G',),
}


def guard():
    for trial,re,te,ae,ce in [
            ('nominal',0.,0.,0.,0.),
            ('selected',.0005,.0002,.00020,.007),
            ('overlife',.0010,.0005,.00050,.009),
            ('native_scale',.0016,.0006,.00080,.008)]:
        for sign in (-1.,1.):
            ref=2.5*(1.+sign*re)
            top=1851650.*(1.+sign*te)
            bottom=100000.*(1.-sign*te)
            gain=1.+150000.*.999/(10000.*1.001)
            trip=(1.+top/bottom)*(ref+sign*(ae+ce/gain))
            yield row(case=trial,sign=int(sign),ref_V=ref,amp_total_uV=ae*1.e6,
                      comparator_total_mV=ce*1e3,ratio_ppm=1.e6*te,low_gain=gain,
                      rise_trial_V=trip,common_divider_tau_us=15.e-6*top*bottom/(top+bottom),
                      gap_normal_mV=(trip-48.6061-.100-.020)*1.e3,
                      gap_dwell_mV=(trip-48.4-.100-.020)*1.e3,
                      before_earliest_brake_mV=(48.8715-trip)*1.e3,
                      over_48p855_mV=(trip-48.855)*1.e3,
                      screen='static_only' if 48.73<=trip<=48.855 else 'refuse')


def screening():
    for label,c,r in [('both_links',557.6,.0315),('one_link',557.6,.0365),
                      ('R580_open',13.21,0.),('direct_P',168.,.0175),
                      ('direct_G',62.72,.0265),('one_P',84.,.035),('one_G',31.36,.053)]:
        for high,aggregate,delay in product((50.473,50.81),(17.,30.),(1.,3.,5.,10.)):
            # At a separately enforced sum, the maximum sum of squares
            # occurs at one 15 A phase, then the remaining current.
            magnetic=.5*11.*(15.**2+(aggregate-15.)**2)
            tail=magnetic*46./(46.-31.5)
            upper=52.5-.10-aggregate*r
            room=.5*c*(upper**2-high**2)
            need=tail+31.5*aggregate*delay
            yield row(case=label,cap_uF=c,path_mohm=1e3*r,trip_V=high,sum_A=aggregate,
                      gate_us=delay,magnetic_mJ=magnetic*.001,tail_mJ=tail*.001,
                      need_mJ=need*.001,room_mJ=room*.001,
                      margin_mJ=(room-need)*.001,ceiling_us=(room-tail)/(31.5*aggregate),
                      screen='scalar_only' if room>=need else 'refuse')


def local_waveform(label,gate,amps,edge,cer,trip=50.81,clamp=0.,h=.002,park=.50):
    """Conservative current waveform into linear capacitors, including ESL.

    Use a finite upper step and hold full coincident current through the
    delay. Every phase then decays at the 46 V minimum opposing voltage.
    The optional dump is an imposed sink for the first 20 us only. Its
    current floor requires a separate gate and loop verification.
    """
    items=['ceramic',*CIRCUITS[label]]
    y=np.array([ELEMENTS[z] for z in items])
    c,r,l=y.T.copy()
    c[0]=cer
    n=len(c)
    # A current source drives a parallel set of series R-L-C branches.
    # Enforce KCL by solving its derivative at the common terminal.
    z=1./np.sum(1./l)
    def flow(x,di):
        current=x[:n]
        vc=x[n:]
        node=z*(di+np.sum((vc+r*current)/l))
        return np.r_[(node-vc-r*current)/l,current/c]
    a=np.column_stack([flow(q,0.) for q in np.eye(2*n)])
    b=flow(np.zeros(2*n),1.)[:,None]
    t=np.linspace(0.,25.,round(25./h)+1)
    # Smoothstep the make edge, with finite slew. Bound the full-current
    # plateau beyond that edge up to gate time. D503 reverse is not a sink.
    def onset(start,duration):
        u=np.clip((t-start)/duration,0.,1.)
        rate=6.*u*(1.-u)/duration
        return 3.*u*u-2.*u**3,rate/(h*np.sum(rate))
    ramp,dr=onset(0.,edge)
    release=np.zeros_like(t)
    for i in (15.,amps-15.):
        rate=(46.-31.5)/11.
        interval=i/rate
        # Put the discontinuity on a cell. Keep the exact charge by
        # adjusting the decay so both endpoints stay on the grid.
        dt=np.ceil(interval/h)*h
        q=t-gate
        active=(q>h*.1)&(q<dt-h*.1)
        release+=np.where(active,-i/dt,0.)
        ends=np.isclose(q,0.,atol=h*.1) | np.isclose(q,dt,atol=h*.1)
        release[ends]-=i/dt*.5
    # A prescribed lower sink current, chosen below the tested minimum.
    # Never assume this transition if the dump or its own supply is missing.
    on,don=onset(park,.20)
    off,doff=onset(20.,.20)
    di=amps*dr+release-clamp*(don-doff)
    # A repeated zero pole represents the integral of input charge.
    # Use the full matrix exponential, which preserves that Jordan block.
    _,x,_=lsim((a,b,np.eye(2*n),np.zeros((2*n,1))),di,t,interp=True)
    node=trip+z*(di+np.sum((x[:,n:]+x[:,:n]*r)/l,axis=1))
    fast=np.max(node)
    total=np.sum(x[:,:n],axis=1)
    qtarget=np.r_[0.,np.cumsum((di[:-1]+di[1:])*.5*h)]
    charge=np.r_[0.,np.cumsum((total[:-1]+total[1:])*h*.5-np.diff(di)*(h*h/12.))]
    assert np.max(abs(qtarget-total))<1e-4 and abs(total[-1])<1.e-5
    assert np.max(abs(x[:,n:]@c-charge))<1e-5
    saturated=bool(np.min(node)<46.)
    cp=np.sum(c)
    return row(case=label,Cer_uF=cer,all_uF=cp,trip_V=trip,peak_A=amps,edge_ns=edge*1e3,
               gate_us=gate,step_ns=h*1e3,dump_A=clamp,initial_dump_us=park if clamp else '',
               peak_HV_V=fast,occurs_us=t[np.argmax(node)],
               tail_error_A=abs(total[-1]),min_HV_V=min(node),
               max_ceramic_A=np.max(abs(x[:,0])),max_storage_A=np.max(abs(x[:,1:n])) if n>1 else '',
               max_HV_at_100ns=max(node[t<=.10]),end_V=node[-1],
               screen='waveform_only' if fast<52.40 and not saturated else 'refuse')


def pulses():
    for label,(current,gate) in product(CIRCUITS,((17.,5.),(30.,5.),(30.,10.))):
        yield local_waveform(label,gate,current,.050,6.)
    for label in ('open_plus_P','open_plus_G','R581_open_P','R581_open_G'):
        for gate,amps,rise,cer in [(2.,17.,.050,6.),(2.,30.,.050,6.),
                                  (5.,30.,.020,6.),(5.,30.,.050,3.),
                                  (5.,30.,.100,10.)]:
            yield local_waveform(label,gate,amps,rise,cer)
        for park,sink in ((.50,15.),(1.,15.),(2.,15.),(1.,30.),(3.,30.)):
            yield local_waveform(label,5.,30.,.050,6.,clamp=sink,park=park)
    for label in ('R580_open','open_plus_P','open_plus_G','R581_open_G'):
        yield local_waveform(label,5.,30.,.050,6.,h=.001)


def reports():
    return {'HeadTrip.csv':list(guard()),'Local.csv':list(screening()),'LocalWave.csv':list(pulses())}
