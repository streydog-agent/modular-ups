"""Analysis of a candidate only. Currents in A, power W, voltages V, SI time unless named."""
from itertools import product
from math import exp, log, pi, sqrt
import cmath
from pathlib import Path
import csv

HERE = Path(__file__).resolve().parent
SUPPLY = ('SYS12', 'SYS5', 'SYS3V3', 'SYS10V5')
NOM = (12., 5., 3.354, 10.53)
# Launch windows from the compact #86 trial, not component ratings.
WINDOW = [(10.892929,12.556634),(4.859650,5.136707),(3.231312,3.430053),(10.277035,10.777515)]
R_LOSS = (.062, .016, .016, .098)  # hot common series path to first bar
R_SPUR = (.12, .030, .030, .050)   # drop beyond individual tap
RV = .039
RUN = .130  # two fuses, six run FETs, shunts, active limiter and copper
GD = .075  # raw post off-shunt allowance


def table(data):
    return [{k:(round(v,6) if type(v) is float else v) for k,v in point.items()}
            for point in data]


def cpl(e, r, p):
    """Higher root of v = e - r * p/v."""
    d=e*e-4*r*p
    if d < 0 or e <= 0:
        raise ValueError('no sustained load point')
    return (e+sqrt(d))*.5


def pickup():
    # R=2m, A3 gain 50. Centre DAT/2, positive limit at DAT x (150/160).
    # Separate drift, gain and common-mode uncertainty allocation.
    for delta in (.003,.01):
        for v in (24.5,29.2):
            lows, highs=[], []
            for s,t,b in product((-1,1),repeat=3):
                ref=3*(1+s*delta)
                ratio=150*(1+t*.005)/(10*(1-t*.005)+150*(1+t*.005))
                # Both correlated and independent reference fault substitutions.
                for mid in (ref*.5,1.5*(1+b*delta)):
                    for polarity in (-1,1):
                        k=.1*(1-polarity*.03)*(1-polarity*.00021)
                        error=.006+.001+.000040*50
                        trip=(ref*ratio-mid+polarity*error)/k
                        lows.append(trip)
                        highs.append(trip+GD)
            lo, hi=min(lows),max(highs)
            yield dict(ref_fraction=delta,post=v,early_A=lo,late_A=hi,
                       dynamic_room_A=15-hi,at_0p7_A=hi+.7,
                       inductive_time_ns=1000*(15-hi)/v,
                       reaches_15A='Refuse' if hi+.7>15 else 'Static only')


def limits():
    # Control means away from both trips. These include observation and arrest errors.
    for hold_ms in (1,10,100,1000):
        jmax, low, high=6.24,-.5,8.2
        avg=min(high,jmax+.8*(jmax-low)/hold_ms)
        irms=sqrt((high+low)*avg-high*low)
        yield dict(T_ms=hold_ms,mean_ceiling=avg,absolute_A=high,negative_A=low,
                   rms_ceiling=irms,each_hot_link_W=irms**2*.019,
                   each_seat_pair_W=irms**2*.006,
                   dual_loss_W=irms**2*.050,separate_rms_limit=6.5,
                   hot_rms_2x=6.5**2*.050,steady_rating='Open')


def thresholds():
    # Check actual transfer functions separately from the signed DC peak assumptions.
    for name,r,g,zero,imax in [
            ('R9670 aggregate',.002,50,1.5,15),('R9672 cold',.005,50,1.5,11.1),
            ('R411 main',.002,50,1.5,15),('R591 or 592',.005,20,1.5,20),
            ('R502 branch',.005,50,1.5,8.2),('R2401 or R24b',.002,50,1.5,25)]:
        yield dict(signal=name,zero_V=zero,slope=r*g,check_A=imax,
                   positive_V=zero+r*g*imax,negative_0p5_V=zero-.5*r*g,
                   margin_to_4p8=4.8-zero-r*g*imax,shunt_peak_W=r*imax**2)


def thermal():
    # No ambient or fan approval inferred from a free air or shutoff number.
    for flow,pressure in [(4,155),(5,127),(6,98)]:
        for watts in (220,240,276):
            losses=watts/.84-watts
            extra=12*.355+5*.42+3.354*.42+10.53*.12+GD*29.2
            q=losses+extra
            volume=flow*.000471947
            speed=volume/(60*14*.60e-6)
            dp=1.16*speed**2/2
            upper=30+q/(1.16*1005*volume)
            yield dict(DC=watts,CFM=flow,path_W=losses,bay_W=q,
                       outlet_C=upper,effective_K_W_to_60=(60-30)/q,
                       max_K_W_above_bulk_to_100=(100-upper)/q,
                       fan_10p2V_Pa=pressure,v_m_s=speed,max_loss_K=pressure/dp,
                       pad_only_K_W=.0005/(3*48*12e-6*4))


def path():
    for case,num in [('Socket',10),('Budget',6)]:
        for amps in (11.,12.,15.):
            # H post external fuse and harness plus board and common pair.
            common=.0220+.0058+2*.00207+2*.00846
            main=num*.00846+.00311+.005
            temp=amps**2*(common+main)
            branch_rms=6.5
            fets=4 if num==10 else 2
            branch=branch_rms**2*(.050+.0052+.012+.007+fets*.01278)
            # Charging path losses separately from measured conversion.
            oring=2*.66*5.3
            yield dict(option=case,amps=amps,common_mohm=1000*common,
                       main_mohm=1000*main,drop_V=amps*(common+main),
                       input_W=temp,bridge_export_W=branch,diodes_W=oring,
                       remaining_W_at_240_84pct=240/.84-240-temp-branch-oring,
                       four_switch_Qg_W=4*87e-9*100000*10.53)


def faults():
    for ind in (1,5,25,100):
        for us in (.1, 1., 3., 10., 45.):
            i0=13.9
            # Illustrative RL step, not a guaranteed pack or wiring impedance.
            r=.040
            v=29.2
            final=v/r+(i0-v/r)*exp(-r*us/ind)
            yield dict(L_uH=ind,t_us=us,at_40mohm_A=final,
                       stored_mJ=.0005*ind*final**2,
                       lossless_increment_A=v*us/ind,
                       trip='Refuse H-only steady basis' if final>15 else 'No pulse qualification')


def fuse():
    # Compare intact links at the charged-can limit and a failed-to-short can.
    for code,mohm,melting in [('010',10.5,206),('015',5.05,292),('020',3.55,631)]:
        for name,cap,df,v in [('new',.00544,.20,48),('age',.005,.40,46),
                              ('tight_retire',.005,.34,46),('energy',.009792,.20,52.5)]:
            esr=df/(2*pi*120*cap)
            lead=.004
            link=mohm*1e-3*1.5+lead
            total=.0005+(esr+link)/6
            # Faulted can has effectively zero series ESR. Model five feeding its link.
            loop=(esr+link)/5 + link+.002
            i2t=(5*cap*v*v/2)/loop
            yield dict(axial='0324'+code+'.MXP',cartridge='0314'+code+'.MXP',
                       screen=name,cold_mohm=mohm,nominal_melt_A2s=melting,
                       hot_path_mohm=link*1000,c_mF=cap*6000,total_mohm=total*1000,
                       in_20mohm=total<=.020,initial_A=v/loop,
                       five_link_A2s=i2t,ratio_to_typical=i2t/melting,
                       short_in_single_can_A2s=cap*v*v/(2*(esr+link+.002)))


def gate_feeds(n, state):
    with (HERE/'Loads.csv').open() as f:
        census=list(csv.DictReader(f))
    def use(node):
        return [sum(float(r[s+'_A']) for r in census if r['node']==node) for s in SUPPLY]
    head,station,fan=(use(s) for s in ('head','station','fan'))
    running={'transfer':1, 'run':n,'pickup':n-1, 'all_pick':0}[state]
    starting={'transfer':0,'run':0,'pickup':1,'all_pick':n}[state]
    fan_units=running + 3*starting
    local=[[a+(fan[j] if i<running else 3*fan[j] if i<running+starting else 0)
            for j,a in enumerate(station)] for i in range(n)]
    current=[head[j]+n*b+fan_units*fan[j] for j,b in enumerate(station)]
    total=2+sum(a*b/(1 if j==0 else .80) for j,(a,b) in enumerate(zip(current,NOM)))
    return total,local,current


def regulation(grade):
    ref=.0025 if grade=='moderate' else .006
    def interval(a,b,nom,tol,leak):
        lo=(nom-tol)*(1+a/b*.9975/1.0025)-a*1.0025*leak
        hi=(nom+tol)*(1+a/b*1.0025/.9975)+a*1.0025*leak
        return lo,hi
    # Include the manufacturer's 0.15% full load variation, both sides of ripple and lead set.
    set12=12-60.45/(998+10.2)
    spread=12*(.010+.0015+.0015+.0002*(50 if grade=='moderate' else 80))+.202
    return [(set12-spread,set12+spread),
            interval(7333,1000,.6,ref,.1e-6),interval(4590,1000,.6,ref,.1e-6),
            interval(9330,1200,1.2,.012,.4e-6)]


def rise(n, station, exports, pole):
    # P2 direction positive for returning auxiliaries. No extra common or separate ground path.
    p2,loss=0.,0.
    cumulative=[0.]*4
    for i in range(n):
        feed=[sum(row[j] for row in station[i:]) for j in range(4)]
        pos=sum(exports[i:])
        returning=sum(feed)-pos
        p2 += returning*pole
        loss += pole*(pos**2+returning**2+sum(x*x for x in feed))
        for j in range(4):
            cumulative[j] += feed[j]*pole
        yield i,p2,list(cumulative),loss


def rails():
    for n,state in product((3,4),('transfer','run','pickup','all_pick')):
        total,station,amps=gate_feeds(n,state)
        yield dict(n=n,state=state,**dict(zip(SUPPLY,amps)),SYS12_W=total,
                   minimum_V=regulation('moderate')[0][0],SYS12_total_A=total/11.39,
                   trial_52W_transfer='Yes' if state=='transfer' and total<=52 else 'No',
                   primary_75pct_W=total/.75,remote='Off' if state=='transfer' else 'Separate permit')


def rail_drop():
    for n,grade,pole in product((3,4),('moderate','wide'),(.00065,.001,.002)):
        spans=regulation(grade)
        for j,rail in enumerate(SUPPLY):
            levels=[]
            for state in ('run','transfer','pickup'):
                _,station,_=gate_feeds(n,state)
                loading=sum(row[j] for row in station)
                for export in (-1,0,6.3,None):
                    src=[sum(row) if export is None else export for row in station]
                    for i,p2,forward,loss in rise(n,station,src,pole):
                        # No upper credit for any positive-line drop.
                        sag=loading*R_LOSS[j]+forward[j]+station[i][j]*R_SPUR[j]+p2
                        levels.append((spans[j][0]-sag,spans[j][1]-min(0,p2),p2,
                                       state,i+1,'cancel' if export is None else str(export)))
            lo=min(levels)
            top=max(x[1] for x in levels)
            yield dict(n=n,grade=grade,pole_mohm=pole*1000,rail=rail,lowest=lo[0],
                       highest=top,low_mV=(lo[0]-WINDOW[j][0])*1000,
                       high_mV=(WINDOW[j][1]-top)*1000,low_slot=lo[4],
                       low_state=lo[3],low_export=lo[5],
                       max_abs_P2=max(abs(x[2])for x in levels),
                       screen='Refuse' if lo[0]<WINDOW[j][0] or top>WINDOW[j][1] else 'Static only')


def transfer(label, post=24.5, load=52., support=85., cap=.001, bank=.030,
             gap=50, pre=3.465, slew=4500, limiter=True, eta=.75, step=4, run_R=RUN):
    """Explicit midpoint bus and converter stores, with idealised measured gate profile.

    This screen does not rely on an instantaneous current limit for acceptance.
    Delivered power, source support and the gate trajectory are requirements.
    """
    power=load/eta
    # Cold Schottky and concurrent start branch allowance.
    initial=cpl(post-.80-.10,.160,power)
    e,b=initial,48.2
    r,rb,rc=run_R,.020,.020
    timed=0
    command=None
    minimum, bus_min=e,b
    peak=raw_peak=pre_j=sw_j=peak_pre=peak_sw=clip_j=0.
    limit=.0485/(.005*1.03)
    def solve(x,y,t):
        src=support/48.5*(1-exp(-max(0.,t-gap-850)/1000))-.020
        remaining=1. if command is None else max(0.,min(1.,1-(t-command)/slew))
        rs=remaining*pre
        if t < gap:
            vin=cpl(x,rc,power)
            return vin,y+rb*src,0.,0.,-power/vin,src,0.,0.,0.
        a=r+rb+rs
        eq=(x*a+rc*(y+rb*src))/(a+rc)
        free=cpl(eq,a*rc/(a+rc),power)
        request=max(0.,(y+rb*src-free)/a)
        current=min(request,limit) if limiter else request
        vin=cpl(x+current*rc,rc,power)
        bus=y+rb*(src-current)
        # Parallel bypass shares the voltage across R91206. Dissipation during crossover.
        pr=pre*(remaining*current)**2
        pq=pre*remaining*current**2-pr
        return (vin,bus,current,request,current-power/vin,src-current,
                pr,pq,max(0.,current*(bus-vin-current*(r+rs))))
    while timed < 20000 and minimum>18 and bus_min>46:
        dt=min(step, gap-timed) if timed<gap else step
        dt_s=dt/1e6
        v,va,_,_,i,j,*_=solve(e,b,timed)
        if timed>=gap and command is None and va-v<=9:
            command=timed+450
        val=solve(e+dt_s*i/(2*cap),b+dt_s*j/(2*bank),timed+dt/2.)
        vin,bus,current,uncapped,icap,ibank,rw,qw,clamp=val
        minimum=min(minimum,v,vin)
        bus_min=min(bus_min,va,bus)
        peak=max(peak,current)
        raw_peak=max(raw_peak,uncapped)
        peak_pre=max(peak_pre,rw)
        peak_sw=max(peak_sw,qw)
        pre_j+=rw*dt_s
        sw_j+=qw*dt_s
        clip_j+=clamp*dt_s
        e+=icap*dt_s/cap
        b+=ibank*dt_s/bank
        timed+=dt
    # Positive reserve must still exist at the floor. Prove actual gates separately.
    remaining=support/48.5-.020-power/45.6
    reject=[]
    if minimum<18: reject.append('UWE input')
    if bus_min<46: reject.append('BUS')
    if command is None or timed<command+slew: reject.append('timeout')
    if remaining<=0: reject.append('recovery')
    if abs(va-v)>.300: reject.append('residual')
    if raw_peak>limit: reject.append('depends on clamp')
    return dict(case=label,post=post,load=load,support=support,cap_uF=cap*1e6,
                bank_mF=bank*1000,gap_us=gap,slew_us=slew,limited=limiter,
                Rpre=pre,hot_mohm=run_R*1000,
                initial=initial,min_pin=minimum,min_bus=bus_min,command_us=command or 0,
                peak_A=peak,raw_A=raw_peak,R_W=peak_pre,R_J=pre_j,Q_W=peak_sw,Q_J=sw_j,
                clamp_J=clip_j,final_delta=va-v,reserve_A=remaining,
                screen=' + '.join(reject) or 'Model only')


def transfers():
    for post,cap,pre,active,res in product((24.5,29.2),(.00047,.001),
                                          (3.135,3.465),(False,True),(.075,RUN)):
        yield transfer('Staged',post=post,cap=cap,pre=pre,limiter=active,run_R=res)
    for w in (85.,92.):
        yield transfer('Heavy',load=62.25005,support=w)
    yield transfer('Short ramp',slew=1500)
    yield transfer('Fast bypass',slew=30,limiter=False)
    yield transfer('Low R bypass',slew=30,limiter=False,run_R=.075)
    yield transfer('Lost ramp',slew=30,limiter=True)
    yield transfer('Long gap',cap=.00047,gap=1000)
    yield transfer('Low input',post=20.,cap=.00047)
    yield transfer('Late support',support=58.)


def startup():
    for m, volts, rnom, cmax, idle, dwell in [
            ('H pre',29.2,12.,.001,.016,.1),
            ('H inhibited fault',29.2,12.,.001,.15,.1),
            ('Local only',29.2,24.,.0021,.002,.500),
            ('Inverter test',52.5,12.,.003,.002,.250),
            ('Inverter remote lost',52.5,12.,.003,.25,.250)]:
        rh=rnom*1.05+.16
        residual=(volts-idle*rh)*exp(-dwell/(rh*cmax))+idle*rh
        yield dict(case=m,source=volts,R=rnom,max_uF=cmax*1e6,dwell_ms=1e3*dwell,
                   initial_peak=volts/(.95*rnom),peak_W=volts**2/(.95*rnom),
                   energy_J=.5*cmax*volts**2,off_A=idle,residual=residual,
                   status='Verify' if residual<=.300 else 'Refuse')


def discharge():
    for name,c,r,v in [('Each bank',.009792,1050,52.5),('C502',.0011316,7625,52.5),
                       ('Dock DC',.003,1050,52.5),('Adverse dock DC',.01,1050,52.5),
                       ('Primary',.001,7575,52.5),('Spur',.000001,101000,52.5),
                       ('HV island',18.23e-6,333300,52.5)]:
        for leakage in (0.,.00005):
            final=r*leakage
            secs='unreachable' if final>=.5 else r*c*log((v-final)/(.5-final))
            yield dict(node=name,cap_uF=c*1e6,resistance=r,stored_J=.5*c*v*v,
                       recharge_uA=leakage*1e6,final=final,time_to_0p5_s=secs,
                       max_steady_injection_uA=.5e6/r,release='Never by timer')


def triangular(v,bus,f,ind,avg,phase):
    """Falling output pulse of ideal isolated phase, includes discontinuous operation."""
    rise=v*(1-v/bus)/(f*ind)
    span=min(1.,sqrt(2*avg/rise))
    lo=max(0.,avg-rise/2)
    hi=lo+rise*span
    width=span*v/bus
    start=phase+span-width
    assert abs((hi+lo)*width*.5-avg*v/bus)<1e-7
    return hi,sqrt(span*(lo*lo+lo*hi+hi*hi)/3),start,width,lo


def ripple():
    for output,extra,lower in ((240,0,8.1),(240,2.64,8.1),(276,2.64,8.1),(276,2.64,7.2),(300,2.64,8.1)):
        peak=rms=phase_peak=phase_rms=0.
        grid=product((22.05,29.2),(48,52.5),(99.497e3,100.508e3),(.486,.514),(.475,.525),
                     (lower*1e-6,11e-6),(lower*1e-6,11e-6),(.030,.090),
                     (6e-6,15e-6),(.020,.045))
        for count,(v,b,f,phase,share,l1,l2,r,cc,esr) in enumerate(grid,1):
            stages=[triangular(v,b,f,l,11.779*s,t)
                    for l,s,t in [(l1,share,0),(l2,1-share,phase)]]
            phase_peak=max(phase_peak,max(a[0]for a in stages))
            phase_rms=max(phase_rms,max(a[1]for a in stages))
            powers=[]
            for k in range(1,65):
                z=2j*pi*k
                w=z*f
                boost=0j
                for hi,_,start,width,lo in stages:
                    end=cmath.exp(-z*width)
                    # Integral of a linear ramp over the conducting fraction.
                    boost += cmath.exp(-z*start)*(
                        (hi-lo*end)/z+(lo-hi)*(1-end)/(width*z*z))
                local=esr+1/(w*.0005576)+w*12e-9
                ceramic=.003+1/(w*cc)+w*2e-9
                depot=local*ceramic/(local+ceramic)
                path_r=r+w*(extra+.05)*1e-6
                powers.append(abs(boost*depot/(path_r+depot)))
            peak=max(peak,2*sum(powers))
            rms=max(rms,sqrt(2*sum(a*a for a in powers)))
        lowfreq=.0011316*2*pi*120*.60
        crest=output/46+lowfreq+peak
        yield dict(DC_W=output,min_L503_uH=extra,min_L501_uH=lower,corners=count,harmonics=64,
                   branch_mean_at_46=output/46,LF_peak=lowfreq,HF_peak=peak,HF_RMS=rms,
                   AC_RMS=sqrt(rms**2+lowfreq**2/2),
                   branch_peak=crest,early_peak_margin=7.5-crest,mean_room=6.-output/46,
                   ideal_phase_peak=phase_peak,ideal_phase_rms=phase_rms,
                   ideal_AC_rms=sqrt(phase_rms**2-(11.779*.525)**2))


def dock():
    for family,dc,max_w in [('GFCI direct',.039,450),('AC monitored',.039,450),
                            ('Hot DC',.066,450),('Oversize',.039,750)]:
        for pf in (1.,.95,.80):
            rms=450/(116.4*pf)
            resist=.43 if family=='AC monitored' else 0.
            ac=450+resist*rms*rms
            # Voltage at the load after any external protection is lower than 116.4.
            power=ac/.90
            amps=power/45
            low=46-2*amps*dc-.10
            yield dict(scheme=family,pf=pf,load_A=rms,VA=450/pf,
                       minimum_contact_loss_W=0 if resist==0 else 'Unspecified',
                       stress_contact_W=resist*rms*rms,required_inverter_W=ac,
                       rating_spare_W=max_w-ac,terminal_V=low,
                       DC_heat=1.5*amps**2*dc,
                       min_load_W_32ohm=116.4**2/32,max_load_W_32ohm=123.6**2/32,
                       headroom_at_450VA_assumption=max_w-450/pf,
                       gate='No margin' if max_w==450 else 'Oversize')


def observation():
    # A DC meter alone does not constrain reactive or distorted AC loads.
    for eta_lo,eta_hi,uncertainty,joules in ((.90,.90,0,0),(.90,.94,.02,0),
                                            (.90,.94,.02,2),(.86,1.,.03,5)):
        meter=(450-joules)/(eta_hi*(1+uncertainty))
        yield dict(eta_lo=eta_lo,eta_hi=eta_hi,relative_meter_error=uncertainty,
                   storage_allowance_per_s=joules,DC_meter_ceiling_W=meter,
                   needed_for_450_W=450/eta_lo,
                   corresponding_lower_W=meter*(1-uncertainty)*eta_lo,
                   VA_RMS_peak='Unknown')


def service():
    for starts in (1,10,30,100):
        for years in (1,3,5):
            mating=starts*12*years
            yield dict(starts_per_month=starts,years=years,cycles=mating,
                       request_qualification_at_2x=2*mating,
                       electrical_switching_per_contact=2*mating,
                       inspect_at_80=mating>=80, replace_at_100=mating>=100,
                       credit='None until lot tests')


def distribution(n, pole, run):
    """Gross upper bounds. P1/P2 use sum of magnitudes for heating and drop."""
    watts,ranks,_=gate_feeds(n,run)
    loss=drop=hot=0.
    for i in range(n):
        p1=(n-i)*6.5
        feeder=[sum(x[k] for x in ranks[i:]) for k in range(4)]
        p2=p1+sum(feeder)
        hot=max(hot,p2)
        drop+=pole*(p1+p2)
        loss+=pole*(p1*p1+p2*p2)
    loss+=.0004*hot**2
    drop+=.0004*hot+.010
    return watts,drop,loss,hot


def delivery(name,n=3,v=24.5,upper=25.1,lower_eff=.84,upper_eff=1.,inv=.90,
             user=15.,pole=.001,more=0.,span=.100,reach=11.679,branch=6.00):
    """Independent of the price calculation. No credit for unverified face power."""
    aux12,drop,wire,rms=distribution(n,pole,'run')
    aux=(aux12+more)/.80
    aux_head=46*aux/cpl(46,RUN,aux)
    p_inv=450/inv
    dock_loss=1.5*(p_inv/45)**2*RV
    head=p_inv+dock_loss+aux_head+20
    bounds={'profile':min(15,user)-GD-.1,'aggregate':12.51-GD-.1-.40,
            'branch':branch*46/(upper*upper_eff)-.1,
            'ISET':reach}
    # Guarantee only a repeatable command under adverse late readback. Round down.
    ceiling=min(bounds.values())
    cmd=max(0,int((ceiling-span)*1000))*.001
    capacity=max(0.,cmd-.1)*v*lower_eff
    available=n*capacity-wire
    recovery=.5*(.058752+n*.0011316)*(48**2-46**2)/.095786
    reserve=max(45.,.10*available,recovery)
    share=(head+wire)/n
    margin=available-head-reserve
    need=(head+wire+reserve)/n
    post=share/lower_eff+29.2*(GD+.201)
    veto=[]
    if margin<0: veto.append('power')
    if drop>.20: veto.append('drop')
    if user==0: veto.append('physical disconnection')
    if n>3: veto.append('new roster')
    if upper_eff<1: veto.append('prove efficiency ceiling')
    return dict(case=name,n=n,v=v,upper=upper,branch_A=branch,inv_floor=inv,eff_floor=lower_eff,
                eff_ceiling=upper_eff,user=user,pole_mohm=pole*1e3,
                SYS12_W=aux12+more,aux_head_W=aux_head,inverter_W=p_inv,
                feed_W=dock_loss,head_W=head,P2_bound=rms,rise_V=drop,transport_W=wire,
                limit=min(bounds,key=bounds.get),command_upper=ceiling,tracking_span=span,
                cmd=cmd,available_each_W=capacity,reserve_W=reserve,run_each_W=share,
                need_each_W=need,margin_W=margin,run_post_W=post,
                gate=' + '.join(veto) or 'Arithmetic only')


def scenarios():
    yield delivery('Low H')
    yield delivery('High H',v=28.5,upper=29.2)
    yield delivery('Early cutoff',branch=5.65)
    yield delivery('Wide recovery',upper=29.2)
    yield delivery('Tighter measured',upper_eff=.94)
    yield delivery('Raised operating voltage',v=25.5,upper=26.1)
    yield delivery('Improved thermal',lower_eff=.87)
    yield delivery('Efficiency miss',lower_eff=.80)
    yield delivery('Inverter miss',inv=.80)
    yield delivery('Aux miss',more=28.5777)
    yield delivery('Span',span=.200)
    yield delivery('10 A request',user=10.)
    yield delivery('Off',user=0.)
    yield delivery('Low resistance',pole=.00065)
    yield delivery('Hot bars',pole=.002)
    yield delivery('Fourth',n=4)
    yield delivery('Fourth tight',n=4,pole=.00065)
    yield delivery('Fourth hot',n=4,pole=.002)


def hours():
    for n in (3,4):
        w=delivery('Run',n=n,pole=.00065)['run_post_W']
        startup=30*29.2*15/3600+w*8/3600+5
        for wh in (600,819.2,1000,1300):
            for factor in (1.,.75):
                least=wh*factor
                yield dict(n=n,W_each=w,budget_each_Wh=startup,Wh=wh,least=least,
                           h=max(0.,least-startup)/w,minimum_Wh_3h=w*3+startup,
                           permission='No')


def phase():
    for n,slots in ((3,(0,333,667)),(4,(0,125,250,375))):
        sequence=sorted((t+d)%1000 for t in slots for d in (0,500))
        for i,t in enumerate(slots,1):
            start=(t+500)%1000
            gap=min((b-a)%1000 for a,b in zip(sequence,sequence[1:]+sequence[:1]))
            yield dict(n=n,position=i,SYNC_tick=t,second_tick=start,
                       cycle=1000,period_us=10,high_ns=250,min_spacing_ns=gap*10,
                       spread_trial_ns=2*10+50,minimum_remaining_ns=gap*10-70)


def steps():
    for c,r in ((.030,.020),(.036,.018),(.03264,.020),(.030,.025),(.030,.030)):
        omega=2*pi*119.8
        i=500/46
        pp=2*i*sqrt(r**2+(1/(omega*c))**2)
        for inc in (50,75,100,150,450):
            dp=inc/.90
            di=dp/46
            low=46+.10+r*di
            available=.5*c*((47.90-.12-.60)**2-low*low)
            lag=.004214
            # Incremental heat upper trial including wiring over two line-ripple periods.
            cu=(2*di*i+di**2)*(.039+r)*(lag+2/119.8)
            debit=dp*(lag+2/omega)+cu
            yield dict(min_bank_mF=1e3*c,hot_mohm=1e3*r,AC_step=inc,
                       RMS=i/sqrt(2),pp=pp,bound=2*i*(r+1/(omega*c)),
                       heat_J=cu,available_J=available,required_J=debit,margin_J=available-debit,
                       insufficient=available<debit or pp>1.2)


def cold_ramp():
    """Only passive charge through one pilot. Later units face a reverse-biased D504."""
    for v,leak in product((24.5,29.2),(.001,.0025,.0028,.003,.004,.0155)):
        c=.058752+.0011316+.000864+.0002524
        r=24*1.05+.20
        floor=r*leak
        target=.080
        # 12 W admitted into the bank during the boost ramp. Separate transient budget.
        rise=.5*c*(48.4**2-(v-4.5)**2)/(12-.020*48.4)
        tail='Refuse'
        total='Refuse'
        if floor<target:
            tail=.100+r*c*log((v-floor)/(target-floor))
            total=tail+rise+2+1.58+.15
        yield dict(V=v,mA=1000*leak,upper_mF=1000*c,hot_ohm=r,
                   residual_mV=1000*floor,tail_s=tail,boost_s=rise,seconds=total,
                   initial_A=v/22.8,stall_W=v*v/22.8,
                   stall_half_28s_J=14*v*v/22.8,normal_total_upper_J=.5*c*v*v,
                   gate='Refuse' if total=='Refuse' or total>21.9 else 'Time only')


def timing():
    for spread in (.05,.10,.15,.20):
        t=8192*2.5*122600*10e-9
        yield dict(timer='Q13 first rising',typical=t,total_error=spread,
                   early=t*(1-spread),late=t*(1+spread),
                   before_30s=30-t*(1+spread),after_21p9=t*(1-spread)-21.9)


def pulse():
    for load in (.075, .13):
        for clip in (False,True):
            trials=[transfer('Refine',run_R=load,limiter=clip,step=step) for step in (8,4,2,1)]
            for step,trial in zip((8,4,2,1),trials):
                yield dict(step_us=step,R=load,clipped=clip,peak=trial['raw_A'],
                           minimum=trial['min_bus'],gate=trial['command_us'],
                           d_mV=1000*(trial['min_bus']-trials[-1]['min_bus']))


def shutdown():
    """Illustrative simultaneous launch and source loss, at the DC cut boundary."""
    for event_us,prop,ind,extra in [(25,5,5,10),(25,5,10,5),(75,5,5,10),(25,100,5,10)]:
        draw=2*500/45.
        detection=event_us+12+35+10
        # No credit for driver sink surge or a MOSFET's typical turn-off time.
        fall=ind*draw/extra
        total=detection+prop+10+fall+10
        yield dict(detect_us=event_us,station_us=12,loops_us=35,head_us=10,
                   driver_us=prop,gate_us=10,L_uH=ind,net_clamp_V=extra,
                   decay_us=fall,tail_us=10,total_us=total,spare_to_150_us=150-total,
                   magnetic_mJ=.0005*ind*draw**2,DC_crest_A=draw,
                   gate='Refuse' if total>=150 else 'Allocation only')


def outlet_energy():
    for c in (.0003,.001,.003,.010):
        for v in (45.,48.,52.5):
            stored=.5*c*v*v
            until39=.5*c*(v*v-39**2)
            yield dict(C_mF=c*1000,V=v,input_J=stored,to_39_J=until39,
                       DC_500W_ms=1000*until39/500,
                       other_stores='Unknown',AC_safe='Never infer')


def bank_gate():
    for cap,df in ((.005,.34),(.006,.4),(.006,.34),(.0068,.2)):
        link=.0105*1.5+.004
        esr=link+df/(2*pi*120*cap)
        actual=.0005+esr/6
        max_df=(6*(.018-.0005)-link)*2*pi*120*cap
        for v in (46.,47.18):
            dc_peak=2*500/45
            total=dc_peak+(58.24+20)/45
            bus=v-actual*total-.0004*total-total*.00015/(6*cap)
            inv=bus-RV*dc_peak-.10
            yield dict(one_mF=cap*1000,DF=df,max_DF=max_df,hot_mohm=1000*actual,
                       initial_no_extra_load=v,hard_launch_A=total,head_150us=bus,
                       terminal_150us=inv,below=bus<46 or inv<=45,
                       cap_esr_screen='Refuse' if cap<.006 or actual>.018 else 'Measured proof required')


def simulation():
    return {name:table(make()) for name,make in (
        ('Pickup',pickup),('Current',limits),('Sense',thresholds),('Cooling',thermal),
        ('Hot',path),('Fault',faults),('Links',fuse),('Power',rails),('Windows',rail_drop),
        ('Transfer',transfers),('Precharge',startup),('Decay',discharge),('Ripple',ripple),
        ('Outlet',dock),('Observation',observation),('Service',service),
        ('Delivery',scenarios),('Hours',hours),('Slots',phase),('Steps',steps),('ColdRamp',cold_ramp),
        ('Timers',timing),('Refine',pulse),('DCStop',shutdown),
        ('InverterStore',outlet_energy),('BankGate',bank_gate))}
