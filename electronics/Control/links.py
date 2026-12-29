"""Keyed clock, CAN, one passive interlock and one maintained load command."""
from circuit import *


def relay(n, drive, sink, a, b):
    add("K"+str(n),"VO14642AABTR","VO14642AABTR","Package_DIP:SMDIP-6_W7.62mm",
        "VO14642","LED+ LED- NC S1 NC S2",[drive,sink,X,a,X,b])


def tee(n,wire,peer,direction,role,domain="Signal / PGND",remote=None):
    external(n,wire,peer,direction,role,"open invalid",domain,remote=remote)


def key_and_clock():
    sheet("Role","Role detection and shared-return links",
          "Both complementary key throws required    •    Keyed B end drives local S11 and S12 only    •    C1 and C4 unused")
    block("01    Twin positive key contacts","Separate cap-only cams. Logical pin 3 is NO.",
          "0101 is the key, 1010 a follower.", "No excitation on C1 or C4.")
    for i in range(2):
        x = "K"+str(i+1)
        m = "S"+str(9671+2*i)
        res(1879+i,"220R",V,x+"_WET",size="1206")
        external(1871+3*i,x+"_WET",m+".1","out","220Ω limited cap contact common","absent","3V3 / PGND")
        for j,label in enumerate(("NC","NO")):
            sig = x+"_"+label
            external(1872+3*i+j,sig,m+"."+str(2+j),"in","Cap plunger "+label,"low","3V3 / PGND")
            res(1871+i*2+j,"2K2",sig,G)
    res(1875,"4K7","KEY_HW",G)
    tp(1873,"KEY_HW")
    block("02    Reference TX and loopback", "Keep phase timing independent of load enable.",
          "RX always active. Cap folds Y / Z to A / B.", "Missing key or DE limit leaves transmitter off.")
    # TI SLLSEY3E, D package (not DGS). Tie both supply and both return pins.
    chip(1801,"THVD1452DR",SO+"SOIC-14_3.9x8.7mm_P1.27mm","NC R RE_N DE D GND GND NC Y Z B A VCC VCC",
         [X,"CLK_RX",G,"CLK_DE","CLK_D",G,G,X,"TX_Y","TX_Z","CLK_B","CLK_A",V,V],
         inputs=(3,4,5,11,12),out=(2,9,10),supplies=(6,7,13,14))
    for j,sig in enumerate(("CLK_D","CLK_DE"),1):
        res(1876+j,"4K7",sig,G)
    tee(7411,"TX_Y","JB9105.S11","out","B only. No A-side mate")
    tee(7412,"TX_Z","JB9105.S12","out","B only. No A-side mate")
    tp(1805,"CLK_RX")
    tp(1806,"CLK_DE")
    tp(1807,"CLK_D")
    block("03    CAN FD", "Both 120 Ω loads are off-board.",
          "TX defaults recessive during reset.", "Check each live and dark common mode.")
    # TCAN1042HGV-Q1 pin 5 is VIO. VCC uses the existing 5 V buck.
    chip(707,"TCAN1042HGVDRQ1",S8,"TXD GND VCC RXD VIO CANL CANH STB",
         ["FDCAN_TX",G,S,"FDCAN_RX",V,"CANL","CANH",G],
         inputs=(1,8),out=(4,),io=(6,7),supplies=(2,3,5),supply=S)
    dec(718,V,G,"U707")
    res(725,"10K","FDCAN_TX",V)
    tee(7402,"CANL","Tee.S2","both","Continuous CAN L trunk")
    tee(7403,"CANH","Tee.S1","both","Continuous CAN H trunk")
    tp(7407,"FDCAN_RX")
    tp(7409,"FDCAN_TX")

    # The two unused conductors are passive through-copper only. The frozen
    # inverter's 330 ohm resistor floats. No connection to a station ground.
    for j in (1801,1802):
        ref = f"J{j}"
        name = "A" if j==1801 else "B"
        wires = ["REF_TEST","CLK_A","CLK_B",F]
        add(ref,"C3 cup "+name,"Four wire lands","C2:Clock4","Clock4",
            "C1 C2 C3 C4",wires,fit="LAND")
        for k,wire in enumerate(wires,1):
            pad = f"{ref}.{k}"
            terminals[pad] = [pad,wire,f"Cup.{ref}.C{k}",wire,"C2-"+pad,"HOLD",
                              "Spare / floating" if k in (1,4) else "Signal / PGND",
                              "both","open invalid","Continuous C3 clock contact "+name,"C3"]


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
    block("03    End loop to ADC", "Ratiometric input. Read PC3 after settling.",
          "2.20 kΩ at far end. Open pulls full scale.", "PB15 must fall on stale or invalid data.")
    res(90100,"806R",V,"END_SENSE")
    res(90101,"1K","END_SENSE","END_ADC")
    cap(9012,"10n","END_ADC")
    res(90104,"4K7","INTERLOCK_OK",G)
    tp(90101,"END_SENSE")
    tp(90102,"INTERLOCK_OK")


def links():
    key_and_clock()
    load_and_interlock()
