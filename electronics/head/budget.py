"""Worst-corner probes for OV1. All are trial screens, never permissions."""
from itertools import product
from math import cos, exp, log, pi, sqrt
from pathlib import Path
from capture import read
from veto import MIN_MS, MAX_MS, WINDOW_MV, RATIO

VERIFY=Path(__file__).resolve().parents[2]/'verification'
HI5=5.14
HI3=3.43
HI12=13.
PRIMARY=52.5**2/7275.+.000576*52.5+.014
SUPPLIES={'SYS12':.065,'SYS5':.10,'SYS3V3':.06}
ALPHA=.80


def bias():
    # mA, per channel. Keep logic inputs, references, pull resistors and
    # signal loading even where retaining them together is conservative.
    return [
        ('SYS5',HI5,'OPA388 ×2',5.20,'2.6 mA upper per amplifier at 5.5 V'),
        ('SYS5',HI5,'TLV3201 ×3',.195,'65 µA at 5 V'),
        ('SYS5',HI5,'REF5025E',.480,'Quiescent, excluding output'),
        ('SYS5',HI5,'Reference load',2.51/.99*(1/10+2/25.76+1/22)+.03,'Bleed, two windows, center and gain arms'),
        ('SYS5',HI5,'Bleed and monitor',HI5/.99*(1/2.2+1/110),'At hot rail, assumed 1% installed'),
        ('SYS5',HI5,'Three outputs',HI5*3/(47*.99)+.04,'Pulls plus leakage allowance'),
        ('SYS12',HI12,'INA149',1.10,'18 V upper-temperature trial, verify at 12 V'),
        ('SYS12',HI12,'OPA191',.25,'Quiescent, excluding output'),
        ('SYS12',HI12,'Bleed and monitor',HI12/.99*(1/22+1/259),'No active actuator in this row'),
        ('SYS12',HI12,'Inputs and output',13/(100*.99)+13/380+2*2.51/400,
         'Saturated high through 100k and internal feedback plus buffer source'),
        ('SYS3V3',HI3,'LVC',9*.08+11*.04+165*.005,
         'Allowance per BQA and small package plus 5 µA per logic pin'),
        ('SYS3V3',HI3,'Supervisor ×4 and one-shot',4*.01+.25,
         'Device table conditions at 3.3 V and wider timing budget'),
        ('SYS3V3',HI3,'Pulls, status, timing',HI3/.99*(5/10+11/47+1/100)+.15,
         'Logic side plus input sources. Simultaneous, no deduction'),
        ('SYS3V3',HI3,'Dynamic and crossing allowance',1.5,'Verify edges, delta ICC and slow inputs')
    ]


def supply():
    for rail,bound in SUPPLIES.items():
        load=sum(v*ma*.002 for r,v,k,ma,n in bias() if r==rail)
        assert load<bound,(rail,load,bound)
        equiv=bound/(ALPHA**{'SYS12':0,'SYS5':1,'SYS3V3':2}[rail])
        yield rail,load,bound,bound-load,equiv,.025 if rail=='SYS12' else 0.


def storage():
    # OV1 only. Use aggregate 1.38 ceramic and 1.10 C0G upper sensitivity.
    for rail,n,u,v,mult in [('CTRL_3V3',50,.1,HI3,1.38),('CUT5',12,.1,HI5,1.38),
                       ('CUT5',2,2.2,HI5,1.38),('CUT12',4,.1,HI12,1.38),
                       ('REF',2,4.7,2.51,1.38),('request RC',4,.001,HI3,1.10)]:
        c=n*u*mult
        yield rail,n,u,c,v,.5*c*v*v,c*v,c*v/100.


def stages():
    stages=read(VERIFY/'outer-loop/Stages.csv')
    for row in stages:
        new=float(row['new_W'])+.025
        assert abs(float(row['extra_W'])-(2.7756491+.5*(row['stage'] in
            ('fan2','coil2','fan3','coil3','run','all_pickup'))))<2e-6
        current=new/11.49
        yield row['stage'],float(row['new_W']),new,current,new/ALPHA+PRIMARY,new*(1/ALPHA-1),(
              'refuse' if current>8.3 else 'rating_only')


def hold():
    load=next(x[2] for x in stages() if x[0]=='transfer')
    # Same trunk threshold and resistive allowance as storage/T4Dark.csv.
    vlim=10.892929
    for source,c,r,us in product((11.490,11.399),(.00144,.00360),(.020,.035),(0,50,55)):
        i=load/(vlim+.20)
        end=sqrt(source**2-2*(load+r*i*i)*us*1e-6/c)-r*i-.20
        yield ('Cincon' if source==11.49 else 'UWE'),c*1e6,r*1e3,us,load,end,1e3*(end-vlim),(
              'voltage_only' if end>=vlim else 'refuse')


def loss():
    power=next(x[2] for x in stages() if x[0]=='run')
    # First-order #50 comparator. Independent second estimate solves the
    # instantaneous series-drop equation for an unsmoothed unity PF sine.
    for row in read(VERIFY/'outer-loop/Power.csv'):
        if row['case']!='trial':continue
        ea,eb,ei=[float(row[k]) for k in ('aux_eff','boost_eff','inv_eff')]
        assert abs(float(row['SYS12_W'])-power+.025)<2.e-6
        for add in (0.,1.6,4.8):
            v=46.
            p=(power+add)/ea+PRIMARY
            aux=2*v*p/(v+sqrt(v*v-4*.070*p))
            p_ac=450/ei
            approx=1.5*.020*(p_ac/45)**2
            # Additional bank ceiling and residual inputs after the two cuts.
            sense=2*v*v/(1950760*.9998)+4*v*v/404800
            available=float(row['available_W'])-float(row['reserve_W'])
            for r in (.020,.039):
                def ii(q):
                    return 2*q/(v+sqrt(v*v-4*r*q))
                n=2048
                heat=sum(ii(p_ac*(1-cos(2*pi*j/n)))**2*r for j in range(n))/n
                pin=45.9
                crest=1000/ei
                terminal=.5*(pin+sqrt(pin*pin-4*r*crest))
                spare=available-aux-p_ac-max(heat,approx)-20-sense
                yield eb,ea,ei,r*1000,add,power+add,aux,heat,sense,terminal,spare,(
                    'capacity_only' if terminal>=45.10 and spare>0 else 'refuse')


def combination():
    for row in read(VERIFY/'outer-loop/Stack.csv'):
        if float(row['AC_W'])!=450.:continue
        eff,eta,r,path,ac,baseline,room=[float(row[k]) for k in ('aux_floor','inv_floor',
            'wire_mohm','path_mohm','AC_W','SYS12_W','after_reserve_W')]
        v=46.
        p=(baseline+.025)/eff+PRIMARY
        aux=2*v*p/(v+sqrt(v*v-4*.001*path*p))
        sense=2*v*v/(1950760*.9998)+4*v*v/404800
        loss=1.5*.001*r*(ac/eta/45.)**2
        spare=room-aux-sense-20.-ac/eta-loss
        terminal=.5*(45.9+sqrt(45.9**2-4*r/eta))
        yield (row['case'],float(row['request_A']),float(row['boost_floor']),eff,eta,
               r,path,baseline+.025,aux,sense,terminal,spare,
               'capacity_only' if terminal>=45.10 and spare>0 else 'refuse')


def pickup():
    # 69.609 mV true may be required at the worst signed installed error.
    for uf,ma,r,delay,span,m in product((0,300,2000,5000,8000,10000),
            (1.,1.5,1.75,54.),(38.,42.),(180,420),(MIN_MS,MAX_MS),(0.,4.)):
        target=(WINDOW_MV-m)*1e-3
        asym=r*ma*1e-3
        t=None if asym>=target else r*uf*.001*log((52.5-asym)/(target-asym))
        # 50 ms total contact allowance split over both pickup edges.
        left=span-delay-50.
        maximum=0. if t is None else left/(r*.001*log((52.5-asym)/(target-asym)))
        yield uf,ma,r,delay,span,m,1000*target,1000*asym,t,maximum,(
              'nonconvergent' if t is None else 'refuse_late' if t>left else 'timing_only')


def analog():
    def row(test,v,unit,meaning):return test,v,unit,meaning
    # Post-calibration *conditions*, including lead, layout, temperature,
    # common mode conversion and ageing. Do not substitute part tolerance.
    gain=(1+1850760/100000)
    nom=gain*2.5
    yield row('new nominal',nom,'V','5.76k lead plus 1M and 845k over 100k')
    yield row('old nominal',2.5*19.5165,'V','Old 6.65k trial retained for comparison')
    for label,ratio,ref,offset,comp in [('new allocation',150,300,.17,7),
                                        ('unnulled',400,500,.2,7)]:
        er=nom*(ratio+ref)*1e-6+gain*(offset+comp/15.95)*1e-3
        yield row(label+' low',nom-er,'V','Required minimum 48.730 V')
        yield row(label+' high',nom+er,'V','Required maximum 48.810 V')
    od=.020*gain/15.95
    yield row('overdrive',1e3*od,'mV','Comparator timing requires 20 mV at pin')
    slope=21.9/.039*1e-6
    yield row('time to overdrive',od/slope,'us','From actual static threshold at 21.9 A and 39 mF')
    yield row('qualified crossing',48.810+od,'V','Separate qualified event from static trip')
    yield row('headroom at 35 us',1e3*(48.8715-48.835-35*slope),'mV','Before ESR steps and actual overshoot')
    yield row('precharge gain',RATIO,'V/V','Nominal equal 24.8 k legs on 380 k internal')
    yield row('window',WINDOW_MV,'mV','Both signs at K2403')
    yield row('worst accepting',WINDOW_MV+4,'mV','Total installed error allocation 4 mV')
    yield row('leg selection',.002*24.8e3*52.5/404800*1000,'mV','Unsorted 0.1 percent pair mismatch alone')
    yield row('2 ohm match',2*52.5/404800*1000,'mV','Require paired matching after assembly')
    yield row('DC rejection',52.5*10**(-90/20)*1000,'mV','INA149 90 dB at specified dual rail, not 12 V credit')
    yield row('stale INA offset',1.1+.015*75,'mV','Table initial and drift across 75 K, before system errors')
    yield row('reference load per live pole',2*52.5/404800*1000,'mA','Two live INA inputs, part of permissive leakage ceiling')
    yield row('reverse from two buffers',2*2.51/404800*1e6,'uA','Nominal equal arm trial toward INV48_P at zero')
    yield row('half-dark 12V',22.22e3*(2*52.5/404800+2.51/21780),'V','All input currents to dark CUT12 at upper bus and live REF')
    yield row('half-dark 5V',2222*(52.5/1850760+13/99990),'V','All input currents to dark CUT5 at upper bank and residual drive')
    yield row('Kelvin bias',2*45,'uA','INA241 open-all supply trial. Verify off state')
    yield row('Kelvin mismatch',.82*10.e-6/.0002,'A','10 uA imbalance with two nominally equal 0.82 ohm fuses')
    yield row('Kelvin hot pair',.0002*.05/45.e-6,'ohm','0.05 A allowance with equal 45 uA. Test imbalance separately')
    yield row('single fuse static sense rise',.82*45e-6/.0002,'A','One-sided equivalent offset')
    yield row('clamp impulse current',(52.5-11.1)/(2*.82),'A','Nominal cold fuse pair, ignores supply and wiring')
    yield row('typical melt sensitivity',.210/((52.5-11.1)/(2*.82))**2*1e6,'us','Nominal I2t only, not a clearing time')
    yield row('17 V clamp minimum series',(52.5-11.1)/88.2,'ohm','Do not assume rated pulse shape')
    yield row('local overshoot budget',(30-17)*.1e-6/25*1e9,'nH','25 A in 100 ns to 30 V absolute maximum')
    for ratio in (.96,1.,1.04):
        yield row('main limit '+str(ratio),48.835-(48.810+od*ratio),'V','Overdrive margin impact of gain and divider')
    assert nom==48.769 and WINDOW_MV+4<78 and MAX_MS<3500


def timing():
    # Elmore delays. A ramp calculation is not a small-OD step bound.
    rt=1/(1/100000+1/1850760)
    for lead,mid,tap,op in product((40,100,300),(1,3),(12,15,25),(.4,.9,2.)):
        t1=1.e-6*5760*lead
        t2=1.e-6*mid/(1/1005760+1/945000)
        t3=1.e-6*rt*tap
        latch=t1+t2+t3+op+.055+.12
        # Physical link, receiver and duty seizure are separate assumptions.
        tx=latch+.050+.2
        source=tx+3.75+2+22
        # Avoid giving early edge credit when 20 mV is reached only asymptotically.
        step=t3*log(.075/(.025-.020*19.5076/15.95))
        yield lead,mid,tap,t1,t2,t3,op,latch,tx,source,step,(
                'ramp_only' if latch<=4 and source<=35 else 'refuse')


def tables():
    yield 'Bias','Rail V Contribution mA_per_lane Assumption',bias()
    yield 'Rails','Rail Load_W Reservation_W Headroom_W At_SYS12_W Delta49_W',supply()
    yield 'SwitchCap','Rail Qty Per_uF Trial_uF V Energy_uJ Charge_uC mA_100ms',storage()
    yield 'Order','Stage Before_W After_W At11V49_A Primary80_W Heat80_W Screen',stages()
    yield 'Blackout','Source Cout_uF ESR_mohm Gap_us SYS12_W Floor_V Margin_mV Screen',hold()
    yield 'Outlet','Boost Aux Inv Dock_mohm Extra_SYS12_W SYS12_W BiasBus_W Wire_W Sense_W Terminal_V Spare_W Screen',loss()
    yield 'Combined','Case Request_A Boost Aux Inv Dock_mohm RUN_mohm SYS12_W BiasBus_W Sense_W Terminal_V Spare_W Screen',combination()
    yield 'Pickup','C_uF Leak_mA R_ohm Dwell_ms Pulse_ms Error_mV True_mV Asym_mV Reach_ms Limit_uF Screen',pickup()
    yield 'Physical','Test Value Unit Meaning',analog()
    yield 'Delay','Lead_pF Mid_pF Tap_pF Lead_us Mid_us Tap_us Op_us Latch_us Tx_us Branch_us StepTail_us Screen',timing()
