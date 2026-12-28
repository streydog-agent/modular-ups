"""Guarded output poles, independent transistor barriers and two-end control of coils."""
from circuit import *


def relay(n, force, dest, role):
    add("K"+str(n),"G9EJH-1-P-E DC12","G9EJH-1-P-E DC12","C1:G9EJH_1_P_E","G9EJH",
        "POS NEG COIL+ COIL-",[force,dest,"DC_COIL",role+"_K"],role+" contact, no mirror",left=(1,3))


def clamp(n,top,bottom):
    # Series forward diode and reverse TVS. Local to coil, separate from either bus.
    node=f"CLAMP{n}"
    add("D"+str(n),"S1M","S1M-13-F","Diode_SMD:D_SMA","Diode","K A",[node,bottom])
    add("D"+str(n+1),"SMAJ15A","SMAJ15A-13-F","Diode_SMD:D_SMA","Diode","K A",[node,top],
        "Reverse coil clamp. Verify stored energy and release at temperature")


def positive(n,command,out):
    gate_pin=out+"_G"
    add("Q"+str(n),"DMP6023LE","DMP6023LE-13",SOT+"SOT-223-3_TabPin2","DMP6023LE",
        "G D S",[gate_pin,out,"ACT12"],inputs=(1,),left=(1,))
    res(n*10,"4K7","ACT12",gate_pin)
    res(n*10+1,"1K",gate_pin,out+"_D")
    fet(n+1,command,G,out+"_D","2N7002-7-F")
    down(n*10+2,command)


def sink(n,command,top,bottom):
    # UCC27511 drives a true 12 V gate. Do not rate a partially enhanced logic FET.
    a=f"HIGH{n}"
    b=f"LOW{n}"
    g=f"GATE{n}"
    chip(n,"UCC27511DBVR",SOT+"SOT-23-6","VDD OUTH OUTL GND IN- IN+",
         ["ACT12",a,b,G,G,command],supply="ACT12",inputs=(5,6),out=(2,3),supplies=(1,4))
    res(n*10,"47R",a,g)
    res(n*10+1,"47R",b,g)
    down(n*10+2,g,"100K")
    down(n*10+3,command)
    add("Q"+str(n),"BSC035N10NS5","BSC035N10NS5ATMA1",
        "Package_SON:Infineon_PG-TDSON-8_6.15x5.15mm","OptiMOS","S S S G D",[G,G,G,g,bottom],inputs=(4,))
    clamp(n*10,top,bottom)


def array(n,key,names):
    # TI SLRS066D sections 5–9. Keep OUT7 unused. COM before separate
    # high-side gates. Local diodes provide a loop even when a high side opens.
    gates=[command for command,name in names]
    ends=[name+"_K" for command,name in names]
    rail="COM_"+key
    nodes=[*gates,*([G]*(8-len(gates))),rail,*([X]*(7-len(gates))),*ends[::-1]]
    chip(n,"TPL7407LPWR",SO+"TSSOP-16_4.4x5mm_P0.65mm",
         "IN1 IN2 IN3 IN4 IN5 IN6 IN7 GND COM OUT7 OUT6 OUT5 OUT4 OUT3 OUT2 OUT1",
         nodes,"Low-side array "+key+". Verify COM below 0.5 V per µs",
         supply=rail,inputs=range(1,8),supplies=(8,9),drain=range(10,17))
    add("D"+str(n),"SMBJ8.0A","SMBJ8.0A-E3/52","Diode_SMD:D_SMB","Diode","K A",
        [rail,"ACT12"],"Series COM reverse-voltage limit. NOT a rail shunt")
    highcap(n+100000,rail,link=f"U{n}")
    # Independent series return for both DC coils when the positive feed drops.
    ret="FLY_"+key
    add("D"+str(n+5),"SMBJ8.0A","SMBJ8.0A-E3/52","Diode_SMD:D_SMB","Diode","K A",
        [ret,"DC_COIL"],"Local return with positive supply off")
    for i,(command,name) in enumerate(names):
        down(n*10+i,command)
        top=name+"_H" if "_" in name else ret
        add("D"+str(10*n+i),"S1M","S1M-13-F","Diode_SMD:D_SMA","Diode","K A",
            [top,name+"_K"],"Diode at winding. Release and minimum parting require new tests")


def photo(n,cmd,ab,cd,*,normally_closed):
    name="AQY410EHAX" if normally_closed else "AQY210EHAX"
    sig=f"LED{n}"
    add("U"+str(n),name,name,"Package_DIP:SMDIP-4_W9.53mm",name,"A K SW1 SW2",[sig,sig+"_K",ab,cd],
        "NC appliance drain" if normally_closed else "NO sense lead only")
    res(n,"560R",S,sig)
    fet(n+100000,cmd,G,sig+"_K")
    down(n*10,cmd)


def dock():
    sheet("Dock","Poles, dedicated interrupt and appliance discharge",
          "K2101 is the positive pole, K2102 the negative    •    K2401 is separate from both    •    Never use a shared sense return on INV48_N")
    block("01    Poles before conversion","M4 switched feed, flexible conductors.",
          "K2401 leads 7 and 8. Verify exact fit.",
          "No manufacturer mirror contacts.")
    relay(2101,"LOAD_F","LOAD_P","POS")
    relay(2102,"INV48_N",G,"NEG")
    add("K2401","G9EN-1-UVD DC12","G9EN-1-UVD DC12","","G9EN","T1 T2 COIL+ COIL-",
        "LOAD_P FEED_P DC_COIL FEED_K","Dedicated DC interrupt, no auxiliary contact",
        ids=(1,2,7,8),left=(1,7))
    tp(2401,"LOAD_P")
    tp(2402,"FEED_P")
    tp(2403,"INV_C")
    block("02    Limited feed","Make through K2402 and both pulse arms.",
          "K2403 requires two independent gap channels.",
          "No single-arm pulse rating is assumed.")
    relay(2402,"INV_C","PRE_P_INV","PRE")
    relay(2403,"INV_C","INV48_P","MAIN")
    for n,value,mpn,first,last in [(2401,"20R","20R00","PRE_P_INV","PRE_R"),
                                    (2404,"20R","20R00","PRE_R","INV48_P"),
                                    (2402,"910R","910R0","INV48_P","DRAIN1"),
                                    (2403,"910R","910R0","INV48_P","DRAIN2")]:
        res_land="Package_TO_SOT_THT:TO-247-2_Vertical"
        add("R"+str(n),value+" 100W","LTO100F"+mpn+"FTE3",res_land,"Resistor","1 2",[first,last],
            "Isolated thermal interface and pulse qualification required")
    tp(2404,"PRE_R")
    tp(2405,"INV48_P")
    tp(2406,"INV48_N")
    block("03    Normally closed drains","Dissipation stays entirely at the input pins.",
          "Either dark path discharges externally.",
          "No claim about the internal HV store.")
    for i,key in enumerate("AB"):
        cmd="DRAIN_OFF_"+key
        and3(2420+i,"DC_ARM_"+key,"RELEASE_"+key,"CLEAR_"+key,cmd)
        photo(98712+i,cmd,"DRAIN"+str(i+1),"BLEED_TEST" if not i else "INV48_N",normally_closed=True)
    tp(2407,"DRAIN1")
    tp(2408,"DRAIN2")

    sheet("Opposed","Two independently controlled bidirectional barriers",
          "Keep source islands separated    •    Each ON path includes two antiparallel body-diode groups    •    No hot interrupt credit")
    for j,key in enumerate("AB"):
        n=2430+j
        feed,dest=[("FEED_P","BETWEEN"),("BETWEEN","INV_C")][j]
        block(f"0{j*2+1}    Isolated driver {key}","Three-wire enable with low default.",
              "Effective VDDM to VDDH capacitance ratio",
              "at least 3 across the operating envelope.")
        src,mid,hi,gate_net,en,px=[key+"_"+v for v in ("SRC","MID","HIGH","DRV","EN","PX")]
        hold(90001+5*j,"Q_ARM_"+key,en,"Open hard enable, no powered barrier")
        res(2430+j,"20K",px,G)
        chip(n,"TPSI3052QDWZRQ1","C1:DWZ0008A","EN PXFR VDDP VSSP VSSS VDDM VDDH VDRV",
             [en,px,V,G,src,mid,hi,gate_net],inputs=(1,),supplies=(3,4),out=(8,),src=(6,7))
        cap(n*10,"4u7",V,link="U"+str(n))
        for k in (1,2):
            cap(n*10+k,"10u",hi,mid,link="U"+str(n))
            cap(n*10+k+2,"47u",mid,src,link="U"+str(n))
        for k in range(4):
            res(n*10+k,"2R2",gate_net,key+"_G"+str(k))
            res(n*10+k+4,"402K",key+"_G"+str(k),src)
        block(f"0{j*2+2}    Bank {key}","Tab = drain, land 9.",
              "Two parallel members each direction.",
              "Check VGS and turn-off at both gates.")
        for k in range(4):
            add("Q"+str(98705+j*4+k),"IPT015N10N5","IPT015N10N5ATMA1","C4:PG_HSOF8","IPT015",
                "G S S S S S S S D_TAB",[key+"_G"+str(k),*([src]*7),feed if k<2 else dest],
                inputs=(1,),left=(1,2,3,4))
        add("D"+str(2430+j),"SMCJ54CA","SMCJ54CA-E3/57T","Diode_SMD:D_SMC",
            "BidirTVS","T1 T2",[feed,dest],"Trial clamp. Verify energy and overshoot with lead L")
        tp(2430+j,src)

    sheet("Actuators","DC coil commands and clamping",
          "Common positive disconnect and separately gated sinks    •    Clamp each winding locally    •    Loss of coil voltage invalidates the powered S7 state")
    block("01    Positive disconnect","F2402 ahead of all actuator paths.",
          "Check real release before opening under load.",
          "Coil feed fault drops both arms.")
    fuse12(2402,2,W,"ACT12")
    cap(2440,"10u","ACT12")
    div(2440,"ACT12","COIL_U","261K","10K")
    div(2442,"ACT12","COIL_O","316K","10K")
    power_window(2441,V,G,"COIL_U","COIL_O","COILS_OK")
    pull(2444,"COILS_OK",val="3K3")
    positive(2442,"DC_DEMAND","DC_COIL")
    for j,(key,ports) in enumerate([("A",[("POS_GO","POS"),("PRE_GO","PRE")]),
                                     ("B",[("NEG_GO","NEG"),("MAIN_GO","MAIN")])]):
        block(f"0{j+2}    Small windings "+key,"No common sink for A and B.",
              "Flyback on each coil. OUT3 to OUT7 unused.",
              "Verify real release under load.")
        array(2450+j,key,ports)
    block("04    Interrupt","Dedicated drive and Zener clamp.",
          "Confirm actual parting after release.",
          "Positive pole follows negative challenge.")
    sink(2452,"FEED_GO","DC_COIL","FEED_K")
    triples(2455,("DC_DEMAND","N_ISOLATED","NEG_TESTED","POS_GO"),
            ("DC_DEMAND","END_B","CLEAR_B","NEG_GO"),
            ("DC_DEMAND","GAPS_HELD","FEED_REQ","FEED_GO"))
    tp(2455,"DC_COIL")


def matched():
    for j,key in enumerate("AB"):
        n=2700+20*j
        base="GAP_"+key
        sheet("Match"+key,"Isolated precharge residual   /   channel "+key,
              "Separate Kelvin route across the bypass    •    High side returns only to INV48_P    •    Never bridge K2102 or supply a charge path around either electronic barrier")
        block("01    Normally open sense","Enable only after independent proof of K2402.",
              "Low leakage limiter during large differential.",
              "Test open, reverse and welded sensing contact.")
        photo(n,"SENSE_"+key,"INV_C",base+"_PICK",normally_closed=False)
        res(n+1,"110K",base+"_PICK",base+"_MID",precision=True,size="0805")
        res(n+2,"110K",base+"_MID",base+"_DIV",precision=True,size="0805")
        res(n+3,"1M",base+"_DIV","INV48_P",precision=True)
        add("D"+str(n),"BAV199","BAV199,215",SOT+"SOT-23","BAV199",
            "A1 K2 K1_A2",["INV48_P","INV48_P",base+"_DIV"],"Antiparallel pair in one package")
        cap(n,"22p",base+"_DIV","INV48_P")
        isolated_voltage(n+1,base,base+"_DIV","INV48_P","GAP_DIAG")
        if not j:
            pull(2718,"GAP_DIAG",val="3K3")
        block("02    Positive signed window","G = 2 / 1.22 at the actual bypass pads.",
              "Open sense reads near zero and must fail.",
              "Verify ±10 mV including drift and dynamic error.")
        div(n+4,"REF3",base+"_HALF","10K","10K")
        buffer(n+2,base+"_HALF",base+"_REF")
        diff(n+3,base+"_P",base+"_M",base+"_REF",base+"_V")
        div(n+6,"REF3",base+"_LO","9K76","10K")
        div(n+8,"REF3",base+"_HI","12K7","16K")
        cmp2(n+4,S,G,base+"_LO",base+"_V",base+"_V",base+"_HI","MATCH_"+key,"MATCH_"+key)
        pull(n+10,"MATCH_"+key,val="3K3")
        tp(n,base+"_V")
        block("03    Uninterrupted dwell","Qualified positive window drives MR directly.",
              "CT via 100 kΩ to VDD, 180 to 420 ms.",
              "Loss before MAIN_REQ immediately rejects.")
        and3(n+5,"SENSE_ENABLE","PIN_LIVE","Q_ARM_"+key,"SENSE_"+key)
        and3(n+6,"MATCH_"+key,"SENSE_"+key,"GAP_DIAG","DWELL_"+key)
        chip(n+7,"TPS3808G33DBVR",SOT+"SOT-23-6","RESET_N GND MR_N CT SENSE VDD",
             ["STABLE_"+key,G,"DWELL_"+key,"CT_"+key,V,V],
             inputs=(3,5),supplies=(2,6),drain=(1,))
        res(n+11,"100K",V,"CT_"+key)
        pull(n+12,"STABLE_"+key)
        # DIV7 one-shot. Worst-case 5.1 percent trial remains below 3.8 s.
        timer(n+8,"PRE_TOKEN","TIME_"+key,7,"85K6",once=True)
        tp(n+1,"MATCH_"+key)
        tp(n+2,"STABLE_"+key)
        tp(n+3,"TIME_"+key)

    contact_tests()
    bypass()
    sheet("Transfer","One-shot precharge and bypass handover",
          "Any missing pickup or late bypass removes both drive paths    •    Never release the temporary resistor branch by elapsed time alone")
    block("01    Zero demand before entry","Check both load poles and every DC gap.",
          "No output from an existing high PRE_REQ.",
          "Hold feed proof through operation.")
    allof(2780,"OFF_ONLY POLES_OPEN PIN_DEAD","COLD_OK")
    triples(2782,("DC_DEMAND","FEED_OK","CLEAR_A","Q_ARM_A"),
            ("DC_DEMAND","FEED_OK","CLEAR_B","Q_ARM_B"),
            ("FEED_OK","PAIR_PROOF","NO_MAIN","PRE_CLEAR"))
    allof(2783,"PRE_CLEAR GAPS_HELD PIN_DEAD PRE_UNUSED","PRE_D")
    dual(2785,("POR_A",V,"PRE_TOKEN",X,"PRE_UNUSED"),
         ("FEED_OK","PRE_D","PRE_REQ","PRE_TOKEN",X))
    block("02    First matching edge","Neither comparator can energize K2403 alone.",
          "Hold a valid command through contact travel.",
          "Live dwell and polarity required at pickup.")
    allof(2786,"PRE_TOKEN PRE_REQ TIME_A TIME_B FEED_OK PAIR_PROOF","PRE_GO")
    allof(2788,"PRE_GO STABLE_A STABLE_B DWELL_A DWELL_B PIN_LIVE GAPS_HELD","TRANSFER_D")
    dff(2790,"TRANSFER_D","MAIN_REQ","FEED_OK","MATCH_HELD")
    and3(2791,"MATCH_HELD","MAIN_REQ","FEED_OK","MAIN_GO")
    allof(2792,"MAIN_GO BYPASS_OK NO_PRE PIN_LIVE RESIDUAL_OK","DC_READY")
    block("03    Expiry and retention","PRE_TOKEN cannot re-trigger after a break.",
          "During transfer the timer and feed stay valid.",
          "By timeout the bypass must be proved made.")
    dual(2793,("POR_A",V,"TIME_A",X,"BEFORE_A"),
         ("POR_B",V,"TIME_B",X,"BEFORE_B"))
    two(2794,("BEFORE_A","TIME_A","LAUNCH_A"),("BEFORE_B","TIME_B","LAUNCH_B"),
        ("LAUNCH_A","MATCHED","IN_TIME_A"),("LAUNCH_B","MATCHED","IN_TIME_B"),op="32")
    allof(2795,"IN_TIME_A IN_TIME_B POLE_TIME BYPASS_TIME RETAINED","DC_SAFE")
    tp(2793,"TRANSFER_D")
    tp(2794,"PRE_TOKEN")
    tp(2795,"DC_READY")
    sheet("Retention","No reconnection after a lost proof",
          "Once a monitored stage has become true it must remain true    •    Loss withdraws both paths    •    Positive reset only at cold POR")
    keep=["DC_DEMAND","FEED_OK","PAIR_PROOF","MAIN_GO","DC_READY","ON_LIVE"]
    for j in range(2):
        names=keep[4*j:4*j+4]
        block("0"+str(j+1)+"    "+["DC sequence","Manual switch"][j],"Before the first edge the state is unused.",
              "After the edge the real input must persist.",
              "Verify asynchronous clear and timing hazards.")
        for k in range(len(names)//2):
            dual(2900+10*j+k,*[("POR_"+"AB"[k],V,src,X,src+"_NEW") for src in names[2*k:2*k+2]])
        two(2902+10*j,*[(src,src+"_NEW",src+"_HELD") for src in names],op="32")
    block("03    Loss latch","Also disconnect when an operator restarts,",
          "the switch opens or an observed feed falls.",
          "A new successful cold start is compulsory.")
    allof(2920," ".join(v+"_HELD" for v in keep),"RETAINED")
    tp(2920,"RETAINED")


def delay(n,enable,out,*,long=False):
    pin=out+"_CT" if long else X
    chip(n,"TPS3808G33DBVR",SOT+"SOT-23-6","RESET_N GND MR_N CT SENSE VDD",
         [out,G,enable,pin,V,V],inputs=(3,5),supplies=(2,6),drain=(1,))
    if long:
        res(n*10+1,"100K",V,pin)
    pull(n*10,out)


def contact_tests():
    sheet("ContactTests","Negative pickup and temporary challenge",
          "No operating path across K2102    •    Two normally open series probes, both removed before positive pickup    •    Require high, low and high again")
    block("01    Low-energy challenge","Use only with both positive breaks open.",
          "A resistive, capacitive or foreign return",
          "can invalidate the current comparison.")
    res(2740,"100K","REF3","N_FORCE",precision=True)
    res(2741,"24K9","N_FORCE","N_SERIES",precision=True,size="1206")
    res(2742,"24K9","N_SERIES","N_GUARDED",precision=True,size="1206")
    photo(2743,"N_INSERT_1","N_GUARDED","N_CHALLENGE",normally_closed=False)
    photo(2744,"N_INSERT_2","N_CHALLENGE","INV48_N",normally_closed=False)
    add("D2740","BAV199","BAV199,215",SOT+"SOT-23","BAV199","A1 K2 K1_A2",
        [G,S,"N_FORCE"],"Limit exceptional pickup current at the logic boundary")
    tp(2740,"N_FORCE")
    block("02    Negative qualification","Initial high with both probes selected.",
          "Then require low after actual coil drive.",
          "High again with both probes withdrawn.")
    div(2745,"REF3","N_LO","10K","10K")
    div(2747,"REF3","N_HI","2K","10K")
    cmp2(2745,S,G,"N_FORCE","N_LO","N_HI","N_FORCE","N_CLOSED","N_ISOLATED")
    pull(2749,"N_CLOSED",val="3K3")
    pull(2750,"N_ISOLATED",val="3K3")
    triples(2746,("NOT_TESTED","POS_OPEN","NO_FEED","N_INSERT_1"),
            ("NOT_TESTED","FEED_OPEN","NO_PRE","N_INSERT_2"),
            ("N_INSERT_1","N_INSERT_2","N_CLOSED","N_ACTIVE"))
    gate(2747,"N_ACTIVE","NEG_GO","N_CHECK")
    delay(2748,"N_CHECK","N_SETTLED")
    dff(2749,V,"N_SETTLED","DC_DEMAND","NEG_TESTED","NOT_TESTED")
    block("03    Positive gap witness","After negative pickup, challenge the two",
          "parallel precharge paths with a low voltage.",
          "Both appliance drains remain closed.")
    photo(2751,"PRE_PROBE","C_INJECT","INV_C",normally_closed=False)
    # A reverse diode protects the 5 V node even with a shorted probe switch.
    diode(2751,"C_BLOCK",S)
    res(2752,"10K","C_BLOCK","C_INJECT",size="1206")
    allof(2752,"POS_GO POS_HIGH FEED_OPEN BEFORE_TEST NO_FEED","PRE_PROBE")
    gate(2753,"PRE_PROBE","C_ABOVE","C_TEST_HIGH")
    delay(2754,"C_TEST_HIGH","C_TEST_END")
    dff(2755,V,"C_TEST_END","POS_GO","C_TESTED","BEFORE_TEST")
    tp(2751,"C_INJECT")
    block("04    Decay before feed","Stored response must fall again.",
          "Require low-high-low and both arm defaults.",
          "No proof inferred from equal voltages.")
    allof(2756,"C_TESTED C_LOW FEED_OPEN POS_HIGH N_ISOLATED NO_PRE NO_MAIN","GAPS_VALID")
    dff(2757,"GAPS_VALID","FEED_REQ","POS_GO","GAPS_HELD")
    timer(2758,"DC_DEMAND","POLE_START",6,"95K3",once=True)
    dff(2759,V,"POLE_START","POR_A",X,"BEFORE_POLES")
    two(2760,("BEFORE_POLES","POLE_START","IN_POLE_TIME"),
        ("IN_POLE_TIME","FEED_OK","POLE_TIME"),op="32")
    tp(2760,"GAPS_VALID")
    tp(2761,"NEG_TESTED")

    sheet("Pickups","Upstream pole pickups and isolated appliance voltage",
          "Vary the positive test before permitting FEED    •    Only the isolated receiver references both appliance pins    •    A failed-open pickup must deny command")
    block("01    Local references","1.58 V near-zero screen.",
          "43.4 V running threshold trial.",
          "Independent detection of both states.")
    # Retain only the former shared references used by U2776/U2777 and the gap channels.
    div(3060,"REF3","BASE_HALF","10K","10K")
    buffer(3060,"BASE_HALF","HALF_REF")
    div(3062,"REF3","DEAD_LO","10K4","10K")
    div(3064,"REF3","DEAD_HI","10K","10K4")
    div(3068,"REF3","CLIP_HI","10K","40K")
    tp(3143,"HALF_REF")
    div(2761,"REF3","CONTACT_HIGH","4K53","10K")
    div(2763,"REF3","CONTACT_LOW","390K","10K")
    for j,(name,node,low,high) in enumerate([("POS","LOAD_P","POS_OPEN","POS_HIGH"),
                                             ("FEED","FEED_P","FEED_OPEN","FEED_WINDOW"),
                                             ("CUT","INV_C","C_LOW","PAIR_PROOF")]):
        n=2770+j
        if j==1:
            block("02    Feed and transistors","Divider returns are local to P2.",
                  "No current pickup to INV48_N.",
                  "Check D504 and every welded path.")
        res(10*n,"100K",node,name+"_T",precision=True,size="0805")
        div(10*n+1,name+"_T",name+"_V","100K","10K")
        cmp2(n,S,G,name+"_V","CONTACT_LOW","CONTACT_HIGH",name+"_V",low,high)
        pull(10*n+3,low,val="3K3")
        pull(10*n+4,high,val="3K3")
        tp(n,name+"_V")
    cmp2(2773,S,G,"CONTACT_LOW","CUT_V","CONTACT_LOW","POS_V","C_ABOVE","POS_ABOVE")
    pull(2773,"C_ABOVE",val="3K3")
    pull(2774,"POS_ABOVE",val="3K3")
    block("03    Isolated DC pins","Voltage ratio 67.445. Sense path ends",
          "on the appliance, never across K2102.",
          "Check large transient exposure.")
    res(2775,"100K","INV48_P","OEM_T",precision=True,size="0805")
    div(2776,"OEM_T","OEM_DIV","100K","3K01","INV48_N")
    isolated_voltage(2775,"OEM","OEM_DIV","INV48_N","GAP_DIAG")
    block("04    Actual pole and voltage logic","Disallow known high pins before contact test.",
          "Require actual voltage above alarm.",
          "Recheck low margin across all corners.")
    half(2776,"OEM_P","OEM_M","PIN_V")
    div(2778,"REF3","OEM_MIN","3K83","10K")
    cmp4(2777,S,G,["DEAD_LO","PIN_V","PIN_V","DEAD_HI","OEM_MIN","PIN_V","PIN_V","CLIP_HI"],
         ["PIN_DEAD","PIN_DEAD","PIN_LIVE","PIN_LIVE"])
    pull(2780,"PIN_DEAD",val="3K3")
    pull(2781,"PIN_LIVE",val="3K3")
    allof(2778,"POS_OPEN FEED_OPEN C_LOW N_ISOLATED N_INSERT_1 N_INSERT_2","POLES_OPEN")
    and3(2779,"POS_HIGH","FEED_WINDOW","FEED_GO","FEED_OK")
    tp(2775,"PIN_V")
    tp(2776,"POS_ABOVE")


def bypass():
    sheet("Bypass","Loaded bypass and drain challenge",
          "Reapply one real bleed after K2402 release    •    Latch only a small residual with confirmed drain current    •    Never claim internal HV discharge")
    block("01    Witness the test load","During the test only drain A is closed.",
          "The added burden is on the appliance side.",
          "Verify optocoupler current at both extremes.")
    res(2805,"68R1","BLEED_TEST","INV48_N",size="2512")
    res(2806,"150R","BLEED_TEST","BLEED_LED",size="1206")
    add("U2796","VO617A-4","VO617A-4","Package_DIP:DIP-4_W7.62mm","VO617A","A K E C",
        ["BLEED_LED","INV48_N",G,"BLEED_DARK"],"Positive drain current test")
    pull(2807,"BLEED_DARK")
    inv(2797,"BLEED_DARK","BLEED_LIT")
    two(2798,("PRE_REQ","BYPASS_OK","RELEASE_A"),("PRE_REQ","MAIN_GO","RELEASE_B"),
        ("PRE_GO","MAIN_GO","SENSE_ENABLE"),op="32")
    tp(2796,"BLEED_LIT")
    block("02    Both polarities","About 426 mV true residual limit during",
          "drain proof and run. Lower positive window",
          "is required separately at first transfer.")
    div(2808,"REF3","POST_MIN","27K4","10K")
    div(2815,"REF3","POST_MAX","10K","27K4")
    cmp4(2799,S,G,["POST_MIN","GAP_A_V","GAP_A_V","POST_MAX","POST_MIN","GAP_B_V","GAP_B_V","POST_MAX"],
         ["RESIDUAL_OK"]*4)
    pull(2817,"RESIDUAL_OK",val="3K3")
    allof(2821,"NO_PRE MAIN_GO PIN_LIVE RESIDUAL_OK SENSE_A SENSE_B","MATCHED")
    and3(2822,"MATCHED","BLEED_LIT","OFF_ONLY","LOAD_TEST")
    block("03    Dwell and timeout","TP must remain valid through 180 to 420 ms.",
          "If the load test never finishes, release all",
          "contacts and require another cold cycle.")
    delay(2824,"LOAD_TEST","LOAD_TESTED",long=True)
    dff(2825,V,"LOAD_TESTED","MAIN_GO","BYPASS_OK")
    timer(2826,"MAIN_GO","MAIN_START",6,"121K",once=True)
    dff(2827,V,"MAIN_START","POR_B",X,"BEFORE_MAIN")
    two(2828,("MAIN_START","BEFORE_MAIN","MAIN_TIME"),("MAIN_TIME","DC_READY","BYPASS_TIME"),op="32")
    tp(8824,"LOAD_TEST")
    tp(8825,"BYPASS_OK")
    tp(8826,"MAIN_START")
