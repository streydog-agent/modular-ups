"""Coupled budget including stage pickup, precharge and discharge consequences."""
from csv import DictReader
from itertools import product
from math import exp, log, sqrt
from bridge import HERE
from inputs import ADDED, METER, RUN, TRANSFER, PRIMARY, trial, dock88
from records import row

C_LV = 2*150e-6*1.2*1.30
C_HV = C_LV
C_PRIOR = .058752 + (1131.6+13.21*1.38+2.2*1.38)*1e-6
C_MAX = C_PRIOR+C_LV+C_HV
# Four can leakages + four NC off burdens + two independent trip dividers.
# Use worst 31.5 V here and retain the HV bleed already in #9.
I_FOUR = 4.*(.01*150.*63.e-6+10e-6)+2.*31.5/(1950760.*.9998)


def root(v,r,power):
    return .5*(v+sqrt(v*v-4.*r*power))


def cases(path):
    with (HERE.parent/path).open() as source:
        return list(DictReader(source))


def available(p,order,eta=.84):
    a = 0.
    for i in range(3):
        if not (p['mask'] & (1<<i)):
            continue
        lower = dict(A=24.,B=26.0,C=28.4,D=24.5)[order[i]]
        a += int((p[f'cap{i}']-.10)*lower*eta*1000.+1.e-8)*.001
    return a-1.860673


def historical_allowance(available_w, restore_w):
    """Original comparison columns only. Current recovery margin is unknown."""
    return max(45., available_w*.1, restore_w)


def power():
    rows = []
    for action,order,module in [('prior','AAA',trial('AAA')),('trial','AAA',trial('AAA')),
                                ('mixed','ABC',trial()),('high','CCC',trial('CCC')),
                                ('one_vacant','ABC',trial(mask=5)),
                                ('socket','DDD',dock88('Socket')),
                                ('budget','DDD',dock88('Budget'))]:
        for eta,boost,inv in ((.80,.84,.90),(.85,.84,.90),(.85,.84,.88),(.85,.82,.90)):
            p = dict(module)
            if action=='prior':
                aux = 73.99005
                p['run_path'] = .060
                bias = aux/eta
            elif order=='DDD':
                aux = 46.42
                bias = aux/eta
            else:
                aux = RUN
                bias = aux/eta+PRIMARY
            head = 46.*bias/root(46.,p['run_path'],bias)
            available_w = available(p,order,boost)
            inv_w = 450./inv
            wire = 1.5*p['ac_wire']*(inv_w/45.)**2
            demand = head+inv_w+wire+20.
            max_local = (1131.6+13.21*1.38)*1e-6+C_HV
            restore = .5*(.058752+3*max_local)*(48.**2-46.**2)/.095
            reserve = historical_allowance(available_w,restore)
            spare = available_w-demand-reserve
            rows.append(row(case=action,order=order,mask=p['mask'],aux_eff=eta,boost_eff=boost,
                            inv_eff=inv,SYS12_W=aux,aux_primary_W=bias,bus_aux_W=head,
                            inv_loss_W=wire,load_W=demand,available_W=available_w,
                            gross_headroom_W=available_w-demand,recovery_margin_W='',
                            reserve_W=reserve,spare_W=spare,
                            historical_screen='capacity_only' if spare>=0. else 'refuse'))
    return rows


def stages():
    for entry in cases('start/Stages.csv'):
        extra = ADDED + (METER if entry['stage'] in ('fan2','coil2','fan3','coil3','run','all_pickup') else 0.)
        value = float(entry['total_W'])+extra
        yield row(stage=entry['stage'],prior_W=float(entry['total_W']),
                  extra_W=extra,new_W=value,amps_min12=value/11.49,
                  head_primary_80_W=value/.80+PRIMARY,
                  screen='nameplate_only' if value/11.49<8.3 else 'refuse')


def overlap():
    # Charge launch LED and branch burdens on top of all prior reserves.
    for post,kind,pilot,eta in product((11.,24.,29.1),('S01','split'),(0.,2.25,5.50),(.75,.80)):
        shared = pilot if kind=='S01' else 0.
        dc = TRANSFER/eta+PRIMARY
        vin = root(post-.035*(shared+.075)-.120*.135,.120,dc)
        cold = dc/vin+.135
        total = cold+shared+.075
        # Independent ripple for each active path, tracking and held readback.
        early = 12.553 if post>=24. else 8.461
        upper = total+.60+(.60+.10+.10 if shared else 0.)
        other = 0. if kind=='S01' else pilot+.075+.60+.10+.10
        reserve = 85./48.5-.040-dc/(46.-.30)
        chosen = 110./48.5-.040-dc/(46.-.30)
        okay = (post>=24. and upper<=early and other<=early and cold+.60<8.575 and
                vin>=9. and chosen>0.)
        yield row(post_V=post,pilot=kind,pilot_A=pilot,bias_eff=eta,SYS12_W=TRANSFER,
                  primary_in_W=dc,VIN_PRI_V=vin,raw_A=cold,post_mean_A=total,
                  upper_S01_A=upper,upper_other_A=other,early_A=early,
                  excess85_A=reserve,excess110_A=chosen,
                  screen='pickup_only' if okay else 'refuse')


def blackout():
    for v,c,r,dt in product((11.49,11.399),(.00144,.0036),(.020,.035),(50.,55.)):
        i = TRANSFER/(10.892929+.20)
        end = sqrt(v*v-2.*(TRANSFER+r*i*i)*dt*1e-6/c)-r*i-.20
        yield row(source_V=v,Cout_uF=c*1e6,ESR_mohm=1e3*r,off_us=dt,SYS12_W=TRANSFER,
                  worst_V=end,spare_mV=1e3*(end-10.892929),
                  screen='voltage_only' if end>=10.892929 else 'refuse')


def precharge():
    source = cases('storage/Leakage.csv')
    for post in (24.,29.2,31.5):
        old = {r['case']:float(r['trial_total_mA'])*1.e-3 for r in source if
               float(r['post_V'])==post}
        for kind,ma,meas,error,ramp in [
            ('prior_threshold',(old['budget']+I_FOUR)*1e3,84.,10.,12.),
            ('revised_trial',(old['budget']+I_FOUR)*1e3,89.,5.,14.),
            ('timing_12W',3.45,89.,5.,12.), ('timing_14W',3.45,89.,5.,14.),
            ('high_leakage',3.61,89.,5.,14.), ('aged',(old['aged_example']+I_FOUR)*1e3,89.,5.,14.),
            ('catalog',(old['five_min_rated']+I_FOUR)*1e3,89.,5.,14.),
            ('UVLO_already_high',(old['active_LM5170']+I_FOUR)*1e3,89.,5.,14.),
            ('one_NC_on',(old['budget']+I_FOUR+post/8446.)*1e3,89.,5.,14.)]:
            r, small = 23.3,20.9
            target = (meas-error)*.001
            assert meas+error<=4.5*small
            leak = ma*.001
            tail = None
            if r*leak < target:
                tail = .100+r*C_MAX*log((post-r*leak)/(target-r*leak))
            power_rise = .5*C_MAX*(48.4**2-(post-4.5)**2)/(ramp-.040*48.4)
            total = tail+power_rise+2. if tail else None
            # Includes RC cross terms. A stalled contact is separately worse.
            upper = post**2*C_MAX/(2.*small)+2.*post*C_MAX*leak+leak**2*(tail or 27.002)
            ok = total and total<=20. and ma<=3.45 and post<=29.2
            yield row(case=kind,post_V=post,C_mF=1e3*C_MAX,leakage_mA=ma,
                      indicated_mV=meas,allowed_error_mV=error,true_goal_mV=meas-error,
                      asymptote_mV=r*ma,tail_s=tail or '',ramp_W=ramp,ramp_s=power_rise,
                      cold_s=total or '',left_to_23k_ticks_s=23./1.05-total if total else '',
                      RC_J=upper*23.1,stall_W=post*post/small,stall_27s_J=post*post*27.002/small,
                      screen='timing_only' if ok else 'refuse')


def discharge():
    # Include the actual connections and the effect of plausible breaks.
    for label, voltage, capacitance, resistance, count in [
            ('G_LV_one',31.5,87.36e-6,2*3300.*1.05+50.,1),
            ('G_HV_one',52.5,87.36e-6,8200.*1.03+50.,1),
            ('G_HV_all',52.5,2.*87.36e-6+1131.6e-6+13.21e-6*1.38,8200.*1.03+50.,3),
            ('G_HV_one_NC_failed',52.5,2.*87.36e-6+1131.6e-6+13.21e-6*1.38,8200.*1.03+50.,2),
            ('LV_one',31.5,C_LV/2,2*3300.*1.05+50.,1),
            ('LV_pair_one_drain',31.5,C_LV+2.2e-6*1.38,2*3300.*1.05+50.,1),
            ('HV_one',52.5,C_HV/2,8200.*1.03+50.,1),
            ('HV_all',52.5,C_HV+1131.6e-6+13.21e-6*1.38,8200.*1.03+50.,3),
            ('HV_one_drain_open',52.5,C_HV+1131.6e-6+13.21e-6*1.38,8200.*1.03+50.,2),
            ('HV_R580_open',52.5,C_HV+13.21e-6*1.38,8200.*1.03+50.,2),
            ('HV_no_new_drains',52.5,C_HV+13.21e-6*1.38,330000.*1.03,1)]:
        for feed in (0.,10.e-6,100.e-6):
            r = resistance/count
            v = feed*r+(voltage-feed*r)*exp(-59.9/(r*capacitance))
            rebound = .995*v+.005*voltage
            yield row(case=label,initial_V=voltage,C_uF=capacitance*1e6,drains=count,
                      R_ohm=r,feed_uA=feed*1e6,upper_J=.5*capacitance*voltage**2,
                      at60_V=v,rebound_V=rebound,
                      screen='voltage_only' if rebound<=.4 else 'refuse')


def reports():
    return dict(zip(('Power.csv','Stages.csv','Cold.csv','Dark.csv','Charge.csv','Decay.csv','Shunts.csv','Stack.csv'),
                    (power(),list(stages()),list(overlap()),list(blackout()),list(precharge()),
                     list(discharge()),list(shunts()),list(stack()))))


def shunts():
    """Jensen lower bound at the physical upper current. No typical Vf or DCR."""
    rmin = .005*(1.-.01-.01-.0075)
    for label,r in [('unknown',0.), ('R501_only',rmin), ('three_shunts',1.5*rmin)]:
        for permille in (1000,999,998,997,996):
            eff = permille*.001
            vmax = 24.8
            hi = int((46.*6.3/vmax/eff)*1000.)*.001
            cmd = hi-.2
            # Compare at the top of the original cap with the full readback
            # span charged as if it flowed. Use mW floors on guaranteed delivery.
            delivered = int((cmd-.1)*24.*.84*1000.)*.001
            usable = 3.*delivered-1.860673
            dc = RUN/.8+PRIMARY
            demand = 46.*dc/root(46.,.07,dc)+20.+500.+1.5*.020*(500./45.)**2
            spare = .9*usable-demand
            floor_loss = r*hi**2
            residual = floor_loss-(1.-eff)*vmax*hi
            limit = (vmax*(1.-eff)/r) if r else (0. if permille==1000 else '')
            yield row(case=label,Rlow_mohm=1000.*r,eta_high_permille=permille,
                      hi_A=hi,request_A=cmd,min_input_for_ratio_A=limit,
                      loss_floor_W=floor_loss,left_for_release_W=residual,
                      release_100ms_mJ=100.*residual,available_W=usable,
                      spare_W=spare,screen='state_proof' if residual>=0. and spare>=0. else 'refuse')


def stack():
    """Sensitivity to concurrent changes. No assumed measurement or tolerance credit."""
    for name,cmd,load,boost,bias,inv,wire,contact,extra in [
            ('unity',11.485,450.,.84,.80,.90,.020,.070,0.),
            ('loss_998',11.508,450.,.84,.80,.90,.020,.070,0.),
            ('loss_998_plus_500mW',11.508,450.,.84,.80,.90,.020,.070,.5),
            ('loss_998_plus_coils',11.508,450.,.84,.80,.90,.020,.070,1.6),
            ('loss_998_plus_stack',11.508,450.,.83,.79,.895,.022,.080,1.6),
            ('extra_U405',11.485,450.,.84,.80,.90,.020,.070,.375),
            ('stronger_U405',11.485,450.,.85,.84,.895,.022,.080,1.975),
            ('stronger',11.485,450.,.86,.85,.90,.020,.070,0.),
            ('stronger_plus_stack',11.485,450.,.85,.84,.895,.022,.080,1.6),
            ('stronger_weak_inverter',11.485,450.,.85,.84,.88,.022,.080,1.6),
            ('weak_derated_fail',11.485,440.,.83,.79,.88,.022,.080,1.6),
            ('weak_derated_probe',11.485,425.,.83,.79,.88,.022,.080,1.6)]:
        p = trial('AAA')
        for j in range(3):
            p[f'cap{j}'] = cmd
        output = available(p,'AAA',boost)
        aux = (RUN+extra)/bias+PRIMARY
        need = (46.*aux/root(46.,contact,aux)+20.+load/inv+
                1.5*wire*(load/inv/45.)**2)
        spare = .90*output-need
        yield row(case=name,AC_W=load,request_A=cmd,SYS12_W=RUN+extra,boost_floor=boost,
                  aux_floor=bias,inv_floor=inv,wire_mohm=wire*1e3,path_mohm=contact*1e3,
                  floor_W=output,gross_headroom_W=output-need,recovery_margin_W='',
                  after_reserve_W=.9*output,need_W=need,spare_W=spare,
                  historical_screen='capacity_only' if spare>=0. else 'refuse')
