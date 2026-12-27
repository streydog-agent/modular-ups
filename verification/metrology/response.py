"""Signed fast-channel DC corners and small-signal wire, ESL, RC and op amp model."""
from itertools import product
from math import pi,sqrt
import numpy as np
from numpy.polynomial import Polynomial
from peer import data, envelope

S=Polynomial([0.,1.])  # frequencies in rad/ns, impedances in ohm
PHASE=(10.,2490.,0.,4990.,24900.)
TOTAL=(1500.,1500.,100.,6040.,15000.)
LEVELS={'phase':(PHASE,4990.,10068.1,3.5,15.),'sum':(TOTAL,6980.,10000.,7.,17.)}


def analog(path,lead_nH,cap_pF,shunt_nH,bw_MHz,c_diff_pF,feedback_pF,clamp_pF):
    """Normalized output per input A. Work backwards from output 1 V.

    Subtract the two arm KCL equations. A physical differential capacitor
    appears as twice C. Each lead has half the stated loop inductance.
    Cf and Rf are paired, to MID and to the output respectively.
    """
    rs,rc,rg,low,fb=path
    v=S/(2*pi*bw_MHz*.001)
    yf=1/fb+S*feedback_pF*.001
    i=v*(1/low+S*c_diff_pF*.001+yf)+yf
    guard=v+rg*i
    j=i+guard*S*clamp_pF*.001
    wire=guard+rc*j
    source=wire+(rs+.5*lead_nH*S)*(j+wire*S*2*cap_pF*.001)
    den=source*(fb/(rs+rc+rg))
    num=1+S*shunt_nH/.005
    assert abs(den(0)-1)<1e-10
    return num,den


def dynamics():
    # Illustrations only. 118 MHz is typical at gain ten. 90/150 MHz,
    # lumped lead L, op input and feedback C are deliberate sensitivities.
    cases = LEVELS | {'sum_gain10':((1500.,1500.,100.,6040.,30900.),4640.,10000.,7.,17.)}
    for kind,(path,upper,lower,slope,limit) in cases.items():
        gain=path[-1]/sum(path[:3])
        base=(4.096*lower/(upper+lower)-2.048)/(.005*gain)
        rev=(4.096*9760/19760-2.048)/(.005*gain)
        od=.010/(.005*gain)
        phase=kind=='phase'
        for case,leads,cap,esl,bw,cp,fb,clamp in (
                ('nominal',2 if phase else 200,10020 if phase else 130,1.,118,4.2,.12,0 if phase else 14),
                ('selected_lag',3 if phase else 300,10100 if phase else 131,.99,110,5.,.15,0 if phase else 17),
                ('selected_lead',2 if phase else 100,9900 if phase else 127,1.01,125,4.,.08,0 if phase else 10),
                ('slow',6 if phase else 400,10550 if phase else 160,.5,90,9.,.7,0 if phase else 22),
                ('high_ESL',6 if phase else 400,9500 if phase else 114,5.,150,5.,.3,0 if phase else 10),
                ('lagging_wire',12 if phase else 500,10020 if phase else 185,1.,118,7.,.5,0 if phase else 20),
                ('feedback_stray',3 if phase else 150,10020 if phase else 130,1.,118,8.,1.,0 if phase else 14)):
            num,den=analog(path,leads,cap,esl,bw,cp,fb,clamp)
            poles=den.roots().astype(complex)
            assert max(poles.real)<0
            lag=den.deriv()(0)-num.deriv()(0)
            # Residues of H(s)/s² plus double pole at the origin.
            residue=num(poles)/(den.deriv()(poles)*poles**2)
            for direction in (1,-1):
                rate=slope if direction==1 else (52.5-10.4)/9*(1 if phase else 2)
                time=np.arange(0.,10000.,.25)
                ramp=time-lag
                for z,k in zip(poles,residue):
                    ramp+=np.real(k*np.exp(z*time))
                assert abs(ramp[0])<1.e-5 and abs(ramp[-1]-time[-1]+lag)<.0001
                target=base if direction==1 else -rev
                raw=(target+od)/rate*1000
                crossing=np.argmax(ramp*rate*.001 >= target+od)
                assert 0<crossing<len(ramp)-1
                t=time[crossing]-raw
                # Account separately for the time to establish comparator
                # overdrive. The physical comparator-input crossing is not
                # substituted for a step at the trip input.
                downstream=12+4.6+4.8+17+4.6+3+2
                entry=t+downstream
                end=entry+100.
                same=(target+od)*direction
                current=(target+od+rate*end*.001)*direction
                if t< -10:
                    screen='early_slew'
                elif entry>80 or end>180 or (direction==1 and current>limit):
                    screen='late'
                elif abs(lag)>32 or case in ('slow','high_ESL','feedback_stray','lagging_wire'):
                    screen='characterize'
                else:
                    screen='conditional'
                yield (kind,case,direction,rate,leads,cap,esl,bw,cp,fb,clamp,
                       -max(poles.real),lag,target*direction,od,same,raw,t,entry,end,current,screen)


def raw():
    # Linearized catalog sensitivities. No hot diode leakage bound is assumed.
    for kind,(path,upper,lower,_,_) in LEVELS.items():
        rs,rc,rg,low,fb=path
        for temp in (25,85):
            dt=temp-25
            gain=fb/(rs+rc+rg)
            ng=1+gain+fb/low
            ref=4.096
            m=ref/2
            high=ref*lower/(upper+lower)
            ideal=(high-m)/(.005*gain)
            prec=.001+25e-6*dt
            hp=.01+100e-6*dt
            arm=hp if kind=='sum' else prec
            extremes=[]
            # Corner both arms separately at V+ = 5 V. Solve explicitly
            # for a positive shunt crossing, not an absolute trip voltage.
            for sign in product((-1,1),repeat=6):
                rp=(rs+rc+rg)*(1+arm*sign[0])
                rn=(rs+rc+rg)*(1+arm*sign[1])
                bp,bn=low*(1+prec*sign[2]),low*(1+prec*sign[3])
                fp,fn=fb*(1+prec*sign[4]),fb*(1+prec*sign[5])
                def voltage(i):
                    a,b=(5.,5.-i*.005) if kind=='phase' else (5.+i*.005,5.)
                    v=(a/rp+m/fp)/(1/rp+1/fp+1/bp)
                    return v*(1+fn/bn+fn/rn)-b*fn/rn
                extremes.append((high-voltage(0.))/(voltage(1.)-voltage(0.)))
            current=.005*gain
            terms=[
                ('paired_arms',max(abs(x-ideal) for x in extremes)),
                ('shunt',ideal*(.01+75.e-6*dt)),
                ('amp_offset',ng*(400. if temp==25 else 765.)*1.e-6/current),
                ('amp_Ios',fb*(180. if temp==25 else 215.)*1.e-9/current),
                ('comparator',(.005 if temp==25 else .006)/current),
                ('mid_divider',m*prec/current),
                ('mid_amp_bias',5000*1.55e-6/current),
                ('trip_divider',2*ref*upper*lower/(upper+lower)**2*prec/current),
                ('datum',ideal*(.001+100e-6*dt)),
                ('anti_pair_2uA_trial',2*rs*2.e-6/.005),
                ('steering_imbalance_2uA_trial',(rs+rc)*2.e-6/.005 if kind=='sum' else 0.)]
            total=sum(v for _,v in terms)
            for name,error in terms+[('linear_sum',total)]:
                yield kind,temp,name,ideal,error,ideal-error,ideal+error,'reject_unscreened'


def selected():
    # Residual *acceptance limits*, including all prior stresses and life.
    # Treat each adverse contribution as independent in sign. In the
    # separate dynamic test ESL mismatch stays in the measured delay.
    for kind,(path,upper,lower,rate,limit) in LEVELS.items():
        gain=path[-1]/sum(path[:3])
        nominal=(4.096*lower/(upper+lower)-2.048)/(.005*gain)
        od=.010/(.005*gain)
        bins=[('mounted_shunt',.0016*nominal),('gain',.0004*nominal),
              ('amplifier_and_bias',.020),('ratio_and_datum',.0005*nominal),
              ('comparator',.0005/(.005*gain)),('common_mode',.012),
              ('clamp_and_board_leakage',.013),('noise_and_reversal',.012)]
        # Tighter dynamic bound also required below. 6 ns mismatch shown
        # as a second adverse sensitivity with no reduction in travel time.
        for drift in (0.,6.,20.):
            err=sum(x for _,x in bins)+rate*drift*.001
            low,high=nominal-err,nominal+err+od
            fixed=(low>=13.70 and high<=14.20) if kind=='phase' else (low>=14.70 and high<=15.74)
            for name,x in bins+[('ESL_mismatch',rate*drift*.001),('sum',err)]:
                yield (kind,drift,name,x,nominal,low,high,high+rate*.180,limit,
                       'screen_required' if fixed and high+rate*.180<=limit else 'reject')


def trouble():
    # Sign faults at individual force/sense leads. The worst shunt short
    # looks like zero. Hardware saturation and explicit opens are different.
    for ref,(positive,negative,receiver,backup) in {
        'R9670':('AKP','AKN','U97000','none before both takeoffs'),
        'R9672':('CKP','CKN','U97001','R9670 covers total only'),
        'R8400':('POST_KP','POST_KN','U8401','R9670 keyed ceiling only'),
        'R501':('CSB1','CSA1','U98005 U8210','P1 and P2 still allow 29.66 A'),
        'R591':('BR_B1_K','BR_A1_K','U98004.A U501','aggregate cannot prove phase 1'),
        'R592':('BR_B2_K','BR_A2_K','U98004.B U501','aggregate cannot prove phase 2'),
        'R502':('OUT_KP','OUT_KN','U505','independent export guard needed')
        }.items():
        for mode in ('open_'+positive,'open_'+negative,'open_both','pair_short','force_open',
                     'reverse','tap_after_takeoff','stuck_midpoint','bias_lost','cross_to_other_pair'):
            risk=('electrical_overstress' if mode=='force_open' else 'false_safe_or_spurious')
            yield ref,mode,receiver,risk,backup,'inhibit_rechallenge_both_signs'
    for cause,why in [('KLO_open','floating supply or false levels'),('ATL431_open','monitor differential overvoltage'),
                      ('Q98000_short','pilot bypass leakage'),('ISO7720_stale','both receives may remain high'),
                      ('ISO7720_dark','default delay to 300 ns'),('one_PK_held','other PK must reach both receivers'),
                      ('common_return_open','false levels and backfeed'),('missing_PER','fresh arm prohibited'),
                      ('repeated_EDGE','unsafe rearm after trip'),('shunt_bypass','no independent current evidence')]:
        yield 'common',cause,'BR_PK1 BR_PK2',why,'separate physical veto required','inhibit_rechallenge_both_signs'
