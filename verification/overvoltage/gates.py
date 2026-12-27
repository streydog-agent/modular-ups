"""Admission corners at the actual detector, driver and flyback terminals."""
from itertools import product
from math import exp, log

from records import row


def detector():
    static, steps = [],[]
    gain = 335./20.
    for name,ratio,ref_ppm,offset in (
            ('nominal',0.,0.,0.), ('incoming',.001,500.,4.),
            ('drift',.001+.0025,500.+12.*145.,4.),
            ('selected',.00025,600.,2.),
            ('selected_at_edge',.00025,600.,4.)):
        for sign in (-1,1):
            top = 315.*(1.+ratio*sign)
            low = 20.*(1.-ratio*sign)
            g = 1.+top/low
            # Input bias applies to Rtop when referred to HV_LOCAL.
            ref = 3.*(1.+ref_ppm*1.e-6*sign)
            vin = (ref+sign*offset*1.e-3)*g
            if name!='nominal':
                vin += sign*5.e-6*top
            static.append(row(corner=name,sign=sign,arm_error_pct=100.*ratio,
                              ref_ppm=ref_ppm,effective_offset_mV=offset,
                              rising_V=vin,delta_V=vin-50.25,overdrive_V=vin+.020*g,
                              unused_V=50.81-vin-.020*g,
                              screen='static_only' if 50.14<=vin<=50.36 else 'refuse'))
    for cu,cl,span in product((95.,99.,100.,101.,105.),(1496.6,1560.,1575.,1590.,1653.4),
                              (.6,2.,5.,50.)):
        beta = cu/(cu+cl)
        tau = (315.*20./335.)*(cu+cl)*1.e-3
        err = span*(gain*beta-1.)
        # Worst initial mismatch on the first edge, and 0.5 us later.
        steps.append(row(top_pF=cu,bottom_pF=cl,step_V=span,nominal_tau_us=tau,
                         reflected_V=err,after_half_us_V=err*exp(-.50/tau),
                         to_10mV_us=max(0.,tau*log(max(.01,abs(err))/.01)),
                         screen='step_only' if abs(err)<=.115 else 'refuse'))
    return {'Pickup.csv':static,'Divider.csv':steps}


def windows():
    out = []
    # Slower supply windows can suppress a release. They do not bound a
    # fast switch transient. ±0.1% on REF ladders is an installed condition.
    for name,upper,lo,hi in [('OVP5',200.,4.738132,5.176213),
                             ('RET10',470.,10.651994,12.879863),
                             ('V10_AUX',412.,9.5,11.5)]:
        for offset in (0.,2.,6.,8.):
            def trip(h,s):
                r = .001*s if offset else 0.
                vc = 3.*(1.+.0025*s) if offset else 3.
                vr = vc*10.*(1.+r)/(10.*(1.+r)+h*(1.-r))
                # 3 comparator inputs on REF, two on the pickup. Each 5 nA.
                err = s*(offset*.001+.00025) if offset else 0.
                return (vr+err)*(1.+upper*(1.+r)/(10.*(1.-r)))
            early, late = [trip(133.,s) for s in (-1,1)]
            first, last = [trip(97.6,s) for s in (-1,1)]
            out.append(row(pickup=name,offset_mV=offset,low_min_V=early,low_max_V=late,
                           high_min_V=first,high_max_V=last,comparison_lo_V=lo,
                           comparison_hi_V=hi,inside_lo_V=max(lo,late),
                           inside_hi_V=min(hi,first),screen='window_only' if
                           lo>=late and hi<=first else 'narrow_or_stop'))
    return {'Windows.csv':out}


def timing():
    receiver,stops,gates = [],[],[]
    # Static receiver equations with one surviving NAND sourcing two
    # common cathodes. No help from the second NAND is assumed.
    for kind,vk,vo,vd in [('low_drive_3V',3.,2.4,.4),('selected',3.7,3.0,.45),
                         ('cold_drop',3.7,3.,.65),('drive_4V5',4.5,3.8,.4)]:
        for fet in (10.,200.,600.):
            rdn = 680.*1.01+2.*fet
            rup = 1./(1./(18.e3*.99)+1./100.e3)
            low = 11.5*rdn/(rdn+rup)
            high = vo-vd
            # Positive at the NAND. Include no credit for local pullups.
            current = 2.e3*high/(680.*.99)
            receiver.append(row(case=kind,VKEEP=vk,VOH=vo,Vf=vd,R_fet_ohm=fet,
                                low_V=low,high_V=high,NAND_mA=current,
                                low_margin_V=1.-low,high_margin_V=high-2.4,
                                screen='level_only' if low<=1. and high>=2.4 else 'refuse'))
    for supply,load,prop in product((8.3,9.5,11.5),(35.,50.,80.,120.,200.),(100.,220.)):
        # Slower independent OV path. External pullup alone is charged,
        # starting at 0 V. Input pickup target 2.4 V maximum.
        inhibit = 18.18*load*log(supply/(supply-2.4))
        # comparator + FRESH NOR + SAFE gate + /CLR + loaded release FETs
        # then rising IN-, receiver propagation and physical commutation.
        total = 65.+12.+52.+42.+prop+inhibit+30.+45.
        stops.append(row(V10=supply,stop_pF=load,drop_GO_ns=prop,
                         rise_IN_minus_ns=inhibit,analog_stop_ns=total,margin_ns=1000.-total,
                         screen='delay_only' if total<=1000. else 'refuse'))
    for q,plateau,rg,drive in product((40.,55.,66.,87.),(3.,4.5),(2.3,3.4),(.65,.75)):
        # Average current surrogate over high-to-plateau and Miller segments.
        # Crossing VGS(th) is NOT the endpoint for cessation. Require actual
        # falling current and measure post-plateau charge and parasitic L.
        fet_time = q*(rg+drive)/plateau
        fast = 80.+25.+30.+fet_time
        dt_nom = 4.*39.2+16.
        room = 4.*39.2*.99+16.-30.-fet_time
        gates.append(row(charge_nC=q,average_V=plateau,internal_plus_trace_ohm=rg,
                         driver_ohm=drive,gate_est_ns=fet_time,total_fast_ns=fast,
                         margin_ns=180.-fast,dt_nominal_ns=dt_nom,
                         programmed_residual_ns=room,screen='sensitivity_only'
                         if fast<=180. and room>0. else 'refuse'))
    return {'Receiver.csv':receiver,'Inhibit.csv':stops,'Gate.csv':gates}


def shot():
    out = []
    # Width uses NDIV=1 and RSET=604 k. Add separate timing variation to
    # expose dependence on loaded propagation and pulse jitter.
    for delta,extra,clock,timer,driver,rise in product((-1,1),(.02,.06), (42.,100.),
                                                     (17.,60.,240.),(26.,50.),(60.,160.)):
        t_high = 604./50.*(1.+delta*.01)*(1.+delta*.06)*(1.+delta*extra)
        launch = 65.+clock+timer+driver+rise
        out.append(row(sign=delta,extra_pct=100.*extra,clock_Q_ns=clock,
                       timer_ns=timer,driver_ns=driver,gate_to_start_ns=rise,
                       width_us=t_high,start_ns=launch,end_slew_ns=launch+200.,
                       screen='shot_only' if 10.6<=t_high<=13.4 and launch<=500. else 'refuse'))
    return {'Shot.csv':out}


def failures():
    faults = []
    # A source-side open removes any HV_LOCAL receiving path. Ideal 60 or
    # 87.1 V SW clamps are stress points only. No extrapolated TVS rating.
    for path,volts in [('intact',46.),('TVS_at_60',60.),('TVS_at_87',87.1)]:
        for source,initial in product((0.,31.5),(3.,14.83,15.)):
            time = 11.*initial/(volts-source)
            energy = .5*volts*initial*time*.001
            faults.append(row(receiving=path,v=volts,source_V=source,phase_A=initial,
                              stop_us=time,one_peak_W=initial*volts,
                              one_mJ=energy,both_mJ=2.*energy,
                              stray_nH_for_95V_10ns=(95.-volts)*10./initial,
                              screen='exposure_only'))
    weld = []
    for connected,hybrids,source,r in product((0,1),(0,2),(0.,31.5,52.5),(2.97,3.63)):
        cap = 18.23+87.36*hybrids+1131.6*connected
        stored = .0005*cap*52.5**2
        continuous = source**2/r
        weld.append(row(C502=connected,G=hybrids,maintained_V=source,ohm=r,
                        initial_mJ=stored,initial_W=52.5**2/r,
                        feed_W=continuous,feed_A=source/r,unfed_tau_ms=cap*r*.001,
                        feed_10ms_mJ=continuous*10.,screen='isolate_and_lock'))
    return {'Freewheel.csv':faults,'Weld.csv':weld}


def reports():
    return {**miller(),**detector(),**windows(),**timing(),**shot(),**failures(),
            "Veto.csv":veto_charge(),"Breaker.csv":efuse()}


def veto_charge():
    rows = []
    for load,delay,go in product((35.,50.,80.),(15.,25.),(0.,1.)):
        # Single NAND drives both BAT54C cathode networks through the two
        # anodes. No drive assistance or capacitance cancellation assumed.
        # Treat any back-driving/concurrent weak logic as an open verification.
        dc = go*2.*2.4/(.680*.99)
        q = 2.*load*2.4
        shoot = q/delay
        pk = 5.30/9.90+.010
        rows.append(row(STOP_each_pF=load,available_ns=delay,slow_chain_closed=go,
                        peak_static_mA=pk,peak_50pF_pC=50.*(5.3-.3),
                        peak_mean_for_80ns_mA=50.*(5.3-.3)/80.,
                        veto_charge_pC=q,both_pull_mA=dc,
                        veto_min_mean_mA=shoot+dc,screen='require_loaded_evidence'))
    return rows


def efuse():
    rows = []
    for side,s,leak in product(('A','B'),(-1,1),(.1,1.,10.)):
        threshold = 1.17 if s<0 else 1.225
        upper = 34.8*(1.+s*.001)
        lower = 10.*(1.-s*.001)
        # Includes possible LM4040 prebias below breakdown in the challenge.
        trip = threshold*(1.+upper/lower)+s*.001*leak*upper
        rows.append(row(side=side,corner=s,input_uA=leak,rising_V=trip,
                        headroom_at_5V176_V=trip-5.176,
                        worst_arm_W=(52.5-2.5)**2/(1000.*upper),
                        shunt_at_fault_mA=(52.5-2.5)/upper-2.5/lower,
                        EF_typ_us=6.,F_nominal_A=.375,EF_timeout_typ_ms=4.,
                        screen='setpoint_only' if trip>5.176 else 'refuse'))
    return rows


def miller():
    rows = []
    # Effective Qgd and plateau at dump current are acceptance targets.
    # The gate, output stage and trace resistances form one series upper
    # limit. Every resistance is in ohms and charge in nC.
    for name,nominal,tol in [('old',2.2,.01),('selected',24.9,.01),('unselected',24.9,.03)]:
        for charge,plateau,sink,s in product((5.,10.,14.,21.,26.),(3.,4.5,5.),
                                             (1.30,3.05,3.50),(-1.,1.)):
            r = nominal*(1.+s*tol)
            path = r+sink
            start = 12.88/path
            time = charge*path/plateau
            rows.append(row(case=name,external_ohm=r,combined_sink_ohm=sink,
                            peak_gate_A=start,peak_external_W=start**2*r,
                            qgd_nC=charge,plateau_V=plateau,estimated_ns=time,
                            off_coupling_at_0p2V_ns_V=.200*60.*path*.001,
                            screen='slew_only' if 50.<=time<=200. else 'refuse'))
    drift = []
    for name,binning,aging in [('selected',.001,.001),('ordinary',.01,.01)]:
        for temp in (-40.,0.,25.,70.,85.,105.,125.):
            err = binning+.0001*abs(temp-25.)+aging
            early = (24.9*(1.-err)+1.30)*10./5.
            late = (24.9*(1.+err)+3.05)*21./3.
            drift.append(row(case=name,ambient_C=temp,incoming_pct=100.*binning,
                             life_pct=100.*aging,TCR_ppm_K=100.,total_pct=100.*err,
                             fast_ns=early,slow_ns=late,screen='temperature_only'
                             if err<=.010001 and early>=50. and late<=200. else 'refuse'))
    return {'Miller.csv':rows,'Drift.csv':drift}
