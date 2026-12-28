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


def stage(clock, before, after=X):
    return ("CLK_RST_N",V,clock,after,before)


def witnesses():
    sheet("Contacts","C3 hardware evidence and service lock",
          "Dry contact pairs belong to C3    •    Request lines cannot serve as feedback    •    A missing channel is an inhibit")
    block("01    Local positive proofs","J7614 requires a conductor challenge at zero force.",
          "A ground bridge or equal voltages cannot pass.", "V3V3 returns must remain local to Control.")
    for n,sig,target,duty in [
            (7601,"FAULT_N","Local.Healthy","Local E-stop and thermal chain healthy"),
            (7602,"PORT_LOCKED","Local.Lock","Key, cover and seam mechanically retained"),
            (7603,"SAFE_OFF","Local.Dead","Cold physical energy and gap evidence"),
            (7608,"PROOF_OK","Local.Proof","Jaw, profile, isolation and terminal custody"),
            (7613,"EXT_OK","Local.External","Independent external safety interlock"),
            (7614,"RET_OK","Return.Proof","Actual P2 and W9601 exclusion and challenge"),
            (7617,"BR_CLEAR","Local.Reset","New manual cold reset only")]:
        external(n,sig,target,"in",duty)
        res({7613:769,7614:770}.get(n,n),"10K",sig,G)
    external(7616,"INPUT_LOSS","Local.Loss","in","Independent normally grounded loss contact","high trips")
    res(7616,"10K",V,"INPUT_LOSS")
    external(7618,G,"Local.Return","return","Local panel only","open inhibits")
    tp(1205,"BR_CLEAR")
    tp(1311,"INPUT_LOSS")
    block("02    Contact closure challenges", "Require separate isolated challenge per pole.",
          "No inferred auxiliary contacts on K401 or K501.", "Keep proof leads isolated on both sides of cuts.")
    for n,sig,target in [(7604,"MAIN_FB","K402.Closed"),(7605,"PRE_FB","K401.Closed"),
                         (7606,"K_OUT_FB","K501.Closed"),(7640,"FRONT_FB","K8101.BothClosed"),
                         (7641,"BANK_FB","K502.Closed")]:
        external(n,sig,target,"in","Actual closed and challenge valid")
        res(n,"10K",sig,G)
    power(7607)
    res(7607,"22K","FRONT_OK",G)
    external(7642,"WITNESS_V","Local.Wet","out","Limited wetting for positive contacts")
    # A single 1 k common source would collapse into several 10 k returns.
    res(7642,"120R",V,"WITNESS_V",size="1206")
    external(7643,"WITNESS_5","Local.Power","out","Panel excitation only, limited to 150Ω","absent","5V / PGND")
    res(7643,"150R",S,"WITNESS_5",size="2512")
    block("03    Open gaps and pilot custody", "Require both poles cold, and both relay gaps.",
          "A pulsed test must reject stuck and open probes.", "S02 is a cold appointment, never a board strap.")
    for n,sig,target in [(7644,"FRONT_OPEN","K8101.BothOpen"),(7645,"MAIN_OPEN","K402.Open"),
                         (7646,"PRE_OPEN","K401.Open"),(7647,"K_OUT_OPEN","K501.Open"),
                         (7648,"BANK_OPEN","K502.Open"),(7649,"D504_OK","D504.Reverse"),
                         (7650,"PILOT_OK","Local.Pilot")]:
        external(n,sig,target,"in","Independent physical proof, unavailable means low")
        res(n,"10K",sig,G)
    tp(7651,"RET_OK")
    tp(7652,"FRONT_OK")


def acquisition():
    sheet("Cold","Cold stroke and raw-side handoff",
          "ISO_POST_OK precedes logic    •    Arm only on a fresh WAKE_PROVED edge    •    Loss must clear independently of both processors")
    block("01    Independent progress", "CPU pulses cross to the raw timer.",
          "FPGA pulses expire here, SET = 200 kΩ.", "Neither progress proof is a free-running clock.")
    power(7620,7621,7622,7623,683)
    res(8320,"22K","ISO_POST_OK",G)
    res(8321,"22K","WAKE_PROVED",G)
    schmitt(1808,"ISO_POST_OK","WAKE_PROVED","POST_VALID","WAKE_EDGE")
    res(1850,"4K7","FPGA_SAFE_KICK",G)
    timer(1859,"FPGA_SAFE_KICK","PROGRESS_OK",2,"200K")
    chip(1850,"SN74AHCT125PWR",PW,"OE1_N A1 Y1 OE2_N A2 Y2 GND Y3 A3 OE3_N Y4 A4 OE4_N VCC",
         [G,"WD_KICK","EDGE_KEEP",G,"LOCAL_GO","LOCAL_PERMIT",G,"MR_OK","AUX_EN",G,X,G,S,S],
         inputs=(1,2,4,5,9,10,12,13),out=(3,6,8,11),supplies=(7,14),supply=S,left=(1,2,4,5,10,9,13,12))
    res(1851,"10K","LOCAL_GO",G)
    block("02    Fresh low before rising WAKE", "AUX_ARM must be low at startup.",
          "Sample PA8 low, WAKE low, role, dead and gaps.", "A prior post receipt cannot manufacture WAKE.")
    invert(1860,("WAKE_EDGE","WAKE_LOW"),("CMD_PWM","PA8_LOW"),("EN_PWM","EN_LOW"),
           ("PWM_GATE","NO_GATE"),("PWM_REQ","NO_REQUEST"),("BANK_PRE_CMD","NO_BANK"))
    veto(1861,"FRONT_OPEN MAIN_OPEN PRE_OPEN BANK_OPEN K_OUT_OPEN SAFE_OFF BR_CLEAR XFER_IDLE","COLD_N")
    triples(1862,("WAKE_LOW","PA8_LOW","NO_GATE","LOW_SAMPLE"),
            ("COLD_PROOF","LOW_SAMPLE","NO_REQUEST","COLD_D"),
            ("PRIMED","LOCAL_ARM","CONTINUE","LOCAL_GO"))
    dual(1852,("EARLY_PB8","COLD_D","AUX_ARM","PRIMED",X),
         ("CLK_RST_N","K1_NO","AUX_ARM","WAS_KEY","WAS_MEMBER"))
    dual(1853,stage("ARMED","UNUSED_STROKE"),stage("PAIR_GOOD","BEFORE_PAIR"))
    block("03    Direct and stored veto", "U1851.1 sees only the positive WAKE receiver.",
          "U1854.3 is asynchronous. PB8 low dominates.", "After ARMED rises, no fall returns to cold mode.")
    chip(1851,"SN74LVC1G74DCUR",DCU,"CLK D Q_N GND Q CLR_N PRE_N VCC",
         ["WAKE_EDGE","FRESH_D",X,G,"ARMED","CLR_OK",V,V],inputs=(1,2,6,7),out=(3,5),supplies=(4,8))
    two(1854,("COMP_OK","QUALIFIED","CLR_OK"),("CMD_PWM","EN_PWM","PWM_AND"),
        ("COMP_OK","EARLY_HW","EARLY_PB8"),("CLR_OK","ARMED","LIVE"))
    res(701,"10K","COMP_OK",G,role="PB8 fail low. No external boot drive")
    triples(1863,("EARLY_HW","POST_VALID","STATE_OK","QUALIFIED"),
            ("POST_VALID","ROLE_HELD","AUX_ARM","LOCAL_ARM"),
            ("LIVE","WAKE_EDGE","AUX_ARM","AUX_EN"))
    two(1864,("UNUSED_STROKE","ARMED","CONTINUE"),("UNUSED_STROKE","WAKE_EDGE","WAKE_HELD"),
        ("START_TIME","PAIR_GOOD","IN_TIME"),("BEFORE_PAIR","PAIR_GOOD","PAIR_HELD"),op="32")
    timer(1865,"AUX_ARM","START_TIME",7,"499K",once=True)
    tp(1220,"POST_VALID")
    tp(1221,"WAKE_EDGE")
    tp(1854,"CLR_OK")
    tp(1855,"ARMED")

    sheet("Veto","Independent withdrawal tree",
          "All eight inputs required at each NAND    •    The only source of ARMED is a cold stroke    •    Hardware expiry backs U1802.54")
    block("01    Local prerequisites", "Gate supply and phase are late checks.",
          "P2, both rails and airflow are early checks.", "Separate hard faults and positive timer proof.")
    veto(1880,"CLK_RST_N NRST CK_PROGRAM_N CK_DONE CK_INIT_N STOP_N PROGRESS_OK SEQUENCE_OK","CONFIG_N")
    veto(1881,"RAILS_OK PORT_LOCKED PROOF_OK FLOW_OK FAN_ALIVE FAULT_N EXT_OK RET_OK","SUPPLY_N")
    invert(1882,("CONFIG_N","CONFIG_OK"),("SUPPLY_N","SUPPLY_OK"),("COLD_N","COLD_PROOF"),
           ("ORDER_N","ORDER_OK"),("PRE_CMD","NO_PRE"),("PILOT_OK","NOT_PILOT"))
    triples(1883,("CONFIG_OK","SUPPLY_OK","LEG_VALID","EARLY_HW"),
            ("LIVE","STOP_N","STOP_A_ENABLE","HEALTH_A"),
            ("ARMED","CLR_OK","STOP_B_ENABLE","HEALTH_B"))
    tp(1883,"EARLY_HW")
    block("02    Role cannot change live", "Retain the role sampled at the cold edge.",
          "U1802 separately checks both complements.", "No live election on a failed chain.")
    triples(1886,("K1_NO","K2_NO","WAS_KEY","LEADER"),
            ("K1_NC","K2_NC","WAS_MEMBER","FOLLOWER"),
            ("LEADER","LIVE","PROGRESS_OK","SOURCE_OK"))
    two(1887,("LEADER","FOLLOWER","ROLE_HELD"),("FOLLOWER","END_CODE","ENDS_VALID"),
        ("BEFORE_COMM","FRAMES_OK","COMM_HELD"),("BEFORE_LOCK","CLOCK_LOCK","LOCK_HELD"),op="32")
    dual(1888,stage("CHAIN_HW","BEFORE_COMM"),stage("CLOCK_LOCK","BEFORE_LOCK"))
    block("03    One-way late checks", "Require a pair before start timer expiry.",
          "Role, WAKE, clock and receipts remain required.", "A restored wire cannot re-clock U1851.")
    veto(1889,"ROLE_HELD WAKE_HELD IN_TIME PAIR_HELD COMM_HELD LOCK_HELD NO_STALE LOCK_DUE_OK","ORDER_N")
    triples(1890,("RECENT_A","RECENT_B","RUN_OK","PAIR_GOOD"),
            ("ORDER_OK","AUX_ARM","PRIMED","STATE_OK"),
            ("FEEDBACK_OK","BIAS_OK","PHASE_VALID","CLOCK_LOCK"))
    tp(1888,"PROGRESS_OK")
    tp(1889,"PAIR_GOOD")
    tp(1890,"STATE_OK")
    tp(1891,"LIVE")
    tp(1892,"START_TIME")


def timing():
    sheet("Stages","From cold probes to live pair receipt",
          "Quiet line before tests    •    Acquire clock before UVLO    •    Require actual feedback and pair receipt before contact permission")
    block("01    Probe exclusion and TX", "Force recessive before and during either test.",
          "POWER_OK is a separate post-test release.", "Require both probes off before enumeration.")
    invert(1900,("PROBE_CAN","NO_CAN_TEST"),("PROBE_CLOCK","NO_CLOCK_TEST"),
           ("POWER_OK","TEST_STAGE"),("ENROLLED","NO_ROSTER"),("DE_REQ","NO_DE"),("COMM_OPEN","CAN_BLOCK"))
    triples(1901,("NO_DE","NO_ROSTER","TEST_STAGE","PRE_TEST"),
            ("PRE_TEST","START_TIME","LINK_OK","TEST_ENABLE"),
            ("NO_CAN_TEST","NO_CLOCK_TEST","PROBE_NOK","PROBES_IDLE"))
    two(1902,("TEST_ENABLE","NO_CAN_TEST","CAN_IDLE"),("TEST_ENABLE","NO_CLOCK_TEST","CLOCK_IDLE"),
        ("FRAMES_OK","LIVE","COMM_OPEN"),("COMM_OPEN","ENROLLED","CHAIN_HW"))
    triples(1903,("LINK_OK","ENDS_VALID","PROBES_IDLE","LINES_OK"),
            ("LINES_OK","POWER_OK","ROLE_HELD","FRAMES_OK"),
            ("CHAIN_HW","RX_AUTH","RX_VALID","RX_STAGE"))
    block("02    Bounded S7 transfer", "XFER_ARM is a single advance after the dark test.",
          "The broad span masks only the transition.",
          "First powered receipt permanently retires dark.")
    invert(1905,("DARK_N","HEALTH_OK"),("POWERED_N","ACTIVE_RAW"),("SEAT_N","DOCK_OK"),
           ("SPAN_N","SPAN_OK"),("XFER_ARM","XFER_IDLE"))
    res(1905,"4K7","XFER_ARM",G)
    triples(1906,("HEALTH_OK","PAIR_GOOD","BEFORE_XFER","XFER_READY"),
            ("XFER_READY","XFER_ARM","LEADER","XFER_TRIGGER"),
            ("XFER_TIME","ACTIVE_RAW","SPAN_OK","ENTER_ACTIVE"))
    timer(1907,"XFER_TRIGGER","XFER_TIME",3,"200K",once=True)
    dual(1908,stage("XFER_TIME","BEFORE_XFER"),stage("ENTER_ACTIVE","BEFORE_ACTIVE","POWERED_ON"))
    block("03    One-way hold", "Take the powered code only in the timed window.", "A second pulse may never renew it.")
    two(1909,("BEFORE_XFER","HEALTH_OK","DARK_GOOD"),("BEFORE_ACTIVE","SPAN_OK","SPAN_TEST"),
        ("SPAN_TEST","XFER_TIME","IN_FLIGHT"),("ACTIVE_RAW","POWERED_ON","END_POWERED"))
    two(1910,("IN_FLIGHT","END_POWERED","LATE_S7"),("DARK_GOOD","LATE_S7","S7_OK"),
        ("CAN_BLOCK","FDCAN_TX","TX_SAFE"),("RX_TIME","CLOCK_LOCK","LOCK_DELAY"),op="32")
    triples(1911,("S7_OK","DOCK_OK","LEADER","END_CODE"),
            ("RX_VALID","RUN_ARM","ENROLLED","PHASE_VALID"),
            ("CK_WD_OK","DRIVE_OK","CLK_OK","FEEDBACK_OK"))
    block("04    Local clock and receive", "RUN_CHAIN exists before RUN_OK.", "Retain all late proofs through extinction.")
    triples(1914,("RX_STAGE","BIAS_OK","UVLO_CMD","UVLO_D"),
            ("CLOCK_LOCK","CHAIN_HW","UVLO_D","RUN_CHAIN"),
            ("LOCK_DELAY","RUN_ARM","ENROLLED","RX_AUTH"))
    triples(1916,("PERMIT","FRONT_CMD","FRONT_MADE","FRONT_GO"),
            ("PAIR_GOOD","RUN_CHAIN","HARD_OK","OPERATING"),
            ("STOP_N","LIVE","OPERATING","PERMIT"))
    tp(1911,"CHAIN_HW")
    tp(1912,"CLOCK_LOCK")
    tp(1913,"RUN_CHAIN")


def interlocks():
    witnesses()
    acquisition()
    timing()
    actuator()
    final_stage()


def actuator():
    sheet("Sequence","Front and export sequence",
          "Contact requests are 3V3 active high    •    Every external witness fails low    •    A live gap window cannot replace physical challenge")
    block("01    Front veto and K401", "No FRONT_OK path feeds its own request.",
          "Prove both poles before precharge.", "K401 precedes K402. Reject both timers together.")
    power(7611,7612,7632)
    res(1920,"4K7","PRE_CMD",G)
    res(1921,"4K7","MAIN_CMD",G)
    res(1922,"4K7","K_OUT_CMD",G)
    res(1923,"4K7","BANK_PRE_CMD",G)
    two(1920,("PERMIT","FRONT_CMD","FRONT_REQ"),("FRONT_OK","FRONT_FB","FRONT_MADE"),
        ("ALLOW_A","ALLOW_B","BOTH_PAIRS"),("RX_DUE","DRIVE_HELD","LOCK_DUE_OK"))
    triples(1921,("NO_GATE","NO_REQUEST","PA8_LOW","IDLE_LOW"),
            ("IDLE_LOW","PRE_ONLY","FRONT_GO","PRE_REQ"),
            ("LOCAL_PRE_OK","PRE_FB","MAIN_OPEN","MAIN_D"))
    triples(1922,("MAIN_ARM","MAIN_CONT","MAIN_CMD","MAIN_REQ"),
            ("MAIN_REQ","MAIN_FB","PRE_OPEN","MAIN_MADE"),
            ("OUT_ARM","OUT_CONT","K_OUT_CMD","K_OUT_REQ"))
    block("02    Bypass and opposed pairs","Capture residual while K401 is actually made.",
          "Use separate AND gates after the SPISO pad.", "K401 gap must return before both export pairs.")
    power(7633,7635,7636)
    res(1924,"4K7","ALLOW_A_CMD",G)
    res(1925,"4K7","ALLOW_B_CMD",G)
    dual(1923,("FRONT_GO","MAIN_D","MAIN_CMD","MAIN_ARM",X),
         ("BOTH_PAIRS","OUT_D","K_OUT_CMD","OUT_ARM",X))
    two(1924,("LOCAL_PRE_OK","MAIN_FB","MAIN_CONT"),("BANK_MATCH","K_OUT_FB","OUT_CONT"),
        ("PILOT_MADE","PASSIVE_MATCH","BANK_SOURCE"),("K_OUT_OPEN","BANK_FB","PRE_PHASE"),op="32")
    triples(1925,("MAIN_MADE","ALLOW_A_CMD","PERMIT","ALLOW_A"),
            ("MAIN_MADE","ALLOW_B_CMD","PERMIT","ALLOW_B"),
            ("K_OUT_REQ","K_OUT_FB","BANK_OPEN","EXPORT_MADE"))
    two(1926,("PRE_CMD","NO_BANK","PRE_ONLY"),("BANK_PRE_OK","GAP_B_OK","BANK_MATCH"),
        ("BANK_SOURCE","BANK_MATCH","MATCHED_SOURCE"),("CLK_TX_S","UVLO_D","SYNC_GATE"))
    block("03    K502 pilot and K501 make", "K502 permitted only for the assigned pilot.",
          "Require both residuals on every K501 request.", "PA2 supervises slope and 5.75 s deadline.")
    power(687,7634)
    triples(1928,("PILOT_OK","BOTH_PAIRS","PRE_PHASE","BANK_READY"),
            ("BANK_READY","IDLE_LOW","NO_PRE","BANK_GO"),
            ("BANK_PRE_CMD","BANK_GO","PERMIT","BANK_PRE_REQ"))
    triples(1929,("BANK_FB","PILOT_OK","BANK_PRE_REQ","PILOT_MADE"),
            ("NOT_PILOT","D504_OK","BANK_OPEN","PASSIVE_MATCH"),
            ("MATCHED_SOURCE","K_OUT_OPEN","IDLE_LOW","OUT_D"))
    tp(1930,"PERMIT")
    tp(1931,"EXPORT_MADE")


def final_stage():
    sheet("Lock","Retained contact and clock evidence",
          "Start window begins at cold authorization    •    A distinct, shorter receive deadline starts on RUN_ARM    •    No autonomous re-entry")
    block("01    Retained feedback", "U1802 captures the three actual make proofs.",
          "Dropping one cancels SEQUENCE_OK and progress.", "The physical proofs also gate downstream.")
    dual(1932,stage("RX_TIME","NO_CLOCK_TRY"),stage("DRIVE_OK","BEFORE_DRIVE"))
    two(1933,("NO_CLOCK_TRY","LOCK_DELAY","RX_DUE"),("BEFORE_DRIVE","DRIVE_OK","DRIVE_HELD"),
        ("NO_PRE","ENROLLED","STOP_A_ENABLE"),("NO_BANK","ENROLLED","STOP_B_ENABLE"),op="32")
    tp(1932,"FRONT_MADE")
    tp(1933,"MAIN_FB")
    tp(1934,"K_OUT_FB")
    block("02    Missing initial lock", "RUN_ARM follows the 12 to 28 ms MR delay.",
          "SET 604 kΩ gives a 49.48 ms window.", "The initial cold window is 20.93 s nominal.")
    timer(1935,"RUN_ARM","RX_TIME",4,"604K",once=True)
    tp(1938,"RX_TIME")
    res(1801,"33R","SYNC_GATE","SYNCIN")
    power(675,672,677)
    res(8322,"2K2","UVLO_D",G)
    res(1935,"4K7","UVLO_CMD",G)
    res(1936,"4K7","CLK_TX_S",G)
    tp(8202,"AGND")
    block("03    Independent missing pulse", "U1803 needs actual SYNCOUT returns.",
          "Check SYNCOUT swing and dead-rail injection.", "nFAULT has no local pull-up.")
    power(681,674)
    res(8305,"100K","NFAULT_D",G)
    cap(1807,"1n","WD_RC","WD_C")
    schmitt(1807,"SYNCOUT","NFAULT_D","CLK_FB","DRIVE_OK")
    chip(1803,"SN74LVC1G123DCUR",DCU,"A_N B CLR_N GND Q CEXT REXT VCC",
         [G,"CLK_FB","CLK_RST_N",G,"CK_WD_OK","WD_C","WD_RC",V],inputs=(1,2,3),out=(5,),supplies=(4,8))
    res(1804,"18K2",V,"WD_RC")
    tp(1308,"DRIVE_OK")
    tp(1939,"CK_WD_OK")
    tp(1940,"SYNCIN")
    tp(1941,"CLK_FB")
    sheet("Drive","Physical PA8 gate and feedback",
          "U1854 first gate clears ARMED    •    Second gate follows the open JP602    •    Neither timing nor software can bridge the open")
    block("01    Stale PA8 rejection","A rising PA8 while EN is low poisons the stroke.",
          "PWM_GATE must rise with PA8 already low.", "Require both the word check and width observation.")
    res(8220,"10K","CMD_PWM",G)
    res(8323,"2K2","PWM_GATE",G)
    dual(1940,("CLK_RST_N","EN_LOW","CMD_PWM",X,"NO_STALE"),
         ("LATE_OK_HW","PA8_LOW","PWM_GATE","PRIOR_LOW",X))
    triples(1941,("PRIMED","UNUSED_STROKE","POST_VALID","FRESH_D"),
            ("EXPORT_MADE","FIRST_OK","PWM_REQ","LATE_OK_HW"),
            ("LATE_OK_HW","PRIOR_LOW","PERMIT","DRIVE_AUTH"))
    tp(1942,"CMD_PWM")
    tp(1943,"NO_STALE")
    tp(1944,"PRIOR_LOW")
    tp(1945,"DRIVE_AUTH")
    block("02    Final three-gate veto", "Asynchronous conditions are in series with Q.",
          "U617 pin 3 replaces the retired shared tap.", "JP602 must remain open at all times.")
    triples(617,("PWM_GATE","CK_WD_OK","DRIVE_OK","DRIVE_ENABLE"),
            ("DRIVE_AUTH","EXT_OK","RET_OK","PORT_READY"),
            ("PORT_READY","RAILS_OK","DRIVE_ENABLE","PWM_DRV"))
    add("JP602","OPEN PWM lock","DNP","Resistor_SMD:R_0603_1608Metric","Link","1 2",
        ["PWM_DRV","EN_PWM"],"Physical PWM inhibit",fit="DNP")
    res(8309,"10K","EN_PWM",G)
    power(673)
    tp(1312,"PWM_GATE")
    tp(1946,"PWM_DRV")
    tp(1947,"EN_PWM")
    block("03    After the open link", "U1854.4 receives PA8 and .5 receives EN_PWM.",
          "The actual stream returns to U1802.67.",
          "Require the Power-side clamp even with PA8 high.")
    res(8223,"33R","PWM_AND","CMD_DIG")
    power(676)
    tp(8200,"CMD_DIG")
    tp(1948,"PWM_AND")
    tp(1949,"NFAULT_D")
    tp(1950,G)
    tp(1951,"UVLO_D")
