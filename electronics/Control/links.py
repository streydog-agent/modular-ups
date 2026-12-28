"""Keyed clock, CAN, one passive interlock and one maintained load command."""
from circuit import *
from bias import fuse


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
    block("02    Reference TX and loopback", "Keep phase timing independent of load enable.",
          "RX always active. Cap folds Y / Z to A / B.", "Missing key or DE limit leaves transmitter off.")
    and3(1874,"KEY_HW","DE_REQ","CHAIN_HW","CLK_DE")
    chip(1801,"ISO1452DWR",DW,"VCC1 GND1 R RE_N DE D NC GND1 GND2 NC Y Z B A GND2 VCC2",
         [V,G,"CLK_RX",G,"CLK_DE","CLK_D",X,G,F,X,"TX_Y","TX_Z","CLK_B","CLK_A",F,I],
         inputs=(4,5,6,13,14),out=(3,11,12),supplies=(1,2,8,9,15,16))
    dec(1802,I,F,"U1801")
    cap(1803,"1u",I,F)
    for j,sig in enumerate(("DE_REQ","CLK_D","CLK_DE")):
        res(1876+j,"4K7",sig,G)
    tee(7411,"TX_Y","JB9105.S11","out","B only. No A-side mate")
    tee(7412,"TX_Z","JB9105.S12","out","B only. No A-side mate")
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


def load_and_interlock():
    sheet("Load","Keyed load request and passive interlock",
          "Followers pass both pairs through C3    •    All four station taps float when unkeyed    •    Never hot-mate the chain")
    block("01    Maintained 5 V request", "K2601 and K2602 open together on disable.",
          "R2607 limits a short even if both contacts stick.", "S4 returns only to the keyed source.")
    res(2602,"4K7","LOAD_REQUEST",G)
    res(2603,"4K7","LOAD_DRIVE",G)
    fet(2601,"LOAD_DRIVE",G,"LOAD_K")
    res(2607,"510R",S,"LOAD_LIMIT",size="1206")
    for n,pin,net,src,pad in [(2601,"S3","LOAD_EN","LOAD_LIMIT",2611),(2602,"S4","LOAD_RET",G,2613)]:
        res(n+10,"560R",S,"LIGHT_"+pin)
        relay(n,"LIGHT_"+pin,"LOAD_K",src,pin+"_T")
        tee(pad,pin+"_T","Tee."+pin,"return" if src==G else "out","Floating inverter LED pair",
            "Keyed load",remote=net)
    tp(2601,"LOAD_REQUEST")
    tp(2602,"LOAD_DRIVE")
    block("02    Passive chain continuity", "Key enables both sense poles before enrollment.",
          "Series contacts in C3. Remote 2.20 kΩ end code.", "S8 has no local return at an unkeyed station.")
    fet(90059,"KEY_HW",G,"ENDS_K")
    for n,pin,src,net in [(90070,"S7","END_SENSE","INTERLOCK_B"),(90071,"S8",G,"INTERLOCK_R")]:
        res(n,"560R",S,"LIGHT_"+pin)
        relay(n,"LIGHT_"+pin,"ENDS_K",src,pin+"_T")
        tee(n,pin+"_T","Tee."+pin,"return" if src==G else "out","Before passive latch contacts",
            "Keyed interlock",remote=net)
    block("03    Open or short inhibits", "45 to 55% of 5 V. Pull up to 3V3 only.",
          "2.20 kΩ loop gives 2.5 V, about 1.14 mA.", "This reports continuity, never AC state.")
    res(90100,"2K2",S,"END_SENSE")
    res(90101,"10K",S,"END_HI")
    res(90102,"2K2","END_HI","END_LO")
    res(90103,"10K","END_LO",G)
    cmp2(9012,S,G,"END_LO","END_SENSE","END_SENSE","END_HI","INTERLOCK_OK","INTERLOCK_OK")
    res(90104,"4K7",V,"INTERLOCK_OK")
    tp(90101,"END_SENSE")
    tp(90102,"INTERLOCK_OK")


def links():
    key_and_clock()
    probes()
    load_and_interlock()
