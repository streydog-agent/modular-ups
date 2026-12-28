"""One station plus the separately identified passive key. Components outside both PCBs.
Connector halves, pilot windings and the fitted wire must remain distinguishable.
"""
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import csv

HERE=Path(__file__).resolve().parent
EL=HERE.parent
ROOT=EL.parent
FIT=ROOT/"verification/distributed/fit"
NC="NC"
MATE="Mate only"
LAND="Boundary"
D2="D2F-01L-D3"
D2B="D2F-01F-D3"
CUT="F20A08005ACFA06E"
NTC="NTCLE100E3103JB0"
PPT="261G3-LPBK"
FLAT="C3-LAND23"
SPRING="P70-1000045R"
HDR="43020-1200"
REC="43025-1200"
MALE="43031-0002"
FEMALE="43030-0002"
PLUG="C3-PP-2"
parts={}
pages={}
board={}
joints=[]
extras=[]
locally={}
uses=defaultdict(set)
sizes={}
cuts={}
engagements=[]


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


tables={k:{r[k]:r for r in read(EL/k/"Endpoints.csv")} for k in ("Power","Control")}


@dataclass
class Part:
    ref:str
    kind:str
    value:str
    code:str
    pins:dict
    nets:dict
    note:str
    page:str
    scope:str
    qty:int


def sheet(key,title,context):
    global current,scope
    assert key not in pages
    current=key
    scope="Cap" if key=="Cap" else "Station"
    pages[key]=[title,context,[]]


def block(title,*notes):
    global stack
    stack=[]
    pages[current][2].append([title,notes,stack])


def add(ref,kind,value,code,pins,nets,note="",*,ids=None,qty=1):
    assert ref not in parts,ref
    names=pins.split() if isinstance(pins,str) else list(pins)
    labels=nets.split() if isinstance(nets,str) else list(nets)
    ids=list(map(str,ids if ids is not None else range(1,len(names)+1)))
    assert len(names)==len(labels)==len(set(ids))==len(ids),(ref,names,labels,ids)
    note=note or pages[current][2][-1][0]
    p=parts[ref]=Part(ref,kind,value,code,dict(zip(ids,names)),dict(zip(ids,labels)),note,current,scope,qty)
    stack.append(ref)
    for n in labels:
        assert n and " " not in n,(ref,n)
        if n!=NC:
            uses[n].add(current)
    return ref


def item(ref,sku,title,count=1,*,unit="ea",group=None):
    extras.append([group or scope,ref,sku,title,count,unit])


def pair(ref,a,b,kind="Wire",value="Permanent",code=LAND,note="",qty=0,pins="1 2"):
    return add(ref,kind,value,code,pins,[a,b],note,qty=qty)


def button(n,a,b,role,*,nc=False,code=D2):
    ref="S"+str(n)
    if code in (D2,D2B):
        add(ref,"Cam",role,code,"COM NC NO",[a,b if nc else NC,NC if nc else b])
    else:
        pair(ref,a,b,"NC" if nc else "NO",role,code,qty=1,pins="NC1 NC2" if nc else "NO1 NO2")
    return ref


def cutoff(n,a,b,where):
    pair("TS"+str(n),a,b,"NC",where,CUT,"Independent NC body trip, provisional temperature",1)


def resist(n,v,a,b,code,note=""):
    return pair("R"+str(n),a,b,"R",v,code,note,1)


def cap(n,v,a,b,code,note="",positive=False):
    return pair("C"+str(n),a,b,"Polar" if positive else "C",v,code,note,1,pins="+ -" if positive else "1 2")


def endpoint(which,pad,net,actual):
    if isinstance(pad,int):
        pad="J"+str(pad)+".1"
    t=tables[which][pad]
    assert not t["Link"].startswith("Copper"),(pad,t)
    ref="X"+which[0]+pad.replace(".","P")
    assert (which,pad) not in board
    board[which,pad]=(ref,net,actual)
    add(ref,"Board",which+" "+pad,LAND,"L",[net],t["Net"]+" / "+actual,qty=0)


def p(n,net,actual):
    endpoint("Power",n,net,actual)


def c(n,net,actual):
    endpoint("Control",n,net,actual)


def cable(net,gauge,mm,group="paired",count=1,note=""):
    # Total cut allowance for a named electrical run before qualification. No routing or stripping instructions.
    assert net not in sizes,net
    sizes[net]=(gauge,mm,group,count,note)


def board_pairs():
    pairs=[(pad,t) for pad,t in tables["Power"].items() if t["Owner"]=="C2"]
    assert len(pairs)==44
    for i,(pad,t) in enumerate(pairs):
        if not i%24:
            sheet("Bridge"+str(i//24+1),"Power and Control   /   dedicated wire pairs",
                  "One direct termination at each board    •    Lines do not daisy-chain through other pins    •    Kelvin departures carry no force current")
        if not i%8:
            block("Conductors "+str(i+1)+" to "+str(min(len(pairs),i+8)),
                  "Matching names here denote one run only.", "Use Links.csv for both native net names.")
        cp=t["Mate"].split(".",1)[1]
        net="BR_"+t["Net"]+"_"+pad[1:-2] if t["Net"]=="PGND" else "BR_"+t["Net"]
        endpoint("Power",pad,net,"Control."+cp)
        endpoint("Control",cp,net,"Power."+pad)
        n=int(pad[1:-2])
        gauge=18 if n in (7815,7816) else 22 if n in (570,571,7801,7802,7809) else 26
        style={570:"gate",571:"gate",577:"PA8",576:"PA8",7801:"5 V",7802:"5 V",7815:"12 V",
               7816:"12 V",7819:"R401",7820:"R401",7821:"R502",7822:"R502"}.get(n,"local")
        cable(net,gauge,80,style,note="Dedicated pair" if style!="local" else "Guarded board pair")
    for which,rows in tables.items():
        for pad,t in rows.items():
            if t["Link"].startswith("Copper"):
                locally[which,pad]=t["Mate"]


def battery():
    sheet("Battery","Guarded posts and double disconnect",
          "Battery is external    •    JBAT moving and fixed are captive    •    S0 opens both raw poles    •    Only the separately fused launch branch precedes S0")
    block("Protected positive jaw","K and V are independent teeth.", "J is taken at the moving force tooth.", "Source cartridge ahead of the cable.")
    add("BT101","Battery","Qualified floating pack",LAND,"PLUS MINUS",["POST_P","POST_N"],
        "External, no pack entitlement",qty=0)
    for i,tag in enumerate("PN"):
        if i:
            block("Negative jaw","No raw link to another station.",
                  "K and V must close on the post.", "Actual zero removes both jaws and the boot.")
        add("JAW"+str(i+1),"Jaw",tag+" split clamp","C3-CLIP-"+tag,"POST FORCE K V",
            ["POST_"+tag,"TOOTH_"+tag,"TOOTH_K_"+tag,"TOOTH_V_"+tag],
            "Three independent contacts on one physical post")
        if not i:
            pair("F101","TOOTH_P","FUSED_P","Fuse","20 A   /   jaw","0314020.MXP",
                 "Source link inside guarded jaw before lead",1)
            item("FH101","C3-SOURCE-314","Touch-guarded 6.3 × 32 well, soldered copper clips and insulated shield")
        wire="FUSED_P" if not i else "TOOTH_N"
        pair("W"+str(101+i),wire,"CABLE_"+tag,value="10 AWG   /   650 mm")
        cable(wire,10,650,"jaw "+tag)
    block("Boot and guarded takeoff","Moving and fixed PP halves shown mated.",
          "Use the closed shutters and distinct shell key.", "No live separation or insertion.")
    add("JBAT1","Plug","Moving   /   PP",PLUG,"RED BLACK","CABLE_P CABLE_N",qty=0)
    add("JBAT2","Plug","Fixed   /   PP",PLUG,"RED BLACK","JBAT_P JBAT_N",qty=0)
    for j in (1,2):
        joints.append(("JBAT1."+str(j),"JBAT2."+str(j),"boot"))
    pair("F9672","JBAT_P","CHARGE_F","Fuse","F_START   /   0.5 A","0324.500MXP",
         "Axial cartridge in insulated sleeve before D9667",1)
    p(7861,"CHARGE_F","F9672.2")
    p(7862,"CHARGE_D","R9671.1")
    cable("CHARGE_F",22,95,"charge")
    block("S0 and release","Thermal trip plus separate undervoltage coil.",
          "The release has no mechanical mirror.", "J101 is internal and downstream of both poles.")
    add("S0","Breaker","3120   /   20 A DP","3120-N524-H7T1-W01D-20A","LINE+ SW+ LINE- SW-",
        ["JBAT_P","S0_P","JBAT_N","S0_N"],ids=[11,12,21,22])
    add("X3120","Coil","S0 release 24 V","X3120-U0203M","COIL+ COIL-","RELEASE_24 RELEASE_K",ids=["A1","A2"])
    for i,tag in enumerate("PN"):
        pair("X101"+str(i+1),"S0_"+tag,"PORT_"+tag,value="J101."+str(i+1)+" captive")
        p(7840+i,"PORT_"+tag,"J101."+str(i+1))
        cable("S0_"+tag,10,35,"breaker")
        cable("PORT_"+tag,10,65,"breaker")
        cable("JBAT_"+tag,10,85,"boot",note="Protected force with 22 AWG branch takeoff")
    p(7847,"RELEASE_24","X3120.A1")
    p(7848,"RELEASE_K","X3120.A2")
    item("S0 terminals","C3-3120-TABS","Four insulated power and two release terminations for exact T1 variant")
    item("JBAT lock","C3-BOOT-12","One shrouded slide, indexed post adapter, twelve-way withdrawal and interlock")


def clips():
    sheet("Clips","Jaw force drops and independent temperature",
          "Full separation at the single ten-way moving plug    •    Separate 3.3 V islands on Control    •    No spare PCB or permanent return through a post")
    left=[]
    right=[]
    for j,tag in enumerate("PN"):
        block(("Positive" if not j else "Negative")+"   /   at jaw","K / J observe the force tooth drop.",
              "V checks an independent touch.", "Temperature bead is insulated from the metal.")
        for k,(net,source) in enumerate(zip(["K","J","V"],["TOOTH_K_"+tag,"TOOTH_"+tag,"TOOTH_V_"+tag])):
            name="CLIP_"+tag+"_"+net
            val="4k99" if k<2 else "10k"
            for m in range(2):
                r=10100+10*j+2*k+m
                resist(r,val+" 1%",[source,name+"_M"][m],[name+"_M",name][m],
                       "MRS25000C"+("4991" if k<2 else "1002")+"FCT00","At tooth, independent series protection")
            left.append(name)
        pair("RT"+str(101+j),"RT_H_"+tag,"RT_L_"+tag,"NTC","10k   /   jaw "+tag,NTC,
             "Insulated independent sensor",1)
        for k,side in enumerate("HL"):
            name="CLIP_"+tag+"_T"+side
            resist(10106+10*j+k,"4k99 0.1%","RT_"+side+"_"+tag,name,"PTF564K9900BYEK",
                   "Thermal lead at jaw, series drift included")
            left.append(name)
        right += [tag+"_"+q for q in ("K","J","V","T","COM")]
    block("J102 + J103   /   shared shell","Circuit 1 is the positive K mark.",
          "Moving 43020 pins, fixed 43025 sockets.", "Fixed housing is counted only once.")
    add("J110","Plug","Moving   /   ten-way","43020-1000","K+ J+ V+ TH+ TL+ K- J- V- TH- TL-",left)
    add("J102","Plug","Fixed    /   P","43025-1000","K+ J+ V+ TH+ TL+",right[:5])
    add("J103","Plug","Fixed    /   N",MATE,"K- J- V- TH- TL-",right[5:],ids=range(6,11),qty=0)
    block("Dedicated Control inputs","V goes only to the local isolated ADC.",
          "SPI and both digital crossings stay on Control.", "See ClipP and ClipN.")
    for j,net in enumerate(right):
        r=("J102." if j<5 else "J103.")+str(j+1)
        c(31000+100*(j//5)+j%5,net,r)
        joints.append(("J110."+str(j+1),r,"boot"))
        cable(left[j],24,650,"jaw "+net[0])
        cable(net,24,115,"internal jaw "+net[0])
    item("Clip pins",MALE,"Moving boot, verify gauge and insulation",10)
    item("Clip sockets",FEMALE,"Fixed boot, verify gauge and insulation",10)
    item("Breakout","C3-CLIP-SLEEVE","Sleeve, sealed split and strain relief for one force plus five sense",2)


def launch():
    sheet("Launch","Detached wake bank and mechanical witnesses",
          "S9672 spring-centres    •    CHARGE 2–3 and 5–6    •    FIRE 2–1 and 5–4    •    Prove zero and actual break before transferring")
    block("Fused charge   /   maximum 28 V switch","Two independent hot-body cutouts.",
          "Power D9667 precedes R9671.", "The charge return never touches PORT_N here.")
    for j,(src,nxt,dest) in enumerate([("CHARGE_D","CHG_TP","CHG_P"),("JBAT_N","CHG_TN","CHG_N")]):
        r=9671+j
        resist(r,"68R   /   25 W",src,nxt,"RH02568R00FE02","Chassis charge limit")
        cutoff(r,nxt,dest,"Charge body "+str(r))
        cable(dest,22,90,"charge")
    add("S9672","Selector","(ON)   OFF   (ON)","7205SYZQE","FIRE+ COM+ CHG+ FIRE- COM- CHG-",
        ["FIRE_P","STORE_P","CHG_P","FIRE_N","STORE_N","CHG_N"])
    p(7845,"FIRE_P","S9672.1")
    p(7846,"FIRE_N","S9672.4")
    cable("FIRE_P",20,90,"fire")
    cable("FIRE_N",20,90,"fire")
    block("Independent floating bank","Both positives go only to the centre pole.",
          "Bleed remains in every selector position.", "R9668, D9668 and D9683 are on Power.")
    for j in range(2):
        cap(9671+j,"2700 µF   /   35 V","STORE_P","STORE_N","EEU-FS1V272",positive=True)
    resist(9673,"22k   /   bleed","STORE_P","STORE_N","MRS25000C2202FCT00")
    # Removing the key mechanically isolates the selector and closes the dump.
    button(9674,"STORE_P","DUMP","Key out",nc=True)
    resist(9674,"330R   /   5 W","DUMP","STORE_N","AC05000003300JAC00")
    block("Four actuators on the raw reference","A key alone cannot prove polarity.",
          "S0 position and both contact gaps differ.", "Permit STROKE only after PG_RAW is high.")
    add("S9681","Cam","Correct key",D2,"COM NC NO","ARM_FEED NC KEYED")
    add("S9682","Cam","S0 travel",D2,"COM NC NO","ARM_FEED LEVER_OFF LEVER_ON")
    add("S9683","Cam","True centre",D2,"COM NC NO","ARM_FEED NC CENTER")
    add("S9684","Cam","Late stroke",D2,"COM NC NO","ARM_FEED NC STROKE")
    for j,s in enumerate(["ARM_FEED","KEYED","LEVER_OFF","LEVER_ON","CENTER","STROKE"]):
        p(7849+j,s,["S9681.1","S9681.3","S9682.2","S9682.3","S9683.3","S9684.3"][j])
    item("Launch latch","C3-BREAK-2","Captive selector gate, spring, four cam followers, dump and S0 interlock")
    item("Start bank","C3-FS-PAIR","Insulating two-can holder and strain-free solder sleeves")
    item("Chassis RH","C3-RH025-MOUNT","One cooled body clamp, insulated posts and pair of fasteners",5)


def profile():
    sheet("Profile","Physical current limit, pilot role and thermal cut",
          "One high profile trial only    •    A zero setting mechanically removes the battery boot and excludes the selector    •    S02 pilot custody independent of cap")
    block("B7 key   /   raw side","Only five electrical codes remain.",
          "Captive key on a dedicated keyed shell.", "No retained BIAS, drive or legacy cold start.")
    for j,signal in enumerate(["REF3","KEY_RETURN","OC_K","RAW_UV","RAW_OV"]):
        p(7856+j,signal,"J9680."+str(j+1))
    add("J9680","Plug","Profile   /   fixed","SMR-06V-B","REF3 N OC UV OV BLOCK","REF3 KEY_RETURN OC_K RAW_UV RAW_OV NC")
    add("J9681","Plug","Profile   /   key","SMP-06V-BC","REF3 N OC UV OV BLOCK","KEY_REF KEY_N KEY_OC KEY_UV KEY_OV NC")
    for j in range(1,6):
        joints.append(("J9680."+str(j),"J9681."+str(j),"profile"))
    item("Profile contact M","SYM-001T-P0.6","Fixed SM series crimp",5)
    item("Profile contact F","SYF-001T-P0.6","Captive current key crimp",5)
    block("High trial code","0 Ω is maximum trial, never zero energy.",
          "An open code must deny the raw release.", "The H key profile and battery remain unapproved.")
    pair("W9680","KEY_REF","KEY_OC",value="0R   /   high code")
    resist(9681,"21k5 0.1%","KEY_UV","KEY_N","PTF5621K500BYEK")
    resist(9682,"2k 0.1%","KEY_OV","KEY_REF","PTF562K0000BYEK")
    add("S9685","Cam","Pilot appoint",D2,"COM NC NO","WET MEMBER_OK PILOT_OK")
    c(31200,"MEMBER_OK","S9685.2")
    c(7650,"PILOT_OK","S9685.3")
    item("Captive raw key","C3-H-KEY","Polarized key carrier, insulation and mechanical zero shoulder")
    item("Pilot token","C3-PILOT","One physical S02 token in the assembled kit",group="Kit")
    block("Three independent thermal elements","NC contacts drop PRE_COOL directly.",
          "R414, R503 and R504 are already counted.", "A slow case sensor cannot stop a short pulse.")
    p(7863,"THERM_FEED","TS414.1")
    for n,a,b in [(414,"THERM_FEED","COOL_A"),(503,"COOL_A","COOL_B"),(504,"COOL_B","PRE_COOL")]:
        cutoff(n,a,b,"R"+str(n)+"   /   NC")
    p(7864,"PRE_COOL","TS504.2")
    for n,where in [(9668,"FIRE"),(9683,"Bias"),(414,"Local")]:
        item("Pair R"+str(n),"C3-RH025-PAIR",where+" chassis pair to both numbered Power lands, two 20 AWG leads, 90 mm each")


def controls():
    sheet("Panel","Fan, local consent and service interlocks",
          "Two switch channels withdraw on a stop    •    Independent pressure-path velocity and rotation    •    Release does not prove a dead fuse bay")
    block("Motor and local air", "Fourth PWM lead insulated separately.",
          "Require calibrated velocity at the duct exit.", "Prove stopped, blocked and tach-only faults.")
    add("B1401","Plug","12 V fan","9GA0412P6G001","PLUS GND TACH PWM","MOTOR MOTOR_N TACH NC")
    for i,n in enumerate(["MOTOR","MOTOR_N","TACH"]):
        c(1401+i,n,"B1401."+str(i+1))
    add("B1402","Plug","Branch velocity","D6F-W04A1","VCC OUT GND","D6_V LOCAL_FLOW D6_N")
    for i,n in enumerate(["D6_V","LOCAL_FLOW","D6_N"]):
        c(31300+i,n,"B1402."+str(i+1))
    pair("RT1401","AIR_T","AIR_N","NTC","Ambient   /   10k",NTC,"Insulated local air probe",1)
    c(7527,"AIR_T","RT1401.1")
    c(7528,"AIR_N","RT1401.2")
    item("D6F tail","D6F-CABLE2","Three-way D6F lead, verify connector and length")
    item("Motor cap","C3-PWM-SLEEVE","Independent insulation on unused PWM end")
    block("Manual and independent stop","Local 3V3 wetting only.",
          "Opening the second NC asserts INPUT_LOSS.", "Test both halves and deliberate rearm.")
    c(7642,"WET","S9400.11")
    c(7643,"PANEL_5","R9401.1")
    add("S9400","EStop","Latched stop","XB5AS8442","NC1 NC1 NC2 NC2","WET LOCAL_NC PANEL_N INPUT_LOSS",ids=[11,12,21,22])
    item("S9400 extra","ZBE102","Second NC contact block, verify stack and wetting")
    c(7616,"INPUT_LOSS","S9400.22")
    c(7618,"PANEL_N","S9400.21")
    button(9401,"WET","BR_CLEAR","Fresh reset")
    c(7617,"BR_CLEAR","S9401.3")
    resist(9401,"2k2","PANEL_5","LAMP","MRS25000C2201FCT00")
    pair("D9401","PANEL_N","LAMP","LED","Panel bias","L-53GD","Not a safe-to-open lamp",1,"K A")
    block("Retention before consent","Physical locks are separate from end codes.",
          "Closed cover and service lock must both return.", "A single permit contact cannot certify isolation.")
    for n,a,b,title in [
            (9402,"WET","SEAT","Boot locked"),(9403,"SEAT","CHECK_SEAT","H retained"),
            (9404,"WET","FIX_A","A retained"),(9405,"FIX_A","FIX_AB","B retained"),
            (9406,"FIX_AB","PORT_LOCKED","Cover latched"),(9407,"WET","INHIBIT","Service key"),
            (9408,"INHIBIT","EXT_OK","Guard closed")]:
        button(n,a,b,title)
    c(31201,"CHECK_SEAT","S9403.3")
    c(7602,"PORT_LOCKED","S9406.3")
    c(7613,"EXT_OK","S9408.3")
    block("Heat withdrawal","Monitor fuse holders separately.",
          "Trips open the hard veto, never auto-rearm.", "Release temperature and location are provisional.")
    nodes=["LOCAL_NC","TH1","TH2","TH3","TH4","TH5","FAULT_N"]
    for j,s in enumerate(["F501","F1101","S0","Spreader","C502","P2 socket"]):
        cutoff(9410+j,nodes[j],nodes[j+1],s+"   /   NC")
    c(7601,"FAULT_N","TS9415.2")
    item("Thermal clips","C3-THERM-FIX","Independent dielectric case clamp, steel keeper and insulation",11)
    item("Panel restraint","C3-PANEL-GUARD","Service-key capture, separate E-stop ring, hinge and captive screw")


def fuses():
    sheet("Branches","Two external cartridges and permanent tee",
          "Power OUT_F → FH501 deep → BUS_TAP → FH1101 deep at TEE_F → Power pair B → P1    •    No circuit may bypass either link")
    for j,(n,port,wire) in enumerate([(501,7842,"OUT_F"),(1101,7843,"TEE_F")]):
        block("FH"+str(n)+"   /   external bay","0031.1631 socket and 0031.1613 carrier.",
              "Tabbed ends require captive insulation.", "Use guarded access for both terminal checks.")
        p(port,wire,f"FH{n}.{1+j}")
        add("FH"+str(n),"Holder","FEC screw socket","0031.1631","DEEP TIP CAP SIDE",
            [wire,f"TIP{n}",f"CAP{n}","BUS_TAP_"+str(j+1)],ids=[1+j,"D","C",2-j])
        first,last=[f"TIP{n}",f"CAP{n}"][::(-1 if j else 1)]
        pair("F"+str(n),first,last,"Fuse","10 A   /   125 VDC","0314010.MXP","One 314 6.3 × 32 link",1)
        item("Carrier "+str(n),"0031.1613","Slotted 6.3 × 32 FEC carrier, cold extraction only")
        item("Bay "+str(n),"C3-FEC-POD","Insulating tab boots, finger guard, slot clearance and separate aperture")
        cable(wire,14,95,"export")
    block("Internal J104 and W9601","The two socket sides are separately observable.",
          "J104.2 stays bonded to P2 through W9601.", "P2 sense winding is entirely non-contact.")
    pair("W9515","BUS_TAP_1","BUS_TAP",value="T15   /   14 AWG")
    pair("W9516","BUS_TAP","BUS_TAP_2",value="T16   /   14 AWG")
    add("J104","Plug","Captive taps","C3-TAP-2","FUSED RETURN","BUS_TAP J104_N")
    p(554,"J104_N","J104.2")
    add("W9601","Tee","Permanent tap","C3-CU-TAP","P1 P2","P1 P2",ids=["P1","P2"])
    p(7844,"P1","W9601.P1")
    cable("BUS_TAP_1",14,65,"export")
    cable("BUS_TAP_2",14,65,"export")
    cable("P1",14,120,"export",1,"Branch to permanent hot tee")
    cable("J104_N",14,120,"export",note="W9601 passes through L32010, no added contact")
    block("Front checks and guarded socket","Separate limited departures from all four tabs.",
          "Check case, P2 and each actual island.", "Require open-lead test and rebound observation.")
    for j,node in enumerate(["OUT_F","BUS_TAP_1","BUS_TAP_2","TEE_F","STORE_P","STORE_N","JBAT_N","CHG_TN"]):
        for k in range(2):
            resist(9500+2*j+k,"330k 1%",[node,f"DEAD{j}"][k],[f"DEAD{j}",f"TAB{j}"][k],
                   "MRS25000C3303FCT00","At terminal, two series protected service resistors")

def pp(name):
    item(name+" red","1327FP","PP finger-proof housing for red high side")
    item(name+" black","1327G6FP","PP finger-proof housing for return")
    item(name+" contact",PPT,"PP silver open barrel, class K 10 AWG",2)


def trunk():
    for j in (1,2):
        pp("JBAT"+str(j))
    sheet("Trunk","Permanent power and floating signal trunk",
          "A faces the inverter    •    B faces the passive key    •    Hard through P1 and P2    •    Dark tap is never a cable break")
    for j,side in enumerate("AB"):
        ref="J9105"+side
        block(ref+"   /   face "+side, "Power and signal inserts in one keyed guard.",
              "Both PP positions populated.", "Empty cavities at S11 and S12." if not j else "S11 and S12 are local TX only.")
        nets=["P1","AP2_METAL" if not j else "P2","CANH","CANL","RUN_A_"+side,"RUN_A_N",
              "RUN_B_"+side,"RUN_B_N","HEALTH_"+side,"HEALTH_R","DOCK_"+side,"DOCK_R"]
        nets+=["TX_Y","TX_Z"] if j else [NC,NC]
        ids=["P1","P2"]+["S"+str(k) for k in range(1,13)]
        add(ref,"Plug","Station   /   "+side,[REC,HDR][j],"BUS48 P2 CANH CANL RUN1 RET1 RUN2 RET2 HEALTH RET3 DOCK RET4 Y Z",nets,ids=ids)
        pp(ref)
        item(ref+" signals",[FEMALE,MALE][j],"Micro-Fit AWG24 single conductor crimp",10+2*j)
        item(ref+" guard","C3-RAIL-"+side,"PP floating carrier, keyed guide, stop, pre-entry shutter and captive fastening")
        for k in [0,1]:
            r=f"J{9193+k-2*j}"
            add(r,"Pilot","P2 challenge" if not k else "C4 challenge",FLAT if j else SPRING,"Q",
                [(["AC_P2","AC_REF"],["P2","CLK_R_B"])[j][k]])
    for net in ["AP2_METAL","P2"]:
        cable(net,10,56,"pitch",note="Actual A conductor threads L32000")
    # A and B use a continuous hot conductor with a protected tee.
    cable("PITCH_P1",10,112,"pitch",note="J9105A.P1 → W9601.P1 → J9105B.P1. Separate branch to Power")
    block("Bus and two loops","Straight CAN and negative returns.",
          "Positive halves run through separate LEDs.", "No ground or screen attachment.")
    for n,sig,dest in [(7403,"CANH","S1"),(7402,"CANL","S2"),
                       (2611,"RUN_A_B","B.S3"),(2612,"RUN_A_A","A.S3"),(2613,"RUN_A_N","S4"),
                       (2711,"RUN_B_B","B.S5"),(2712,"RUN_B_A","A.S5"),(2713,"RUN_B_N","S6"),
                       (7411,"TX_Y","B.S11"),(7412,"TX_Z","B.S12")]:
        c(n,sig,"J9105"+dest if "." in dest else "Tee."+dest)
        cable(sig,24,110 if n in (7411,7412) else 145 if dest.startswith("S") else 60,"trunk")
    block("Health and dock   /   withdrawal","B side taps before either latch.",
          "C2 stop relays must also close in S7.", "S9 is position evidence only.")
    for i,net in enumerate(["HEALTH_B","HEALTH_R","DOCK_B","DOCK_R"]):
        c(90070+i,net,"Tee.S"+str(7+i))
        cable(net,24,145 if i%2 else 65,"trunk")
    for i,(start,end,name) in enumerate([("HEALTH_B","HEALTH_OUT","B health"),("HEALTH_IN","HEALTH_A","A health"),
                                     ("DOCK_B","DOCK_L","B dock"),("DOCK_L","DOCK_A","A dock")]):
        button(90071+i,start,end,name)
    c(90062,"HEALTH_OUT","S90071.3")
    c(90061,"HEALTH_IN","S90072.1")


def clocks():
    sheet("Clock","Floating clock, return winding and cap position",
          "C1 continuity stimulus only    •    Through connection on Control J1801 ↔ J1802    •    C4 is isolated from CAN ground and from P2")
    for j,key in enumerate(["A","B"]):
        ref="J180"+str(j+1)
        block(ref+"   /   face "+key,"Four independent clock positions.",
              "A-side C4 passes through L32020.", "No line shield or auxiliary current.")
        ids=["C"+str(k) for k in range(1,5)]
        nets=["TEST_"+key,"CLK_P_"+key,"CLK_N_"+key,"CLK_R_"+key]
        add(ref,"Plug","Clock   /   "+key,"C3-CUP-"+key,"REF A B ISO_R",nets[:3]+[nets[3] if j else "ARF_METAL"],ids=ids)
        item(ref+" contacts",SPRING if j else FLAT,"Clock spring" if j else "Clock flush target",4)
        for k,(net,pin) in enumerate(zip(nets,ids),1):
            c(ref+"."+str(k),net,ref+"."+pin)
            cable(net,24,60,"clock",note="No new joint at pickup")
    block("Dual cap position   /   local wetting","Positive NC and NO indications.",
          "No end-cap power or shared wetting.", "A single moving switch cannot appoint.")
    for j,n in enumerate([9671,9673]):
        nets=[f"K{j+1}_"+s for s in ("WET","NC5","NO5")]
        add("S"+str(n),"Cam","Cap test "+str(j+1),D2B,"COM NC NO",nets)
        for k,net in enumerate(nets):
            c(1871+3*j+k,net,f"S{n}.{k+1}")
    item("End proof","C3-CAM-ADJ","Individual adjustable stop and switch keeper",2)
    item("C3 add","C3-AC-SEAT","Additional captive Y172 carriers, matched guides and insulating webs",2)


def tail():
    sheet("Cap","Single passive cap   /   B at the last station",
          "Only S1, S2, S11, S12, C2 and C3 have metal    •    No P1 or return contacts    •    Two independent operating cams")
    block("J9107   /   keyed blind end","Two deep dielectric wells.",
          "S3…10 have no crimps.", "Protect the unused B metal and pilot lands.")
    ids=["P1","P2"]+["S"+str(k) for k in range(1,13)]
    add("J9107","Plug","End   /   passive",REC,"BLIND BLIND CANH CANL - - - - - - - - Y Z",
        [NC,NC,"END_H","END_L"]+[NC]*8+["END_Y","END_Z"],ids=ids)
    item("Cap sockets",FEMALE,"Only S1, S2, S11 and S12",4)
    block("Fold and termination","One independent lead for each clock leg.",
          "Both 120 Ω resistors belong to the cap.", "Use insulated axial joints, no circuit board.")
    add("J1803","Plug","End   /   return","C3-CUP-K","BLIND A B BLIND","NC END_Y END_Z NC",ids=["C1","C2","C3","C4"])
    item("Cap clock",FLAT,"Clock pair flush targets",2)
    for j,(a,b) in enumerate([("END_H","END_L"),("END_Y","END_Z")]):
        resist(1801+j,"120R   /   1%",a,b,"MRS25000C1200FCT00","0.5 W minimum differential termination")
        for n in (a,b):
            cable(n,24,42,"cap")
    item("Cap shroud","C3-END-2","Wells, key, captive rail, insulating caps over C1/C4 and both extra targets")
    item("Cap actuator","C3-CAM-K","Independent operating cam, captive adjuster and lock",2)


def transfers():
    sheet("Evidence","Limited test and handover conductors",
          "Eleven supplementary direct links    •    Only 3V3/PGND signals    •    Returns on the signed Control grounds    •    No force current")
    for i,net in enumerate("L_BIAS B_BIAS L_PLUS B_PLUS L_MINUS B_MINUS D_REVERSE B_REVERSE L_LOAD B_LOAD EQ_REQ".split()):
        n=31700+i
        if i in (0,4,8):
            block(["Cold and positive signs","Release and reverse signs","Burden and equalization outputs"][i//4],
                  "C1 Power and C2 Control pads on one wire.",
                  "Proof inputs pull down at the receiver.", "Use the two native child drawings for logic.")
        p(n,net,f"Control.J{n}.1")
        c(n,net,f"Power.J{n}.1")
        cable(net,26,80,"arm evidence")
    for i,(tag,high,low,through) in enumerate([("AP2","AC_P2","P2","AP2_METAL"),
                                            ("BOND","J104_N","P2","J104_N"),
                                            ("ARF","AC_REF","CLK_R_A","ARF_METAL")]):
        n=32000+10*i
        sheet("Probe"+tag,"Direct continuity   /   "+["A to far P2","local bond to P2","A to far C4"][i],
              "Coreless winding around one continuous conductor    •    Calibration threads the opposite way    •    Never bridge a DC return")
        block("Local paired wires","Primary block belongs to the winding.",
              "Use one isolated secondary per challenge.", "Sensor return to PICK_M, never to the seam.")
        g=lambda name:tag+"_"+name
        for j,net in enumerate(["TX","TN","RX","M"]):
            c(n+j,g(net),("T" if j<2 else "L")+str(n)+"."+str(1+j%2) if j!=1 else f"C{n}.1")
            cable(g(net),24,75,"T"+str(n)+(" primary" if j<2 else " receiver"))
        cap(n,"1 µF   /   63 V",g("TN"),g("N"),"MKS2B041001K00KSSD","DC block on winding")
        add("T"+str(n),"Pulse","1 : 1   /   "+tag,"C3-PULSE","P+ P- S+ S-",[g(x) for x in ["TX","N","H","L"]])
        block("Secondary and burden","The high side reaches the far pickup.",
              "The low side returns from the local tap.", "Both DC blocks must survive the fault.")
        resist(n,"39R   /   1%",g("H"),g("SRC"),"MRS25000C3909FCT00","Source-limited continuity impulse")
        for j,(a,b) in enumerate([(g("SRC"),high),(low,g("L"))]):
            cap(n+1+j,"33 nF   /   250 V",a,b,"MKS2D023301A00KSSD","AC-only trial, verify repetitive dV/dt")
        block("Threaded conductor and calibration","5 to 6 denotes the actual unsplit wire.",
              "3 to 4 opposes that current exactly once.", "1 to 2 senses both with a coreless winding.")
        resist(n+1,"75R   /   1%",g("H"),g("CAL"),"MRS25000C7509FCT00")
        cap(n+3,"8n2   /   250 V",g("CAL"),g("CC"),"MKS2D028201A00KSSD")
        add("L"+str(n),"Pickup","220 T   /   air","C3-AIR","RX MID CAL+ CAL- IN OUT",
            [g("RX"),g("M"),g("CC"),g("L"),through,low])
        item("Probe "+tag,"C3-AIR-MOUNT","Dielectric carrier, winding cover and separate one-turn calibration sleeve")
    item("Pulse installation","C3-T-BOOT","Individual insulating compartment and pair restraint",3)


def service():
    sheet("Checks","Protected dead tests   /   closed covers",
          "No common or fitted meter    •    Contacts have separate limited leads    •    Check case and all energy sources independently")
    for j in range(22):
        if j in (0,7,14):
            block(["Power   /   1 to 7","Power   /   8 to 14","External tabs and launch bank"][j//7],
                  "Live-dead-live and positive lead proving.","Read against each relevant return and case.","A low reading alone proves no isolation.")
        ref="J"+str(31850+j)
        if j<14:
            net=tables["Power"][f"J{31800+j}.1"]["Net"]
            p(31800+j,net,ref+".1")
        else:
            net="TAB"+str(j-14)
        add(ref,"Jack",net,"C3-CHECK-2","TEST",net,"Single insulated 2 mm test well with recessed contact")
        cable(net,26,120,"service")
    item("Test block","C3-CHECK-DOOR","Keyed insulating shutter and separate legends, no common return")


def build():
    board_pairs()
    battery()
    clips()
    launch()
    profile()
    controls()
    fuses()
    trunk()
    clocks()
    transfers()
    service()
    tail()
    for which,rows in tables.items():
        missing={(which,pad) for pad in rows}-set(board)-set(locally)
        assert not missing,missing
    assert not(set(board)&set(locally))
    return parts


if __name__=="__main__":
    build()
    print(len(parts),len(pages),len(board),len(locally))
