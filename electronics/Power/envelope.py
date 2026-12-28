"""Installed signal and power challenges for C1. All limits are conditional.
Inputs come from the exported BOM and native net names. See Limits.md for source
conditions, historical boundaries and omissions. Nothing here grants operation.
"""
from itertools import product
from math import exp, isclose, log
import re


def magnitude(text):
    raw = text.split()[0]
    a, mark, b = re.fullmatch(r"([0-9]+)([pnuRkM])([0-9]*)", raw).groups()
    return float(a + "." + b)*dict(p=1e-12, n=1e-9, u=1e-6, R=1., k=1e3, M=1e6)[mark]


def residual(bom):
    """Input-refer thresholds by inverting both near-make transfers."""
    def r(n):
        rec = bom["R"+str(n)]
        if 5901 <= n <= 5931:
            assert ("0.02%" if 5921<=n<=5925 else "0.05%") in rec["Value"], rec
            assert rec["MPN"].startswith("TNPU0603") and rec["MPN"].endswith("EA00")
        else:
            assert "0.1%" in rec["Value"], (n, rec)
        return magnitude(rec["Value"])

    assert bom["U5902"]["MPN"] == "OPA4192IPWR"
    assert bom["U5905"]["MPN"] == "TLV1824PWR"
    assert bom["U5924"]["MPN"] == "OPA192IDBVR"
    assert bom["U5923"]["MPN"] == "OPA388IDBVR"
    assert r(9638) + r(9640) == 72000 and r(9639) + r(9642) == 71000
    assert r(9641) == r(9643) == 10000
    assert r(5924) == 49900 and r(5925) == 10000
    assert r(5921) + r(5922) == 4*r(5923) == 40000
    assert r(5930) == r(5928) == 30000 and r(5931) == r(5929) == 10000
    g_b = 1 + r(5924)/r(5925)
    att = r(5923)/(r(5923)+r(5921)+r(5922))
    assert isclose(att*g_b,1.198)
    load = 1e6/(1e6+magnitude(bom["R5926"]["Value"]))
    for diff in (-.28,0,.28):
        v = att*(2.5+g_b*diff)
        assert .15 < v*load < 3.3-.15
        yield f"PC0 delta {diff:+.3f} V", v*load, v, "V", "1 Mohm Control to unloaded, linear neighbourhood only"
    yield "PC0 one percent 1 nF", -100*1e-9*log(.01)*1e6, -100*1e-9*log(.01)*1e6, "us", "RC alone. Excludes amplifier settling, cable and ADC."
    yield "PC0 overdrive",0.,13.2*.201,"V","Illustrative output rails 0 to 13.2 V into attenuator only. Any overload invalid."
    yield "PC0 unpowered injection",0.,13.2/39960*1e3,"mA","Forced 13.2 V, 39.96k, pessimistic all through U5923. No rail-off claim."

    def ratio(top, bottom, tol):
        return tuple(bottom*(1+s*tol)/(bottom*(1+s*tol)+top*(1-s*tol)) for s in (-1,1))

    def gain(top, bottom, tol):
        return tuple(1+top*(1+s*tol)/(bottom*(1-s*tol)) for s in (-1,1))

    def bank_a(t, ref, offset, side):
        n = 5914 if side>0 else 5916
        return [((tgt-mid)*5*(1+v)+e*offset)/g
                for tgt,mid,v,e,g in product(ratio(r(n),r(n+1),t),ratio(r(5901),r(5902),t),
                                               (-ref,ref),(-1,1),gain(r(5928),r(5929),t))]

    def bank_b(t, ref, offset, side, remote=None):
        # Remote divider endpoints are an independent C2 contract, checked by Control.
        top,bottom = (10200,5110) if side>0 else (16200,1150)
        t2,r2=(t,ref) if remote is None else remote
        return [((2.5*(1+v)*tgt+e*offset)/(k*load)-2.5*(1+w))/g
                for v,w,tgt,e,g,k in product((-r2,r2),(-ref,ref),ratio(top,bottom,t2),(-1,1),
                                              gain(r(5924),r(5925),t),ratio(r(5921)+r(5922),r(5923),t))]

    local = [(r(n+1)/(r(n)+r(n+1))-.5)*5/4 for n in (5912,5910)]
    yield "K402 A nominal", local[0]*1e3,local[1]*1e3,"mV","Through U5903, U5902B and U5905A/B"
    a = [bank_a(0,0,0,s)[0] for s in (-1,1)]
    b = [bank_b(0,0,0,s)[0] for s in (-1,1)]
    assert all(.279 < abs(v) < .280 for v in a+b)
    for path, pair in zip("AB",(a,b)):
        yield f"K501 {path} nominal",pair[0]*1e3,pair[1]*1e3,"mV","Inverted transfer at contact"
    # Initial and thermal offsets plus stress extrapolations from the split supply table.
    def ina(temp):
        return .0011+15e-6*temp + (26.8+18)*10**(-90/20) + .28*(.0002+10e-6*temp) + .0002

    discarded = ina(100) + .0055 + .005
    assert discarded>.010
    yield "Rejected unity A", discarded*1e3,discarded*1e3,"mV","TLV1704, 2 x 2.5 mV divider, 100 K and split-supply transfer assumptions"
    for label,temp,t_a,t_b,ref in [("new",50,.00075,.00045,.0005),("new",100,.001,.0007,.0005),
                                  ("installed",100,.001,.001,.0005),("aged",100,.0015,.0012,.001),
                                  ("former grades",100,.0035,.0035,.001)]:
        common = ina(temp)
        for path,pair,tol in zip("AB",(a,b),(t_a,t_b)):
            if path=="A":
                # Reference buffer and G4 amplifier offsets, plus 1.2 nA comparator bias.
                extra = 75e-6/4+75e-6+1.2e-9*7500/4
                errors = [abs(ideal-y) for ideal,s in zip(pair,(-1,1))
                          for y in bank_a(tol,ref,.004,s)]
            else:
                # C2 comparator stress includes an additional millivolt for supply/common mode.
                extra = 75e-6+(7.5e-6+800e-12*8000)/1.198
                errors = [abs(ideal-y) for ideal,s in zip(pair,(-1,1))
                          for y in bank_b(tol,ref,.003,s)]
            budget = common + extra + max(errors)
            yield f"K501 {path} {label} {temp} K, {tol*100:.3f}% arms", -budget*1e3,budget*1e3,"mV",(
                f"Ref ±{100*ref:.2f}%. Before pickup imbalance, settling, slew, CM transients and ADC.")
            if tol == .0035:
                assert budget > .010
    # Independent inversion with the same C2 receiver corners as Control/Pickup.csv.
    extra = 75e-6+(7.5e-6+800e-12*8000)/1.198
    for ideal,s in zip(b,(-1,1)):
        edge = "low" if s<0 else "high"
        nominal = (.500+1.198*ideal)*load
        for cmrr in (None,60,50):
            error = 0 if cmrr is None else .002+nominal*10**(-cmrr/20)+1.71*10**(-75/20)
            peer = (0,0) if cmrr is None else (.0004,.0005)
            values=bank_b(.0007,.0005,error,s,peer)
            span=ina(100)+extra+max(abs(ideal-y) for y in values)
            if cmrr==50 and s>0:
                assert span>.010
            case="C1 only" if cmrr is None else f"C1+C2 {cmrr} dB"
            yield f"PC0 {edge} {case}",-span*1e3,span*1e3,"mV","100 K, loaded PC0, no additional wire or settling error"
    # B8 load includes all current already. Incremental cases assume pickups omitted.
    v = 26.8
    p1 = v/(r(321)+r(322)+r(323))
    flow = v/(r(8170)+r(8171)+r(8172))
    one = 2*v/400e3
    extra = 3*p1+one
    yield "Extra P1 load",extra*1e3,(3*(p1+one+flow))*1e3,"mA","Three bus dividers and one pair of OUT_F pickups through all three synchronized stations, sensitivity only"
    limit = min(a[1],b[1],-a[0],-b[0])
    for label,t,draw,error in [("B6 earlier",5.4,.030,.040),("B8 inclusive",5.75,.030,.010),
                              ("Uncounted pickups",5.75,.030+extra,.010),
                              ("Uncounted all",5.75,.030+3*(p1+one+flow),.010),
                              ("Higher standby",5.75,.033,.010)]:
        rc = 8.49*.0866
        f = exp(-t/rc)
        gap = 8.49*draw*(1-f)+v*f
        margin = limit-gap-error
        if label=="B8 inclusive":
            assert abs(gap-.265354)<1e-6 and margin>0
        if label in {"B6 earlier","Uncounted all","Higher standby"}:
            assert margin<0
        yield label+" gap",gap*1000,gap*1000,"mV",f"{t:.2f} s conducting, {draw*1e3:.3f} mA"
        yield label+" guard",margin*1e3,margin*1e3,"mV",f"Smaller nominal absolute window less gap and {error*1000:.0f} mV error"
    for t in [5.40,5.55,5.75]:
        f = exp(-t/(8.49*.0866))
        total = (limit-.010-26.8*f)/(8.49*(1-f))
        yield f"All non-station loads, {t:.2f} s",total*1e3-1.2, total*1e3-1.2,"mA",(
            "After 1.20 mA station reserve, true ceiling before other uncertainty.")
    yield "B8 non-station budget",28.8,28.8,"mA","30 mA less 1.2 mA for three stations. See #114."
    yield "Make loop current",.290/.080,.290/.020,"A","290 mV true differential at 80 and 20 milliohm, omits bounce and L"
    timeout = 2**21*3*.97*.99*.989/1000
    spare = timeout-5750-100-94*1.03*1.01*1.011
    assert spare>0
    yield "Latest timed handover",spare,spare,"ms","DIV7 minimum less 5.75 s, 100 ms and pessimistic 94 ms x 1.052 first make"



def power(bom, nets):
    """Count actual direct bypass. Illustrative concurrent loads, not peak guarantees."""
    def at(name, rail):
        return [r for r,pins in nets.items() if r in bom and
                rail in pins.values() and bom[r]["MPN"].startswith(name)]

    def chips(name, rail, count, stimulus):
        landed = at(name, rail)
        assert len(landed) == count, (name,rail,landed)
        return stimulus*count

    def par(rail, volts, gnd="PGND"):
        bypass = [r for r,pins in nets.items() if r in bom and r.startswith("C")
                  and set(pins.values())=={rail,gnd}]
        uf = sum(magnitude(bom[r]["Value"]) for r in bypass)*1e6
        yield rail+" direct capacitors",uf,uf,"uF","Nameplate only. Excludes boot, switched nodes and remote loads"
        yield rail+" direct charge",uf*volts/10,uf*volts,"mA","Linear ramp in 10 ms vs 1 ms, excludes DC"
    for rail,volts in [("SYS5",5.),("V3V3",3.3),("V10_AUX",10.62),("V12_LOCAL",12.),("COIL12",12.),("COM_CLAMP",35.1),("BREF",5.)]:
        yield from par(rail,volts,"PORT_N" if rail=="BREF" else "PGND")

    # Accounting in mA with kOhms. Low/high describes the named experiment,
    # not min/max supply current across switch states.
    sys = (chips("INA241","SYS5",2,3.2)+chips("TLV9024","SYS5",2,.14)+chips("TLV9022","SYS5",1,.070)
           +chips("REF50","SYS5",1,1.2)+chips("ISO6742","SYS5",1,6.3)+.05
           +5.25*(1+1/3.3+1/11+1/.470)+2.5*(1/12.05+1/22.7+1/37.4+1/402+1/58.7))
    yield "J7801 SYS5 tally",sys,sys,"mA","High pull loads, 10 comparator channels, 2 legs, references, ISO, 50 uA logic and shorted equaliser LED"
    v3 = (chips("TLV9061","V3V3",6,.80)+chips("OPA388","V3V3",1,2.6)+chips("ISO1540","V3V3",1,6.7)
          +chips("LTC6993","V3V3",4,.20)+chips("SN74LVC","V3V3",23,.04)
          +3.381*(8/2.2+2/4.4+1/10+1/20+6/3.3+2/3.9+1/4.12+4/1000+9/10))
    on = v3+chips("TPSI3052","V3V3",2,26.)
    yield "J7809 V3V3 tally",v3,on,"mA","Omit both drivers vs 2 x 26 mA example. Not a startup or guaranteed max"
    yield "J570 V10_AUX stimulus",99,99,"mA","Retain A2 gate-bias stimulus incl bleeds. Gate charge and peak demand need test"
    aux = (chips("INA149","V12_LOCAL",6,1.10)+chips("REF50","V12_LOCAL",2,1.20)
           +chips("OPA4192","V12_LOCAL",1,6.)+chips("OPA192","V12_LOCAL",1,1.50)
           +chips("TLV1824","V12_LOCAL",3,.04)+5*(2/16+1/20.7+1/20+2/18.48+2/36.9)+.50)
    yield "V12_LOCAL added analog",aux,aux,"mA","Residual references, amplifiers, dividers and 0.5 mA output-load trial"
    assert len(at("G2R","COIL12"))==4 and len(at("G9EJH","COIL12"))==2
    for temp in [23,-25,85]:
        copper=1+.00393*(temp-23)
        p=12.51**2/(275*.90*copper)
        k=12.51**2/(120*.90*copper)
        normal=3*p+2*k
        yield f"COIL12 {temp} C",normal,normal+p,"W","Three small plus two G9EJH at transfer, then force K401 overlap"
        yield f"C1 direct 12V {temp} C",normal+aux*.01251,normal+p+aux*.01251,"W","Before TPL, external loads, fans and any Control draw"
    assert magnitude(bom["R97200"]["Value"]) == 220
    assert all(magnitude(bom["R"+str(i)]["Value"]) == 3300 for i in range(97201,97206))
    yield "Three healthy cam closures",4.65/(3.3*1.01+3*.22*1.01),5/(3.3+3*.22),"mA",(
        "Per contact with common 220 ohm feed. Compare 1 mA at 5 V Omron reference.")
    yield "Cam short",5.25**2/.2222,5.25**2/.2178,"mW","Common 1206 feed at 5.25 V and +/-1 percent"
    # Separate isolated BREF. Deliberately stack pullups even when mutually exclusive.
    raw = (chips("INA241","BREF",1,3.2)+chips("TLV9024","BREF",1,.14)+chips("TLV9022","BREF",3,.070)
           +chips("ISO6742","BREF",1,6.3)+chips("ISO1540","BREF",1,7.2)+chips("LTC6993","BREF",3,.2)
           +chips("ADS1015","BREF",1,.3)+chips("SN74HC","BREF",15,.04)+.15
           +5.25*(1/47+8/10+1/4.7+1/3.3+2/3.9+1/59.9+.005+1/(.22+3.3/4)+2/10)
           +3*(2/2.022+1/10.59+1/31.5+1/12+1/19.53))
    release = [raw+24*(coil+24/297)/5/.70 for coil in [2.5,5.0]]
    yield "U9672 subtotal",raw,raw,"mA","Stacked raw loads before boost, including four simultaneous cam contacts"
    yield "U9672 with release", *release,"mA","X3120 2.5 mA and 5 mA stresses, 24 V, 70% assumed boost, before inrush"
    assert release[1] > 62
    for v in [26.8,29.2]:
        heat = [(v-5)*i/1000 for i in release]
        yield f"U9672 at {v} V",*heat,"W","Ignore feed drops. No thermal credit for diode or chassis"
        yield f"U9672 Tj at {v} V", *(45+44.5*x for x in heat),"C","45 C ambient and 44.5 K/W data-sheet DRB board only"
    for post,drain in product([11.,25.6],[.00189,.020]):
        charge=(post-1-drain*142.8)*(1-exp(-4.5/(.00648*142.8)))
        hold=[max(0,charge-1-10.1*i*.001-5.5)*3.24/(i*.001+drain) for i in release]
        yield f"FIRE {post} V {drain*1000:.2f} mA",min(hold),max(hold),"ms","B4 charge, 3240 uF available. No PG delay, charging losses or transients deducted"
    yield "Q booster initial energy", .5*2.2*24**2,.5*2.2*24**2/.70,"uJ","C9661 nominal output, then 70% input. Add real release and ramp loads"
