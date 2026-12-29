"""C3 isolated jaw instruments and power interlocks, physically on Control.
The original logic reservations are now same-laminate observation lands.
Only the two sets of five jaw wires cross the post isolation boundary.
"""
from circuit import *
from interlocks import triples, two, dual, invert, veto

PW16 = SO+"TSSOP-16_4.4x5mm_P0.65mm"
LOCAL = {}


def local(n, end, note):
    """An existing C3 reservation is now a visible probe on the same laminate."""
    ref="J"+str(n)
    p=products[ref]
    j=terminals[ref+".1"]
    assert j[-1]=="C3" and p.land==WIRE
    p.land=PAD
    p.value="On board  /  "+end
    p.duty=j[9]=note
    j[2]="Control."+end
    j[4]="Copper-"+ref
    p.mpn="Probe land"
    LOCAL[ref]=end


def jaw(i):
    tag="PN"[i]
    n=31000+i*100
    t=lambda v: tag+"_"+v
    v,z,r=[t(q) for q in ("3V3","COM","ISO")]
    loc,src="V3V3","V5"
    sheet("Clip"+tag,"Jaw "+tag+"   /   isolated acquisition",
          "Independent floating island    •    Galvanic boundary at both packages    •    Remove all 12 boot conductors for zero")
    block("01    Protected power and SPI", "Default-high CS and isolated enable.",
          "VSEL low for 3.3 V. No bond to either rail.", "Observe EN / FLT under actual startup load.")
    wire=["SCLK_"+tag,"JAW_DOUT_P" if not i else "DOUT_N","DIN_"+tag,"CS_N_"+tag,
          "DRDY_"+tag,"DIAG_"+tag,"PULSE_"+tag,G]
    for j,s in enumerate([".3",".5",".4",".2",".5",".3",".4",".6"]):
        local(7501+10*i+j,"U"+str(n+int(j in (4,5,6)))+s,"Local jaw SPI and challenge observation")
    for j,s in enumerate([".1",".9"]):
        local(7541+2*i+j,"U"+str(n)+s,"Local jaw protected supply observation")
    chip(n,"ISOW7741DFMR","C2:DFM0020A",
         "VIO A B C D GNDIO EN1 EN_FLT VDD GND1 GND2 VISOOUT VSEL EN2 GISOIN D C B A VISOIN",
         [loc,wire[3],wire[0],wire[2],wire[1],G,loc,t("FLT"),src,G,z,r,z,v,z,t("MISO"),
          t("MOSI"),t("SCK"),t("CS_N"),v],bypass=False,
         inputs=(2,3,4,7,13,14,16),out=(5,17,18,19),io=(8,),src=(11,12),
         supplies=(1,6,9,10,15,20))
    res(n,"10K",loc,t("FLT"))
    tp(n,t("FLT"))
    for j,(supply,gnd,val) in enumerate([(loc,G,"100n"),(src,G,"10u"),(src,G,"1u"),
                                         (src,G,"10n"),(r,z,"10u"),(r,z,"1u"),(r,z,"10n"),(v,z,"100n")]):
        cap(n+10+j,val,supply,gnd,link="U"+str(n))
    add("FB"+str(n),"600R at 100 MHz","BLM18AG601SN1D","Inductor_SMD:L_0603_1608Metric",
        "Ferrite","1 2",[r,v])
    block("02    Diagnostic and independent ADC", "FAULT defaults high on a dark island.",
          "AIN0 / AIN1 read K / J. AIN3 is the V tooth.", "DRDY must alternate even with CS high.")
    chip(n+1,"ISO7742DWR",DW,"VCC1 GND1 A B C D EN1 GND1 GND2 EN2 D C B A GND2 VCC2",
         [loc,G,wire[5],wire[6],wire[4],t("BAD"),loc,G,z,v,t("ALARM"),t("RDY"),t("STEP"),
          t("DIAG"),z,v],supply=loc,inputs=(3,4,7,10,11,12),out=(5,6,13,14),supplies=(1,2,8,9,15,16))
    dec(n+18,v,z,"U"+str(n+1))
    res(n+1,"10K",t("BAD"),V)
    chip(n+2,"ADS1220IPWR",PW16,"SCLK CS_N CLK DGND AVSS AIN3 AIN2 REFN0 REFP0 AIN1 AIN0 AVDD DVDD DRDY DOUT DIN",
         [t(s) if s!="-" else X for s in
          "SCK CS_N COM COM COM V T - - J K 3V3 3V3 RDY MISO MOSI".split()],
         supply=v,ground=z,inputs=(1,2,3,6,7,10,11,16),out=(14,15),supplies=(4,5,12,13))
    dec(n+19,v,z,"U"+str(n+2))
    cap(n+20,"1u",v,z)
    for j,line in enumerate(("CS_N","MISO","RDY")):
        res(n+2+j,"10K",t(line),v)
    block("03    Five captive conductors", "All post leads resistively protected at source.",
          "PULSE changes K bias. V is a separate tooth.", "K, J and V have no strap to a force return.")
    for j,(label,net) in enumerate(zip(["K","J","V","TH","TL"],["K","J","V","T","COM"])):
        external(n+j,t(net),f"J10{2+i}."+str(1+j+5*i),"both","Isolated "+label+" lead",
                 "open invalid",tag+" jaw / floating")
    div(n+5,v,t("MID"),"10K","10K",z)
    cap(n+21,"1u",t("MID"),z)
    for j,lead in enumerate(["K","J","V"]):
        res(n+7+j,"1M",t("MID"),t(lead))
        cap(n+22+j,"1n",t(lead),z)
    res(n+10,"330K",t("STEP"),t("K"))
    res(n+11,"330K",t("V"),t("MID"))
    cap(n+25,"10n",t("K"),t("J"))
    # Antiparallel low-leakage BAV199 series pair. The midpoint is deliberately unused.
    for j,(a,k) in enumerate([("K","J"),("J","K")]):
        add("D"+str(n+j),"BAV199","BAV199,215",SOT+"SOT-23","BAV199","A K MID",
            [t(a),t(k),X],"Differential transient clamp only")
    block("04    Independent jaw thermal trip", "DIAG forces a hot test before authorization.",
          "Separate comparator directly inhibits PROOF.", "TH open and NTC short must each fail.")
    res(n+12,"20K",v,t("T"),precision=True)
    cap(n+26,"100n",t("T"),z)
    res(n+13,"3K3",t("T"),t("TEST"))
    fet(n,t("DIAG"),z,t("TEST"))
    div(n+14,v,t("LOW"),"15K","10K",z)
    div(n+16,v,t("HIGH"),"10K","30K",z)
    # Both open drains sink under bad conditions. Inversion ensures default high on crossing loss.
    cmp2(n+3,v,z,t("LOW"),t("T"),t("T"),t("HIGH"),t("TEMP"),t("TEMP"))
    res(n+18,"10K",v,t("TEMP"))
    chip(n+4,"SN74LVC1G14DCKR",DCK5,"NC A GND Y VCC",
         [X,t("TEMP"),z,t("ALARM"),v],supply=v,ground=z,inputs=(2,),out=(4,),supplies=(3,5))
    tp(n+1,t("T"))
    tp(n+2,t("TEMP"))


def safeguards():
    sheet("Limit","Launch current and cold state",
          "Independent of the normal current veto    •    Opening PRE_LIMIT directly clears the captured stroke    •    No unqualified bypass")
    block("01    Precharge overcurrent", "Challenge by pulling the threshold low.",
          "A high trip resets the test latch through handover.", "No dependency on CPU interrupt or CAN.")
    div(31200,"BR_REF","PRE_REF","9K09","10K")
    # No shared new load on the fast current wire. R31202 terminates the new receiver.
    res(31202,"1K","BR_I","PRE_SENSE")
    res(31203,"1M","PRE_SENSE",S)
    fet(31200,"DIAG_N",G,"PRE_REF")
    chip(31200,"TLV3201AIDBVR",DBV,"OUT GND IN+ IN- VCC",
         ["PRE_TRIP",G,"PRE_SENSE","PRE_REF",S],supply=S,
         inputs=(3,4),out=(1,),supplies=(2,5),left=(3,4))
    res(31204,"10K","PRE_TRIP",S)
    invert(31201,("PRE_TRIP","LIMIT_LOW"),("DIAG_N","QUIET_N"),("BANK_FB","NO_K502"),
           ("P_BAD","P_TEMP_OK"),("N_BAD","N_TEMP_OK"),("DIAG_P","QUIET_P"))
    block("02    Positive test before clear","Apply DIAG_N then re-establish a low trip.", "No timer can substitute for the measured edge.")
    triples(31202,("NO_K502","EXPORT_MADE","NO_BANK","HANDOVER"),
            ("QUIET_N","QUIET_P","LIMIT_LOW","TEST_END"),
            ("TEST_END","TEST_START","POST_VALID","TEST_VALID"))
    two(31203,("HANDOVER","LIMIT_LOW","BELOW_OR_DONE"),op="32")
    two(31204,("BELOW_OR_DONE","CLK_RST_N","KEEP_LIMIT"),("ROLE_UNIQUE","CLIP_OK","SOURCES_OK"))
    dual(31205,("CLK_RST_N","DIAG_N","PRE_TRIP","TEST_START",X),
         ("KEEP_LIMIT","TEST_VALID","BR_CLEAR","PRE_LIMIT",X))
    tp(31200,"PRE_TRIP")
    tp(31201,"PRE_LIMIT")
    block("03    Local cold consent", "Pilot and member are opposite throws.",
          "An open pilot lead cannot become a follower.", "Test one independent jaw at a time.")
    external(31200,"MEMBER_OK","Pilot.NC","in","Physical member code, pilot must be low")
    res(31205,"10K","MEMBER_OK",G)
    chip(31206,"SN74LVC1G86DCKR",DCK5,"A B GND Y VCC",
         ["MEMBER_OK","PILOT_OK",G,"ROLE_UNIQUE",V],inputs=(1,2),out=(4,),supplies=(3,5))
    # Sample both selected states on cold consent and compare continuously.
    dual(31207,("CLK_RST_N","PILOT_OK","BR_CLEAR","WAS_PILOT","WAS_OTHER"),
         ("CLK_RST_N","MEMBER_OK","BR_CLEAR","WAS_NORMAL","WAS_STANDBY"))
    triples(31208,("PILOT_OK","WAS_PILOT","WAS_STANDBY","PILOT_HELD"),
            ("MEMBER_OK","WAS_OTHER","WAS_NORMAL","MEMBER_HELD"),
            ("ROLE_HELD_2","SOURCES_OK","PROBE_OK","FIELD_OK"))
    two(31209,("PILOT_HELD","MEMBER_HELD","ROLE_HELD_2"),op="32")
    external(31201,"CHECK_SEAT","Seat.NO","in","Both boot locks and source profile retention")
    res(31206,"10K","CHECK_SEAT",G)
    sheet("Consent","Source and cold energy proof","Both jaws require data and challenge edges    •    Cold voltage is independent of mechanical gaps")
    block("01    Physical custody","Local retention and expiration combine before PROOF.", "Latch a failure after the initial cold stroke.")
    triples(31210,("P_TEMP_OK","P_RECENT","P_WIT","P_VALID"),
            ("N_TEMP_OK","N_RECENT","N_WIT","N_VALID"),("P_VALID","N_VALID","CHECK_SEAT","CLIP_OK"))
    triples(31211,("FIELD_OK","PRE_LIMIT","RET_OK","PROOF_OK"),
            ("STORES_LOW","PADS_LOW","RAILS_OK","SAFE_OFF"))
    local(7608,"U31211.12","Both jaws, profile, return, precharge and challenge proof")
    local(7603,"U31211.6","Cold analog veto only. Service requires separate dead tests")
    block("02    Jaw sample expiry", "PULSE must advance after an actual jaw check.",
          "Independent DRDY watchdog expires on either level.", "49.5 ms nominal is a trial, verify latency.")
    for j,tag in enumerate("PN"):
        timer(31212+2*j,"DRDY_"+tag,tag+"_RECENT",4,"604K")
        timer(31213+2*j,"PULSE_"+tag,tag+"_WIT",4,"604K")
    block("03    Voltage before first stroke", "Threshold 10 mV after the 32.6 divider.",
          "No indication here proves a safe service bay.", "Reject saturation, open pickups and rebounding nodes.")
    div(31210,"BR_REF","V_COLD","249K","1K")
    div(31214,"BR_REF","V_PROBE","17K4","1K")
    # A wired pair per group, open collector outputs go low when any measured voltage is high.
    cmp4(31218,V,G,["VHV_A","V_COLD","VBUS_A","V_COLD","VLV_A","V_COLD","VPROT_A","V_PROBE"],
         ["STORES_LOW","STORES_LOW","PADS_LOW","PADS_LOW"])
    for j,s in enumerate(["STORES_LOW","PADS_LOW"]):
        res(31212+j,"10K",V,s)
    tp(31202,"V_COLD")


def field():
    for i in range(2):
        jaw(i)
    safeguards()
    air_and_clock()
    for i in range(3):
        probe(i)
    fronts()
    gaps()


def air_and_clock():
    sheet("Challenge","C3 line and contact challenge",
          "Arm after a live post and the first jaw update    •    Sample both quiescent and driven states    •    A missing cycle expires")
    block("01    Duct velocity and supply", "Measure actual branch velocity independently.",
          "10 kΩ over 15 kΩ attenuates the 5 V signal.", "FAN12 supplies motor and D6F sensor.")
    external(31300,"FAN12","B1402.1","out","W04 sensor after fan eFuse","off","12V / PGND")
    external(31301,"LOCAL_FLOW","B1402.2","in","D6F velocity output","open invalid","5V / PGND")
    external(31302,G,"B1402.3","return","Sensor return on motor domain","open","12V / PGND")
    div(31300,"LOCAL_FLOW","FLOW_DIV","10K","15K")
    cap(31300,"1n","FLOW_DIV")
    div(31302,"BR_REF","FLOW_MIN","10K","10K")
    div(31304,S,"FLOW_MAX","24K9","30K")
    cmp2(31300,S,G,"FLOW_MIN","FLOW_DIV","FLOW_DIV","FLOW_MAX","FLOW_OK","FLOW_OK")
    res(31306,"1K","FLOW_WET","FLOW_OK")
    local(1405,"R31306.1","Limited pull rail for velocity window")
    local(1406,"U31300.1","Measured duct velocity window")
    block("02    Local pulse source", "A short pulse follows the quiet snapshot.",
          "Four-wire pairs each drive one isolated transformer.", "CH_ACTIVE falls on a stalled source.")
    cap(31307,"10n","OSC_C")
    res(31307,"10K","OSC_O","OSC_C")
    for j,wire in enumerate(["PICK_DLY","RESET_DLY"]):
        res(31308+j,("1K","1K5")[j],"CYCLE",wire)
    add("C31308","220p 50V C0G","C0603C221J5GACTU","Capacitor_SMD:C_0603_1608Metric","Capacitor",
        "1 2",["PICK_DLY",G])
    cap(31309,"1n","RESET_DLY")
    invert(31301,("OSC_C","OSC_O"),("RESET_DLY","DRIVE_END"),("PICK_DLY","SAMPLE_N"),
           ("SAMPLE_N","SAMPLE"),("RAW_CHECK_N","RAW_CHECK"),("EQ_REQ","EQ_IDLE"))
    triples(31302,("POST_VALID","P_WIT","P_RECENT","START_SCAN"),
            ("START_SCAN","CLK_RST_N","OSC_O","CYCLE"),("CYCLE","DRIVE_END","CLK_RST_N","STRIKE"))
    timer(31303,"SAMPLE","CH_ACTIVE",2,"392K")
    tp(31300,"SAMPLE")
    tp(31301,"STRIKE")
    tp(31302,"CYCLE")
    block("03    Receiver and test supply", "Air-core winding around the actual conductor.",
          "Shared midpoint and two 16 mV comparators.", "Loss of line identity or valid pulse inhibits.")
    res(31310,"10R","FAN12","AC12",size="2512")
    for j,(a,b,r) in enumerate(zip(("V3V3_LOCAL","PICK_HI","PICK_M","PICK_LO"),
                                    ("PICK_HI","PICK_M","PICK_LO",G),("1K","10R","10R","1K"))):
        res(31311+j,r,a,b,size="0805")
        if j<3:
            cap(31311+j,"1u",b)
    tp(31303,"PICK_M")
    tp(31304,"AC12")
    tp(31305,"PICK_HI")
    tp(31306,"PICK_LO")
    block("04    Independent return and permit", "RET_OK requires A, W9601 and reference.",
          "No gap result from equal terminal voltages.", "R31319 stays absent pending physical evidence.")
    triples(31304,("AP2_Y","ARF_Y","BOND_Y","RET_OK"))
    local(7614,"U31304.12","Independent A seam, local bond and reference")
    veto(31306,"N_WIT START_SCAN POST_VALID CH_ACTIVE RAILS_OK RET_OK CLK_RST_N NRST","RAW_CHECK_N")
    res(31319,"0R","RAW_CHECK","PROBE_OK",omit=True,role="No permission without qualified pole / seam proof")
    res(31320,"10K","PROBE_OK",G)
    tp(31307,"RAW_CHECK")
    tp(31308,"PROBE_OK")


def probe(i):
    prefix,target=[("AP2","P2 A"),("BOND","W9601"),("ARF","C4 A")][i]
    t=lambda v:prefix+"_"+v
    if i%2==0:
        name=["Return","Reference"][i//2]
        title=["Independent P2 challenges","C4 reference integrity"][i//2]
        sheet(name,title,"Positive response requires current in the actual conductor    •    Negative response sees calibration only    •    A missing response denies")
    n=32000+10*i
    block(f"0{1+2*(i%2)}    {target}   /   T{n} and L{n}", "Q channels capture zero before the pulse.",
          "D channels capture sign at the delayed sample.", "Both signs or neither is invalid.")
    chip(n,"UCC27511DBVR",SOT+"SOT-23-6","VDD OUTH OUTL GND IN- IN+",
         ["AC12",t("HI"),t("LO"),G,G,"STRIKE"],supply="AC12",inputs=(5,6),out=(2,3),supplies=(1,4))
    cap(n+5,"10u","AC12",G,link="U"+str(n))
    res(n,"4R7",t("HI"),t("TX"),size="1206")
    res(n+1,"10R",t("LO"),t("TX"),size="1206")
    for j,(net,end,role) in enumerate([(t("TX"),f"T{n}.1","Primary high"),(G,f"C{n}.1","Primary block return"),
                                      (t("RX"),f"L{n}.1","Air core high"),("PICK_M",f"L{n}.2","Air core reference")]):
        external(n+j,net,end,"out" if j==0 else "in" if j==2 else "return",
                 target+" / "+role,"loss invalid","Isolated primary" if j<2 else "3V3 / PGND")
    res(n+2,"1K",t("RX"),t("S"),size="1206")
    add("C"+str(n+6),"330p 50V C0G","C0603C331J5GACTU","Capacitor_SMD:C_0603_1608Metric",
        "Capacitor","1 2",[t("S"),"PICK_M"])
    add("D"+str(n),"BAT54S","BAT54S,215",SOT+"SOT-23","BAT54S","A K MID",[G,V,t("S")],
        "Input excursion clamp, qualify leakage and rail injection")
    chip(n+1,"TLV3202AIDGKR",DGK,"Y1 IN1- IN1+ GND IN2+ IN2- Y2 VCC",
         [t("UP"),"PICK_HI",t("S"),G,"PICK_LO",t("S"),t("DN"),V],
         inputs=(2,3,5,6),out=(1,7),supplies=(4,8),left=(2,3,6,5))
    block(f"0{2+2*(i%2)}    {target}   /   sampled polarities", "A non-zero idle reading holds clear active.",
          "Only one polarity can survive the pair.", "Observe stale and stuck high separately.")
    dual(n+2,("CLK_RST_N",t("UP"),"CYCLE",X,t("Q1")),("CLK_RST_N",t("DN"),"CYCLE",X,t("Q2")))
    dual(n+3,(t("QUIET"),t("UP"),"SAMPLE",t("D1"),t("Z1")),
         (t("QUIET"),t("DN"),"SAMPLE",t("D2"),t("Z2")))
    triples(n+4,(t("Q1"),t("Q2"),"CLK_RST_N",t("QUIET")),
            (t("D1"),t("Z2"),"CH_ACTIVE",t("Y")),(t("D2"),t("Z1"),"CH_ACTIVE",t("N")))
    tp(n,t("S"))
    tp(n+1,t("N"))

def fronts():
    block("03    Main energy path","The pair is tested as an energy barrier.",
          "A welded single pole can escape this check.", "Require both independent gaps at service.")
    div(31400,V,"BAT_LO","10K5","10K")
    div(31402,V,"BAT_HI","10K","10K5")
    div(31404,V,"BAT_RUN","10K","30K")
    div(31406,"BR_REF","PROT_RUN","40K","10K")
    cmp4(31400,V,G,["BAT_LO","VRAW_A_IN","VRAW_A_IN","BAT_HI","BAT_RUN","VRAW_A_IN","PROT_RUN","VPROT_A"],
         ["BOTH_COLD","BOTH_COLD","BOTH_MADE","BOTH_MADE"])
    res(31408,"4K7",V,"BOTH_COLD")
    res(31409,"4K7",V,"BOTH_MADE")
    triples(31401,("BOTH_COLD","PADS_LOW","STORES_LOW","FRONT_OPEN"),
            ("BOTH_MADE","RAILS_OK","POST_VALID","FRONT_FB"))
    local(7640,"U31401.6","Positive BAT_RAW and PROT under load")
    local(7644,"U31401.12","Cold switched BAT_RAW within window and PROT low, pair only")
    tp(31400,"BOTH_COLD")
    tp(31401,"BOTH_MADE")


def gaps():
    sheet("TestWinding","Limited contact evidence   /   cold and initial current",
          "Both positive gaps required before BR_CLEAR    •    Positive arm currents precede match    •    Negative test currents follow arm release")
    block("01    Power measurements","Live 3V3 assertions only.",
          "A >0.625 V residual with a limited cold bias.", "Loss or missing proof cannot command a pole.")
    tags="L_BIAS B_BIAS L_PLUS B_PLUS L_MINUS B_MINUS D_REVERSE B_REVERSE L_LOAD B_LOAD EQ_REQ".split()
    for i,net in enumerate(tags[:8]):
        n=31700+i
        external(n,net,f"Power.J{n}.1","in","C3 measured "+net,route=f"C1-J{n}")
        res(n,"22K",net,G)
    block("02    Arm current history","A request never clocks a positive result.",
          "Only the actual positive arm pulse clocks it.", "A cancelled request clears its evidence.")
    dual(31700,("PRE_REQ",V,"L_PLUS","PRE_FB",X),("BANK_PRE_REQ",V,"B_PLUS","BANK_FB",X))
    local(7605,"U31700.5","Actual K401 arm current retained until PRE_REQ drops")
    local(7641,"U31700.9","Actual K502 arm current retained until BANK_PRE_REQ drops")
    two(31701,("L_BIAS","PRE_FB","MAIN_OPEN"),("B_BIAS","BANK_FB","PILOT_GAP"),
        ("PILOT_GAP","D504_OK","K_OUT_OPEN"),("B_BIAS","D504_OK","B_BEFORE"),op="32")
    two(31702,("L_BIAS","MAIN_FB","PRE_OPEN"),("B_BEFORE","K_OUT_FB","BANK_OPEN"),op="32")
    for n,end,purpose in [(7645,"U31701.3","K402 cold gap or prior positive K401 current"),
                          (7646,"U31702.3","K401 cold gap or loaded release and retained match"),
                          (7647,"U31701.8","K501 cold gap or tested pilot / follower handover"),
                          (7648,"U31702.6","K502 cold or follower qualification or loaded release")]:
        local(n,end,purpose)
    block("03    Follower equalisation","Require actual reverse gap then D504 reverse.",
          "One limited pulse from a higher running P1.", "Both normal FET drives remain mandatory.")
    div(31710,"BR_REF","EQ_LOW","13K3","10K")
    cmp2(31703,V,G,"EQ_LOW","VBUS_A","EQ_LOW","VBUS_A","EQ_V","EQ_V")
    res(31712,"10K",V,"EQ_V")
    triples(31704,("IDLE_LOW","BOTH_PAIRS","NOT_PILOT","EQ_FOLLOW"),
            ("EQ_FOLLOW","NOT_PILOT","B_GAP_SEEN","EQ_START"),
            ("EQ_PULSE","EQ_FOLLOW","EQ_V","EQ_REQ"))
    timer(31705,"EQ_START","EQ_PULSE",4,"604K",once=True)
    dual(31719,("EQ_REQ",V,"D_REVERSE","D_SEEN",X),("EQ_FOLLOW","EQ_V","B_REVERSE","B_GAP_SEEN",X))
    triples(31706,("EQ_REQ","D_REVERSE","D_SEEN","D504_OK"))
    local(7649,"U31706.12","Direct D504 reverse under actual limited follower equalisation")
    tp(31700,"EQ_PULSE")
    tp(31701,"EQ_START")
    sheet("TestExport","Loaded bypass test and retention",
          "K401 and K502 open under shunt test    •    Dwell with both residuals retained    •    Clear with command or match, even after handover")
    block("01    Guarded diagnostic loads","No extra path across either electronic pair.",
          "Pull down only the internal arm node.", "Q clears the burden after measured dwell.")
    two(31707,("MAIN_REQ","LOCAL_PRE_OK","L_KEEP"),("K_OUT_REQ","BANK_MATCH","B_KEEP"),
        ("MAIN_REQ","L_WAIT","L_LOAD"),("K_OUT_REQ","B_WAIT","B_LOAD"))
    dual(31718,("L_LOAD",V,"L_MINUS","L_NEG_EDGE",X),("B_LOAD",V,"B_MINUS","B_NEG_EDGE",X))
    two(31720,("L_NEG_EDGE","NO_PRE","L_RELEASED"),("B_NEG_EDGE","B_LOAD","B_RELEASED"))
    triples(31708,("L_KEEP","L_MINUS","L_RELEASED","L_CHECK"),("B_KEEP","B_MINUS","B_RELEASED","B_TEST"),
            ("B_TEST","EQ_IDLE","NO_BANK","B_CHECK"))
    for i,net in enumerate(tags[8:],8):
        n=31700+i
        external(n,net,f"Power.J{n}.1","out","C3 limited "+net,route=f"C1-J{n}")
    block("02    Continuous loaded dwell","40.96 ms winding, 3.46 s pilot or 16.5 ms follower.",
          "A returning step retriggers the whole dwell.", "No early removal or simple coil echo.")
    timer(31711,"L_CHECK","L_HOLD",4,"500K")
    timer(31712,"B_CHECK","B_LONG",7,"82K5")
    timer(31715,"B_CHECK","B_SHORT",4,"201K")
    two(31716,("B_LONG","PILOT_OK","B_PILOT"),("B_SHORT","NOT_PILOT","B_FOLLOW"))
    two(31717,("B_PILOT","B_FOLLOW","B_HOLD"),op="32")
    block("03    Measured make","Falling timer edge clocks the live sign.",
          "Agreement required throughout the dwell.", "C5 must hard-stop on lost retained evidence.")
    invert(31713,("L_HOLD","L_EDGE"),("B_HOLD","B_EDGE"),("LOAD_REQUEST","LOAD_IDLE"))
    dual(31714,("L_KEEP","L_CHECK","L_EDGE","MAIN_FB","L_WAIT"),
         ("B_KEEP","B_CHECK","B_EDGE","K_OUT_FB","B_WAIT"))
    local(7604,"U31714.5","Actual local match retained through K401 negative arm-load dwell")
    local(7606,"U31714.9","Both bank matches retained through K502 negative arm-load dwell")
    tp(31712,"L_CHECK")
    tp(31713,"B_CHECK")
