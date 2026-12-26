"""Offline independent L501 audit. SI internally except where names carry units.
Standard library only. No firmware, package or active hardware settings.
"""
import argparse
import cmath
import csv
import io
import math
from functools import lru_cache
from itertools import product
from pathlib import Path

DIR = Path(__file__).resolve().parent
ROOT = DIR.parents[1]
NOM = (22, 33, 47, 56, 68, 82)
VIN = (10, 10.4, 12, 18, 24, 28, 31.5, 32)
F = 100e3
DT = 172.8e-9
RSH = .005065
RCOIL = .0178 * (1 + .00393 * 80)
MU0 = 4e-7 * math.pi
P_RUN = (450/.8 + 103)/3
P_TEST = P_RUN/.9
P_RAIL = (450/.8 + 116.9115)/3
IPK = .0385 * 24.375e-6 * 68100 * .999 / RSH
IPK_AGED = IPK * RSH / .0051375
COMMAND = 4 * 2.5 * 1.18 / (1 + 109*(1/10000+1/170000))
FSLOW = 100e6*(1-53e-6)/1005
FFAST = 100e6*(1+53e-6)/995
OSC_LOW = 90e3*40/40.2/1.001
OSC_HIGH = 110e3*40/40.2/.999


def read(rel):
    with (ROOT/rel).open(newline='') as f:
        return list(csv.DictReader(f))


def check_sources():
    idx = {r['reference']:r for r in read('consolidation/source-integration/Index.csv')}
    required = dict(U501='LM5170QPHPRQ1', R501='WSK25125L000DEA', R516='40k2',
        R517='39k2', R518='68k1', R525='95k3', R528='536R', C516='4u7',
        C517='3n3', C513='1n', C521='100n', Q502='CSD19536KCS', Q503='CSD19536KCS',
        D503='STPS30100ST', D504='STPS30100ST', R8212='11k', R8213='10k',
        U8210='INA241A2', U8211='TLV9032', C551='2u2', C502='APL90A821LH080',
        R580='WSK2512R0100DEA', R609='100R', R610='10k', R8420='1k80', R8222='10k0')
    for k,v in required.items():
        assert idx[k]['value'].startswith(v), (k,idx[k]['value'])
    for p in ('38=/AGND','40=/SYNCIN','42=/AGND','44=/AGND','45=/CMD_A','24=/SW1'):
        assert p in idx['U501']['pins'].split()
    assert idx['Q502']['pins']=='1=/GL 2=/SW1 3=/PGND'
    assert idx['Q503']['pins']=='1=/GH 2=/LEG_H 3=/SW1'
    assert idx['D503']['pins']=='1=/LEG_H 2=/HV_LOCAL 3=/LEG_H'
    assert idx['D504']['pins']=='1=/HV_LOCAL 2=/OUT_AN 3=/HV_LOCAL'
    assert 'C501' not in idx and 'C503' not in idx
    assert all(idx[k]['dnp']=='1' for k in ('JP602','R535','R546','R8405','R8408'))
    assert '1=/HV_LOCAL' in idx['R580']['pins'] and '4=/CAP_P' in idx['R580']['pins']
    assert '1=/CAP_P' in idx['C502']['pins']
    paths = [r for r in read('consolidation/source-integration/Paths.csv') if r['grid_mm']=='0.15']
    assert abs(sum(float(r['hot_mohm']) for r in paths if r['board']=='Control')-2.430017)<.0001
    assert 'age<994 || age>1004' in (ROOT/'l32/clock/phase.v').read_text()


def trip(slope, tight=False, aged=False):
    # Early rising, late opposite-sign uncertainty, in A/us, nH and milliohms.
    rail = (3.135,3.465)
    r = .0275 if aged else .013
    n, pad = (5,.5) if tight else (10,1)
    err = .15 + n*slope
    out = []
    for sign in (-1,1):
        bot = 10*(1+sign*.0035)
        top = 11*(1-sign*.0035)
        t = rail[int(sign==1)]*bot/(bot+top)+sign*.01
        sh = 5*(1-sign*r) + (pad if sign<0 else 0)
        out.append((1000*t/(20*(1-sign*.001))+sign*err)/sh)
    return tuple(out)


def scenario():
    # Separate power demand and leg volt-seconds. Not a loss-balanced operating point.
    for v,p,eta,n,b in product(VIN,(150,P_RUN,P_RAIL,240,P_TEST,P_RAIL/.9),(.8,.88,.94),NOM,(.8,1.,1.2)):
        l = n*b
        d = 1-v/49.75
        avg = p/(v*eta)
        delta = v*d*1e6/(l*F)
        pk = avg + delta/2
        assert avg>delta/2
        yield dict(Vboost_V=v,P_W=p,eta=eta,nom_uH=n,fraction=b,effective_uH=l,
                   kHz=F/1000,D=d,mean_A=avg,ripple_pp_A=delta,valley_A=avg-delta/2,
                   peak_A=pk,rms_A=math.hypot(avg,delta/math.sqrt(12)),U501_room_A=IPK-pk,
                   U8211_wide_room_A=trip(32/l)[0]-pk,U8211_tight_room_A=trip(32/l,True)[0]-pk,
                   U501_aged_room_A=IPK_AGED-pk,CCM_floor_A=delta/2,
                   C551_only_Vpp=delta/(8*F*2.2e-6),R501_W=RSH*(avg**2+delta**2/12))


def bounds():
    # I + K/L + slope coefficient/L < T0, with L in uH.
    for v,p,eta,vs,f in product((12,18,24,28,31.5),(P_RUN,240,P_TEST),(.88,.94),
                                (48,49.75,53.25),(F,FSLOW,90e3,67.5e3)):
        i = p/(v*eta)
        k = v*(1-v/vs)*1e6/(2*f)
        def req(t, extra=0):
            return (k+extra)/(t-i) if i<t else 'none'
        def threshold(tight):
            t = trip(0,tight)[0]
            return req(t,t-trip(32,tight)[0])
        yield dict(Vboost_V=v,P_W=p,eta=eta,leg_V=vs,kHz=f/1000,mean_A=i,
                U501_min_uH=req(IPK),U501_plus_100mA_min_uH=req(IPK-.1),
                U501_aged_min_uH=req(IPK_AGED),
                U8211_wide_min_uH=threshold(False),U8211_tight_min_uH=threshold(True),
                rms_shunt_min_uH=k/math.sqrt(3*(.7/RSH-i*i)) if .7/RSH>i*i else 'none',
                control_mean_room_A=COMMAND-i,CCM_min_uH=k/i,TI_example80_min_uH=k/(.4*i))


def clock():
    for n,(tag,f) in product(NOM,[('head',F),('head_low',F*(1-53e-6)),('observer',1/10.04e-6),
                      ('ticks_lo',FSLOW),('ticks_hi',FFAST),('osc_lo',OSC_LOW),('osc_hi',OSC_HIGH),
                      ('prior_lo',90e3),('prior_hi',110e3),('prior_dip',67.5e3),('scaled_dip',OSC_LOW*.75),
                      ('equal_ripple',0)]):
        if tag=='equal_ripple':
            f=68*F/n
        l = n*.8
        d = 1-24/49.75
        pp = 24*d*1e6/(f*l)
        i = 240/(.88*24)
        # Blanket 53.25 V only when the two-state switching span stays below this value.
        worst = 53.25e6/(4*f*l)
        yield dict(nom_uH=n,effective_uH=l,probe=tag,kHz=f/1000,pp_24_A=pp,
                   pk_24_A=i+pp/2,pp_span_max_A=worst,span_max_IPK_room_A=IPK-i-worst/2,
                   retained_lock_range=.8*OSC_HIGH < f < 1.2*OSC_LOW,
                   dead_fraction=2*DT*f,Dmax_at250ns=1-(250e-9+DT)*f,
                   gates_mA=2*153e-9*f*1000,charge_stress_W=52.5*1218e-9*f,
                   RAMP_48V_linear=48/(95300*1e-9*f))


def mode():
    # Ideal lossless zero-clamped DCM, k=ton/T at boundary normalized to 1.
    for v,n,i in product((10,12,18,24,28,31.5,32),NOM,(.25,1,2,4,8)):
        l = .8*n
        dc = 1-v/49.75
        rip = dc*v*1e6/(l*F)
        b = rip/2
        k = min(1.,math.sqrt(i/b))
        pk = rip*k if i<b else i+b
        mean_square = pk**2*k/3 if i<b else i*i+rip**2/12
        out = pk*k*(1-dc)/2 if i<b else i*(1-dc)
        assert abs(v*i-49.75*out)<1e-9
        yield dict(Vboost_V=v,nom_uH=n,effective_uH=l,mean_A=i,boundary_A=b,
                mode='DCM' if i<b else 'CCM',D=dc*k,q=(1-dc)*k,idle=1-k,
                peak_A=pk,rms_A=math.sqrt(mean_square),leg_A=out,
                C_out_A=math.sqrt((1-dc)*mean_square-out**2))


def bisect(fun,a,b):
    fa,fb = fun(a),fun(b)
    assert fa*fb<=0,(a,b,fa,fb)
    for _ in range(40):
        x = (a+b)/2
        if fun(x)*fa>0:
            a=x
        else:
            b=x
    return (a+b)/2


@lru_cache(None)
def skin(f):
    return math.sqrt(1.724e-8*(1+.00393*80)/(math.pi*f*MU0))


@lru_cache(None)
def fourier(f):
    # Complex coth and tanh identities for the slab and two-layer proximity terms.
    terms=[]
    for h in range(1,101):
        z = (1+1j)*.0012/skin(f*h)
        factor = (z/cmath.tanh(z)+2*z*cmath.tanh(z/2)).real
        terms.append((math.pi*h,factor/h**4))
    return terms


def ac_copper(d,delta,f=F):
    coeff = delta/(math.pi**2*d*(1-d))
    ac = sum(c*math.sin(x*d)**2 for x,c in fourier(f))
    return RCOIL * coeff**2*ac/2


def source(v,i,path):
    # Return BOOST_IN voltage, auxiliary current, battery path loss.
    if path=='boost':
        return v,0.,0.
    worn = path=='worn'
    rraw = (.00676+.006+.00206+(.04 if worn else .008))
    rnext = (.0128+.00105+(.010 if worn else .002))
    # Feed 5.16 W/0.8 plus 75 mA at BAT_RAW. Gate converter on retained rails.
    u = v-rraw*(i+.075)
    raw = (u+math.sqrt(u*u-4*rraw*5.16/.8))/2
    iaux = .075+5.16/(.8*raw)
    return raw-i*rnext, iaux, rraw*(i+iaux)**2+rnext*i*i


def physics(v,i,j,l,path='clean',relocate=False):
    """CCM triangle at the specified currents. Iterate parasitic power partition.
    Returns the independent check on charge balance in 'balance'.
    """
    vb,ia,pre = source(v,i,path)
    rcom = .002430017+.001+.01012+RSH+RCOIL
    rlo = .002358697+.000465148+.0064
    rhi = .001410082+.000789857+.0064+.006
    rout = (.16806 if path=='worn' else .07806)+.006
    hv = 48+.475+rout*j
    dead = 2*DT*F
    # Lump high-side switching, leakage, AC, core and cap stress at HV_LOCAL.
    # Relocate to a series drop at input as a duty sensitivity.
    extra=0
    for _ in range(15):
        ve = vb-(extra/i if relocate else 0)
        on = ve-i*(rcom+rlo)
        off = hv+.475+i*(rcom+rhi)-ve
        limp = 1.1-i*.0064
        q = (on-dead*limp)/(on+off)
        d = 1-q
        assert dead<q<1 and on>0
        delta = on*d*1e6/(F*l)
        pk = i+delta/2
        assert pk < 2*i
        ripple2 = delta**2/12
        # Average of squared current at dead bands approximated by off-window mean.
        ac = ac_copper(d,delta)
        ac_other = ripple2*(rcom-RCOIL+rlo*d+rhi*q)
        sw = 52.5*F*(pk*30e-9+(2*335+548)*1e-9)
        loss = 3.8+ac+ac_other+sw+2*1.4+.214+.364+.06+rout*1.2**2
        if not relocate or abs(extra-loss)<1e-10:
            extra=loss
            break
        extra=loss
    else:
        raise ArithmeticError('No duty convergence')
    assert abs(on*d-off*q-dead*limp)<1e-8
    cond = i*i*(rcom+rlo*d+rhi*q)+i*(dead*limp+.475*q)
    outloss = j*(hv-48)
    balance = hv*(q*i-j)-(0 if relocate else extra)
    assert abs(balance-(vb*i-48*j-cond-outloss-extra))<1e-8
    aux = (v*(i+ia)-vb*i-pre)
    return dict(boost_V=vb,LV_FAST_V=vb-i*(.01012+.000955477),local_V=hv,
                SW_low_V=i*rlo,SW_high_V=hv+.475+i*rhi,SW_dead_V=hv+.475+i*rhi+limp,
                D=d,q_leg=q,q_export=j/i,mean_A=i,aux_A=ia,pre_W=pre,aux_W=aux,
                rise_A_us=on/l,fall_A_us=off/l,ripple_pp_A=delta,peak_A=pk,
                valley_A=i-delta/2,rms_A=math.sqrt(i*i+ripple2),
                shunt_W=RSH*(i*i+ripple2),copper_ac_W=ac,coil_W=ac+RCOIL*i*i+3.8,
                Qsw_W=sw,leg_cond_W=cond,outpath_dc_W=outloss,extra_W=extra,
                total_loss_W=pre+aux+cond+outloss+extra,balance=balance)


def solve_goal(v,path,l,p,relocate=False):
    j=p/48
    def state(i):
        return physics(v,i,j,l,path,relocate)
    low=p/v
    high=low
    # Seek first crossing, no operational limit implied by the search.
    while high<2.5*low and state(high)['balance']<0:
        high+=.75
    if state(high)['balance']<0:
        return None
    x=bisect(lambda i:state(i)['balance'],low,high)
    r=state(x)
    assert abs(r.pop('balance'))<1e-7
    assert abs(v*(x+r['aux_A'])-p-r['total_loss_W'])<1e-7
    return r


def loaded():
    for v,path in [(24,'boost')]+[(v,p) for v in VIN for p in ('clean','worn')]:
        for n,b,p in product(NOM,(.8,1.),(P_RAIL,240,P_RAIL/.9)):
            # Extra voltage-dependence rows only for baseline or tuned trial.
            if v!=24 and (n not in (47,68) or b!=.8 or p!=240):
                continue
            l=n*b
            for relocated in ([False,True] if v==24 and p==240 and b==.8 else [False]):
                r=solve_goal(v,path,l,p,relocated)
                item = dict(input_V=v,feed=path,nom_uH=n,effective_uH=l,power_W=p,
                            losses_at='input' if relocated else 'HV')
                if r is None:
                    yield item|dict(result='no root in search')
                    continue
                i,pk,up = r['mean_A'],r['peak_A'],r['rise_A_us']
                # Residual long-ramp shunt error including both R571/R572 lead estimates.
                false_peak = (5/5-2.098*.1)*up
                fz = r['q_leg']**2*(48**2/p)/(2*math.pi*l*1e-6)
                yield item|dict(result='arithmetic',**r,U501_room_A=IPK-pk,
                     U501_room_5nH_A=IPK-pk-false_peak,command_room_A=COMMAND-i,
                     U8211_rise_wide_room_A=trip(up)[0]-pk,
                     U8211_32_wide_room_A=trip(32/l)[0]-pk,
                     U8211_32_tight_room_A=trip(32/l,True)[0]-pk,
                     command_A_at_88pct=p/(v*.88),RHPz_proxy_Hz=fz,
                     off_us=r['q_leg']*1e6/F,guard_fwd_A=i*r['q_leg'],
                     post_total_if_post_A=(i+r["aux_A"] if path!="boost" else ""))


def output(v,l,i):
    """Inverted ledger for given clean loaded posts and a known winding mean."""
    return 48*bisect(lambda j:physics(v,i,j,l)['balance'],0,i)


def intercept(v,l,tight):
    def limits(i):
        j = output(v,l,i)/48
        r = physics(v,i,j,l)
        return dict(U501=IPK-r['peak_A'], U8211=trip(32/l,tight)[0]-r['peak_A'],
                    R501=math.sqrt(.7/RSH)-r['rms_A'], winding=12-r['rms_A'],
                    command=COMMAND-i)
    i=bisect(lambda x:min(limits(x).values()),4.5,COMMAND)
    k=limits(i)
    return i,min(k,key=k.get),output(v,l,i)


def available():
    for v,n,tight in product(VIN,NOM,(False,True)):
        l=n*.8
        i,c,p=intercept(v,l,tight)
        yield dict(loaded_post_V=v,nom_uH=n,effective_uH=l,taps='tight' if tight else 'wide',
                  boost_A=i,post_A=i+source(v,i,'clean')[1],limiting=c,arithmetic_W=p)


def threshold():
    for path,p,relocate in product(('boost','clean','worn'),(P_RAIL,240,P_RAIL/.9),(False,True)):
        def solve(which):
            def gap(l):
                r=solve_goal(24,path,l,p,relocate)
                return r['peak_A']-which(l)
            if gap(1000)>0:
                return 'above search'
            if gap(15)<0:
                return 'below search'
            return bisect(gap,15,1000)
        yield dict(input_V=24,feed=path,power_W=p,losses_at='input' if relocate else 'HV',
                U501_min_uH=solve(lambda l:IPK),U501_aged_min_uH=solve(lambda l:IPK_AGED),
                U501_plus100mA_min_uH=solve(lambda l:IPK-.1),
                U8211_wide_min_uH=solve(lambda l:trip(32/l)[0]),
                U8211_tight_min_uH=solve(lambda l:trip(32/l,True)[0]))


def closure(l,t=2,c=557.6):
    return math.sqrt((50.5899908+27*t/c)**2+(l*27**2+32**2)/c)+.65


def arrest(l,case='wide',t=5,c=1):
    pickup = (20 if case=='20A' else trip(32/l,case=='tight',case=='aged')[1])
    return math.hypot(pickup+t*32/l,32*math.sqrt(c/l))


def fault():
    for n in NOM:
        a,b=.8*n,1.2*n
        early,late=trip(32/a)
        peak=arrest(a)
        rise=32/a
        yield dict(nom_uH=n,min_uH=a,max_uH=b,slope_A_us=rise,
            wide_early_A=early,wide_late_A=late,tight_early_A=trip(rise,True)[0],
            aged_late_A=trip(rise,aged=True)[1],residual_5nH_A=(1-.2098)*rise,
            hypothetical_250ns_add_A=.25*rise,
            crest_wide_A=peak,crest_aged_A=arrest(a,'aged'),crest_tight_A=arrest(a,'tight'),
            crest_20A_A=arrest(a,'20A'),crest_10uF_A=arrest(a,c=10),crest_470uF_A=arrest(a,c=470),
            Vdiff_mV=peak*5.065+5*rise,
            delay_to_27A_us=(math.sqrt(27**2-32**2/a)-late)/rise,
            E27_mJ=b*27**2/2000,freewheel_0p5V_ms=27*b/500,
            cutoff_2us_V=closure(b),cutoff_5us_V=closure(b,5),
            open_spur_no_delay_no_Cx_V=math.hypot(50.5899908,27*math.sqrt(b/13.21))+.65,
            reverse_guard_residual_LC_A=53*math.sqrt(.1/a))


def controller(l,f,stress):
    def gain(x):
        s = 2j*math.pi*x
        z = 1/(1/(536+1/(s*4.7e-6*(.5 if stress else 1))) + s*3.3e-9 + 1/5e6)
        h = (1+s*(0 if stress else 1e-9)/.005)/(1+s*(2.098+s*100e-9)*(120 if stress else 100)*1e-9)
        y = .001*50*.005*f*95.3e-6*(1.2 if stress else 1)
        pole = (1+1j*x/1e7)*(1+1j*x/4e6)*(1+1j*x/2e4 if stress else 1)
        td = 50e-9+(1 if stress else .5)/f
        return y*z*h*cmath.exp(-s*td)/((s*l*1e-6+(.015 if stress else .025))*pole)
    cross = bisect(lambda x:abs(gain(x))-1,1,f/2)
    pm = 180+math.degrees(cmath.phase(gain(cross)))
    if pm>180: pm-=360
    # Locate first negative-real crossing independently of the 0 dB solution.
    prev = 1
    for k in range(1,501):
        x = (f/2)**(k/500)
        if gain(prev).imag<0<=gain(x).imag and gain(x).real<0:
            pc=bisect(lambda w:gain(w).imag,prev,x)
            return cross,pm,-20*math.log10(abs(gain(pc)))
        prev=x
    return cross,pm,'no crossing'


def loops():
    for n,(kind,b,f,stress) in product(NOM,[('nominal',1,F,False),('hot',.8,F,True),
                         ('ticks_hi',.8,FFAST,True),('sensitivity',.8,110e3,True),
                         ('equal_ripple',.8,68*F/22,True)]):
        if kind=='equal_ripple':
            f=68*F/n
        l=n*b
        x,pm,gm=controller(l,f,stress)
        yield dict(nom_uH=n,probe=kind,effective_uH=l,kHz=f/1e3,
              f_unity_Hz=x,PM_deg=pm,GM_dB=gm,
              RHPz_ideal24_240_Hz=24**2/(2*math.pi*l*1e-6*240),
              RHPz_ideal12_240_Hz=12**2/(2*math.pi*l*1e-6*240))


def cap_current(i,q,pp,nh):
    # Independent AC model. Isolated local AC, constant export, no line contribution.
    # Fourier integral for a falling ramp over qT. Six equal ceramics in parallel.
    squares=[0.,0.,0.]
    for k in range(1,401):
        s=2j*math.pi*k
        start,end=i+pp/2,i-pp/2
        e=cmath.exp(-s*q)
        amp=(start-end*e)/s-pp*(1-e)/(q*s*s)
        adm=[1/(r+s*F*l*1e-9+1/(s*F*c*1e-6))
             for r,l,c in [(.018396,nh,656),(.003,1,4.7),(.020,2,.010)]]
        for j,y in enumerate(adm):
            squares[j]+=2*abs(amp*y/sum(adm))**2
    return [math.sqrt(z) for z in squares]


def capacitor():
    for v,n,nh in product((10,12,18,24,28,31.5,32),NOM,(20,40)):
        l=.8*n
        i=240/(.88*v)
        d=1-v/49.75
        q=1-d
        pp=v*d*1e6/(F*l)
        iac=pp/math.sqrt(12)
        iout=math.sqrt(d*q*i*i+q*iac**2)
        bulk,cer,c524=cap_current(i,q,pp,nh)
        yield dict(Vboost_V=v,nom_uH=n,effective_uH=l,polymer_path_nH=nh,
               mean_A=i,delta_A=pp,input_triangle_Arms=iac,input_only_2u2_Vpp=pp/(8*F*2.2e-6),
               input_only_470u_Vpp=pp/(8*F*470e-6),
               Q502_Arms=math.sqrt(d*(i*i+iac*iac)),off_path_Arms=math.sqrt(q*(i*i+iac*iac)),
               D503_Aavg=i*q,off_crest_A=i+pp/2,out_all_Arms=iout,
               Q_over_656u_Vpp=i*q*d/(F*656e-6),all_in_R580_W=.01*iout*iout,
               polymer_Arms=bulk,ceramic_each_Arms=cer/6,C524_Arms=c524,
               R580_split_W=.010*bulk**2,R580_beyond_125C_W=.010*bulk**2-.45)


def geometry(standalone):
    # Regenerate the specified centreline, replacing virtual vertices by tangent arcs.
    nodes=[(61.5,135.3,30.8,0)]
    for k in range(22):
        a,b,r,dz=(10.90,12.80,2.90,2.50) if k<11 else (12.40,14.30,4.40,-2.30)
        z = 30.8+k*dz if k<11 else 58.3+(k-11)*dz
        if k==11:
            nodes.extend([(45,135.3,z,8),(33,133.8,z,8)])
        for x,y,h,rad in [(-a,-b,0,r),(-a,b,0,r),(-5.6,b,0,7),
                          (5.6,b,dz,7),(a,b,dz,r),(a,-b,dz,r)]:
            nodes.append((39+x,148.1+y,z+h,rad))
    nodes.append((16.5,133.8,33,0))
    if not standalone:
        rows=read('manufacturing/custom-parts/Axis.csv')
        assert len(rows)==len(nodes)
        for row,p in zip(rows,nodes):
            assert math.dist(tuple(float(row[k]) for k in ('X','Y','Z','tangent_radius')),p)<1e-6
    directions=[]
    length=0
    for a,b in zip(nodes,nodes[1:]):
        seg=[y-x for x,y in zip(a[:3],b[:3])]
        size=math.hypot(*seg)
        length+=size
        directions.append([v/size for v in seg])
    for j,(u,v) in enumerate(zip(directions,directions[1:]),1):
        angle=math.acos(math.fsum(x*y for x,y in zip(u,v)))
        length+=nodes[j][3]*(angle-2*math.tan(angle/2))
    return length


def gap_al(gap,fringe,al0=6400):
    return 1/(1/al0+gap*1e-3/(fringe*MU0*354e-6)*1e-9)


def core(length):
    area = 2*1.2-(4-math.pi)*.15**2
    for gap,fringe,al0 in product((3.42,3.45,3.48),(1,1.08,1.1124283,1.25),(5120,6400,8320)):
        al=gap_al(gap,fringe,al0)
        l=al*22**2/1000
        dc=.01724*(length/1000)/area
        yield dict(g_total_mm=gap,f_fringe=fringe,AL0_nH=al0,AL_nH=al,L0_uH=l,
            conductor_mm=length,bare_mm2=area,wire_20_mohm=dc*1e3,wire_100_mohm=dc*1314.4,
            B27_constL_mT=l*27*1000/(22*351),within_5pct=64.6<=l<=71.4)


def application(cases):
    for n,taps,roster,eff in product(NOM,('wide','tight'),
                 ((24,24,24),(24,18,12),(12,18,24),(24,28,31.5), (31.5,28,24)),
                 (.80,.91)):
        rows = [next(r for r in cases if r['loaded_post_V']==v and r['nom_uH']==n
                     and r['taps']==taps) for v in roster]
        powers=[r['arithmetic_W'] for r in rows]
        flows=[sum(powers[k:])/48 for k in range(3)]
        harness=.0004*sum(i*i for i in [flows[0]]+flows)
        net=sum(powers)-harness
        base=450/eff+116.9115
        yield dict(nom_uH=n,taps=taps,roster_V=' '.join(map(str,roster)),inverter_eta=eff,
            boost_A=' '.join('%.4f'%r['boost_A'] for r in rows),
            allocations_W=' '.join('%.3f'%p for p in powers),
            tee_total_W=sum(powers),wire_W=harness,net_W=net,
            room_run_W=net-base,room_reserve_W=net-base/.9,
            loss_1_deficit_W=base-sum(powers[1:]),
            loss_2_deficit_W=base-powers[0]-powers[2],loss_3_deficit_W=base-sum(powers[:2]),
            loss_response='all stop',authorized_W=0)


def phases():
    # Examine the sum of D503 pulses ahead of each branch's reservoir.
    # Direct midpoint integration is independent of the cap spectrum calculation.
    ns=12000
    for roster,n,placement in product(((24,24,24),(24,18,12)),(47,68),('slots','aligned')):
        phases=(0,.333,.667) if placement=='slots' else (0,0,0)
        streams=[]
        for v,i,angle in zip(roster,(8,8,8),phases):
            q=v/49.75
            delta=v*(1-q)*1e6/(F*n*.8)
            streams.append([i+delta*(.5-u/q) if u<q else 0
                for u in (((k+.5)/ns-angle+q)%1 for k in range(ns))])
        def ac(xs):
            mean=math.fsum(xs)/len(xs)
            return math.sqrt(math.fsum((u-mean)**2 for u in xs)/len(xs))
        for missing in (0,1,2,3):
            total=[sum(x for k,x in enumerate(amps,1) if k!=missing) for amps in zip(*streams)]
            yield dict(Vboost_V=' '.join(map(str,roster)),nom_uH=n,phase=placement,
                  omitted=missing,individual_before_A=' '.join('%.4f'%ac(xs) for xs in streams),
                  sum_raw_ac_A=ac(total),sum_raw_peak_A=max(total),authorized_W=0)


def tests(length,tables):
    assert abs(length-2130.189771)<1e-6
    assert 11.665<COMMAND<11.666 and 12.6048<IPK<12.6049
    assert abs(24*(1-24/49.75)*10/68-1.8268)<.001
    assert abs(49.75e6/(4*90e3*54.4)-2.54)<.001
    assert abs(240/(24*.88)+.44*.56*52500/(2*54.4*100)-12.553)<.001
    assert abs(trip(32/54.4)[1]-18.11920756)<1e-7
    assert abs(arrest(54.4)-21.502635)<1e-6
    assert arrest(17.6)>27 and arrest(26.4)<27 and arrest(54.4,c=470)>90
    assert closure(81.6)<52.5<closure(98.4) and closure(81.6,5)>52.5
    assert 25.60<bisect(lambda l:arrest(l,'20A')-27,10,100)<25.61
    assert 89.82<bisect(lambda l:closure(l)-52.5,60,140)<89.83
    assert abs(ac_copper(.5,52.5e6/(4*F*54.4))-.174)<.001
    assert 82<controller(68,F,False)[1]<83 and controller(37.6,F,True)[1]<50
    assert abs(controller(54.4,110e3,True)[1]-56.25)<.02
    assert abs(gap_al(3.45,1)*.484-61.17536)<1e-5
    assert abs(gap_al(3.45,1.1124283)*.484-67.90244)<1e-5
    assert 99e3<FSLOW<F<FFAST<101e3
    # No unguarded interpolation across the two models.
    a=solve_goal(24,'boost',54.4,240)
    b=solve_goal(24,'clean',54.4,240)
    w=solve_goal(24,'worn',54.4,240)
    assert a['peak_A']<IPK<b['peak_A']<w['peak_A']
    assert solve_goal(24,'clean',54.4,240,True)['peak_A']<IPK
    assert b['q_leg']-b['q_export']>.02
    assert all(r['authorized_W']==0 for r in tables['Application'])
    assert any(r['mode']=='DCM' for r in tables['Mode'])
    assert any(r['result']=='no root in search' for r in tables['Loaded'])
    # Coherent slots cancel part of the sum, never the local triangle.
    a,b=[r for r in tables['Phases'] if r['Vboost_V']=='24 24 24' and
         r['nom_uH']==68 and not r['omitted']]
    assert a['sum_raw_ac_A']<b['sum_raw_ac_A'] and a['individual_before_A']==b['individual_before_A']
    # Midpoint integration of triangular current and discharge pulse versus closed forms.
    for d in (.2,.5,.79):
        n=20000
        y=[]
        for k in range(n):
            t=(k+.5)/n
            x=8+3*((t/d if t<d else (1-t)/(1-d))-.5)
            y.append((x,0 if t<d else x))
        assert abs(math.fsum(x*x for x,_ in y)/n-64.75)<1e-6
        assert abs(math.fsum((z-(1-d)*8)**2 for _,z in y)/n-(1-d)*(64*d+.75))<1e-6


def render(rows):
    f=io.StringIO(newline='')
    columns=list(dict.fromkeys(k for row in rows for k in row))+['release']
    w=csv.DictWriter(f,fieldnames=columns,lineterminator='\n')
    w.writeheader()
    for row in rows:
        w.writerow({k:round(x,7) if isinstance(x,float) else x for k,x in row.items()}|{'release':'HOLD'})
    return f.getvalue()


def main():
    if not __debug__:
        raise RuntimeError('Run without -O to preserve checks')
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true',help='compare committed tables without writing')
    parser.add_argument('--standalone',action='store_true',help='skip external source checks only')
    args=parser.parse_args()
    if not args.standalone:
        check_sources()
    length=geometry(args.standalone)
    tables=dict(Scenario=list(scenario()),Bounds=list(bounds()),Clock=list(clock()),
                Mode=list(mode()),Loaded=list(loaded()),Threshold=list(threshold()),
                Intercept=list(available()),Fault=list(fault()),Loop=list(loops()),
                Capacitor=list(capacitor()),Core=list(core(length)),Phases=list(phases()))
    tables['Application']=list(application(tables['Intercept']))
    tests(length,tables)
    for name,rows in tables.items():
        path=DIR/(name+'.csv')
        content=render(rows)
        if args.check:
            assert path.read_text()==content, path
        else:
            path.write_text(content)
    print('PASS',len(tables),'tables',sum(map(len,tables.values())),
          'rows;', 'standalone' if args.standalone else 'including R1 and C01 source checks',
          'HOLD, no power or release')


if __name__=='__main__':
    main()
