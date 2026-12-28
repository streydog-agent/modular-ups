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
    sheet("Consent","Pilot assignment and battery monitoring",
          "One physical pilot token    •    Both jaw streams must advance    •    P2 and station thermal chain stay independent")
    block("01    Complementary roles","Both pilot contacts are sampled on BR_CLEAR.",
          "A missing or duplicate role denies permission.", "Leader and pilot are independent assignments.")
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
    block("02    Physical custody","Local retention and expiration combine before PROOF.", "Latch a failure after the initial cold stroke.")
    invert(31201,("P_BAD","P_TEMP_OK"),("N_BAD","N_TEMP_OK"),("LOAD_REQUEST","LOAD_IDLE"))
    two(31204,("ROLE_UNIQUE","CLIP_OK","SOURCES_OK"))
    triples(31210,("P_TEMP_OK","P_RECENT","P_WIT","P_VALID"),
            ("N_TEMP_OK","N_RECENT","N_WIT","N_VALID"),("P_VALID","N_VALID","CHECK_SEAT","CLIP_OK"))
    triples(31211,("FIELD_OK","RAILS_OK","RET_OK","PROOF_OK"))
    local(7608,"U31211.12","Both jaws, retained role, return and challenge")
    block("03    Jaw sample expiry", "PULSE must advance after an actual jaw check.",
          "Independent DRDY watchdog expires on either level.", "49.5 ms nominal is a trial, verify latency.")
    for j,tag in enumerate("PN"):
        timer(31212+2*j,"DRDY_"+tag,tag+"_RECENT",4,"604K")
        timer(31213+2*j,"PULSE_"+tag,tag+"_WIT",4,"604K")


def field():
    for i in range(2):
        jaw(i)
    safeguards()
    air_and_clock()
    for i in range(3):
        probe(i)


def air_and_clock():
    sheet("Challenge","C3 line and contact challenge",
          "Arm after AUX_HOLD and the first jaw update    •    Sample both quiescent and driven states    •    A missing cycle expires")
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
           ("SAMPLE_N","SAMPLE"),("RAW_CHECK_N","RAW_CHECK"))
    triples(31302,("AUX_HOLD","P_WIT","P_RECENT","START_SCAN"),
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
    veto(31306,"N_WIT START_SCAN AUX_HOLD CH_ACTIVE RAILS_OK RET_OK CLK_RST_N NRST","RAW_CHECK_N")
    res(31319,"0R","RAW_CHECK","PROBE_OK",omit=True,role="No permission without qualified return evidence")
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
