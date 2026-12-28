"""One-way startup bounds and power flow. SI units except where named in column headings."""
import csv
from itertools import product
from math import exp, log, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
B = HERE.parent
ROOT = B.parents[1]


def table(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


# Every bound below is a comparison input, never a setting for hardware.
GROUND_R = .002   # loop per segment
PRE_R = 2*3.9
C_FRONT = (2*87.36 + 2.2*1.38)*1e-6
C_HV = (1131.6 + 174.72 + 13.21*1.38)*1e-6
C_DARK = .00020   # pre-eFuse and all other P1 capacitance allowance outside cans
C_NOM = 6*.0068
CAPS = [C_NOM*i for i in (.64, .8, 1., 1.2, 1.44)]
APPLIANCE = .010  # unknown NTS input, adverse case in Dock
DARK_I = .025 + .005
GAIN_LO = .93962
GAIN_HI = 31.88/31.25*20.3/20/.9725
I_PER_TICK = 25/1600
EPOCH = .0015
SETPOINT = 47.6
HOLD = "HOLD"
SENSE_EX = .0002*1.035
LINK = 2*.00355
I_LIMIT = 20*.75*.90
AC_FUSE = 4/6**2
AC_R = AC_FUSE + 4*.100 + 2*.0018 + .030
AC_SHUNT = .100  # upper burden allowance, including all active pressure tests
VPIN = 45


def thresholds(top, low=1.176, high=1.224):
    return [v*(1+top*r/(10000*(2-r))) + sign*150e-9*top*r
            for v, r, sign in ((low, .999, -1), (high, 1.001, 1))]


UV_MIN, UV_MAX = thresholds(261000)
UVF_MIN, UVF_MAX = thresholds(261000, 1.090, 1.150)
OV_MIN, OV_MAX = thresholds(453000)
PG_MIN, PG_MAX = thresholds(232000)
SLEW_LO = 1.775e-6*23.5/110e-9
SLEW_HI = 2.225e-6*26/90e-9
C_AUX = .0005  # two 180 uF +20%, plus 68 uF for the input filter and stray
# High 12 V trial, tolerance at 20/23 C. Motor surge never overlaps relay pickup.
G9 = 12.51**2/(120*.90)
G9EN = 12.51**2/(28.8*.90)
SF = 12.51**2/(400*.90)
ISO = 12.51*.030 + 5.29*(.04858+.0734+.010)/.70
BANK_DRAIN = 48**2*6/(22000*.99)
CABLES = (.020, .033, .060)


def supply(stage):
    """Power downstream of R2101 excluding bank, appliance, and its DC path."""
    names = ("meter", "spin", "ready", "poles", "feed", "pre", "overlap",
             "main", "invert", "ac", "stall")
    n = names.index(stage)
    logic, analog, field = 1.35, 1.00, (1.50 if n>=2 else 0)
    fan = 2.76*(3 if n in (1,10) else int(n>=2))
    # P and N, PRE independently, MAIN kept during PRE release and thereafter.
    carry = 2*(n>=3) + (n in (5,6)) + (n>=6)
    coils = carry*G9 + (n>=4)*G9EN + 2*SF*((n>=8)+(n>=9))
    guards = .45 + .48*(n>=4)
    brick = (logic+analog+field)/.80 + ISO + fan + coils + guards
    # TPS26630 and dividers, upstream copper, fuse, eFuse, B-FET, AUX shunt.
    aux_i = brick/.80/UV_MIN
    parasitic = .005*55 + .20*aux_i**2
    total = brick/.80+parasitic
    assert brick < 50 and brick/11.49 < 4.17 and aux_i < 1.84
    return (stage, logic, analog, field, ISO, fan, coils, guards, brick,
            brick*.25, aux_i, parasitic, total, total-22, HOLD)


def watts(stage):
    return supply(stage)[-3]


def supplies():
    for s in ("meter","spin","ready","poles","feed","pre","overlap","main","invert","ac","stall"):
        yield supply(s)


def station(trial):
    data = [row for row in table(B/"protection/Trials.csv") if row["profile"]=="high"
            and int(row["ticks"])==trial]
    assert [d["role"] for d in data]==["leader","follower"]
    branch = float(data[0]["branch_RMS_hi_A"])
    output = sum(float(d["output_min_W"])*q for d,q in zip(data,(1,2)))
    trunk = (1+4+9)*GROUND_R*branch**2 + .0004*(3*branch)**2
    assert abs(trunk + 1.5*.020*(450/.85/VPIN)**2 - float(data[0]["wire_plus_trunk_W"])) < 1e-5
    return output, branch*3, trunk


def launch():
    # Worst DC source bounds with no credit for diode drop for peak or residual.
    for stage, cap, r, load, t in (
        ("local B2", .001271292, 22*1.01, 0., .240),
        ("local late", C_FRONT+C_HV, 22*1.01+.25, .001, .205),
        ("local high leakage", C_FRONT+C_HV, 22*1.01+.25, .010, .205),
        ("bad joined bank", C_FRONT+C_HV+CAPS[-1], 22*1.01, 0., .240),
        ("K502 six late", CAPS[-1]+C_DARK, PRE_R*1.05+.30, DARK_I, 3.6),
        ("K502 six new", CAPS[3]+C_DARK, PRE_R*1.05+.30, DARK_I, 3.6),
        ("K502 leakage", CAPS[-1]+C_DARK, PRE_R*1.05+.30, .050, 3.6),
        ("K502 NC drains", CAPS[3]+C_DARK, PRE_R*1.05+.30, .250, 3.6),
    ):
        front = stage.startswith(("local","bad"))
        for v in (25.6,26.8):
            r_low = 22*.99 if front else PRE_R*.95
            u = v - r*load
            f = exp(-t/(r*cap))
            rise = u*(1-f)
            gap = v-rise
            # Integral of r*(u/r * exp(-t/tau) + load)^2. Includes wire.
            heat = .5*cap*u*u*(1-f*f) + 2*load*r*cap*rise + r*load*load*t
            drawn = v*(cap*rise+load*t)
            parasitic = load*u*(t-r*cap*(1-f))
            store = cap*rise*rise/2
            assert abs(drawn-heat-parasitic-store) < 1e-9
            passing = gap <= (.175 if front else .280)
            assert passing == (stage in ("local B2","local late","K502 six late","K502 six new"))
            yield (stage, cap*1e6, v, load*1000, r, v/r_low, v*v/r_low, t*1000, gap,
                   drawn, store, heat, parasitic, "screen" if passing else "block", HOLD)


def currents():
    for stage, r, v, time, count in (
        ("K401 front", 22*.99, 26.8, .285, 1),
        ("K502 bank", PRE_R*.95, 26.8, .120, 2),
        ("K502 no slope veto", PRE_R*.95, 26.8, 4.5, 2),
        ("K502 one R short", PRE_R*.95/2, 26.8, .120, 1),
        ("K502 illegal high", PRE_R*.95, 52.5, .120, 2),
        ("K502 illegal high one R", PRE_R*.95/2, 52.5, .120, 1),
        ("K502 failed D504 reverse", PRE_R*.95, -52.5, .120, 2),
        ("K501 bypass", .050, .320, .010, 1),
        ("K501 too little R", .020, .320, .010, 1),
        ("K501 welded", .050, 26.8, .000012, 1),
        ("K2402 shorted input", 38., 52.5, .12, 2),
        ("K2402 one R short", 19., 52.5, .12, 1),
        ("K2403 bypass", .010, .120, .010, 1),
        ("K2403 low R", .004, .120, .010, 1),
        ("K2403 welded", .033, 48., .000020, 1),
    ):
        i = v/r
        yield (stage, r, v, i, time*1e3, i*i*time, v*i/count, v*i*time/count, HOLD)


def dock():
    # Two ±10 mV channels against indicated 110 mV over known precharge polarity.
    for vc, capacitance, leak in product((48.,52.5),(.005,.010,.015),(.0015,.0025,.012)):
        r = 42
        peak = vc/38
        final = leak*r
        t = r*capacitance*log((vc-final)/(.100-final)) if final<.100 else None
        # Allocations for contact make, continuous dwell and verified handover.
        full = t+.040+.100+.040+.040 if t is not None else None
        valid = full is not None and full<3.8
        if capacitance==.010 and leak==.0015:
            assert valid
        yield (vc, capacitance*1000, leak*1000, peak, final, .5*capacitance*vc**2,
               t if t is not None else "", full if full is not None else "",
               "screen" if valid else "block", HOLD)


def outlet():
    # Psource fixed at 450 W. Separate solve for exactly 450 W downstream.
    for label,r,b in (("OEM direct",0.,0.), ("breaker only",AC_FUSE,0.),
                      ("one complete cut",AC_R-.2,AC_SHUNT),
                      ("two cuts only",.4,0.), ("guard low contact",AC_R-.36,AC_SHUNT),
                      ("guard catalog",AC_R,AC_SHUNT), ("guard double contact",AC_R+.4,AC_SHUNT)):
        for v in (116.4,120.,123.6):
            i = (450-b)/v
            useful = (v-r*i)*i
            # Positive lower-current root, no low-voltage unstable solution.
            need_i = 900/(v + sqrt(v*v-4*r*450))
            assert abs(need_i*(v-need_i*r)-450) < 1e-8
            yield (label,v,r,b,i,r*i*i,v-i*r,useful,need_i,need_i*v+b,
                   450/(v*.8),450/.8,HOLD)


def delivery():
    available, max_rms, trunk = station(600)
    # B3 sensitivities, no simultaneous operation with the independent overcurrent trip assumed.
    for efficiency, factor, r in product((.8,.85,.91),(0.,.75,1.),CABLES):
        pin_load = 450/efficiency
        current = pin_load/VPIN
        apex = current*(1+factor)
        rms = current*sqrt(1+factor**2/2)
        cable = rms*rms*r
        sum_path = (LINK+SENSE_EX+.002)*max_rms**2
        bank = 1.35 + 2.0
        required = pin_load + cable + watts("ac") + sum_path + bank + trunk
        dc = available-trunk-sum_path-bank-watts("ac")
        k = r*(1+factor**2/2)/VPIN**2
        oem = efficiency*2*dc/(1+sqrt(1+4*k*dc))
        useful = min(oem,450)-AC_SHUNT
        useful -= AC_R*(useful/116.4)**2
        yield (efficiency,factor,r,apex,rms,I_LIMIT-rms,VPIN+apex*r,
               rms**2*LINK, rms**2*SENSE_EX,max_rms,max_rms**2*LINK,max_rms**2*SENSE_EX,
               available,trunk,sum_path,bank,watts("ac"),cable,required,available-required,oem,useful,HOLD)


def alternatives():
    """Compare a single 450 W outlet on exactly three stations. No SKU change."""
    available, rms_hi, trunk = station(600)
    common = trunk+(LINK+SENSE_EX+.002)*rms_hi**2+3.35+watts("ac")
    output = next(row[9] for row in outlet() if row[:2]==("guard catalog",116.4))
    for model, rated, floor, typ, box in (
        ("NTS-450-148GFCI",450,45.,.91,(210,130,55)),
        ("TS-700-148F",700,46.8,.89,(295,184,70))
    ):
        for eff, factor, r in product((.85,typ),(.75,1.),(.033,.060)):
            pin = output/eff
            avg = pin/floor
            rms = avg*sqrt(1+factor*factor/2)
            cable = r*rms*rms
            vmin = floor+r*avg*(1+factor)
            yield (model,box[0]*box[1]*box[2]/1e6,output,rated-output,eff,factor,r,
                   pin,pin-output,common,cable,rms,I_LIMIT-rms,vmin,SETPOINT-vmin,
                   available-common-pin-cable,HOLD)


def burden():
    """Hard VA screen from a weighted sum of independently measured RMS values."""
    a = 120/222*10/24.4
    b = 3.75*.1*14.4/24.4
    threshold = 2.5*10/(47.5+.412+10)
    for gain,offset in ((0.,0.),(.015,.004),(.03,.010)):
        early = (threshold-offset)/(1+gain)
        late = (threshold+offset)/(1-gain)
        max_va = 450*late*late/(4*a*b)+AC_SHUNT
        assert (max_va<=450)==(gain<=.015)
        for v in (116.4,120.,123.6):
            i = 3.75*(early-a*v/120)/b
            assert 0<i<6 and i*v+AC_SHUNT<=max_va
            yield (gain,offset,threshold,v,i,AC_R*i*i,(v-AC_R*i)*i,
                   max_va,450-max_va,HOLD)


def cuts():
    # Existence tests after a trip demand, not a bound on extinction time.
    # Both contacts in each named stage remain closed on its weld fault.
    for n in range(3):
        for reason,first,second,energized,foreign in (
            ("ordinary trip",False,False,False,False),
            ("open RC and stored charge",False,False,True,False),
            ("first cut stuck",True,False,True,False),
            ("second cut stuck",False,True,True,False),
            ("both welded",True,True,True,False),
            ("foreign load backfeed",False,False,False,True)):
            live = energized and (n<1 or first) and (n<2 or second) or foreign
            if n<2 and first:
                assert live
            if n==2 and first!=second:
                assert not live
            yield (n,reason,int(energized),int(foreign),int(live),"locked",HOLD)


def residual():
    # No inferred NTS HV discharge. Evaluate aggregate B5 delay against the B2
    # uniform bank proxy including endurance and single-open challenges.
    r = next(t for t in table(B/"network/Loss.csv")
             if int(t["n"])==3 and int(t["counts"])==600 and float(t["start_V"])==48)
    watts_hi,tail,proxy = (float(r[k]) for k in ("lossless_W","tail_J","OVPA_proxy_V"))
    for cap,v,t in product((CAPS[1],CAPS[0],CAPS[0]*5/6),(47.6,48.,50.),(tail,.25083054656)):
        delay = 2998+284.906
        energy = watts_hi*delay*1e-6+t
        ceiling = .5*cap*((proxy-1.55)**2-v*v)
        high = sqrt(v*v+2*energy/cap)+1.55
        yield (cap*1000,v,watts_hi,t,delay,energy,high,proxy,
               (ceiling-energy)/watts_hi*1e6,HOLD)


def ride():
    """eFuse first-charge challenge. Linear power ramp is not a SOA rating."""
    for v,slew in product((UV_MAX,48.,52.5),(SLEW_LO,SLEW_HI)):
        current = C_AUX*slew
        heat = .5*C_AUX*v*v
        assert current+.010<1.84
        yield (v,slew,current,v*current,heat,v/slew*1000,PG_MAX/slew*1000,HOLD)


def temperature():
    for t in (-25,23,45,85):
        factor = 1+.00393*(t-23)
        front = 12.51**2/(275*.9*factor)
        k = G9/factor
        draw = 3*front+2*k
        yield (t,front,k,draw,4.8-draw,4*front+2*k,HOLD)


def selector():
    # A2 detachable supply, B2 draw at the isolated raw guard. Include a
    # one-arm failure, then contrast nominal and early leakage and sag.
    cmin,cmax = .0054*.8*.75,.0054*1.2
    rlow,rhigh = 136*.95,136*1.05
    for post,drain in product((11.,25.6,26.8,29.2),(.00189,.020)):
        charge = (post-1-drain*rhigh)*(1-exp(-4.5/(cmax*rhigh)))
        guard = .062
        hold = max(0,charge-1-10.1*guard-5.5)*cmin/(guard+drain)
        if post in (25.6,26.8):
            assert hold>.08
        yield(post,drain*1e3,post/rlow,2*post/rlow,cmax*post**2/2,charge,hold*1000,
              (hold-.08)*1000,28-post,HOLD)


def discharges():
    for cap,r,replenish in product((.005,.010,.015),(960.,1920.),(.0002,.0004)):
        start = 52.5
        final = r*replenish
        after = final+(start-final)*exp(-60/(r*cap))
        yield(cap*1e3,r,replenish*1e3,.5*cap*start**2,
              .5*cap*(start**2-39**2)*1e3/450,after,HOLD)


def codes():
    # A3 1 mA ±3%, 0..20 ohm wiring and 1% codes. Active return is the
    # original code paralleled by a resistor and the optotransistor.
    for line,off,shunt,cold,active in (
        ("S7",2200.,330.,(2.,2.40),(.225,.750)),
        ("S9",3320.,0.,(3.05,3.60),None)):
        for armed in ((False,True) if active else (False,)):
            cases=[]
            lo,hi=active if armed else cold
            for scale,series,tol,parallel,drop in product((.97,1.03),(0.,20.),(.99,1.01),(.99,1.01),(0.,.4)):
                full = off*tol
                branch = shunt*parallel
                current = scale*.001
                v = (current+drop/branch)/(1/full+1/branch) if armed else current*full
                if armed:
                    assert 0<(v-drop)/branch<.001
                cases.append(v+current*series)
            assert min(cases)>lo and max(cases)<hi
            yield(line,int(armed),off,shunt,min(cases),max(cases),lo,hi,
                  min(min(cases)-lo,hi-max(cases)),HOLD)


def storage():
    """Cross-check the actual B3 consumer boundary, not its internal solver."""
    available, bound, trunk = station(600)
    thermal = LINK+SENSE_EX+.002
    compared=0
    for record in table(B/"storage/Pending.csv"):
        if record["ticks"]!="600" or record["case"] not in ("B2","plus MID","endurance","one open"):
            continue
        matches=[r for r in residual() if abs(r[0]*1000-float(record["bank_uF"]))<.01
                 and r[1]==float(record["start_V"]) and abs(r[3]-float(record["tail_J"]))<1e-6]
        assert len(matches)==1
        row=matches[0]
        assert abs(row[6]-float(record["local_old_drop_V"]))<2e-6
        assert abs(row[8]-float(record["old_OV_room_us"]))<.002
        compared+=1
    assert compared==12
    for record in table(B/"storage/Bank.csv"):
        values={k:float(v) for k,v in record.items() if k not in ("case","clearance")}
        eta=values["eta"]
        cold=values["load_W"]
        load=values["F2401_rms_A"]
        total=values["F2101_rms_A"]
        demand=(cold/eta+load**2*values["ohm"]+total**2*thermal+watts("ac")
                +values["bank_total_W"]+trunk)
        err=available-demand-values["net_DC_W"]
        assert abs(err)<.00001
        if record["case"] in ("endurance","one open"):
            yield (record["case"],cold,eta,values["mod"],values["ohm"],load,
                   I_LIMIT-load,total,I_LIMIT-total,bound,available-demand,
                   values["pin_low"]-VPIN,err*1e6,HOLD)
