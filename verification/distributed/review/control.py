"""Independent checks on the simplified station, downstream of the native C2/C3 checks.

No hardware I/O. Measurement intervals are illustrative. Reject ambiguous pickup.
The retired OR packing experiment remains at 78e63e4.
"""
from math import exp, log, isclose, isfinite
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
    # Local TPS7A25. Verify the two native pin tables and the actual stuffing.
    assert {"U8200","L91701"}.isdisjoint(power)
    assert {"V10_AUX","ISO5","BG_IN"}.isdisjoint(pins.values())
    assert power["U8201"]["Value"].startswith("TPS7A2501")
    for ref,nets in {
        "U8201":"V10_AUX BG_FB BIAS_OK GATE_EN PGND BG_IN PGND",
        "D8201":"BG_IN V12_LOCAL","J570":"BIAS_OK",
        "R91701":"MR_OK GATE_EN","R91702":"GATE_EN PGND",
        "R91705":"V10_AUX BG_FB","R91706":"BG_FB PGND",
        "R8206":"V3V3 BIAS_OK","C91706":"BG_IN PGND","C91710":"V10_AUX PGND",
    }.items():
        assert power[ref]["Pin_nets"].split()==[f"{i}={net}" for i,net in enumerate(nets.split(),1)],ref
        assert power[ref]["Population"]==("DNP" if ref=="R91701" else "LAND" if ref=="J570" else "FIT"),ref
    assert "19=V10_AUX" in power["U501"]["Pin_nets"].split()
    assert b["R8207"]["Value"]=="47K 1%" and pins["R8207.2"]=="PGND"
    # TI SBVS372C §6.5. Reference, ratio, 10 nA FB trial, line and load.
    top,bot=map(value,("R91705","R91706"))
    target=1.24*(1+top/bot)
    vmin=(1.228*(1+top*.999/(bot*1.001))-10e-9*top*1.001)*.999*.995
    vmax=(1.252*(1+top*1.001/(bot*.999))+10e-9*top*1.001)*1.001*1.005
    assert 9 < vmin < target < vmax < 12 and abs(target-10)<.01
    # Load and wiring sensitivities. Full regulation at the low input is unproven.
    print(f"DC trial {vmin:.3f} to {vmax:.3f} V. At 10.84 V allow {10.84-target-.5:.3f} V for D8201 and wiring at TI test conditions.")
    assert .84*target < 9 < .965*target
    # U736 sees the incoming supply upstream of D8201, not actual VCC.
    # TI SBVS187G §6.5, ±25 nA input sensitivity and 0.1% resistor arms.
    assert b["U736"]["Value"].startswith("TPS3700")
    for net,pads in {"V12_LOCAL":"R810.1", "V12_UV":"R810.2 R811.1 U736.3",
                     "PGND":"R811.2", "RAILS_OK":"U736.1 U736.6"}.items():
        assert all(pins[pad]==net for pad in pads.split())
    assert [b[q]["Value"] for q in ("R810","R811")]==["261K 0.1%","10K 0.1%"]
    uv_min=.387*(1+261e3*.999/(10e3*1.001))-25e-9*261e3*.999
    uv_max=.400*(1+261e3*1.001/(10e3*.999))+25e-9*261e3*1.001
    assert 9 < uv_min < uv_max
    print(f"U736 falling {uv_min:.3f}–{uv_max:.3f} V at Control. Slow common sag allows {uv_min-9:.3f} V total drop to 9 V before delays.")
    # PG sink and illustrative input leakage. Valid local supplies and no pulls.
    up,down=value("R8206"),47000
    sink=3.6/(up*.99)+11e-6
    high=(3.0-11.3e-6*up*1.01)*down*.99/(down*.99+up*1.01)
    broken=11e-6*down*1.01
    assert sink<500e-6 and high>2.0 and max(broken,.4)<.85
    # Old pull-up overloads PG. Old pull-down fails high with new pull-up.
    assert (3.6-.4)/2200>500e-6 and 3*10000/(10000+up)<2
    assert 309e-6*down>2
    print(f"J670 trial PG sink {sink*1e6:.1f} uA, high {high:.3f} V, open {broken:.3f} V. Active pull-up defeats open default.")
    caps={r["Net"]:float(r["Combined_uF"]) for r in read(c+"DirectCaps.csv")}
    assert isclose(caps["V10_AUX"],7.1)
    print(f"Direct bias charge {caps['V10_AUX']*target:.1f} uC, excluding switched loads.")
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
