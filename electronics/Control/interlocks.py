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
    block("02    Panel and appointment", "S9685 selects member or pilot.",
          "The start switch at C1 gives no permission.", "The MCU must sustain AUX_HOLD after boot.")
    external(7642,"WITNESS_V","Local.Wet","out","Limited wetting for positive contacts")
    # A single 1 k common source would collapse into several 10 k returns.
    res(7642,"120R",V,"WITNESS_V",size="1206")
    external(7643,"WITNESS_5","Local.Power","out","Panel excitation only, limited to 150Ω","absent","5V / PGND")
    res(7643,"150R",S,"WITNESS_5",size="2512")
    external(7650,"PILOT_OK","Local.Pilot","in","Pilot pole, other pole is MEMBER_OK")
    res(7650,"10K","PILOT_OK",G)
    tp(7651,"RET_OK")


def acquisition():
    sheet("Cold","Hardware arm and independent progress",
          "PB9 holds the local converter    •    The MCU and FPGA must advance    •    No power command follows from START alone")
    block("01    Progress and gate bias","A qualified step pulses FPGA_SAFE_KICK.",
          "Stalled high and low expire in hardware.", "MR_OK reaches the Power supervisor before DRIVE_OK.")
    power(683)
    res(1850,"4K7","FPGA_SAFE_KICK",G)
    timer(1859,"FPGA_SAFE_KICK","PROGRESS_OK",2,"200K")
    chip(1850,"SN74AHCT1G125DBVR",DBV,"OE_N A GND Y VCC",
         [G,"AUX_EN",G,"MR_OK",S],inputs=(1,2),out=(4,),supplies=(3,5),supply=S)
    timer(1865,"BR_CLEAR","START_TIME",7,"499K",once=True)
    block("02    Fresh idle before arming","AUX_ARM requires fresh BR_CLEAR and idle pins.",
          "The FPGA separately checks both role wires.", "Role changes require a new cold start.")
    invert(1860,("JOIN_CMD","NO_JOIN"),("CMD_PWM","PA8_LOW"),("EN_PWM","EN_LOW"),
           ("PWM_GATE","NO_GATE"),("PWM_REQ","NO_REQUEST"),("PRE_CMD","NO_PRE"))
    veto(1861,"NO_JOIN NO_PRE PA8_LOW NO_GATE EN_LOW NO_REQUEST BR_CLEAR COLD_IDLE","COLD_N")
    two(1862,("COLD_PROOF","UNUSED_STROKE","COLD_D"),("LIVE","AUX_ARM","AUX_EN"),
        ("RX_DUE","DRIVE_HELD","LOCK_DUE_OK"),("CLK_TX_S","UVLO_D","SYNC_GATE"))
    dual(1852,("CLR_OK","COLD_D","AUX_ARM","ARMED",X),
         ("CLK_RST_N","K1_NO","BR_CLEAR","WAS_KEY","WAS_MEMBER"))
    dual(1853,stage("ARMED","UNUSED_STROKE"),stage("COMMAND_GOOD","BEFORE_CMD"))
    block("03    Direct and stored veto","PB8 low asynchronously clears the arm latch.",
          "A spent edge cannot rearm through firmware.", "Startup timing is a trial only.")
    two(1854,("COMP_OK","QUALIFIED","CLR_OK"),("CMD_PWM","EN_PWM","PWM_AND"),
        ("COMP_OK","EARLY_HW","EARLY_PB8"),("CLR_OK","ARMED","LIVE"))
    res(701,"10K","COMP_OK",G,role="PB8 fail low. No external boot drive")
    triples(1863,("GO_OK","ROLE_HELD","ORDER_OK","QUALIFIED"),
            ("STEP_OK","AUX_HOLD","EARLY_PB8","GO_OK"))
    two(1864,("UNUSED_STROKE","AUX_ARM","STEP_OK"),
        ("START_TIME","COMMAND_GOOD","IN_TIME"),("BEFORE_CMD","COMMAND_GOOD","CMD_HELD"),op="32")
    tp(1854,"CLR_OK")
    tp(1855,"ARMED")

    sheet("Veto","Independent withdrawal tree",
          "All eight inputs required at each NAND    •    The only source of ARMED is a cold stroke    •    Hardware expiry backs U1802.54")
    block("01    Local prerequisites", "Gate supply and phase are late checks.",
          "P2, both rails and airflow are early checks.", "Separate hard faults and positive timer proof.")
    veto(1880,"CLK_RST_N NRST CK_PROGRAM_N CK_DONE CK_INIT_N STOP_N PROGRESS_OK SEQUENCE_OK","CONFIG_N")
    veto(1881,"RAILS_OK PORT_LOCKED PROOF_OK FLOW_OK FAN_ALIVE FAULT_N EXT_OK RET_OK","SUPPLY_N")
    invert(1882,("CONFIG_N","CONFIG_OK"),("SUPPLY_N","SUPPLY_OK"),("COLD_N","COLD_PROOF"),
           ("ORDER_N","ORDER_OK"),("TEST_SAFE_N","TEST_SAFE"))
    triples(1883,("CONFIG_OK","SUPPLY_OK","LEG_VALID","EARLY_HW"),
            ("PERMIT","INTERLOCK_OK","FIRST_OK","LOAD_SAFE"),
            ("LOAD_SAFE","KEY_HW","LOAD_REQUEST","LOAD_DRIVE"))
    tp(1883,"EARLY_HW")
    block("02    Role cannot change live", "Retain the role sampled at the cold edge.",
          "U1802 separately checks both complements.", "No live election on a failed chain.")
    triples(1886,("K1_NO","K2_NO","WAS_KEY","LEADER"),
            ("K1_NC","K2_NC","WAS_MEMBER","FOLLOWER"),
            ("LEADER","LIVE","PROGRESS_OK","SOURCE_OK"))
    two(1887,("LEADER","FOLLOWER","ROLE_HELD"),("FOLLOWER","END_CODE","ENDS_VALID"),
        ("BEFORE_COMM","FRAMES_OK","COMM_HELD"),("BEFORE_LOCK","CLOCK_LOCK","LOCK_HELD"),op="32")
    dual(1888,stage("CHAIN_HW","BEFORE_COMM"),stage("CLOCK_LOCK","BEFORE_LOCK"))
    block("03    One-way late checks", "Acquire command before start timeout.",
          "Role, clock and receipts remain required.", "A restored wire cannot re-clock U1852.")
    veto(1889,"ROLE_HELD_2 AUX_HOLD IN_TIME CMD_HELD COMM_HELD LOCK_HELD NO_STALE LOCK_DUE_OK","ORDER_N")
    triples(1890,("CMD_OK","ENROLLED","CLOCK_LOCK","COMMAND_GOOD"),
            ("FEEDBACK_OK","BIAS_OK","PHASE_VALID","CLOCK_LOCK"))
    tp(1888,"PROGRESS_OK")
    tp(1889,"COMMAND_GOOD")
    tp(1890,"ORDER_OK")
    tp(1891,"LIVE")
    tp(1892,"START_TIME")


def timing():
    sheet("Stages","From cold probes to command validity",
          "Quiet line before tests    •    Acquire clock before UVLO    •    Require feedback and a valid CAN command before contact permission")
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
    block("02    Keyed passive end code", "The leader requires a valid window throughout.",
          "Followers use local command expiry.", "Loss on the leader also vetoes load directly.")
    two(1910,("CAN_BLOCK","FDCAN_TX","TX_SAFE"),("RX_TIME","CLOCK_LOCK","LOCK_DELAY"),op="32")
    triples(1911,("INTERLOCK_OK","KEY_HW","LEADER","END_CODE"),
            ("RX_VALID","CLOCK_ARM","ENROLLED","PHASE_VALID"),
            ("CK_WD_OK","DRIVE_OK","CLK_OK","FEEDBACK_OK"))
    block("03    Local clock and receive", "CLOCK_READY exists before CMD_OK.", "Retain all late proofs through extinction.")
    triples(1914,("RX_STAGE","BIAS_OK","UVLO_CMD","UVLO_D"),
            ("CLOCK_LOCK","CHAIN_HW","UVLO_D","CLOCK_READY"),
            ("LOCK_DELAY","CLOCK_ARM","ENROLLED","RX_AUTH"))
    triples(1916,("NORMAL_PERMIT","NO_PRE","NO_JOIN","NO_RAMP"),
            ("COMMAND_GOOD","CLOCK_READY","HARD_OK","OPERATING"),
            ("STOP_N","LIVE","OPERATING","PERMIT"))
    tp(1911,"CHAIN_HW")
    tp(1912,"CLOCK_LOCK")
    tp(1913,"CLOCK_READY")


def interlocks():
    witnesses()
    acquisition()
    timing()
    actuator()
    enrollment()
    final_stage()


def actuator():
    sheet("Sequence","Input relay and independent live-bus join",
          "Power commands default low    •    Match and transfer evidence comes from the MCU, never the coil request    •    No timeout credit without mapped FPGA")
    block("01    Requests and overlap veto","PRE charges input. JOIN equalizes output.",
          "Only the follower may use JOIN.", "Neither resistor path may conduct during PWM.")
    power(7612,7632,7633,7634)
    for j,sig in enumerate(("PRE_CMD","MAIN_CMD","K_OUT_CMD","JOIN_CMD"),1920):
        res(j,"4K7",sig,G)
    triples(1921,("NO_GATE","NO_REQUEST","PA8_LOW","IDLE_LOW"),
            ("IDLE_LOW","NO_JOIN","PRE_CMD","PRE_ONLY"),
            ("PRE_ONLY","EN_LOW","PRE_PERMIT","PRE_REQ"))
    triples(1922,("MAIN_CMD","LV_MATCH","MAIN_SAFE","MAIN_REQ"),
            ("MAIN_REQ","MAIN_VERIFIED","PERMIT","MAIN_READY"),
            ("MEMBER_HELD","MAIN_READY","JOIN_PERMIT","JOIN_ARM"))
    triples(1923,("JOIN_ARM","JOIN_CMD","IDLE_OK","JOIN_REQ"),
            ("K_OUT_CMD","OUT_MATCH","OUT_SAFE","K_OUT_REQ"),
            ("K_OUT_REQ","OUT_VERIFIED","MAIN_READY","BOTH_READY"))
    block("02    ADC evidence","MCU maintains LV_MATCH and OUT_MATCH.",
          "Sample through actual pickup and bounce.", "Verify signs, open sensors and stale readings.")
    for n,sig in enumerate(("LV_MATCH","OUT_MATCH","MAIN_VERIFIED","OUT_VERIFIED"),1926):
        res(n,"10K",sig,G)
    two(1924,("PRE_REQ","MAIN_VERIFIED","PRE_OR_HELD"),("JOIN_REQ","OUT_VERIFIED","JOIN_OR_HELD"),
        ("PILOT_HELD","FOLLOW_PATH","OUTPUT_PATH"),op="32")
    two(1925,("PRE_OR_HELD","PERMIT","MAIN_SAFE"),("JOIN_OR_HELD","JOIN_ARM","FOLLOW_PATH"),
        ("PERMIT","OUTPUT_PATH","OUT_SAFE"),("NO_RAMP","BOTH_READY","RUN_RAW"))
    block("03    Physical inhibits","No PWM or load before both transfers.",
          "R8619 is absent pending measured pickup,", "reverse feed and demagnetization checks.")
    res(8619,"0R","RUN_RAW","FIRST_OK",omit=True,role="No gate or load permission")
    res(8620,"10K","FIRST_OK",G)
    for n,sig in enumerate(("PERMIT","PRE_REQ","MAIN_REQ","JOIN_REQ","K_OUT_REQ","FIRST_OK"),1952):
        tp(n,sig)

def enrollment():
    sheet("Pulse","Battery enrollment   /   one local load pulse",
          "D0 prepare, D1 fire, D2 release after measured recovery    •    Keep K402 and cold pilot K501 up    •    Block JOIN, PWM and load until release")
    block("01    One test per cold reset", "D0 blocks run until a qualified trailing edge.",
          "The first fire edge consumes the only attempt.", "U1961 rising, single pulse. Check SET faults.")
    for i,sig in enumerate(("TEST_MODE","TEST_FIRE")):
        res(1960+i,"4K7",sig,G)
    dual(1960,stage("TEST_MODE","NOT_TEST","TEST_STROKE"),
         stage("TEST_FIRE","NOT_FIRED","FIRED"))
    timer(1961,"FIRED","TEST_WINDOW",5,"154K",once=True)
    tp(1960,"TEST_MODE")
    tp(1961,"TEST_FIRE")
    tp(1962,"TEST_WINDOW")
    block("02    Local mains, pilot held", "Pilot requires K501 and OUT_VERIFIED.",
          "Followers leave K501 open until release.", "U1882 inverts the eight-input veto.")
    invert(1963,("TEST_MODE","NO_MODE"),("TEST_FIRE","NO_FIRE"),
           ("TEST_WINDOW","WINDOW_N"),("K_OUT_REQ","NO_OUT_PIN"),
           ("PRE_REQ","NO_PRE_PIN"),("JOIN_REQ","NO_JOIN_PIN"))
    triples(1964,("NORMAL_UNLOCK","NO_MODE","PERMIT","NORMAL_READY"),
            ("NORMAL_READY","NO_FIRE","WINDOW_N","NORMAL_PERMIT"),
            ("PILOT_HELD","K_OUT_REQ","OUT_VERIFIED","PILOT_LOCAL"))
    veto(1965,"OUTPUT_OK MAIN_READY PINS_IDLE NO_PRE NO_JOIN IDLE_OK TEST_MODE LOAD_IDLE","TEST_SAFE_N")
    two(1966,("PERMIT","NOT_FIRED","PRE_PERMIT"),("NORMAL_PERMIT","NO_PRE","JOIN_PERMIT"),
        ("TEST_SAFE","TEST_FIRE","PULSE_ENABLE"),("MEMBER_HELD","NO_OUT_PIN","FOLLOW_LOCAL"))
    block("03    Asynchronous withdrawal", "An interrupted pulse cannot resume.",
          "No release on elapsed time alone.", "Power R97702 must remain open.")
    # The accepted pulse is asynchronously cleared if interrupted. Its
    # surviving state is sampled only at the physical timer falling edge.
    dual(1962,("PULSE_ENABLE","FIRED","TEST_WINDOW","TEST_CAPTURE",X),
         ("CLK_RST_N","TEST_CAPTURE","WINDOW_N","PULSE_DONE",X))
    and3(1967,"PULSE_ENABLE","TEST_WINDOW","TEST_CAPTURE","TEST_DRIVE")
    two(1968,("ORDINARY","PULSE_DONE","NORMAL_UNLOCK"),
        ("PILOT_LOCAL","FOLLOW_LOCAL","OUTPUT_OK"),op="32")
    triples(1969,("NO_PRE_PIN","NO_JOIN_PIN","TEST_STROKE","PINS_IDLE"),
            ("NOT_TEST","NOT_FIRED","PERMIT","ORDINARY"),
            ("NO_FIRE","NO_MODE","LOAD_IDLE","COLD_IDLE"))
    res(1962,"330R","TEST_DRIVE","TEST_REQ")
    res(1963,"10K","TEST_REQ",G)
    power(7636)
    tp(1963,"TEST_DRIVE")
    tp(1964,"TEST_REQ")
    tp(1965,"PULSE_DONE")


def final_stage():
    sheet("Lock","Clock capture and deadline",
          "Start window begins at BR_CLEAR    •    A distinct, shorter receive deadline starts on CLOCK_ARM    •    No autonomous re-entry")
    block("01    Retained clock", "U1802 captures the monitored transitions.",
          "Dropping one cancels SEQUENCE_OK and progress.", "The clock watchdog also gates downstream.")
    dual(1932,stage("RX_TIME","NO_CLOCK_TRY"),stage("DRIVE_OK","BEFORE_DRIVE"))
    two(1933,("NO_CLOCK_TRY","LOCK_DELAY","RX_DUE"),("BEFORE_DRIVE","DRIVE_OK","DRIVE_HELD"),op="32")
    tp(1932,"LIVE")
    tp(1933,"MAIN_VERIFIED")
    tp(1934,"OUT_VERIFIED")
    block("02    Missing initial lock", "CLOCK_ARM follows the 12 to 28 ms MR delay.",
          "SET 604 kΩ gives a 49.48 ms window.", "The initial cold window is 20.93 s nominal.")
    timer(1935,"CLOCK_ARM","RX_TIME",4,"604K",once=True)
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
    triples(1941,("NO_RAMP","FIRST_OK","PWM_REQ","LATE_OK_HW"),
            ("LATE_OK_HW","PRIOR_LOW","PERMIT","DRIVE_AUTH"),
            ("IDLE_LOW","EN_LOW","PERMIT","IDLE_OK"))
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
