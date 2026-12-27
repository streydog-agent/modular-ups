"""Head branch protection, selected C windows and consequences of larger cans."""
from itertools import product
from math import exp, log, pi, sqrt
from records import row
from energy import C_MAX, I_FOUR, cases
from pilot import C_G

OMEGA = 2.*pi*119.8
C_AUX = C_MAX-.058752
# Amp code, nominal cold resistance, nominal 10x melting I2t.
LINKS = [(10,.01050,206.),(15,.00505,292.),(20,.00355,631.)]
# Type, V, C uF, L mm, tan delta new, Arms.
CANS = [('LLS1K682MELB',80,6800,50,.20,5.27),
        ('LLS1J822MELB',63,8200,45,.25,5.12),
        ('LLS1J103MELB',63,10000,50,.25,5.78)]


def links():
    for amp,cold,melt in LINKS:
        for case,cap,df,hot,pads in [
                ('cold_new',.00544,.20,1.,.002), ('old_retire',.005,.40,1.70,.002),
                ('low_retire',.006,.40,1.70,.002), ('selected',.0065,.35,1.70,.002),
                ('loose',.0065,.35,2.,.005), ('high_DF',.0065,.50,1.70,.002)]:
            esr = df/(OMEGA*cap)
            link = hot*cold+pads
            each = esr+link
            r = each/6.+.0005
            # Neighbour discharge enters a fault *behind* one link.
            # The failed can can self-discharge without crossing it.
            five = each/5.+.0005+link
            def incident(n,v,ohm):
                return n*cap*v*v/(2.*ohm)
            for v in (24.,48.10,52.50):
                ir = incident(5,v,five)
                other = incident(1,v,each)
                melt_start = sqrt(2.*melt*five/(5.*cap))
                # Measured DF and installed path must meet both ceilings.
                yield row(item=f'0324{amp:03d}.MXP',case=case,cold_mohm=cold*1.e3,
                          nominal_melt_A2s=melt,opening_2x_s=15 if amp<=12 else 30,
                          measured_C_mF=cap*1.e3,DF=df,assumed_hot_ratio=hot,
                          extra_mohm=1e3*link,full_bank_mohm=1e3*r,
                          max_DF_16mohm=OMEGA*cap*(6.*.0155-link),
                          over_16mohm_mohm=(r-.016)*1e3,
                          start_V=v,Rfive_mohm=1e3*five,I0_five_A=v/five,
                          adjacent_into_short_A2s=ir,each_healthy_A2s=ir/25.,
                          five_to_nominal_ratio=ir/melt,need_nominal_start_V=melt_start,
                          single_into_bus_fault_A2s=other,
                          ratio_single=other/melt,
                          flag='below_nominal' if ir<melt else 'clearing_unknown')


def windows():
    for name,v,nom,length,df,rated in CANS:
        for label,scale,tan in [('new_lo',.80,df),('shelf_lo',.80*.85,1.5*df),
                                ('endurance_lo',.80*.80,2.*df),('upper',1.44,2.*df),
                                ('screen36',6000./nom,.38),('screen39',6500./nom,.35)]:
            c = nom*scale*1e-6
            rb = tan/(OMEGA*c)
            rr = .0005+(rb+.020)/6.
            dcl = 3.*sqrt(nom*v)
            # During a separate full-size comparison, current sharing is
            # bounded only for inspected cans, each >=6.5mF, DF incl holder
            # <=0.48. Sum all 2nd harmonic current in the worst one.
            ratio = (1.+.48**2)*nom*1.44/(nom*1.44+5.*6500.)
            first=(500.+2.*.020*(500./45.)**2)/(46.*sqrt(2.))
            second=.020*(500./45.)**2/(2.*46.*sqrt(2.))
            ripple=first*ratio+second
            yield row(model=name,rated_V=v,nominal_uF=nom,length_mm=length,
                      case=label,cap_uF=1e6*c,bank_mF=c*6000.,DF=tan,
                      ESR_mohm=1e3*rb,bank_with_20_mohm_each_mohm=1e3*rr,
                      rated_120Hz_A=rated,trial_floor_A=.88*rated,
                      ripple_trial_A=ripple,ripple_room_A=sqrt(max(0.,(.88*rated)**2-ripple**2)),
                      can_worst_W=ripple*ripple*rb,link_worst_W=ripple*ripple*.020,
                      bank_loss_at_16mohm_W=.016*(first*first+second*second),
                      DCL_5min_uA=dcl,
                      bank_J=3.*c*52.5**2,at_500mV_mJ=3.e3*c*.50**2,
                      new_min_uF_for_20pct_to_6mF=7500.,new_min_uF_for_20pct_to_6p5mF=8125.,
                      room_to_new_max_uF=1.2*nom-8125.,
                      screen='selected_only' if c>=.0065-1e-12 and rr<=.016 else 'refuse')


def increased():
    # Non-head burdens include only one pilot, as in outer-loop/Charge.
    prior = {float(r['post_V']):float(r['trial_total_mA'])*.001
             for r in cases('storage/Leakage.csv') if r['case']=='budget'}
    for name,v,nom,*_ in CANS:
        for action,upper,burn,bleed,extra in [
                ('retained',1.44*nom,14.,910.,.00345),
                ('higher_pilot',1.44*nom,30.,750.,.00345),
                ('full_leakage',1.44*nom,30.,750.,0.),
                ('selected_upper',9792.,14.,910.,.00345),
                ('G_matched',9792.,24.,910.,.00375),
                ('G_full',1.44*nom,24.,910.,.00375),
                ('G_higher',1.44*nom,30.,750.,.00375)]:
            for post in (24.,29.2):
                lc = extra or prior[post]+I_FOUR+6.*(3.*sqrt(nom*v)*1e-6-.0001)
                r,small=23.3,20.9
                g=action.startswith('G_')
                c=6.*upper*1e-6+(C_G-.058752 if g else C_AUX)
                target=.090 if g else .084
                tail=None
                if r*lc<target:
                    tail=.1+r*c*log((post-r*lc)/(target-r*lc))
                ramp=.5*c*(48.4**2-(post-4.5)**2)/(burn-.04*48.4)
                total=tail+ramp+2. if tail else None
                energy=3.*upper*1e-6*52.5**2
                link=23.1*(post**2*c/(2.*small)+2.*post*c*lc+lc**2*(tail or 27.002))
                drain=bleed*1.05+50.
                rest=10e-6*drain+(52.5-10e-6*drain)*exp(-59.9/(drain*upper*1e-6))
                rebound=.995*rest+.005*52.5
                ok=(total and total<=20. and energy+1.095e3*.000035+.026<=100.
                    and rebound<.4)
                yield row(model=name,trial=action,Vpost=post,upper_each_uF=upper,
                          total_pilot_mF=c*1000.,true_goal_mV=target*1e3,leak_mA=lc*1000.,hold_s=tail or '',
                          ramp_W=burn,ramp_s=ramp,cold_s=total or '',R414_trial_J=link,
                          max_bank_J=energy,left_to_100J_ms=(100.-energy-.026)/1.095,
                          NC_nom_ohm=bleed,NC_max_ohm=drain,NC_peak_W=52.5**2/(.95*bleed),
                          NC_peak_mA=1e3*52.5/(.95*bleed),decay_V=rest,rebound_V=rebound,
                          screen='arithmetic_only' if ok else 'refuse')


def reports():
    return {'Links.csv':list(links()),'Windows.csv':list(windows()),
            'Upper.csv':list(increased())}
