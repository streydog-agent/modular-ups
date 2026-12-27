"""Bounded selector calculations. Deliberately keep disqualifying cases.
SI units unless named otherwise. No interpolation higher than a graph trace.
"""
from itertools import product
from math import exp, log, sqrt
from dynamics import SCALE

def spread(fn,*ranges):
    a = [fn(*v) for v in product(*ranges)]
    return min(a),max(a)

def tol(value,frac):
    return value*(1-frac),value*(1+frac)

def receiver():
    # U91241 sections A and B. Include divider rejection, source balance and
    # both common-mode paths. Resistances in kΩ. End errors are adverse,
    # independently installed at ±0.1%, not a matched tracking network.
    def section(plus,bus,gnd,nom,minus,zero,fb):
        den = 1/plus+1/bus+1/gnd+1/nom
        mult = 1 + fb/zero + fb/minus
        return mult/den/plus,mult/den/bus,mult/den/nom,-fb/minus
    def weights(acc):
        return [section(*r) for r in product(*(tol(x,acc)
              for x in (2.,8.,53.3,480.,2.,8.,48.)))]
    sens = []
    for bus,pri in ((48.3,48.3),(48.3,48.),(48.3,37.3)):
        for mode,dt,rs in (('plus 80 K installed',80,.001),('initial 25 C',0,.0001),('nominal',None,0)):
            coefs=weights(rs)
            gn = spread(lambda p,n:(1+n/p),tol(10.,rs),tol(70.,rs))
            gain = spread(lambda a,b:b/(a+b),tol(200.,rs),tol(1.,rs))
            # Gain drift compared with 25 °C. AMC3330 bias error at each input
            # pad, offset and gain. OPA388 VOS allocation includes drift.
            gg,dp,cv,pc,offset,oa,divider,cm = (
                (gn, tol(1.,.002+.000045*dt),tol(5.,.012),coefs,
                 tol(0.,0.),(-10e-6,10e-6),gain,(1.39,1.49))
                if dt is not None else ((8.,),(1.,),(5.,),
                [section(2,8,53.3,480,2,8,48)],(0.,),(0.,),(1/201,),(1.44,)))
            if dt is not None:
                off = .0003+.000004*dt+.000010
                offset = (-off,off)
            x = spread(lambda gb,g,e:(bus*gb+e)*g,divider,gg,oa)
            y = spread(lambda gp,k,e:(pri*gp+e)*k,divider,dp,offset)
            err = []
            for (a,b,c,d),vv,s in product(pc,cv,cm):
                val = spread(lambda xb,yp,e: ((s-yp)*a+xb*b+vv*c+(s+yp)*d+31*e
                             -.1*vv)/SCALE-(bus-pri),x,y,oa)
                err.extend(val)
            sens.append(dict(receiver=mode,actual_drop_V=bus-pri,
                static_error_min_V=min(err),static_error_max_V=max(err),
                trial_plusminus_V=.16,filtered_noise_and_ADC_included='no',
                acceptance='calibrate or redesign' if max(map(abs,err))>.16
                           else 'nominal only'))
    return sens


def limits():
    rows=[]
    def row(item,span,unit,note):
        rows.append(dict(item=item,minimum=span[0],maximum=span[1],unit=unit,
                         basis=note))
        return span
    def one(item,value,unit,note):
        row(item,(value,value),unit,note)
    # Receiver threshold versus actual configured rails.
    supply = tol(5.,.012)
    cold = tol(5.,.02)
    def ref(t,b,f,offset,nom,sup=supply):
        return spread(lambda a,u,v,e:a*(v/(v+u)-nom)+e,
                      sup,tol(t,f),tol(b,f),(-offset,offset))
    coarse = ref(10000,18700,.003,.002,.1)
    fine = ref(73200,10000,.003,.002,.1)
    for name,v in [('COARSE',coarse),('FINE',fine)]:
        cuts = row(name,tuple(x/SCALE+s*.16 for x,s in zip(v,(-1,1))),
                   'V','Raw installed analog error ≤160 mV. Hardware gross veto only.')
        if name=='FINE':
            assert cuts[0]>.19 and cuts[1]<.650,cuts
    row('FINE no calibration', (fine[0]/SCALE-.790,fine[1]/SCALE+.790),'V',
        'Untrimmed adverse physical veto range. No normal permit when the trim table is absent.')
    row('Calibrated physical proof',(-.100-.075,.215+.075),'V',
        'Five fresh consecutive samples. Residual budget must include count conversion and dynamic error.')
    one('R91246 step',48.3*.1/80,'V','100 Ω nominal increments. Target nearest R91246 at 48.3 V common input, remeasure static error.')
    one('Q91120 sorted worst',55.+133*(31.5-.017*171)*.017,'°C',
        'Screen 17 mA installed at every hot input. Keep 180 Ω fast tail. Verify ≤140 K/W including neighboring Q91109 heat.')
    one('Q91120 preselection',(2.45+.0045*100)/171*1000,'mA',
        '2.45 V at 10 µA, published drift applied at 100 K. A trial prescreen only. Measure the actual assembled I–V curve.')
    for name,x in [('SW_SAFE minus',10400),('SW_SAFE plus',3570)]:
        edges = ref(x,10000,.003,.011,.5)
        span = spread(lambda e,g:e/g,edges,tol(.1,.018))
        row(name,span,'A','U91261. Include ±9 mV front end and ±2 mV comparator. Asynchronous veto, not the limiter.')
    amps = spread(lambda v,a,b,c,g,e:(v*(a/(a+b+c)-.5)+e)/g,cold,
        tol(10000,.001),tol(432,.001),tol(10000,.001),tol(.28,.011),(-.011,.011))
    zero = row('C_ZERO',(-amps[1],-amps[0]),'A',
        'Both signs. R91101 5.6 mΩ ±1%, INA241A3 50× ±0.1%, comparator and full-chain error ±11 mV')
    bias = spread(lambda r1,r2,i1,i2: 50*(r1*i1-r2*i2),
                  tol(4.7,.003),tol(4.7,.003),(25e-6,45e-6),(25e-6,45e-6))
    row('Kelvin pickup bias',bias,'V','4.7 Ω pickup pair. Only given zero-differential bias range, qualify dynamic mismatch.')
    def charge(t):
        return spread(lambda v,r,c,i:v/r*exp(-t/(r*c))+i,(23.,31.5),
            (11.4,12.755),(.00047,.001),(0.,.019))
    dec = charge(.057)
    high = row('Precharge to C_ZERO',(dec[0],dec[1]+.065+.015),'A',
        'After 57 ms. Includes 19 mA primary off + bleeder, ≤65 mA bias and ≤15 mA pilot. Before 65.536 ms hardware limit.')
    assert high[1]<zero[0]
    row('Cold 100 ms resistor drop',spread(lambda v,r,c,i:v*exp(-.1/(r*c))+i*r,
        (23.,31.5),(11.4,12.6),(.00047,.001),(0.,.019)),'V',
        'Voltage across R91106. Include remaining resistance separately in the differential and hot-charge check.')
    row('First two ON samples',charge(.0022),'A',
        '2.2 ms latest. Both resistor drop and current must be high before admitting the bypass.')
    # ALM1 comparator is low on high drop. ALM2 low on enhanced gate.
    cut = tol(.310,.015)
    pull = (1.3e6,3.8e6)
    pre = row('BYP drop',spread(lambda v,r,b,p,a:v+r*(v/p+(v-a)/b),
        cut,tol(8040.,.01),tol(1e6,.01),pull,(4.7,5.5)),'V',
        'TPSI3120 pin 12. Four-diode stack dynamic leakage at the trip point requires its own error margin.')
    assert pre[1] < .300
    gate = row('BYP high gate',spread(lambda v,r,l,p:v*(1+r/l+r/p),
        cut,tol(330000.,.003),tol(10000.,.003),pull),'V',
        'TPSI3120 pin 11. Require ≥10 V on proof.')
    assert gate[0]>10
    def gate_volt(v,r,a,b):
        return v/(1+r/a+r/b)
    full = row('Q91206 gate after shaping',spread(gate_volt,(16.,18.),
        tol(27000.,.01),tol(220000.,.01),tol(339900.,.003)),'V',
        'Resistive division after R91443, excluding leakage during switching.')
    assert full[0]>gate[1]
    fast,slow = spread(lambda v,c,r,m:-r*c*log(1-m/v),
        full,tol(22.,.1),tol(22460.,.015),gate)
    row('Q91206 control RC only',(fast*.001,slow*.001),'µs',
        'C91443 plus bleeds. Also add FET and Miller charge, signal propagation and actual switched load.')
    pair = row('Pair test anode',spread(lambda v,a,b,r:v*(1+a/b+a/r),
        tol(1.23,.015),tol(22000.,.01),tol(33000.,.01),pull),'V',
        'TPSI3123 per drain. Low ALM output requires high anode and an operating driver.')
    assert 2.<pair[0]<pair[1]<2.2
    one('Floating anode hold',4.7*54000/(54000+22220),'V',
        'Minimum source-divider trial ignoring leakage. During stuck-on need BAV99 drop plus VDS below trip.')
    one('Probe current available',(4.7-2.2)/22220-2.2/54000,'A',
        'Only maintenance resistor. A leaky unpowered channel can deny start.')
    one('Test pulse current',5.5/(22*.99),'A','Worst single leg, neglecting FET RDS. Include both simultaneous legs on BSS84.')
    one('Reservoir droop',242e-9/1e-6,'V','Two 121 nC allocations, installed C ≥1 µF at 5 V.')
    one('Drain short evidence',1.+11*.007,'V','Shorted or conducting channel including a ≤1 V diode. Must stay below anode trip.')
    row('T91390/1 v.t',spread(lambda v,t:v*t,cold,(7.,8.5)),'Vµs',
        'One pulse. 56 Vµs part. No repetitive drive or secondary storage.')
    plat = row('Healthy pulse plateau',spread(lambda v,t,r,j:v*r/(r+j)+
        v*t/0.010*r,cold,(0,8.5e-6),tol(10,.01),(225.,246.)),'V',
        '10 Ω sense. 10 mH, 220 Ω reflected load with series losses. ADC window 101…379 mV.')
    short = row('Failed pulse plateau',spread(lambda v,r,f,j:(v-f)*r/(r+j),cold,
        tol(10,.01),(.5,1.25),(11.,24.)),'V',
        'Hard short, reflected diode, winding and 2N7002, before leakage-inductance settling. Verify pulse aperture.')
    assert .10<plat[0] and plat[1]<.38 and short[0]>.38
    mirror = row('NC pilot current',spread(lambda v,r:v/r,(23.0,31.5),
        tol(2180,.01)),'A','Force-guided 21–22 only, 10 mA pilot minimum. Load after bias is present.')
    assert mirror[0]>.01
    # Charge and short-circuit limit screen, separate from the dynamic clamp assumption.
    sense = row('LTC4286 full DC limit',spread(lambda m,r,e:(m+e)/r,
        (18.55,21.45),tol(2.,.017),(-.020,.020)),'A',
        'R2501 in mΩ. Includes 20 µV pickup. Does not include dynamic overdrive.')
    row('LTC4286 30% foldback',(sense[0]*.15,sense[1]*.45),'A',
        'At high VDS only. Fig 8 is typical, validate active characteristic and ramp-up at bypass.')
    row('LTC4286 PG pickup',spread(lambda a,b,v:(1+a/b)*v,tol(154000.,.003),
        tol(10000.,.003),(2.51,2.61)),'V','Require FEED_N asserted and all four drain witnesses low before arm.')
    row('LTC4286 startup',(86.1+172,95.2+190),'ms',
        'Only internal debounce and PG. Add relay movement, bounce, gate slew, symbol pin capacitance and qualification.')
    row('LTC4286 TMR',spread(lambda v,c,i:v*c/i,(2.5,2.62),tol(22.,.10),
        (15.,25.)),'ms','Fully discharged start, comparator only. Retained timer charge shortens this.')
    one('TMR residual',19.8*(2.5-.22)/25,'ms',
        'At stated low threshold. No second attempt in a held session.')
    one('R91218 plus IGSS',14/4.653+5,'µA','Compare 10 µA gate-drive test, GATE high 10…14 V and Q91209 IGSS test at 20 V.')
    one('OC acquisition budget',10.+.4*1.5+.2,'A',
        'Acceptance requires screened DC high ≤10.0 A, 0.4 A/µs maximum slew, ≤1.5 µs actuation and ≤0.2 A total ringing.')
    one('OC adverse latency',141/6,'µs',
        'Typical Qgd at 180 A and 50 V divided by 6 mA. Not a timing prediction. Slow sink alone cannot prove the 1.5 µs budget.')
    one('OC unscreened trial',sense[1]+.4*1.5+.2,'A',
        'Over 11 A even on the proposed dynamic budget. Reject unscreened parts.')
    one('Gate slew sensitivity',(16.-5.)/(27e3*22e-9)*100./1e6,'A/µs',
        'Shunt at 5 V, 100 S trial transconductance. Ignores Miller, source motion and circuit response.')
    row('LM5069 DC power trial',spread(lambda r,s,v:(r/130000+.00118*v)/s,
        tol(27400.,.003),tol(.0056,.01),(0.,31.5)),'W',
        'TI equation 9 model, typical. The datasheet limit spread is at a different RPWR and voltage.')
    row('Linear pass loss',(.024**2*.004,11.1**2*.004),'W',
        'Each Q91109 or Q91209 at 4 mΩ fully enhanced trial. Excludes ramp and fault.')
    one('Free turn-off energy',.5*1e-6*11**2*1e6,'µJ',
        'One 1 µH loop. Not a repetitive avalanche rating. Bound measured spikes at every isolated drain.')
    row('Control gate drains',spread(lambda v,q,c:q*30/v/c,
        (16.,18.),(300e-9,600e-9),(1e-6,1e-6)),'µF',
        'Required effective series drive store for either a pair or shaped shunt. Require Cdiv2 ≥ 3 Cdiv1 in circuit.')
    # Bias rise, release, timing and service stores.
    row('Private LDO power',spread(lambda v,i,r,d:i*(v-5.-d-i*r),
        (23.,31.5),(.065,.080),tol(100.,.01),(.5,1.1)),'W',
        'D91118 and R91117 in series. Check exposed pad, junction and resistor derating over the entire held press.')
    one('Pulse on R91117',.1**2*101,'W',
        '100 mA as an input-power limit trial. Separately qualify charging pulse into C91117.')
    one('Dock steady shunt worst',(31.5-.024*171)*.024,'W',
        'DN2540 at proposed 24 mA top clamp. Verify 20+ s thermal transient and hot leakage.')
    one('DN2540 hot trial',55.+133*(31.5-.024*171)*.024,'°C',
        '133 K/W on reference copper. Fails 125 °C design target, qualify at lower current or cooler local ambient.')
    one('Shorted Q91120',31.5**2/171,'W',
        'R91121 continuous challenge. Prove fusible clearing without sustained heating or PCB damage.')
    row('C91102 and C9687',(370*.62,370*1.38),'nF',
        'Direct pair only. Total before the hot switch and after station cutoff must be ≤1 µF including parasitics.')
    # Compare nominal challenge and malformed transition.
    for stamp,value in [('U91368',65.536),('U91280',17.2032),('U91283',10.15808)]:
        row(stamp+' qualified interval',tol(value,.05),'ms',
            'Include SET drift, divider and environment in ±5%. A missing SET can stop the oscillator. Require independent timeout.')
    one('Break budget',.6+3+1+6+30+1+4.5+1.5,'µs',
        'Logic, release, charge, drain proof, alarm, logic, make and gate. Loaded delay and CE conditions remain unproved.')
    one('VDDP loss release',210,'µs',
        'TPSI tHL_VDRV_PD test. An unpowered state is a latched refusal and never permission to make.')
    one('Earliest valid release',320/1.05-20,'ms','S4 home confirmation with adverse PRESS to OPEN_TRUE phase.')
    one('Latest valid release',620/.95+20+18+10,'ms','Includes two post-home reports, host processing and OPEN_TRUE skew.')
    return rows


def stress(cases):
    """Read-down screens from inf6 and BSC Fig.3, LTO pulse graph.
    A longer trace at the next adverse voltage only. Linear temperature
    sensitivity is a challenge, not temperature-scaled SOA certification.
    """
    high = cases[:128]
    assert len(high)==128
    rows=[]
    def screen(ref,event,us,V,amps,curve,bound,kind='A',tj=150):
        for tc in (25,80,105,125):
            thermal = (tj-tc)/(tj-25.)
            demand = amps if kind=='A' else V*amps*us*1e-6
            rows.append(dict(ref=ref,event=event,duration_us=us,volts=V,amps=amps,
                  peak_W=V*amps,rectangular_J=V*amps*us*1e-6,case_C=tc,
                  read_down_curve=curve,units=kind,read_down_at_25=bound,
                  linear_trial=bound*thermal,demand=demand,
                  screen='above_trial' if demand>bound*thermal else 'below_trial'))
    screen('Q91109','LM5069 acquired limit',2100,31.5,2.,
           'inf6 10 ms at 60 V',9.)
    screen('Q91109','LM5069 short if power foldback late',2100,31.5,11.1,
           'inf6 10 ms at 60 V',9.)
    screen('Q91109','Breaker step before decay',10,53.3,23.45,
           'inf6 100 µs at 100 V',35.)
    screen('Q91209','Installed bypass, 12V restricted VDS',max(d['limiting_us']for d in high),
           12.,11.,'inf6 10 ms at 15 V',36.)
    screen('Q91209','High-drop foldback fault including gate decay',4400,52.5,4.92,
           'inf6 10 ms at 60 V',9.)
    screen('Q91209','Full limit if foldback absent',4400,52.5,11.,
           'inf6 10 ms at 60 V',9.)
    screen('Q91206','Recharge bypass shunt',45.,12.,11.,
           'BSC 100 µs at 12 V',70.)
    screen('Q91101…4 or Q91201…4','Fast opening with limited kick',10.,60.,11.,
           'BSC 10 µs at 60 V',55.)
    screen('Q91101…4 or Q91201…4','Slow isolation failure',100.,60.,11.,
           'BSC 100 µs at 60 V',3.5)
    screen('Q91106','Cold shunt after residual',100.,.30,3.,
           'BSC 100 µs at 12 V',70.)
    # Check individual overload durations separately. A 10 ms rule cannot
    # justify an arbitrary earlier peak. Include a short rectangular peak
    # and the whole event at equivalent average as separate questions.
    screen('R91106','Normal cold peak held for 1 ms',1000,31.5,31.5/11.4+.019,
           'LTO 1 ms',2.5,'J',175)
    screen('R91106','Cold stalled through longest healthy one-shot',68813,31.5,31.5/11.4,
           'LTO 50 ms',20.,'J',175)
    screen('R91206','Predecessor peak and energy',1.304e6/411,411/11,11.,
           'LTO 1 ms',2.5,'J',175)
    screen('R91206','Unbypassed 11 A including switch delay',10680.,11.*3.465,11.,
           'LTO 10 ms',8.5,'J',175)
    screen('R91206','Dynamic peak held for 1 ms',1000,
           max(d['R91206_peak_W']for d in high)/11,11.,'LTO 1 ms',2.5,'J',175)
    return rows


def envelope():
    """Cold path remains a veto even if H handoff has adequate main power."""
    rows=[]
    for U, vpost, eta, P, same in product(('Cincon','UWE'),(11.,24.,29.2,31.5),
                                          (.75,.80),(62.25005,85.),(False,True)):
        pilot=12/(10.4*.6) if same else 0.
        start=vpost-.035*(.075+pilot)-.120*.135
        vin=(start+sqrt(start**2-4*.120*P/eta))*.5
        primary=P/(vin*eta)
        tap=primary+.135
        post=tap+.075+pilot
        floor=9. if U=='Cincon' else 18.
        headroom=min(vin-floor,vpost-.035*post-.030*pilot-10.4)
        rows.append(dict(module=U,post_V=vpost,eff=eta,secondary_W=P,
                   concurrent_A=pilot,primary_V=vin,primary_A=primary,tap_A=tap,
                   post_A=post,voltage_margin_V=headroom,
                   LM5069_margin_A=8.574965-tap-.6,
                   key_margin_A=12.6-post-.6-.1*same,
                   trial='H_only' if 24<=vpost<=29.2 and headroom>0 and tap+.6<8.575 else 'refuse'))
    return rows


def thermal():
    """Explicit sensitivity to unqualified aging and spread."""
    rows=[]
    for target,label,limit in (('installed','normal load',.070),
                               ('gross','hardware gross veto',.6097),
                               ('untested','untrimmed veto',1.240)):
        for i in (1.7,2.31,2.75,4.0,11.):
            v=i*limit if target=='installed' else limit
            loss=i*v
            rows.append(dict(case=label,run_A=i,drop_V=v,total_loss_W=loss,
                  VDS_7mohm_V=i*.007,one_BSC_W=i*i*.007,
                  shunt_at_trip_W=i*.2821,one_Q91209_W=i*i*.004,
                  fuse_W=i*i*.00505,allowed_K_per_W_at_55C=70/loss,
                  type='fault pulse only' if i>4 else 'thermal check required'))
    return rows


def grades():
    # Initial production sensitivity. R91246 in increments of 100Ω.
    # Fit once at 48.3 V with independently measured true zero before knots.
    rows=[]
    for initial_mv,drift,temp in product(range(-205,206,5),(-1,1),(0,15,25,40,80)):
        initial=initial_mv*.001
        trim=max(-4,min(4,round(-initial/.060375)))
        residual=initial+trim*.060375
        # Deliberately additive first-order sensitivity, including both
        # divider legs, feedback and common-mode paths. Compare measured
        # knots separately. This cannot certify unknown strain or ageing.
        gain=48.4*.000045*temp
        offset=201*4e-6*temp
        resistors=(4*48.4 + 2*48.4 + 2*1.49*24/SCALE)*5e-6*temp
        error=residual+drift*(gain+offset+resistors)
        rows.append(dict(sensor_initial_mV=initial_mv,R91246_ohm=70000+trim*100,
            selected_MPN='PLT0603Z'+str(700+trim)+'2LST1',
            applied_zero_mV=residual*1000,shift_K=temp,drift_sign=drift,
            amp_gain_mV=1000*gain,amp_offset_mV=1000*offset,
            network_mV=1000*resistors,trial_mV=1000*error,
            result='room_before_noise' if abs(error)<.16 else 'reject'))
    return rows
