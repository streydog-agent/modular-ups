"""Fixed appliance interface, guarded branch and individual control / feedback."""
from circuit import *
from dock import positive


def mirror(n,label,ret):
    # Each proof returns through two force-guided contacts in series.
    add("U"+str(n),"VO617A-4","VO617A-4","Package_DIP:DIP-4_W7.62mm","VO617A","A K E C",
        [label+"_AN",ret,G,label+"_N"],"Independent floating contact receiver")
    res(n,"1K5",label+"_LAST",label+"_AN")
    pull(n+1,label+"_N",val="4K7")


def sfs(n,key,ac):
    typ="AC" if ac else "RC"
    sig=typ+"_"+key
    start="FLOAT_"+key
    first,mid,last=start,sig+"_MID",sig+"_LAST"
    lines=("LA","LB","NA","NB") if key=="A" else ("LB","L_OUT","NB","N_OUT")
    if ac:
        nc=[first,mid,mid,last]
        no=list(lines)
    else:
        nc=["RC1","RC2","RC1","RC2"]
        no=[first,mid,mid,last]
    add("K"+str(n),"SFS2-DC12V","SFS2-DC12V","C4:SFS2","SFS2",
        "COIL+ COIL- NC1 NC1 NC2 NC2 NO1 NO1 NO2 NO2",
        [sig+"_H",sig+"_K",*nc,*no],sig+" separate drive and witness",left=(1,3,5,7,9))


def appliance():
    sheet("Appliance","Intact inverter and captive guarded branch",
          "MEAN WELL NTS-450-148GFCI    •    DIP 1 to 4 ON ON OFF OFF    •    120 V 60 Hz    •    Open J402 requests normal operation    •    Never interrupt PE")
    block("01    Appliance and remote","Wire DC with OEM switch OFF.",
          "Pins identify distinct external terminals.",
          "No access to either OEM receptacle.")
    add("INV90001","NTS-450-148GFCI","NTS-450-148GFCI","","NTS450",
        "DC+ DC- RC1 RC2 L N PE FG","INV48_P INV48_N RC1 RC2 OEM_L OEM_N PE_HEAD PE_HEAD",
        "Unmodified, horizontal with factory GFCI. Second outlet physically blank",
        ids=("DCP","DCN","R1","R2","L","N","PE","FG"),left=("DCP","DCN","R1","R2"))
    add("J402","JST XH   dry","XHP-2","","RemotePlug","RC1 RC2","RC1 RC2",
        "Captive OEM dry-contact plug. Do not inject power")
    sfs(90002,"A",False)
    sfs(90004,"B",False)
    block("02    Captive plug and breaker","Use both poles of the common trip breaker.",
          "First resistor at each sense departure.",
          "No assumption of a neutral-earth bond.")
    add("J90002","NEMA 5-15P","HBL5266C","","CaptivePlug","HOT NEUTRAL PE","OEM_L OEM_N PE_HEAD",
        "Captive approved connection inside the guarded enclosure")
    add("QF90001","SU202M-C6","2CDS272337R0064","","SU202M","1 2 3 4","OEM_L SRC_L OEM_N SRC_N",
        "ABB branch-rated two-pole breaker. Verify installation and clearing",left=(1,3))
    add("W90001","Permanent PE","UL1015 12AWG GN/YE","","EarthWire","BOND OUTLET",
        ["PE_HEAD","PE"],"Permanent low-impedance conductor, never insert a switch")
    add("PE90001","PE bonding point","Panduit LCA12-10-L","","Bond","PE",["PE_HEAD"],
        "Case and fixed earth bond. First make, last break")
    block("03    Both-pole separation","Metering L and N Hall sensors feed LA / NA.",
          "K90005 and K90006 are KAC1 and KAC2.",
          "No field wire bypasses either relay.")
    sfs(90005,"A",True)
    sfs(90006,"B",True)
    add("J90001","NEMA 5-15R","HBL5261","","GuardedOutlet","HOT NEUTRAL PE","L_OUT N_OUT PE",
        "Sole external outlet, fixed PE, independent shutter and lock")

    sheet("Mirrors","Floating relay witnesses",
          "One floating stimulus per channel    •    No witness conductors reach RC1, RC2, L, N, PE, C4 or P2    •    Check wetting and insulation separately")
    for j,key in enumerate("AB"):
        n=2800+10*j
        rail="FLOAT_"+key
        ret="FRET_"+key
        block(f"0{1+j}    Stimulus "+key,"EC2SA output isolated from every other return.",
              "Remote NO pair in series. AC NC pair in series.",
              "No cross-connection between A and B.")
        if j==0:
            fuse12(2800,1,W,"MIRROR12")
        chip(n,"EC2SA-12S12N","C2:EC2SA","VIN- VIN+ CTRL NC VOUT+ VOUT- NC",
             [G,"MIRROR12",G,X,rail,ret,X],ids=(1,2,3,5,6,7,8),left=(1,2,3),
             supply="MIRROR12",supplies=(1,2),src=(6,7),inputs=(3,))
        cap(n+1,"10u","MIRROR12")
        cap(n+2,"1u",rail,ret,link=f"U{n}")
        res(n,"560R",rail,ret,size="2512")
        mirror(n+1,"AC_"+key,ret)
        mirror(n+3,"RC_"+key,ret)
        inv2(n+2,"AC_"+key+"_N","RC_"+key+"_N","OPEN_"+key,"REMOTE_"+key)
    block("03    Cold and made witnesses","Open indicator cannot verify released NO contacts.",
          "A field, backfeed or bad ground vetoes directly.",
          "Demand and proof have different conductors.")
    two(2820,("OPEN_A","OPEN_B","AC_OPEN"),("REMOTE_A","REMOTE_B","INV_PROOF"),
        ("RC_A_N","RC_B_N","RC_IDLE"),("AC_A_N","AC_B_N","MIRROR_RUN"))
    for n,node in enumerate(["OPEN_A","OPEN_B","REMOTE_A","REMOTE_B","AC_OPEN","INV_PROOF"],2820):
        tp(n,node)
    for j,key in enumerate("AB"):
        sheet("Guard"+key,"Remote and outlet drivers   /   channel "+key,
              "Both coil terminals must be energized    •    A low control or unpowered coil removes the request    •    A broken common remote lead can still start the appliance")
        n=2830+20*j
        for i,kind in enumerate(["RC","AC"]):
            b=n+5*i
            root=kind+"_"+key
            block(f"0{i+1}    "+kind+" drive "+key,"Low-side array is on Actuators.",
                  "No controller GPIO at a coil.",
                  "Verify clamp and fuse overlap.")
            positive(b,root+"_TOP",root+"_H")
            tp(b+2,root+"_K")
        block("03    Hardware actions","Loss of local validity drops the high side.",
              "Separate command path at the sink.",
              "No permission from an idle contact.")
        triples(n+10,("DC_ARM_"+key,"DC_READY","CLEAR_"+key,"RC_"+key+"_TOP"),
                ("INV_ACCEPT","INV_REQ","CLEAR_"+key,"RC_"+key+"_BOT"),
                ("AC_ARM_"+key,"AC_VALID","CLEAR_"+key,"AC_"+key+"_TOP"))
        and3(n+11,"STAGE_"+key,"AC_REQ_"+key,"CLEAR_"+key,"AC_"+key+"_BOT")
        tp(n+10,"AC_"+key+"_TOP")
        tp(n+11,"AC_"+key+"_BOT")


def ac_voltage():
    for j,(key,title,pairs) in enumerate([
            ("Source","Branch before both cuts",[("VS_A","SRC_L","SRC_N"),("VS_B","SRC_L","SRC_N")]),
            ("Output","Protected line and neutral",[("VO_A","L_OUT","N_OUT"),("VO_B","L_OUT","N_OUT")]),
            ("Earth","Outlet line to earth and neutral to earth",[("V_LE","L_OUT","PE"),("V_NE","N_OUT","PE")])]):
        sheet(key,title,"Floating high-side input per channel    •    Five separate upper arms at the tap    •    No low-voltage probe on a mains-referenced terminal")
        for i,(name,line,ret) in enumerate(pairs):
            n=3000+20*j+10*i
            block(f"0{1+2*i}    "+name+" pickup","First 442 kΩ at the actual terminal.",
                  "10 kΩ to its own high-side return.",
                  "5 x 442 kΩ plus 10 kΩ gives 1/222.")
            start=line
            for k in range(5):
                end=f"{name}_R{k}"
                res(n*10+k,"442K",start,end,precision=True,size="1206")
                start=end
            res(n*10+5,"10K",end,ret,precision=True,size="1206")
            cap(n*10+8,"22p",end,ret)
            isolated_voltage(n,name,end,ret,"AC_DIAG")
            block(f"0{2+2*i}    "+name+" analog","Unity overall voltage gain after divider.",
                  "Dead screen around 1.5 V plus overrange.",
                  "Monitor DIAG independently of the signal.")
            half(n+1,name+"_P",name+"_M",name)
            quiet="SOURCE_QUIET" if j==0 else "OUTPUT_QUIET"
            cmp4(n+2,S,G,["DEAD_LO",name,name,"DEAD_HI","CLIP_LO",name,name,"CLIP_HI"],
                 [quiet,quiet,"CLIP_OK","CLIP_OK"])
            tp(n,name)
            if j==0:
                # Positive edge comparator at ~75 V. Hardware period envelope covers only gross faults.
                cmp2(n+3,S,G,"POS_CROSS",name,name,"NEG_CROSS",name+"_UP",name+"_DN")
                pull(n+6,name+"_UP",val="3K3")
                pull(n+7,name+"_DN",val="3K3")
            if j==1:
                cmp2(n+3,S,G,"POS_CROSS",name,name,"NEG_CROSS",name+"_UP",name+"_DN")
                pull(n+6,name+"_UP",val="3K3")
                pull(n+7,name+"_DN",val="3K3")
            if j==2:
                # Prevent a single open-via indication from carrying commissioning credit.
                tp(n+1,name+"_P")
                tp(n+2,name+"_M")
    sheet("Witness","Isolation diagnostics, field and dead windows",
          "A quiet instantaneous comparator is never evidence of a dead load    •    Require continuous dwell and a separate live–dead–live challenge")
    block("01    Window references","Half of REF3 is the precision center.",
          "Screen about ±6.7 V AC or DC when quiet.",
          "Clip veto precedes nominal input clipping.")
    div(3060,"REF3","BASE_HALF","10K","10K")
    buffer(3060,"BASE_HALF","HALF_REF")
    for i,(name,rhi,rlo) in enumerate([("DEAD_LO","10K4","10K"),("DEAD_HI","10K","10K4"),
                                       ("CLIP_LO","40K","10K"),("CLIP_HI","10K","40K"),
                                       ("POS_CROSS","10K","15K8"),("NEG_CROSS","15K8","10K")]):
        div(3062+2*i,"REF3",name,rhi,rlo)
    for i,signal in enumerate(["SOURCE_QUIET","OUTPUT_QUIET","CLIP_OK","AC_DIAG"],3074):
        pull(i,signal,val="3K3")
    block("02    Absence dwell","Each lost quiet window actively resets MR.",
          "180 ms minimum trial. Test both polarities.",
          "No service or unlocking output exists.")
    for i,(node,ready) in enumerate([("SOURCE_QUIET","SRC_DEAD"),("OUTPUT_QUIET","OUT_DEAD")]):
        n=3070+i
        chip(n,"TPS3808G33DBVR",SOT+"SOT-23-6","RESET_N GND MR_N CT SENSE VDD",
             [ready,G,node,"CT_"+ready,V,V],inputs=(3,5),supplies=(2,6),drain=(1,))
        res(n*10,"100K",V,"CT_"+ready)
        pull(n*10+1,ready)
    and3(3072,"SRC_DEAD","OUT_DEAD","RC_IDLE","FIELD_DEAD")
    block("03    Captive guard and burden","No actuation until the actual outlet is locked.",
          "Before receipt, pulse LIMIT_CMD and require",
          "both threshold receivers to trip then recover.")
    add("S90012","D4NS-1BF","D4NS-1BF","","GuardNC","11 12 21 22",
        ["GUARD_WET","GUARD_1","GUARD_1","OUTLET_RAW"],"Captive single receptacle cover",
        ids=(11,12,21,22),left=(11,21))
    res(3078,"1K",S,"GUARD_WET")
    down(3079,"OUTLET_RAW","2K2")
    nor2(3074,"LIMIT_A","LIMIT_B","TEST_BOTH")
    and3(3076,"TEST_BOTH","LIMIT_CMD","NO_LOAD","BURDEN_TEST")
    dff(3077,V,"BURDEN_TEST","NRST","W_PROVED")
    for i,net in enumerate(["SOURCE_QUIET","OUTPUT_QUIET","CLIP_OK","AC_DIAG","FIELD_DEAD"]):
        tp(3070+i,net)


def currents():
    sheet("Hall","Both conductor currents and fast crest veto",
          "Hall sensors have the same source-to-load orientation on L and N    •    Normal currents therefore have opposite signs    •    No PE current path")
    for j,key in enumerate("AB"):
        n=3100+10*j
        base="HALL_"+key
        block(f"0{1+j}    "+"LN"[j]+" current","100 mV/A, VZERO 1.65 V.",
              "ALERT and OC are open drains.",
              "Buffered 320 mV crest reference.")
        chip(n,"TMCS1123B4AQDVGR","C4:DVG0010A","IN+ IN- GND ALERT VREF VOUT OC VS VOC NC",
             ["SRC_"+"LN"[j],["LA","NA"][j],G,base+"_ALERT",base+"_Z",base,base+"_OC",V,base+"_SET",X],
             supplies=(3,8),inputs=(9,),out=(5,6),drain=(4,7),left=(1,2))
        cap(n+1,"1u",V,link=f"U{n}")
        div(n,"REF25",base+"_TH","68K1","10K")
        buffer(n+2,base+"_TH",base+"_SET",V)
        pull(n+2,base+"_OC",val="3K3")
        pull(n+3,base+"_ALERT",val="3K3")
        gate(n+3,base+"_OC",base+"_ALERT",base+"_OK")
        tp(n,base)
        tp(n+1,base+"_Z")
        tp(n+2,base+"_SET")
    block("03    Equal and opposite","The mean belongs near the 1.65 V zero.",
          "Coarse leakage and current sensor mismatch.",
          "OEM GFCI is always required.")
    res(3120,"10K","HALL_A","HA_MEAN",precision=True)
    res(3121,"10K","HALL_B","HA_MEAN",precision=True)
    div(3122,"REF3","MEAN_LO","8K47","10K")
    div(3124,"REF3","MEAN_HI","7K87","10K")
    cmp2(3120,S,G,"MEAN_LO","HA_MEAN","HA_MEAN","MEAN_HI","BALANCED","BALANCED")
    pull(3126,"BALANCED",val="3K3")
    half(3121,"HALL_A","HALL_B","OUT_I")
    tp(3120,"HA_MEAN")
    tp(3121,"OUT_I")
    block("04    Gross reverse quadrant","Reject opposite high voltage and current.",
          "This is deliberately unsuitable for",
          "unspecified reactive loads or regeneration.")
    div(3130,"REF3","I_POS","8K66","10K")
    div(3132,"REF3","I_NEG","10K","8K66")
    cmp2(3130,S,G,"I_POS","OUT_I","OUT_I","I_NEG","LOAD_PLUS","LOAD_MINUS")
    pull(3134,"LOAD_PLUS",val="3K3")
    pull(3135,"LOAD_MINUS",val="3K3")
    # Keep TP3130 active high. The last NAND inverts the combined rejection.
    two(3131,("VO_A_UP","LOAD_MINUS","REV_POS_N"),("VO_B_DN","LOAD_PLUS","REV_NEG_N"),
        ("REV_POS_N","REV_NEG_N","BACKFEED"),("BACKFEED","BACKFEED","POLARITY_OK"),op="00")
    tp(3130,"BACKFEED")

    sheet("PowerRead","Actual protected-outlet voltage and current",
          "U2202 ADC1/2 simultaneous capture    •    24 kS/s trial    •    Calibrate offset and gain before signed W, VA or RMS use    •    No permission from software")
    for i,(node,dest) in enumerate([("VO_A","OUT_V_ADC"),("OUT_I","OUT_I_ADC")]):
        n=3140+i
        block(f"0{i+1}    "+dest,"Matched second-order filter at 2.04 kHz.",
              "Both are centered on HALF_REF.",
              "Verify below-Nyquist content and pickup.")
        for j,(start,end) in enumerate([(node,node+"_A1"),(node+"_A1",node+"_A2")]):
            res(n*10+2*j,"11K3",start,start+"_R",precision=True)
            res(n*10+2*j+1,"40R2",start+"_R",end,precision=True)
        cap(n*10,"10n",node+"_A1",node+"_BUF")
        cap(n*10+1,"68p",node+"_A1",node+"_BUF")
        cap(n*10+2,"4n7",node+"_A2")
        buffer(n,node+"_A2",node+"_BUF",V)
        res(n*10+4,"47R",node+"_BUF",dest)
        cap(n*10+3,"1n",dest)
        tp(n,dest)
    block("03    Independent hard path","A low or missing receiver blocks both arms.",
          "Verify installation before using open-drain",
          "status as a positive proof.")
    allof(3142,"HALL_A_OK HALL_B_OK BALANCED POLARITY_OK CLIP_OK AC_DIAG","ANALOG_OK")
    tp(3142,"ANALOG_OK")
    tp(3143,"HALF_REF")
    tp(3144,"VO_B")


def rms(n,positive,negative,result):
    chip(n,"LTC1968IMS8#PBF",SO+"MSOP-8_3x3mm_P0.65mm","GND IN1 IN2 NC OUT RTN V+ EN_N",
         [G,positive,negative,X,result+"_R",G,S,G],supply=S,inputs=(2,3,8),out=(5,),supplies=(1,6,7))
    cap(n*10,"1u",result+"_R")
    buffer(n+1,result+"_R",result)


def burden():
    for i,key in enumerate("AB"):
        sheet("Burden"+key,"Hard RMS and apparent-power screen   /   "+key,
              "Independent analog burden screen    •    Retain the open load-limit authority    •    It cannot guarantee full useful watts at the protected outlet")
        n=3200+20*i
        block("01    True RMS channels","Voltage after ABB and before AC contacts.",
              "Divide AMC differential by two.",
              "Rated Hall signal 100 mV per ampere.")
        hp="HALL_"+key
        vs="VS_"+key
        vr="VRMS_"+key
        ir="IRMS_"+key
        for j,node in enumerate([vs+"_P",vs+"_M"]):
            div(n*10+2*j,node,node+"_H","2K","2K")
        rms(n,vs+"_P_H",vs+"_M_H",vr)
        rms(n+2,hp,hp+"_Z",ir)
        tp(n,vr)
        tp(n+1,ir)
        block("02    Weighted sum and test","Reference from 2.5 V through 47k5 and 412 Ω.",
              "Challenge both paths before applying power.",
              "No permission at threshold or saturation.")
        total="VA_"+key
        res(n+4,"14K4",vr,total,precision=True)
        res(n+5,"10K",ir,total,precision=True)
        res(n+6,"47K5","REF25",total+"_R",precision=True)
        div(n+7,total+"_R",total+"_MAX","412R","10K")
        res(n+9,"10K","LIMIT_CMD",total+"_TEST")
        diode(n,total,total+"_TEST")
        cmp2(n+4,S,G,total,total+"_MAX",vr,"VRMS_MAX","LIMIT_"+key,"VR_HIGH_OK")
        pull(n+10,"LIMIT_"+key,val="3K3")
        tp(n+4,total)
        tp(n+5,total+"_MAX")
        block("03    Source and load cycles","Source and load have separate expiries.",
              "A and B monitor opposite half cycles.",
              "This loose envelope is not frequency approval.")
        edge="_UP" if i==0 else "_DN"
        # 14.25 ms lower screen, 19.0 ms expiry. Sample previous interval
        # before re-starting the minimum-period timer on the same edge.
        for j,(base,present) in enumerate([(vs,"SOURCE_"+key),("VO_"+key,"OUTPUT_"+key)]):
            timer(n+5+j,base+edge,present,4,"232K")
        timer(n+7,vs+edge,"FAST_"+key,4,"174K",once=True)
        inv(n+8,"FAST_"+key,"PERIOD_"+key)
        dff(n+9,"PERIOD_"+key,vs+edge,"NRST","RATE_"+key)
        tp(n+6,vs+("_UP" if i else "_DN"))
        tp(n+7,"VO_"+key+("_UP" if i else "_DN"))

    sheet("Field","Remote release and actual source verification",
          "An open dry contact requests operation    •    The AC cut remains independent    •    Verify the guarded OEM switch position before enabling either remote driver")
    block("01    Voltage and burden","Nominal voltage screen near 116 to 124 V.",
          "Sustained proof requires both channels.",
          "Keep peak and overrange checks active.")
    div(3240,"REF25","VRMS_MIN","37K7","10K")
    div(3242,"REF25","VRMS_MAX","34K8","10K")
    cmp2(3240,S,G,"VRMS_MIN","VRMS_A","VRMS_MIN","VRMS_B","VR_LOW_OK","VR_LOW_OK")
    pull(3244,"VR_LOW_OK",val="3K3")
    pull(3245,"VR_HIGH_OK",val="3K3")
    gate(3241,"LIMIT_A","LIMIT_B","LIMIT_ECHO")
    allof(3242,"VR_LOW_OK VR_HIGH_OK RATE_A RATE_B SOURCE_A SOURCE_B","SOURCE_OK")
    tp(3242,"LIMIT_ECHO")
    block("02    Remote acceptance","At the installation, manually prove OFF,",
          "wire DC, qualify precharge, then true ON.",
          "Both independent remote NC sets must release.")
    add("S90010","D2F-01F-D3","D2F-01F-D3","","EquipmentKey","COM NC NO",
        ["YOKE_SUPPLY","Y_OFF","Y_ON"],"Guarded external yoke follows OEM power switch",
        ids=("COM","NC","NO"))
    res(3246,"1K",S,"YOKE_SUPPLY")
    down(3247,"Y_OFF","2K2")
    down(3248,"Y_ON","2K2")
    allof(3245,"DC_READY AC_OPEN FIELD_DEAD ON_ONLY NO_AC_A NO_AC_B CONSENT_N","INV_D")
    dff(3247,"INV_D","INV_REQ","DC_READY","INV_ACCEPT")
    allof(3248,"INV_ACCEPT INV_REQ INV_PROOF DC_READY ON_ONLY","INV_OK")
    and3(3250,"INV_OK","SOURCE_OK","LIMIT_ECHO","AC_VALID")
    tp(3250,"AC_VALID")
    block("03    Forbid foreign fields","No waiting for the next CAN frame.",
          "Instantaneous quiet is not a gap test.",
          "No line is expected until its own stage.")
    invert(3255,("Y_OFF","NOT_OFF"),("Y_ON","NOT_ON"),("NOT_OFF","OEM_OFF"),
           ("NOT_ON","OEM_ON"),("OUTLET_RAW","COVER_OPEN"),("COVER_OPEN","OUTLET_OK"))
    two(3256,("OEM_ON","NOT_OFF","ON_ONLY"),("OEM_OFF","NOT_ON","OFF_ONLY"))
    triples(3251,("STAGE_B","AC_REQ_B","AC_ARM_B","OUT_EXPECT"),
            ("INV_ACCEPT","INV_REQ","DC_READY","SRC_EXPECT"),
            ("OUTPUT_A","OUTPUT_B","MIRROR_RUN","LOAD_FIELD"))
    two(3252,("SRC_EXPECT","SOURCE_QUIET","SRC_SAFE"),
        ("OUT_EXPECT","OUTPUT_QUIET","OUT_SAFE"),op="32")
    allof(3253,"ANALOG_OK LIMIT_ECHO SRC_SAFE OUT_SAFE CONTACT_OK","AC_GUARD")
    tp(3253,"AC_GUARD")
    tp(3254,"SRC_EXPECT")
    tp(3255,"OUT_EXPECT")


def enable():
    sheet("Outlet","Attended two-stage outlet pickup",
          "Fresh AC consent after measured source    •    Stage A first while B holds open    •    Then verify an actual outlet field    •    No automatic restart")
    block("01    Consent only after source","AC keys cannot authorize DC precharge.",
          "Occupied or held actuators deny acceptance.",
          "Load-specific and installation evidence absent.")
    allof(3260,"OUTLET_OK W_PROVED AC_OPEN NO_AC_A NO_AC_B OUT_DEAD","AC_D")
    and3(3262,"AC_VALID","AC_GUARD","OUTLET_OK","AC_CLEAR")
    for j,key in enumerate("AB"):
        dff(3263+j,"AC_D","AC_CONSENT","AC_CLEAR","AC_AUTH_"+key)
    tp(3263,"AC_AUTH_A")
    tp(3264,"AC_AUTH_B")
    block("02    First contact challenge","Check A NC release, B NC still closed.",
          "Qualify that the outlet is still quiet.",
          "No proof from drive voltage.")
    allof(3265,"AC_ARM_A AC_OPEN NO_AC_B OUT_DEAD","A_D")
    dff(3267,"A_D","AC_REQ_A","AC_CLEAR","STAGE_A")
    allof(3268,"STAGE_A AC_REQ_A AC_A_N OPEN_B OUT_DEAD","A_PROBE")
    chip(3270,"TPS3808G33DBVR",SOT+"SOT-23-6","RESET_N GND MR_N CT SENSE VDD",
         ["A_PROVED",G,"A_PROBE",X,V,V],inputs=(3,5),supplies=(2,6),drain=(1,))
    pull(3270,"A_PROVED")
    tp(3270,"A_PROVED")
    block("03    B pickup and retained state","Outlet command must follow the first proof.",
          "If either command falls after pickup,",
          "cut the endpoint until another cold cycle.")
    and3(3271,"AC_ARM_B","A_PROVED","OUT_DEAD","B_D")
    dff(3272,"B_D","AC_REQ_B","AC_CLEAR","STAGE_B")
    dual(3273,("POR_A",V,"A_SETTLE",X,"BEFORE_AC_A"),
         ("POR_B",V,"B_SETTLE",X,"BEFORE_AC_B"))
    triples(3274,("STAGE_A","AC_REQ_A","AC_ARM_A","A_HELD"),
            ("STAGE_B","AC_REQ_B","AC_ARM_B","B_HELD"))
    tp(3271,"A_HELD")
    tp(3272,"B_HELD")
    block("04    Physical response deadlines","Temporary allowances for make and bounce.",
          "A must release its NC mirror.",
          "B must also produce a new measured field.")
    timer(3275,"STAGE_A","A_SETTLE",5,"150K",once=True)
    timer(3276,"STAGE_B","B_SETTLE",5,"150K",once=True)
    two(3277,("A_SETTLE","AC_A_N","A_FB"),("B_SETTLE","LOAD_FIELD","B_FB"),
        ("BEFORE_AC_A","A_VALID","A_STATE"),("BEFORE_AC_B","B_VALID","B_STATE"),op="32")
    two(3278,("A_HELD","A_FB","A_VALID"),("B_HELD","B_FB","B_VALID"),
        ("A_STATE","B_STATE","CONTACT_OK"))
    tp(3278,"LOAD_FIELD")


def bond():
    sheet("Bond","Isolated earth-continuity pilot",
          "Fixed W90001 always remains the protective path    •    The floating microampere pilot cannot verify fault current, return impedance or required safety approvals")
    block("01    Separate terminal returns","First pair at the source bond terminal.",
          "Second pair at the outlet PE terminal.",
          "No normal load current through this network.")
    for j,(a,b) in enumerate([("PE_TEST_LDO","PE_HEAD"),("PE","PE_SENSE")]):
        node=f"EARTH_R{j}"
        res(3300+2*j,"220K",a,node,precision=True,size="1206")
        res(3301+2*j,"220K",node,b,precision=True,size="1206")
    res(3304,"47K","PE_SENSE","PE_ISO",precision=True)
    add("D3300","BAV199","BAV199,215",SOT+"SOT-23","BAV199","A1 K2 K1_A2",
        ["PE_ISO","PE_ISO","PE_SENSE"],"Bipolar clamp at independent isolated receiver")
    block("02    Floating detector","High-side 3.0 to 3.4 V LDO feeds the pilot.",
          "No power from PE, P2 or the clock cable.",
          "Confirm actual protection of both pickoffs.")
    isolated_voltage(3300,"PE_TEST","PE_SENSE","PE_ISO","AC_DIAG")
    block("03    Mechanical and electrical check","A broken or high-impedance lead denies.",
          "Parallel PE can mask a fault. Independent",
          "bond and GFCI tests remain compulsory.")
    half(3301,"PE_TEST_P","PE_TEST_M","PE_EVIDENCE")
    div(3305,"REF3","PE_MIN","8K66","10K")
    div(3307,"REF3","PE_MAX","7K5","10K")
    cmp2(3302,S,G,"PE_MIN","PE_EVIDENCE","PE_EVIDENCE","PE_MAX","EARTH_OK","EARTH_OK")
    pull(3309,"EARTH_OK",val="3K3")
    tp(3300,"PE_EVIDENCE")
    tp(3301,"EARTH_OK")
