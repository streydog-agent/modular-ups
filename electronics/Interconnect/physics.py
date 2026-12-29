"""Unenergized RC and fault comparisons for the relay architecture.

These are analytical sensitivities. Matching an ideal RC curve cannot prove that
an actual contact can make or break, or that the pack accepts the charge.
"""
from math import exp, log
from itertools import product
from harness import FIT, read

HOLD="HOLD"


def fmt(v):
    return f"{v:.7g}"


def simulate(step, resistance, cap, sink, elapsed):
    """Stiff source across R to C with constant downstream sink (SI units)."""
    assert resistance > 0 and cap > 0 and elapsed >= 0
    floor = resistance * sink
    k = step - floor
    tau = resistance * cap
    a = exp(-elapsed/tau)
    residual = floor + k*a
    dissipated = (floor**2*elapsed + 2*floor*k*tau*(1-a)
                  + k*k*tau*(1-a*a)/2)/resistance
    return residual, dissipated


def evaluate(out, power):
    def value(ref):
        return power.find(f"components/comp[@ref='{ref}']/value").text
    def uf(ref):
        part = value(ref).split()[0]
        for unit,scale in (("u",1.),("n",.001)):
            if unit in part:
                return float(part.replace(unit,"."))*scale
        raise ValueError((ref,part))
    def resistance(ref):
        return float(value(ref).split("R")[0])
    local = sum(uf(f"C{ref}") for ref in (551,552,553))*1e-6
    high = sum(uf(f"C{ref}") for ref in (502,524,554,555))*1e-6
    # MLCC names use the 2u2 convention.
    assert all(value(f"C{ref}").startswith("2u2") for ref in [551,*range(504,510)])
    high += sum(uf(f"C{ref}") for ref in range(504,510))*1e-6
    pre = resistance("R414")
    join = resistance("R503")+resistance("R504")
    assert (pre,join) == (22,164)
    assert abs(high-945.21e-6)<1e-12 and abs(local-114.2e-6)<1e-12
    # 3.3 V ADC span, 12-bit. Near 48 V each 316k/10k divider can err
    # in the opposite direction. This excludes op-amp, sampling and temperature.
    ratios=[1+31.6*(1+d)/(1-d) for d in (-.001,.001)]
    spread=48*32.6*(1/ratios[0]-1/ratios[1])
    step_lsb=3.3*32.6/4096
    shunt_lsb=3.3/.1/4096
    rows=[]
    def case(kind,name,val,units,premise):
        rows.append([kind,name,fmt(val),units,premise,"HOLD"])
    case("ADC","One voltage count",step_lsb*1000,"mV","3.3 V / 4096 times 32.6")
    case("ADC","One current count",shunt_lsb*1000,"mA","3.3 V / 4096 divided by 100 mV/A")
    case("ADC","Opposing divider errors",spread*1000,"mV","48 V true match, 0.1 percent resistors at opposite extremes")
    case("ADC","False match impulse",(spread+step_lsb)/.020,"A","20 milliohm sensitivity only, no contact motion or ADC error")
    case("battery","Low-side short",26/10,"A/us","26 V and one 10 uH leg before saturation")
    case("capacitors","Local absorption",high*(54**2-48**2)/2,"J","48 to 54 V sensitivity only")
    case("capacitors","Time at 180 W",high*(54**2-48**2)/2/180*1000,"ms","Ideal effective storage only, no direct battery fault coverage")
    case("join","Initial current",24/join,"A","24 to 48 V local bank, negative export")
    case("join","Ideal resistor energy",.5*high*24**2,"J","No load, only C1 HV")
    case("join","Time constant",high*join*1000,"ms","No external capacitance")
    case("join","Failed-on switch",48**2/join,"W","Both series arms intact, bus high and persistent short on local side")
    case("join","Failed-on plus one short",48**2/(join/2),"W","Single remaining arm, sustained 48 V, no clearing credit")
    case("precharge","Stalled pilot",26.8**2/pre,"W","Full battery voltage maintained across R414 until cutoff")
    case("OR","Battery diode short",.25,"A","Counterexample, current limited by an external source to 250 mA, below both trial fuse ratings")
    case("OR","Charge in one hour",.25*1,"Ah","Same fault, no assumed BMS or auxiliary load")
    case("OR","Input capacitor energy",.5*(uf("C9652")+uf("C9653"))*1e-6*48**2,"J","Cold connection to 48 V even with remote off")
    assert spread>.15 and shunt_lsb>0.008
    out("Screens","Group Check Value Unit Conditions State",rows)
    trials=[]
    for mode,extra,ma,t in product(("pilot","local","join"),(0,1,10,20,40,80),(0,.15,1,5,25,100),(.25,1,2,5)):
        if mode!="pilot" and extra: continue
        if mode=="join" and ma>5: continue
        r=join if mode=="join" else pre
        capacitance=high if mode=="join" else high+local+extra*.001
        dv=24 if mode=="join" else 26.8
        err,j=simulate(dv,r,capacitance,ma*.001,t)
        trials.append([mode,extra,ma,t,*map(fmt,(dv,r,capacitance*1e6,r*capacitance*1000,dv/r,err*1000,
            err/r*1000,j,r*ma)), "HOLD"])
    out("Charge","Mode Assumed_inverter_mF Sink_mA Time_s Initial_gap_V R_ohm Total_uF Tau_ms Initial_A Gap_mV End_mA Resistor_J Final_floor_mV State",trials)
    e,j=simulate(24,join,high,0,2)
    assert e<.001 and abs(j-0.5*high*24**2)<1e-9
    assert simulate(24,join,high,.001,5)[0]>.163
    assert simulate(26.8,pre,high+local+.080,.100,5)[0]>2.2
    assert simulate(24,join,high,0,0)==(24.0,0.0)
    # Opposite direction to a follower join. Here an already charged pilot
    # supplies empty P1 through R503/504 with K402 held. With K402 open
    # the two banks instead share a finite charge. Never assume a stiff source.
    target=.25  # sensitivity only, not an authorization threshold
    v=26.8
    forward=[]
    for mf,ma in product((1,10,20,40,80),(0,1,1.5,2,5,200)):
        far=mf*.001
        floor=ma*.001*join
        if floor < target:
            t=join*far*log((v-floor)/(target-floor))
            dv,j=simulate(v,join,far,ma*.001,t)
            assert abs(dv-target)<1e-10
            result=[fmt(t),fmt(j)]
        else:
            result=["no crossing","-"]
        forward.append([fmt(v),mf,ma,fmt(join),fmt(target),fmt(v/join),fmt(join*far),fmt(floor),
                        *result,fmt(v*high/(high+far)),HOLD])
    assert abs(float(forward[12][8])-15.33)<.02 and forward[15][8]=="no crossing"
    out("EmptyBus","Source_V Bus_mF Assumed_mA Series_ohm Example_gap_V Initial_A Tau_s Floor_V Crossing_s Resistor_J Isolated_charge_share_V State",forward)
    clearing(out)


def clearing(out):
    data=[]
    def add(name,volts,ohm,melt,duration,where):
        amps=volts/ohm
        data.append([name,*map(fmt,(volts,ohm*1000,amps,melt,1000*melt/amps**2,duration,amps**2*duration)),where,HOLD])
    for r in (.035,.080,.200):
        add("post to R9670",26.8,r,631,.020,"F101 jaw, constant-current illustration only")
    for r in (.005,.020,.080,.110,.300,1.):
        add("backfeed OUT_F",48,r,206,.005,"F1101 plus F501 if path includes both")
    add("input precharge short",26.8,22,631,1,"F101 does not enforce a timer")
    add("join stuck on",48,164,206,1,"Both fuses see far below their rating")
    out("Clearing","Fault V Loop_mohm Prospective_A Nominal_melt_A2s Constant_ratio_ms Time_s Applied_A2s Barrier State",data)
    rows=[]
    for n in read(FIT/"Paths.csv"):
        if n["route"] not in ("pitch x3 load","export","approach"):
            continue
        rows.append([n["case"],n["route"],n["rms_A"],n["total_mohm"],n["air_nH"],n["heat_W"],n["room_mohm"],HOLD])
    for name,mm,area,i in [("jaw pair",1300,5.26,17.5),("boot and land pair",300,5.26,17.5),
                          ("branch wire",560,2.08,5.837033),("clock foreign return",120,.205,17.511)]:
        r=.017241*(1+.00393*65)*mm/1000/area
        rows.append(["85C copper only",name,fmt(i),fmt(1000*r),"-",fmt(i*i*r),"-",HOLD])
    out("Copper","Case Path RMS_A R_mohm Air_nH W Room_mohm State",rows)


def reference(docs,out):
    """Key at S03, C4 opened between S01 and S02, all other leads intact.

    The remaining two stations on the source side retain their input dividers.
    The load side has one pair of dividers and the inverter resistor. Assume
    ideal switch, negligible input current, no traffic and nominal 5 V.
    """
    def resistance(board,ref):
        word=docs[board].findtext(f"components/comp[@ref='{ref}']/value").split()[0].upper()
        return float(word.replace("K","."))*1e3 if "K" in word else float(word.rstrip("R"))
    src,a,b,c,d=(resistance("Control",f"R{i}") for i in (1813,1824,1825,1826,1827))
    end=resistance("Inverter","R2207")
    assert (src,end)==(330,330)
    lo,hi=(.4*(a+b)/b,.4*(c+d)/d)
    assert abs(lo-2.1)<1e-6 and abs(hi-2.9)<1e-6
    input_g=1/(a+b)+1/(c+d)
    load=1/(1/end+input_g)
    rows=[]
    for name,path,expect in (("All returns intact",0,True),
                             ("Open C4",float("inf"),False),
                             ("Open C4 with two accidental P2 bonds",.120,True),
                             ("Open trunk P2 with two C4 bonds",0,True),
                             ("Open local P2 tap with two C4 bonds",0,True)):
        source_v=5/(1+src*(2*input_g+1/(load+path)))
        far_v=source_v*load/(load+path)
        inside=lo<source_v<hi and lo<far_v<hi
        assert inside==expect,name
        rows.append([name,"open" if path==float("inf") else path,fmt(lo),fmt(hi),
                     fmt(source_v),fmt(far_v),fmt(far_v/load*1e3),
                     "inside" if inside else "outside",HOLD])
    out("Reference","Case Clock_return_ohm UV_V OV_V S03_C1_to_C4_V S01_C1_to_C4_V Return_mA Nominal_windows State",rows)
