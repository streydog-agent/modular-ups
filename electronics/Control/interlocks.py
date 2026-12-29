"""External stage gates and clocks. NO implied pin joins or programmable veto logic here."""
from circuit import *


def logic(n, model, pins, groups, assignments):
    """One package per call. A tuple gives inputs then output for each physical gate."""
    wires, ins, outs, left = {7:G,14:V}, [], [], []
    assert 0 < len(assignments) <= len(groups)
    for i,group in enumerate(groups):
        entry = assignments[i] if i<len(assignments) else [G]*(len(group)-1)+[X]
        assert len(entry) == len(group), (n,entry)
        wires.update(zip(group,entry))
        ins.extend(group[:-1])
        outs.append(group[-1])
    # On a package with three three-input gates, put supplies on the output side.
    chip(n,model,PW,pins,[wires[k] for k in range(1,15)],
         inputs=ins,out=outs,supplies=(7,14),left=ins)


def triples(n,*terms):
    logic(n,"SN74HCS11PWR","1A 1B 2A 2B 2C 2Y GND 3Y 3A 3B 3C 1Y 1C VCC",
          [(1,2,13,12),(3,4,5,6),(9,10,11,8)],terms)


def two(n,*terms,op="08"):
    logic(n,f"SN74LVC{op}APWR","1A 1B 1Y 2A 2B 2Y GND 3Y 3A 3B 4Y 4A 4B VCC",
          [(1,2,3),(4,5,6),(9,10,8),(12,13,11)],terms)


def invert(n,*terms):
    logic(n,"SN74LVC14APWR","1A 1Y 2A 2Y 3A 3Y GND 4Y 4A 5Y 5A 6Y 6A VCC",
          [(1,2),(3,4),(5,6),(9,8),(11,10),(13,12)],terms)


def dual(n,a,b):
    # Order per section is clear low / data / rising clock / Q / complementary Q.
    def seq(clr,d,clk,q,qn):
        return [clr,d,clk,V,q,qn]
    chip(n,"SN74LVC74APWR",PW,"1CLR_N 1D 1CLK 1PRE_N 1Q 1Q_N GND 2Q_N 2Q 2PRE_N 2CLK 2D 2CLR_N VCC",
         seq(*a)+[G]+seq(*b)[::-1]+[V],inputs=(1,2,3,4,10,11,12,13),
         out=(5,6,8,9),supplies=(7,14),left=(1,2,3,4,13,12,11,10))


def veto(n,inputs,output):
    x=inputs.split()
    assert len(x)==8
    order=(1,2,3,4,5,6,11,12)
    chip(n,"SN74HCS30PWR",PW,"A B C D E F GND Y NC NC G H NC VCC",
         x[:6]+[G,output,X,X]+x[6:]+[X,V],inputs=order,out=(8,),supplies=(7,14),left=order)


def witnesses():
    sheet("Contacts","C3 hardware evidence and service lock",
          "Dry contact pairs belong to C3    •    Request lines cannot serve as feedback    •    A missing channel is an inhibit")
    block("01    Local positive proofs","The thermal chain shares the manual stop.",
          "Check each opening through the latch.", "V3V3 returns must remain local to Control.")
    for n,sig,target,duty in [
            (7601,"FAULT_N","Local.Healthy","Local E-stop and thermal chain healthy"),
            (7602,"PORT_LOCKED","Local.Lock","Key, cover and seam mechanically retained"),
            (7613,"EXT_OK","Local.External","Independent external safety interlock"),
            (7617,"BR_CLEAR","Local.Reset","New manual cold reset only")]:
        external(n,sig,target,"in",duty)
        res({7613:769}.get(n,n),"10K",sig,G)
    external(7616,"INPUT_LOSS","Local.Loss","in","Independent normally grounded loss contact","high trips")
    res(7616,"10K",V,"INPUT_LOSS")
    external(7618,G,"Local.Return","return","Local panel only","open inhibits")
    tp(1205,"BR_CLEAR")
    tp(1311,"INPUT_LOSS")
    block("02    Panel and appointment", "S9685 selects member or pilot.",
          "The start switch at C1 gives no permission.", "The MCU must sustain AUX_HOLD after boot.")
    external(7642,"WITNESS_V","Local.Wet","out","Limited wetting for positive contacts")
    # A single 1 k common source would collapse into several 10 k returns.
    res(7642,"120R",V,"WITNESS_V",size="1206")
    external(7650,"PILOT_OK","Local.Pilot","in","Pilot pole, other pole is MEMBER_OK")
    res(7650,"10K","PILOT_OK",G)
    tp(7651,"PILOT_OK")
    tp(7643,S)
    block("03    Progress independent of the FPGA clock", "U1859 requires new rising edges.",
          "Each edge needs a fresh CPU heartbeat.", "A stalled clock or DC level must time out.")
    res(1850,"4K7","FPGA_SAFE_KICK",G)
    timer(1859,"FPGA_SAFE_KICK","PROGRESS_OK",2,"200K")
    tp(1888,"PROGRESS_OK")
    tp(1889,"FPGA_SAFE_KICK")


def acquisition():
    sheet("Cold","Hard stop and a single arm latch",
          "U1802 owns startup history    •    Any missing prerequisite clears U1852 without a clock    •    Check PB8 option bytes before use")
    block("01    Stop chain","The two NANDs require every input.",
          "No fan or airflow vote. Clip and body heat", "contacts can independently clear the latch.")
    veto(1880,"CLK_RST_N NRST CK_PROGRAM_N CK_DONE CK_INIT_N STOP_N PROGRESS_OK SEQUENCE_OK","CONFIG_N")
    veto(1881,"RAILS_OK PORT_LOCKED CLIP_OK CHECK_SEAT FAULT_N EXT_OK AUX_HOLD LEG_VALID","SUPPLY_N")
    invert(1882,("CONFIG_N","CONFIG_OK"),("SUPPLY_N","SUPPLY_OK"),("PRE_CMD","NO_PRE"),
           ("JOIN_CMD","NO_JOIN"),("TEST_MODE","NORMAL"),("PWM_GATE","NO_GATE"))
    res(701,"10K","COMP_OK",G,role="PB8 fail low. No external boot drive")
    tp(1883,"SUPPLY_OK")
    block("02    Cold latch and gate supply","A clean MCU arm edge samples BR_CLEAR.",
          "The other flip-flop spends one test attempt.", "Loss of LIVE removes the Power supervisor.")
    triples(1883,("CONFIG_OK","SUPPLY_OK","COMP_OK","CLR_OK"),
            ("ARMED","CLR_OK","AUX_ARM","LIVE"),("LIVE","ENROLLED","LINK_OK","CHAIN_HW"))
    dual(1852,("CLR_OK","BR_CLEAR","AUX_ARM","ARMED",X),
         ("CLK_RST_N","TEST_MODE","TEST_FIRE","FIRED",X))
    chip(1850,"SN74AHCT1G125DBVR",DBV,"OE_N A GND Y VCC",
         [G,"LIVE",G,"MR_OK",S],inputs=(1,2),out=(4,),supplies=(3,5),supply=S)
    power(683)
    tp(1854,"CLR_OK")
    tp(1855,"ARMED")
    tp(1891,"LIVE")
    block("03    Keyed reference then phase lock","Only the keyed station drives the clock.",
          "UVLO precedes return pulses. A healthy", "return and live grant are needed for transfer.")
    triples(1886,("LIVE","LEADER_CMD","PROGRESS_OK","SOURCE_OK"),
            ("CHAIN_HW","BIAS_OK","UVLO_CMD","UVLO_D"),
            ("UVLO_D","CK_WD_OK","DRIVE_OK","TIMING_OK"))
    triples(1890,("LIVE","TIMING_OK","CMD_OK","PERMIT"),
            ("FIRST_OK","KEY_HW","INTERLOCK_OK","LOAD_SAFE"),
            ("LOAD_SAFE","PERMIT","LOAD_REQUEST","LOAD_DRIVE"))
    res(1935,"4K7","UVLO_CMD",G)
    res(1936,"4K7","CLK_TX_S",G)
    tp(1911,"CHAIN_HW")
    tp(1912,"TIMING_OK")
    tp(1913,"SOURCE_OK")


def actuator():
    sheet("Sequence","Input precharge, output join and relay drives",
          "U1802 owns order    •    R414 charges local storage    •    Followers equalize output through R503 and R504    •    No PWM during either pulse")
    block("01    Resistor path exclusion","PRE and JOIN must be mutually exclusive.",
          "D0 permits PRE with K501 held at the pilot.", "Remove both resistor paths before testing.")
    power(7612,7632,7633,7634)
    for j,sig in enumerate(("PRE_CMD","MAIN_CMD","K_OUT_CMD","JOIN_CMD"),1920):
        res(j,"4K7",sig,G)
    triples(1921,("NO_GATE","PERMIT","ZERO_COMMAND","RAMP_OK"),
            ("RAMP_OK","NO_JOIN","PRE_CMD","PRE_REQ"),("RAMP_OK","NO_PRE","NORMAL","JOIN_OK"))
    block("02    Requests with independent veto","Keep the MCU match input asserted.",
          "Pickup requires an actual response.", "Equal static readings do not prove closure.")
    for n,sig in enumerate(("LV_MATCH","OUT_MATCH","MAIN_VERIFIED","OUT_VERIFIED"),1926):
        res(n,"10K",sig,G)
    triples(1922,("MAIN_CMD","LV_MATCH","PERMIT","MAIN_REQ"),
            ("MAIN_REQ","MAIN_VERIFIED","PERMIT","MAIN_READY"),
            ("MAIN_READY","MEMBER_OK","JOIN_OK","JOIN_ARM"))
    triples(1923,("JOIN_ARM","JOIN_CMD","NORMAL","JOIN_REQ"),
            ("K_OUT_CMD","OUT_MATCH","PERMIT","K_OUT_REQ"),
            ("K_OUT_REQ","OUT_VERIFIED","MAIN_READY","BOTH_READY"))
    tp(1933,"MAIN_VERIFIED")
    tp(1934,"OUT_VERIFIED")
    block("03    No run or load before pickup","R8619 is omitted. No physical authorization.",
          "The separate EN_PWM lock is on Drive.", "Power has its own omitted links.")
    triples(1924,("NO_PRE","NO_JOIN","BOTH_READY","NO_RAMP"),
            ("NO_RAMP","NORMAL","WINDOW_N","RUN_RAW"),
            ("PA8_LOW","EN_LOW","WINDOW_N","IDLE_LOW"))
    res(8619,"0R","RUN_RAW","FIRST_OK",omit=True,role="No gate or load permission")
    res(8620,"10K","FIRST_OK",G)
    for n,sig in enumerate(("PERMIT","PRE_REQ","MAIN_REQ","JOIN_REQ","K_OUT_REQ","FIRST_OK"),1952):
        tp(n,sig)


def enrollment():
    sheet("Pulse","Battery characterization with one independent timer",
          "D0 prepare    •    D1 fire once    •    D2 requires measured recovery    •    Testing keeps the pilot relay up and followers isolated")
    block("01    One hardware attempt per power cycle","U1852B on Cold consumes the first fire.",
          "Check resistor pulse energy, lead faults", "and the independent TS415 thermal switch.")
    for i,sig in enumerate(("TEST_MODE","TEST_FIRE")):
        res(1960+i,"4K7",sig,G)
    timer(1961,"FIRED","TEST_WINDOW",5,"154K",once=True)
    tp(1960,"TEST_MODE")
    tp(1961,"TEST_FIRE")
    tp(1962,"TEST_WINDOW")
    block("02    Test veto independent of firmware","K402 must be made. No PRE, JOIN, PWM or load.",
          "The FPGA checks K501 against the pilot code.", "An open chain or lost grant cancels the pulse.")
    invert(1963,("CMD_PWM","PA8_LOW"),("EN_PWM","EN_LOW"),("TEST_WINDOW","WINDOW_N"),
           ("LOAD_REQUEST","LOAD_IDLE"),("TEST_SAFE_N","TEST_SAFE"),("PWM_REQ","NO_REQUEST"))
    veto(1965,"MAIN_READY NO_PRE NO_JOIN NO_GATE NO_REQUEST PA8_LOW EN_LOW LOAD_IDLE","TEST_SAFE_N")
    triples(1964,("TEST_SAFE","TEST_FIRE","TEST_MODE","PULSE_ENABLE"),
            ("PULSE_ENABLE","TEST_WINDOW","TEST_CAPTURE","TEST_DRIVE"),
            ("NO_REQUEST","NO_GATE","IDLE_LOW","ZERO_COMMAND"))
    tp(1967,"ZERO_COMMAND")
    block("03    No resumed pulse after a trip","The capture clears asynchronously.",
          "Only a timer rising edge can re-clock it.", "R97702 remains absent on Power.")
    chip(1962,"SN74LVC1G74DCUR",DCU,"CLK D Q_N GND Q CLR_N PRE_N VCC",
         ["TEST_WINDOW","FIRED",X,G,"TEST_CAPTURE","PULSE_ENABLE",V,V],
         inputs=(1,2,6,7),out=(3,5),supplies=(4,8),left=(1,2,6,7))
    res(1962,"330R","TEST_DRIVE","TEST_REQ")
    res(1963,"10K","TEST_REQ",G)
    power(7636)
    tp(1963,"TEST_DRIVE")
    tp(1964,"TEST_REQ")
    tp(1965,"TEST_CAPTURE")


def final_stage():
    sheet("Drive","Synchronization, feedback and final hardware gate",
          "SYNCIN at 100 kHz    •    PA8 command at 20 kHz only after EN_PWM    •    Remove gate permission on missing LM5170 feedback")
    block("01    Launch and return","Return actual SYNCOUT via U1807.",
          "The Power side supplies the nFAULT pull-up.", "Do not substitute outgoing SYNCIN.")
    power(675,672,677,681,674)
    res(1801,"33R","SYNC_GATE","SYNCIN")
    res(8322,"2K2","UVLO_D",G)
    res(8305,"100K","NFAULT_D",G)
    cap(1807,"1n","WD_RC","WD_C")
    schmitt(1807,"SYNCOUT","NFAULT_D","CLK_FB","DRIVE_OK")
    tp(8202,"AGND")
    tp(1308,"DRIVE_OK")
    tp(1940,"SYNCIN")
    tp(1941,"CLK_FB")
    block("02    Independent missing pulse","U1803 retriggers on real feedback only.",
          "Measure minimum width and expiry on the", "assembled return path at temperature.")
    chip(1803,"SN74LVC1G123DCUR",DCU,"A_N B CLR_N GND Q CEXT REXT VCC",
         [G,"CLK_FB","CLK_RST_N",G,"CK_WD_OK","WD_C","WD_RC",V],inputs=(1,2,3),out=(5,),supplies=(4,8))
    res(1804,"18K2",V,"WD_RC")
    two(1854,("UVLO_D","CLK_TX_S","SYNC_GATE"),("CMD_PWM","EN_PWM","PWM_AND"))
    tp(1939,"CK_WD_OK")
    tp(1949,"NFAULT_D")
    tp(1951,"UVLO_D")
    block("03    Physical PWM inhibit","Both R8619 and JP602 stay open.",
          "The FPGA checks PA8 before enabling.", "Monitor the stream after the hard gate.")
    res(8220,"10K","CMD_PWM",G)
    res(8323,"2K2","PWM_GATE",G)
    triples(617,("PWM_GATE","CK_WD_OK","DRIVE_OK","DRIVE_ENABLE"),
            ("FIRST_OK","PWM_REQ","PERMIT","PORT_READY"),
            ("PORT_READY","STOP_N","DRIVE_ENABLE","PWM_DRV"))
    add("JP602","OPEN PWM lock","DNP","Resistor_SMD:R_0603_1608Metric","Link","1 2",
        ["PWM_DRV","EN_PWM"],"Physical PWM inhibit",fit="DNP")
    res(8309,"10K","EN_PWM",G)
    res(8223,"33R","PWM_AND","CMD_DIG")
    power(673,676)
    for i,sig in enumerate(("PWM_GATE","PWM_DRV","EN_PWM","PWM_AND","CMD_PWM","CMD_DIG"),1943):
        tp(i,sig)


def interlocks():
    witnesses()
    acquisition()
    actuator()
    enrollment()
    final_stage()
