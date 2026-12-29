"""Independent checks on the simplified station, downstream of the native C2/C3 checks.

No hardware I/O. Measurement intervals are illustrative. Reject ambiguous pickup.
The retired OR packing experiment remains at 78e63e4.
"""
from math import exp, log, isclose, isfinite
from itertools import product
from power import read
from characterization import Window, resistance


def pickup(while_closing, bypass_ohms, gap_error, current_error, direction):
    """Test if current is inconsistent with only the parallel resistor conducting.

    Model: bypass and one relay only, known direction, stable measured dwell.
    No actuator command or operating threshold follows from this necessary test.
    """
    if not while_closing or direction not in (-1, 1):
        return False
    if not all(isfinite(x) and x > 0 for x in (bypass_ohms, gap_error, current_error)):
        return False
    for gap, amps in while_closing:
        if not (isfinite(gap) and isfinite(amps)):
            return False
        if direction * amps - current_error <= (abs(gap) + gap_error) / bypass_ohms:
            return False
    return True


def check():
    if not __debug__:
        raise SystemExit("Enable assertions")
    c="electronics/Control/"
    w="electronics/Interconnect/"
    b={r["Ref"]:r for r in read(c+"Netlist.csv")}
    pins={f"{r['Ref']}.{r['Pin']}":r['Net'] for r in read(c+"Pinout.csv")}
    kit={r["Reference"]:r for r in read(w+"BOM.csv") if r["Scope"]=="Station"}
    power={r["Ref"]:r for r in read("electronics/Power/Netlist.csv") if r["Population"]!="REMOVED"}
    def value(ref):
        token=power[ref]["Value"].split()[0]
        for u,scale in (("R",1),("K",1000),("M",1000000)):
            if u in token:
                return float(token.replace(u,"."))*scale
        raise ValueError(token)
    assert len(b)==len(read(c+"Netlist.csv"))
    assert {k for k,v in b.items() if v['Population']=='FIT'}=={r['Ref'] for r in read(c+"BOM.csv")}
    assert {k for k,v in b.items() if v['Population']=='DNP'}=={
        'R91501','R91601','R535','R546','R31319','R8619','JP602'}
    assert {k for k in kit if k.startswith("TS")}=={
        "TS414","TS415","TS503","TS504","TS9410","TS9411","TS9413","TS9414","TS9415"}
    assert {"B1401","RT101","RT102","RT1401"}<=kit.keys()
    assert not {"B1402","D9401","R9401"}&kit.keys()
    assert all(x not in pins.values() for x in
               ("FAN_ALIVE","FAN_TACH","FLOW_OK","BR_REF","P_WINDOW","PROBE_CAN","PROBE_CLOCK","RET_OK"))
    for net,pads in {
        "FAN12":"F1401.2 J1401.1", "FAULT_N":"J7601.1 U1802.42",
        "CLIP_OK":"R31319.2 U1802.18 R31320.1", "STOP_N":"U1855.7 U1856.7 U1880.6 U1802.15",
        "LIVE":"U1802.47 U1850.1 R8201.1", "MR_OK":"U1850.4 J683.1",
        "BIAS_OK":"J670.1 R8207.1 U1802.36", "PRE_REQ":"U711.18 J7632.1",
        "MAIN_REQ":"U711.16 J7633.1", "K_OUT_REQ":"U711.12 J7634.1",
        "JOIN_REQ":"U711.14 J7612.1", "TEST_REQ":"R1962.2 U1802.88 J7636.1",
        "OUTPUT_DISABLE":"U711.1 U711.19 U1880.8 U1802.10", "LOAD_RAW":"U711.5 R8619.1", "LOAD_DRIVE":"R8619.2 Q2601.1",
        "CLK_RX":"U1801.2 U1802.7", "SYNCIN":"R1801.2 J675.1",
        "END_ADC":"R90101.2 U701.11", "INTERLOCK_OK":"U701.37 R90104.1 U1802.12",
        "STATUS_P":"U1802.99 U701.20", "ADC_PROGRESS":"U701.30 U1802.38",
        "RECOVERED":"U701.33 U1802.35"
    }.items():
        for pad in pads.split():
            assert pins[pad]==net,(pad,pins[pad],net)
    assert len({k for k in b if k.startswith("K")})==4
    # Power monitors bias locally. Control receives a logic indication only.
    assert "V10_AUX" not in pins.values() and "ISO5" not in pins.values()
    for ref,terms in {"U8201":["3=NC","11=V10_AUX","12=V10_AUX"],"U8200":["1=BIAS_OK","6=BIAS_OK"],
                      "J570":["1=BIAS_OK"], "R91701":["1=MR_OK","2=GATE_EN"]}.items():
        assert set(terms).issubset(power[ref]["Pin_nets"].split())
    assert power["R91701"]["Population"]=="DNP"
    top,mid,bot=map(value,("R8203","R8204","R8205"))
    target=1.2*(1+value("R91705")/value("R91706"))
    lo=.4*(top+mid+bot)/(mid+bot)
    hi=.4*(top+mid+bot)/bot
    # TI TPS3700 positive and negative thresholds, TPS552892 VREF.
    # Printed resistor tolerances only, unrelated worst-case corners.
    def limits(middle, bottom):
        def span(pick):
            return min(pick), max(pick)
        def trip(refs, upper):
            v=[]
            for a,b,c,ref in product((.999,1.001),(.999,1.001),(.999,1.001),refs):
                t,m,l=top*a,middle*b,bottom*c
                v.append(ref*(t+m+l)/(l if upper else m+l))
            return span(v)
        return [trip(edge, upper) for edge in ((.396,.404),(.387,.400)) for upper in (False,True)]
    vmin,vmax=[v*(1+value("R91705")*a/value("R91706")/b)
               for v,a,b in ((1.188,.999,1.001),(1.212,1.001,.999))]
    former=limits(33.2,619)
    assert former[3][0]<vmax and former[1][0]-vmax<.020
    uv_on,ov_trip,uv_trip,ov_on=limits(mid,bot)
    assert 9<uv_trip[0] and uv_on[1]<vmin<target<vmax<ov_on[0] and ov_trip[1]<12
    print(f"DC low/high margins {1000*(vmin-uv_on[1]):.1f}, {1000*(ov_on[0]-vmax):.1f} mV")
    print(f"Regulated {vmin:.4f} to {vmax:.4f} V, extreme UV/OV trips {uv_trip[0]:.4f}/{ov_trip[1]:.4f} V")
    print(f"R7806 stress at upper trip {ov_trip[1]**2/(2.2*.99):.2f} mW before hot derating")
    caps={r["Net"]:float(r["Combined_uF"]) for r in read(c+"DirectCaps.csv")}
    cap=caps["V10_AUX"]*1e-6
    pull=1/(1/value("R8202")+1/(top+mid+bot)+1/(value("R91705")+value("R91706")))
    # No assumed active discharge. A disabled regulator can leave stored bias.
    tail=cap*pull*log(target/lo)
    assert tail>0 and isclose(cap,93e-6)
    print(f"Gate {target:.3f} V, sense {lo:.3f} to {hi:.3f} V, {tail*1000:.2f} ms passive decay to UV (ideal).")
    # C1 power-on stress: 88.2 uF at 12 V alone requires ~1.06 A for a 1 ms ramp.
    assert 1 < caps["BUCK_12"]*.012 < 2
    # Pilot example from the C3 table. The stopped case may start already equal.
    row,=[r for r in read(w+"Charge.csv") if r["Mode"]=="pilot" and
          float(r["Time_s"])==1 and float(r["Sink_mA"])==0 and float(r["Assumed_inverter_mF"])==20]
    tau=float(row["Total_uF"])*1e-6*float(row["R_ohm"])
    start=float(row["Initial_gap_V"])
    assert isclose(start*exp(-1/tau),float(row['Gap_mV'])/1000,rel_tol=1e-5)
    t=tau*log(start/.25)
    assert 2.16<t<2.17
    # Conservative illustration with an error bound on each signed observation.
    for sign,ohms in ((1,22),(-1,164)):
        def made(samples):
            return pickup(samples,.95*ohms,.186,.01,sign)
        good=(.15,.3*sign)
        bypass=(.15,.15*sign/ohms)
        assert made([good]*4)
        assert not any(made(x) for x in ([],[(0,0)],[bypass]*4,
                        [good,bypass,good],[good,(.15,-.3*sign)],[(0,float('nan'))]))
    assert not pickup([(.15,.3)],22,0,.01,1)
    base=Window(24, .12, .02, .01)
    load=Window(23.8,4.37,.02,.01)
    assert resistance(base,load,base)
    assert not resistance(base,load,load)
    print(f"Pilot example {t:.3f} s. Equal voltage, bounce, wrong sign, invalid samples and stuck load rejected.")
    print("Direct stops, command links, 9 body switches, 2 jaw sensors and fan feed checked. HOLD.")


if __name__=="__main__":
    check()
