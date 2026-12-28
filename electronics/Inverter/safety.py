"""Positive safety conditions. Physical absences and reset state are part of the design."""
from circuit import *


def rails():
    sheet("Supervision","Actual supply checks and held reset",
          "Open-drain windows precede local operation    •    Either missing converter invalidates S7    •    A software reset cannot re-arm an occupied endpoint")
    block("01    Local rail windows","TPS3700 checks both sides at each load.",
          "Use independent 0.4 V internal references.",
          "PG signals are additional evidence only.")
    for n,(rail,low,high) in enumerate([(W,"267K","316K"),(S,"107K","121K"),(V,"68K1","76K8")],2540):
        uv,ov=f"UV_{rail}",f"OV_{rail}"
        div(10*n,rail,uv,low,"10K")
        div(10*n+2,rail,ov,high,"10K")
        power_window(n,V,G,uv,ov,"LOCAL_OK")
    pull(2543,"LOCAL_OK",val="3K3")
    block("02    Floating field window","Low or high isolated supply turns off the LED.",
          "The optocoupler output is absent on lost power.",
          "No P2 bond to the field side.")
    div(2544,I,"FIELD_U","105K","10K",F)
    div(2546,I,"FIELD_O","124K","10K",F)
    power_window(2544,I,F,"FIELD_U","FIELD_O","FIELD_ENABLE")
    res(2548,"10K",I,"FIELD_ENABLE")
    fet(2544,"FIELD_ENABLE",F,"FIELD_K")
    res(2549,"536R",I,"FIELD_LED")
    add("U2545","VO617A-4","VO617A-4","Package_DIP:DIP-4_W7.62mm","VO617A","A K E C",
        ["FIELD_LED","FIELD_K",G,"FIELD_FAIL"],"Floating field power only")
    pull(2550,"FIELD_FAIL")
    inv(2546,"FIELD_FAIL","FIELD_OK")
    block("03    Independent histories","POR_A and POR_B clear history only on 3.3 V loss.",
          "NRST does not clear either used latch.",
          "Check minimum reset width and ordering.")
    for i,signal_name in enumerate(["POR_A","POR_B","NRST"]):
        n=2550+i
        # Physical reset and SWD remain additional sinks. CT open = 20 ms.
        chip(n,"TPS3808G33DBVR",SOT+"SOT-23-6","RESET_N GND MR_N CT SENSE VDD",
             [signal_name,G,V,X if i<2 else "RST_CT",V,V],inputs=(3,5),supplies=(2,6),drain=(1,))
        if i<2:
            pull(n+1,signal_name)
        tp(n,signal_name)
    cap(2553,"10n","RST_CT")
    fet(2550,"RESET_REQ",G,"NRST")
    chip(2553,"SN74LVC1G17DCKR",DCK5,"NC A GND Y VCC",[X,"B0_PG",G,"B0_OK",V],
         inputs=(2,),out=(4,),supplies=(3,5))
    allof(2554,"B0_OK B1_PG LOCAL_OK FIELD_OK REF_OK NRST POR_A POR_B","RAILS_OK")


def cooling():
    sheet("Cooling","Fan, tachometer and actual through-flow",
          "Guarded 12 V motor and independent return probe    •    Air movement is required as well as speed    •    Do not combine OEM and DC airflow")
    block("01    Motor protection","Fan at full speed on open PWM, verify actual part.",
          "TPS26600 latch. 1 A nominal via 12 kΩ.",
          "RTN stays local to the eFuse.")
    chip(2560,"TPS26600PWPR",SO+"HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask2.66x2.46mm",
         "IN IN UVLO NC OVP MODE SHDN RTN GND IMON ILIM DVDT NC FLT_N OUT OUT EP",
         [W,W,"FRTN",X,"FRTN","FMODE","FAN_EN","FRTN",G,X,"FLIM","FDV",X,"FAN_GUARD","FAN12","FAN12","FRTN"],
         supply=W,inputs=(3,5,6,7),supplies=(1,2,9),drain=(14,),src=(15,))
    res(2560,"12K","FLIM","FRTN")
    res(2561,"402K","FMODE","FRTN")
    cap(2561,"10n","FDV","FRTN")
    cap(2562,"1u","FAN12")
    res(2562,"1K",S,"FAN_EN")
    down(2563,"FAN_EN")
    pull(2564,"FAN_GUARD")
    add("B2560","9GA0412P6G001","9GA0412P6G001","","Motor","RD BK YE BR",
        ["FAN12",G,"FAN_TACH",X],"Four factory leads. Confirm colors and idle at exact suffix",
        ids=("RD","BK","YE","BR"),drain=("YE",),supplies=("RD","BK"))
    block("02    Recent movement","PA15 reads the open collector tachometer.",
          "Reset the expiry only from actual edges.",
          "Block a lost, high or grounded lead.")
    pull(2565,"FAN_TACH",val="4K7")
    res(2566,"1K","FAN_TACH","TACH_IN")
    cap(2566,"1n","TACH_IN")
    chip(2567,"SN74LVC1G17DCKR",DCK5,"NC A GND Y VCC",[X,"TACH_IN",G,"RPM",V],
         inputs=(2,),out=(4,),supplies=(3,5))
    timer(2568,"RPM","RECENT_RPM",4,"154K")
    allof(2570,"RECENT_RPM FAN_GUARD FLOW_OK","AIR_OK")
    tp(2567,"RPM")
    tp(2568,"RECENT_RPM")
    block("03    Actual return velocity","Independent D6F-W04A1, 10 kΩ load.",
          "Area and duct profile require calibration.",
          "No credit before blocked-duct qualification.")
    fuse12(2561,1,W,"FLOW12")
    add("U2572","D6F-W04A1","D6F-W04A1","","D6F_W","VCC VOUT GND",
        ["FLOW12","RETURN",G],"Duct velocity, factory cable",supplies=(1,3),out=(2,))
    dec(2572,"FLOW12",G)
    div(25720,"RETURN","RETURN_V","5K","5K")
    cmp2(2574,S,G,"VEL_LO","RETURN_V","RETURN_V","VEL_HI","FLOW_OK","FLOW_OK")
    tp(2572,"RETURN_V")
    div(2571,"REF3","VEL_LO","23K2","10K")
    div(2573,"REF3","VEL_HI","1K65","10K")
    pull(2575,"FLOW_OK",val="3K3")

    sheet("Temperature","Independent thermal withdrawal",
          "Fail if open, shorted or hot    •    These are actual local thermistors, never direct electrical contact to a live bus or mains conductor")
    block("01    Shared temperature limits","10 kΩ at 25°C. B25/50 trial 3380 K.",
          "About 74°C nominal trip at 0.17 of V3V3.",
          "Verify mounting, lag, hot spots and calibration.")
    div(2580,V,"HOT_LIMIT","48K7","10K")
    div(2582,V,"LOSS_LIMIT","261R","10K")
    pull(2584,"HOT_OK",val="3K3")
    tp(2584,"HOT_OK")
    for i,role in enumerate(["Opposed A","Opposed B","Bank vent area","F2101 lead","Precharge arms",
                             "K2401 lug","AC contact group","Breaker ambient","OEM air intake"]):
        n=2585+i
        if i%3==0:
            block(f"0{2+i//3}    "+["DC sinks and bank","Input and dock","Guarded AC"][i//3],
                  *[f"TH{n+j}   "+r for j,r in enumerate(
                      [["Opposed A","Opposed B","Bank vent area"],["Collector link","Precharge arms","K2401 lug"],
                       ["AC relays","Breaker","OEM intake"]][i//3])])
        v="TEMP"+str(n)
        res(n,"10K",V,v,precision=True)
        add("TH"+str(n),"10K NTC","NCP18XH103F03RB","Resistor_SMD:R_0603_1608Metric",
            "NTC","1 2",[v,G],role)
        cap(n*10,"10n",v)
        if i%2:
            prev="TEMP"+str(n-1)
            cmp4(n,S,G,["HOT_LIMIT",prev,prev,"LOSS_LIMIT","HOT_LIMIT",v,v,"LOSS_LIMIT"],["HOT_OK"]*4)
        elif i==8:
            cmp2(n,S,G,"HOT_LIMIT",v,v,"LOSS_LIMIT","HOT_OK","HOT_OK")
        tp(n,v)


def run_channels():
    sheet("Watch","Two progress strobes and pulse receivers",
          "External limits are fallback timeouts only    •    U2202 must also verify width, phase, sequence, CAN freshness and watchdog service on actual execution")
    for j,key in enumerate("AB"):
        n=2600+10*j
        block(f"0{1+j}    Channel {key}","WATCH expiry 256 µs nominal.",
              "RUN expiry 1730.56 µs nominal.",
              "End of optical pulse is a positive edge.")
        inv(n+2,"PULSE_"+key,"FALL_"+key)
        # Non-retriggerable wide outer pulse envelope. Time the end at the rising edge.
        timer(n+3,"FALL_"+key,"MIN_"+key,0,"402K" if j==0 else "487K",once=True)
        timer(n+4,"FALL_"+key,"MAX_"+key,0,"649K" if j==0 else "750K",once=True)
        inv(n+5,"MIN_"+key,"LONG_"+key)
        and3(n+6,"MAX_"+key,"LONG_"+key,"PULSE_"+"BA"[j],"WIDTH_"+key)
        dff(n+7,"WIDTH_"+key,"PULSE_"+key,"NRST","SHAPE_"+key)
        tp(n,"PROGRESS_"+key)
    block("03    External expiry limits","Four separate timers outside U2202.",
          "No periodic output from a peripheral may",
          "substitute for a renewed execution witness.")
    for j,key in enumerate("AB"):
        n=2600+10*j
        timer(n,"WATCH_"+key,"PROGRESS_"+key,2,"200K")
        timer(n+1,"PULSE_"+key,"RECENT_"+key,3,"169K")
    sheet("Appointment","Ordering and local actions",
          "Keep AC consent separate from cold reset, DC request and keyed RUN    •    Prior operator state cannot re-arm an occupied module")
    block("01    Order and non-overlap","B starts within the A post-pulse window.",
          "Hold an error until power-up qualification.",
          "The CPU must check exact 10 and 12 µs widths.")
    timer(2620,"PULSE_A","B_EARLY",1,"95K3",once=True)
    timer(2621,"PULSE_A","B_LATE",1,"178K",once=True)
    inv(2622,"B_EARLY","B_OPEN")
    triples(2623,("B_OPEN","B_LATE","PULSE_A","ORDER_D"),
            ("ORDERED","RECENT_B","SHAPE_B","RUN_FB_B"),
            ("RECENT_A","SHAPE_A","SEPARATE","RUN_FB_A"))
    dff(2624,"ORDER_D","FALL_B","NRST","ORDERED")
    gate(2625,"PULSE_A","PULSE_B","SEPARATE",either=True)
    tp(2620,"RUN_FB_A")
    tp(2621,"RUN_FB_B")
    block("02    Operator switches","Independent NO contacts and low defaults.",
          "Reset is a veto, never a re-arm.",
          "AC consent needs its own new edge.")
    for j,name in enumerate(["START_REQ","RESET_REQ","AC_CONSENT"]):
        n=2630+j
        signal(n,"ZBE101","W_"+name,name+"_KEY",ids=(13,14),pads="NO1 NO2",role=name)
        res(n*10,"1K",S,"W_"+name)
        down(n*10+1,name+"_KEY","2K2")
        cap(n,"100n",name+"_KEY")
        chip(n,"SN74LVC1G17DCKR",DCK5,"NC A GND Y VCC",[X,name+"_KEY",G,name,V],
             inputs=(2,),out=(4,),supplies=(3,5))
    block("03    Captive appliance and identity","Dedicated two-terminal coded bracket.",
          "No inferred DIP or serial identity.",
          "Use separate hands-on inspection before service.")
    add("S90009","D2F-01F-D3","D2F-01F-D3","","CradleKey","COM NC NO",["KEY_W",X,"KEY_RAW"],
        "Local retained appliance tongue. Terminal identity by function",ids=("COM","NC","NO"))
    res(2633,"1K",S,"KEY_W")
    down(2634,"KEY_RAW","2K2")
    chip(2633,"SN74LVC1G17DCKR",DCK5,"NC A GND Y VCC",[X,"KEY_RAW",G,"KEY_OK",V],
         inputs=(2,),out=(4,),supplies=(3,5))
    res(2635,"10K","REF3","TAG_V",precision=True)
    add("R2636","6K81 0.1%","RT0805BRD076K81L","","Resistor","1 2",["TAG_V",G],
        "Fixed to mechanically coded appliance cradle. No OEM modification")
    div(2637,"REF3","TAG_LO","15K4","10K")
    div(2639,"REF3","TAG_HI","14K","10K")
    cmp2(2635,S,G,"TAG_LO","TAG_V","TAG_V","TAG_HI","PROFILE_OK","PROFILE_OK")
    pull(2641,"PROFILE_OK",val="3K3")
    tp(2635,"TAG_V")


def permission():
    sheet("Consent","Dominant veto and first powered receipt",
          "Re-arm needs a fresh cold cycle    •    The S7 receipt never authorizes DC contactors    •    Each channel retains history across controller reset")
    block("01    Positive inputs","No command or burden output may be above idle",
          "at S7 entry. The final outlet has separate",
          "load-specific permission and AC consent.")
    invert(2640,("LOAD_REQ","NO_LOAD"),("INV_REQ","NO_INV"),("FEED_REQ","NO_FEED"),
           ("PRE_REQ","NO_PRE"),("MAIN_REQ","NO_MAIN"),("LIMIT_CMD","NO_LIMIT"))
    invert(2641,("AC_REQ_A","NO_AC_A"),("AC_REQ_B","NO_AC_B"),("START_REQ","START_N"),
           ("AC_CONSENT","CONSENT_N"),("END_REQ","END_N"))
    allof(2642,"NO_LOAD NO_INV NO_FEED NO_PRE NO_MAIN NO_AC_A NO_AC_B NO_LIMIT","QUIET")
    block("02    Input groups","Verify each direct fault and missing proof.",
          "Physical return cannot depend on software.",
          "Coils require their own supply check.")
    allof(2644,"RAILS_OK V_OK I_OK BANK_OK AIR_OK HOT_OK STOP_N","HEALTH_OK")
    allof(2646,"SEAT_OK LOCK_OK PROFILE_OK EARTH_OK KEY_OK","LINE_OK")
    allof(2648,"AC_GUARD DC_SAFE COILS_OK GAP_DIAG","DOCK_OK")
    block("03    Physical cut links","A new edge cannot recover an expired receipt.",
          "Drive supplies use separate default-low links.",
          "Omitted links keep all downstream gates off.")
    for n,sig,sink in [(90086,"ARMED_A","DC_ARM_A"),(90100,"ARMED_B","DC_ARM_B"),
                       (90087,"AC_AUTH_A","AC_ARM_A"),(90101,"AC_AUTH_B","AC_ARM_B")]:
        res(n,"1K",sig,sink,omit=True,role="Open actuator permission, do not bridge")
    for j,wire in enumerate(["DC_ARM_A","DC_ARM_B","AC_ARM_A","AC_ARM_B"]):
        down(2670+j,wire)
    and3(2670,"DC_ARM_A","DC_ARM_B","LOAD_REQ","DC_DEMAND")
    tp(2670,"HEALTH_OK")
    tp(2671,"LINE_OK")
    tp(2672,"DOCK_OK")
    tp(2673,"COLD_OK")

    sheet("Receipts","First active S7 and attended DC request",
          "Two independent histories    •    A reset after receipt cannot regain the unused state without a loss of protected bias")
    for j,key in enumerate("AB"):
        n=2650+j*10
        block("0"+str(j+1)+"    S7 and DC history "+key,"Power reset samples a prior low END_REQ.",
              "Opening either arm removes DC permission.",
              "User START must follow receipt of active S7.")
        # Capture prior low directly on reset release. The later unused bit changes
        # on the accepted Q edge, never from an autonomous clock.
        dual(n,("POR_"+key,"END_N","NRST","WAS_LOW_"+key,X),
             ("POR_"+key,V,"LIVE_"+key,X,"UNUSED_"+key))
        allof(n+1,"HEALTH_OK LINE_OK DOCK_OK PROGRESS_"+key+" RUN_FB_A RUN_FB_B V_OK NRST","CLEAR_"+key)
        dff(n+5,"ENTRY_"+key,"END_REQ","CLEAR_"+key,"LIVE_"+key)
        triples(n+6,("LIVE_"+key,"END_REQ","CLEAR_"+key,"END_"+key),
                ("QUIET","CONSENT_N","COLD_OK","DC_IDLE_"+key),
                ("END_"+key,"V_OK","CLEAR_"+key,"ARM_CLR_"+key))
        dff(n+7,"DC_IDLE_"+key,"START_REQ","ARM_CLR_"+key,"ARMED_"+key)
        tp(n,"END_"+key)
    block("03    Entry conditions","Require observed prior low plus all quiet.",
          "Do not join or rejoin on an existing request.",
          "Verify actual contact state before each action.")
    for j,key in enumerate("AB"):
        n=2650+j*10
        allof(n+3,"UNUSED_"+key+" WAS_LOW_"+key+" QUIET START_N CONSENT_N COLD_OK","ENTRY_"+key)
