"""One electrically keyed clock, isolated CAN, dark end tests, two RUN paths on a shared floating rail."""
from circuit import *
from bias import fuse
from measure import reference


def capacitor(n, value, mpn, a, b):
    add("C"+str(n),value,mpn,"Capacitor_SMD:CP_Elec_6.3x5.8","Polar","POS NEG",[a,b])


def ec2(n, voltage, control, output, ret):
    chip(n,f"EC2SA-12S{voltage}N","C2:EC2SA","VIN- VIN+ CTRL NC VOUT+ VOUT- NC",
         [G,"LINK12",control,X,output,ret,X],ids=(1,2,3,5,6,7,8),left=(1,2,3),
         supply="LINK12",supplies=(1,2),src=(6,7),inputs=(3,))
    cap(n*10,"10u","LINK12")
    cap(n*10+1,"100n",output,ret,link="U"+str(n))


def optical(n, anode, cathode, wire):
    chip(n,"TLP2361(TPL,E",SO+"SO-5_4.4x3.6mm_P1.27mm","A K GND Y_N VCC",
         [anode,cathode,G,wire,V],ids=(1,3,4,5,6),left=(1,3),supplies=(4,6),out=(5,))
    res(n,"10K",V,wire)


def relay(n, drive, sink, a, b):
    add("K"+str(n),"VO14642AABTR","VO14642AABTR","Package_DIP:SMDIP-6_W7.62mm",
        "VO14642","LED+ LED- NC S1 NC S2",[drive,sink,X,a,X,b])


def tee(n,wire,peer,direction,role,domain="ISO5 / C4",remote=None):
    external(n,wire,peer,direction,role,"open invalid",domain,remote=remote)


def key_and_clock():
    sheet("Role","Role detection and protected serial links",
          "Both complementary key throws required    •    Keyed B end drives local S11 and S12 only    •    C4 floats from PGND")
    block("01    Twin positive key contacts","Separate cap-only cams. Logical pin 3 is NO.",
          "0101 is the key, 1010 a follower.", "Qualification must precede C1 excitation.")
    for i in range(2):
        x = "K"+str(i+1)
        m = "S"+str(9671+2*i)
        res(1879+i,"220R",S,x+"_WET",size="1206")
        external(1871+3*i,x+"_WET",m+".1","out","220Ω limited cap contact common","absent","5V / PGND")
        for j,label in enumerate(("NC","NO")):
            sig = x+"_"+label+"5"
            external(1872+3*i+j,sig,m+"."+str(2+j),"in","Cap plunger "+label,"low","5V / PGND")
            res(1871+i*2+j,"3K9",sig,G)
        schmitt(1871+i,x+"_NC5",x+"_NO5",x+"_NC",x+"_NO")
    and3(1873,"K1_NO","K2_NO","SOURCE_OK","KEY_HW")
    res(1875,"4K7","KEY_HW",G)
    tp(1873,"KEY_HW")
    block("02    Reference TX and loopback", "Clock never originates from a RUN receiver.",
          "RX always active. Cap folds Y / Z to A / B.", "Missing key or DE limit leaves transmitter off.")
    and3(1874,"KEY_HW","DE_REQ","CHAIN_HW","CLK_DE")
    chip(1801,"ISO1452DWR",DW,"VCC1 GND1 R RE_N DE D NC GND1 GND2 NC Y Z B A GND2 VCC2",
         [V,G,"CLK_RX",G,"CLK_DE","CLK_D",X,G,F,X,"TX_Y","TX_Z","CLK_B","CLK_A",F,I],
         inputs=(4,5,6,13,14),out=(3,11,12),supplies=(1,2,8,9,15,16))
    dec(1802,I,F,"U1801")
    cap(1803,"1u",I,F)
    for j,sig in enumerate(("DE_REQ","CLK_D","CLK_DE")):
        res(1876+j,"4K7",sig,G)
    tee(7411,"TX_Y","J9105B.S11","out","B only. No A-side mate")
    tee(7412,"TX_Z","J9105B.S12","out","B only. No A-side mate")
    tp(1805,"CLK_RX")
    tp(1806,"CLK_DE")
    tp(1807,"CLK_D")
    block("03    CAN FD", "Both 120 Ω loads are off-board.",
          "Default recessive. No transmission while probing.", "Check each live and dark common mode.")
    chip(707,"ISO1042DWR",DW,"VCC1 GND1 TXD NC RXD NC NC GND1 GND2 GND2 VCC2 CANL CANH NC GND2 VCC2",
         [V,G,"TX_SAFE",X,"FDCAN_RX",X,X,G,F,F,I,"CANL","CANH",X,F,I],
         inputs=(3,),out=(5,),io=(12,13),supplies=(1,2,8,9,10,11,15,16))
    dec(718,I,F,"U707")
    dec(719,I,F,"U707")
    cap(720,"1u",I,F)
    res(725,"10K","FDCAN_TX",V)
    res(729,"10K","TX_SAFE",V)
    tee(7402,"CANL","Tee.S2","both","Continuous CAN L trunk")
    tee(7403,"CANH","Tee.S1","both","Continuous CAN H trunk")
    tp(7407,"FDCAN_RX")
    tp(7408,"TX_SAFE")
    tp(7409,"FDCAN_TX")

    sheet("Floating","Isolated communications power and C1 proof",
          "Tests use the existing isolated communications rail    •    No station-to-station positive supply    •    Require a separate P2 test")
    block("01    Local field side", "EC2SA pin 3 open is ON. Pins 5 and 8 float.",
          "Verify 400 µF maximum and dynamic load.", "C4 has no connection to PGND or PE.")
    fuse(1801,"1 A","0467001.NR",W,"LINK12")
    ec2(1811,"05",X,I,F)
    res(1811,"110R",I,F,size="2512")
    for j in (1812,1813):
        capacitor(j,"150u 10V","EEE-FK1A151P",I,F)
    for j in (1801,1802):
        ref = f"J{j}"
        name = "A" if j==1801 else "B"
        wires = ["REF_TEST","CLK_A","CLK_B",F]
        add(ref,"C3 cup "+name,"Four wire lands","C2:Clock4","Clock4",
            "C1 C2 C3 C4",wires,fit="LAND")
        for k,wire in enumerate(wires,1):
            pad = f"{ref}.{k}"
            terminals[pad] = [pad,wire,f"Cup.{ref}.C{k}",wire,"C2-"+pad,"HOLD","ISO5 / C4",
                              "both","open invalid","Continuous C3 clock contact "+name,"C3"]
    block("02    C1 and supply challenge","330 Ω only at source and inverter.",
          "Check open, valid, open before accepting.", "A second reference can conceal a broken C4.")
    res(1812,"470R","KEY_HW","KREF_LED")
    relay(1812,"KREF_LED",G,"REF_LIMIT",I)
    res(1813,"330R","REF_LIMIT","REF_TEST",size="1206")
    for i,(source,low,high) in enumerate([(I,"107K","125K"),("REF_TEST","42K5","62K5")]):
        p = "ISO" if not i else "C1"
        div(1820+i*4,source,p+"_UV",low,"10K",F)
        div(1822+i*4,source,p+"_OV",high,"10K",F)
        power_window(1814+i,I,F,p+"_UV",p+"_OV","WINDOW_ISO","TLV6700DDCR")
    block("03    Link receipt", "Either voltage window pulls WINDOW_ISO low.",
          "The local receiver must fail low with the LED off.", "No current returns through the signal harness.")
    res(1828,"47K",I,"WINDOW_ISO")
    fet(1814,"WINDOW_ISO",F,"LINK_K")
    res(1829,"470R",I,"LINK_A")
    add("U1816","VO617A-4","VO617A-4","Package_DIP:DIP-4_W7.62mm","VO617A",
        "A K E C",["LINK_A","LINK_K","LINK_OK",V])
    res(1830,"4K7","LINK_OK",G)
    tp(1814,"LINK_OK")
    tp(1815,"CLK_RX")
    tp(1816,G)


def probes():
    sheet("Probes","Cold termination challenge",
          "Clock driver disabled and CAN recessive    •    Test CAN then clock, requiring open / valid / open per pair")
    for j,(cmd,other,x,y) in enumerate([("PROBE_CAN","CLOCK_IDLE","CANH","CANL"),
                                         ("PROBE_CLOCK","CAN_IDLE","CLK_A","CLK_B")]):
        block("0"+str(j+1)+("    CAN termination" if j==0 else "    Clock termination"),
              "Both NO contacts select one pair only.", "Interlock requests in hardware. Check for welds.",
              "Coil return isolated from test and traffic nets.")
        r = 1840+j
        en, coil = f"TEST{j}",f"PROBE_K{j}"
        and3(r,"KEY_HW",cmd,other,en)
        res(r,"4K7",cmd,G)
        res(r+2,"10K",en,G)
        fet(r,en,G,coil)
        diode(r,S,coil)
        add(f"K{r}","G6K-2F-Y DC5","G6K-2F-Y DC5","Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y",
            "G6K","COIL+ NC1 COM1 NO1 NO2 COM2 NC2 COIL-",[S,X,"P_PLUS",x,y,"P_MINUS",X,coil])
        tp(r,en)
    block("03    Floating resistance window", "75 Ω per side, 0.25 W minimum trial.",
          "Use two separate input dividers per channel.", "Low receipt alone never proves power continuity.")
    res(1844,"75R",I,"P_PLUS",size="1206")
    res(1845,"75R","P_MINUS",F,size="1206")
    for j,(name,a,b,value) in enumerate([("P_LP","P_PLUS",F,"40K2"),("P_LN","P_MINUS",I,"40K2"),
                                         ("P_HP","P_MINUS",I,"28K"),("P_HN","P_PLUS",F,"28K")]):
        div(18460+j*2,a,name,"10K",value,b)
    cmp2(1842,I,F,"P_LN","P_LP","P_HN","P_HP","P_WINDOW","P_WINDOW","TLV1702DGKR")
    res(1846,"47K",I,"P_WINDOW")
    fet(1842,"P_WINDOW",F,"TEST_SINK")
    res(1847,"1K3",I,"TEST_LED")
    optical(1848,"TEST_LED","TEST_SINK","PROBE_NOK")
    tp(1848,"PROBE_NOK")


def pulse(j):
    name = "A" if j==0 else "B"
    def sig(s):
        return "P"+name+"_"+s
    post = "S"+str(3+2*j)
    ret = "S"+str(4+2*j)
    base = 2600+100*j
    supply,ground,control = "RUN15","RUN_RET","RUN_OFF"
    sheet("Run"+name, "RUN "+name+"   /   "+post+" forward and "+ret+" return",
          "Series LED receives on every station    •    Keyed injection only    •    Both logic and 15 V domains must fail dark")
    if j==0:
        block("01    Shared floating RUN supply", "Open CTRL is on. Hard key pulls it low.",
              "One source feeds separately gated S3 and S5.", "Check both dark returns and forbidden overlap.")
        ec2(base,"15",control,supply,ground)
        res(base,"10K","LINK12",control)
        fet(base,"KEY_HW",G,control)
        res(base+1,"1K",supply,ground,size="2512")
        capacitor(base+2,"47u 25V","EEE-FK1E470P",supply,ground)
    else:
        block("01    Separate launch", "U2600 also supplies channel A.",
              "Distinct sinks and series arms. No PGND tie.", "A return bridge can cause coincident receipts.")
        tp(2704,"RUN15")
        tp(2705,"RUN_RET")
    and3(base+1,"KEY_HW","REQUEST_"+name,"RUN_CHAIN",sig("FIRE"))
    res(base+2,"4K7","REQUEST_"+name,G)
    res(base+3,"4K7",sig("FIRE"),G)
    block("02    Keyed driver", "Off means no low-side drive even with 15 V live.",
          "Require actual 14.22 to 15.78 V during pulses.", "1.82 kΩ needs ±0.2% including temperature.")
    chip(2607+j,"UCC5350SBDR",S8,"VCC1 IN+ IN- GND1 VCC2 OUTH OUTL VEE2",
         [V,sig("FIRE"),G,G,supply,sig("HI"),sig("LO"),ground],inputs=(2,3),
         out=(6,7),supplies=(1,4,5,8))
    dec(base+4,supply,ground,f"U{2607+j}")
    cap(base+5,"1u",supply,ground)
    res(base+4,"10R",sig("HI"),sig("G"))
    res(base+5,"10R",sig("LO"),sig("G"))
    res(base+6,"100K",sig("G"),ground)
    fet(base+1,sig("G"),ground,ret+"_T","2N7002-7-F")
    diode(base,sig("BLOCK"),supply)
    res(base+7,"1K82",sig("BLOCK"),post+"_B",precision=True,size="0805")
    block("03    Series receipt", "Do not bridge a dark LED. High or low DC expires.",
          "Separate hardware expiry backs the pair decoder.", "The external witness is slower than the FPGA lease.")
    tee(base+11,post+"_B","J9105B."+post,"in","Upstream series LED",name+" loop",
        remote="RUN_"+name+"_P")
    tee(base+12,post+"_A","J9105A."+post,"out","Downstream series LED",name+" loop",
        remote="RUN_"+name+"_P")
    tee(base+13,ret+"_T","Tee."+ret,"in","Continuous return to isolated sink",name+" loop",
        remote="RUN_"+name+"_N")
    optical(90112+6*j,post+"_B",post+"_A","RUN_"+name+"_NRX")
    timer(base+9,"RUN_"+name+"_NRX","RECENT_"+name,3,"169K")
    tp(base+1,"RUN_"+name+"_NRX")
    tp(base+2,"RECENT_"+name)
    tp(base+3,sig("FIRE"))


def health():
    sheet("Ends","Series stop and two-pole excitation",
          "Both poles disconnected when unkeyed    •    Health S7 has two local normally open stops    •    S9 mechanical contacts belong to C3")
    block("01    Two independent stops", "Each isolated switch must interrupt S7 by itself.",
          "Before enrollment, challenge via PRE then BANK.", "Read the actual outage and return at the key.")
    tee(90061,"HEALTH_IN","Latch.S7_A","out","Downstream to second panel latch","S7 floating")
    tee(90062,"HEALTH_OUT","Latch.S7_B","in","Upstream from first panel latch","S7 floating")
    for j in range(2):
        n=90013+j
        en = "HEALTH_A" if not j else "HEALTH_B"
        res(n,"820R",S,"LED_"+en)
        res(n+10,"4K7",en,G)
        fet(n,en,G,"SINK_"+en)
        relay(n,"LED_"+en,"SINK_"+en,"HEALTH_IN" if not j else "HEALTH_M","HEALTH_M" if not j else "HEALTH_OUT")
    tp(90013,"HEALTH_A")
    tp(90014,"HEALTH_B")
    block("02    Keyed injector contacts", "S7 and S9 connect before the local latch contacts.",
          "Return legs reach C4 only through selected poles.", "Four independent LED resistors. No tie to PGND.")
    fet(90059,"KEY_HW",G,"ENDS_K")
    for j,(pin,a,b,net) in enumerate([("S7","HEALTH_V","S7_T","HEALTH_F_B"),("S8",F,"S8_T","HEALTH_R"),
                                       ("S9","DOCK_V","S9_T","DOCK_F_B"),("S10",F,"S10_T","DOCK_R")]):
        n=90070+j
        res(n,"820R",S,"LIGHT_"+pin)
        relay(n,"LIGHT_"+pin,"ENDS_K",a,b)
        tee(n,b,"Tee."+pin,"out" if not j%2 else "return","Key-side sense before latch",
            "Floating field",remote=net)
    block("03    Two 1 mA test sources", "D9010 subtracts 2.5 V from ISO5.",
          "1 to 4 divider sets a 500 mV source drop.", "Validate PMOS compliance and loop stability.")
    add("D9010","LM4040B25IDBZR","LM4040B25IDBZR",SOT+"SOT-23","LM4040",
        "K A NC",[I,"END_LOW",X])
    res(90100,"3K3","END_LOW",F)
    div(90101,I,"END_SET","10K","40K","END_LOW")
    chip(9010,"OPA2333AIDGKR",DGK,"OUT1 IN1- IN1+ V- IN2+ IN2- OUT2 V+",
         ["H_SERVO","H_FB","END_SET",F,"END_SET","D_FB","D_SERVO",I],
         supply=I,ground=F,inputs=(2,3,5,6),out=(1,7),supplies=(4,8))
    for j,(tag,sig) in enumerate([("H","HEALTH_V"),("D","DOCK_V")]):
        n=90103+j*4
        res(n,"500R",I,tag+"_S",precision=True)
        res(n+1,"1K",tag+"_SERVO",tag+"_G")
        res(n+2,"10K",tag+"_S",tag+"_FB")
        cap(n,"1n",tag+"_SERVO",tag+"_FB")
        fet(n,tag+"_G",tag+"_S",sig,"BSS84-7-F")

    sheet("Witness","Independent dark and powered codes",
          "Open, short and out-of-band results veto    •    S7 transfer is timed and one way    •    S9 remains required throughout")
    block("01    Local 2.5 V field reference", "No window output crosses the isolation barrier.",
          "S9 sensed through 1 MΩ total.", "Thresholds apply only with verified excitation.")
    reference(9011,I,F,"END_REF")
    res(90120,"1R1","END_REF","END_ESR")
    cap(90120,"4u7","END_ESR",F)
    div(90121,"DOCK_V","DOCK_HALF","499K","499K",F)
    for j,(name,val) in enumerate([("H_LO","2K5"),("H_HI","417R"),("D_LO","6K39"),
                                   ("D_HI","3K89"),("A_LO","101K"),("A_HI","23K3")]):
        div(90123+2*j,"END_REF",name,val,"10K",F)
    block("02    Four physical windows", "Dark 2.0 to 2.4 V. Active 0.225 to 0.750 V.",
          "Span is valid only during timed acquisition.", "Dock 3.05 to 3.60 V without interruption.")
    for j,(pos,neg) in enumerate([(("H_LO","H_HI"),("A_LO","A_HI")),
                                    (("D_LO","D_HI"),("A_LO","H_HI"))]):
        u,v = ("DARK","POWERED") if j==0 else ("SEAT","SPAN")
        a,b = ("HEALTH_V","HEALTH_V") if j==0 else ("DOCK_HALF","HEALTH_V")
        cmp4(9012+j,I,F,[pos[0],a,a,pos[1],neg[0],b,b,neg[1]], [u,u,v,v])
    for j,wire in enumerate(("DARK","POWERED","SEAT","SPAN")):
        res(90140+j,"10K",I,wire)
        fet(90140+j,wire,F,wire+"_K")
    block("03    Isolated observations", "Require separate low and high challenges.",
          "Confirm thermal LED current and dark defaults.", "A substituted code can still look plausible.")
    for j,wire in enumerate(("DARK","POWERED","SEAT","SPAN")):
        res(90150+j,"1K3",I,wire+"_A")
        optical(90200+j,wire+"_A",wire+"_K",wire+"_N")
    res(90160,"1K","ACTIVE_RAW","S7_ACTIVE",role="Limit SI/SISPI contention during configuration")
    tp(90160,"S7_ACTIVE")


def links():
    key_and_clock()
    probes()
    pulse(0)
    pulse(1)
    health()
