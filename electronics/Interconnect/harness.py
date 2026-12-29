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
    if code in (D2,D2B,"D2F-01"):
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
    assert len(pairs)==31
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
               7816:"12 V",7819:"R9670",7820:"R9670",7821:"R502",7822:"R502"}.get(n,"local")
        cable(net,gauge,80,style,note="Dedicated pair" if style!="local" else "Guarded board pair")
    for which,rows in tables.items():
        for pad,t in rows.items():
            if t["Link"].startswith("Copper"):
                locally[which,pad]=t["Mate"]


def battery():
    sheet("Battery","Guarded battery posts and common return",
          "Battery is external    •    JBAT moving and fixed are captive    •    F101 precedes all draws    •    Battery negative is bonded to P2 inside Power")
    block("Protected positive jaw","K and V are independent teeth.", "J is taken at the moving force tooth.", "Source cartridge ahead of the cable.")
    add("BT101","Battery","Qualified floating pack",LAND,"PLUS MINUS",["POST_P","POST_N"],
        "External, no pack entitlement",qty=0)
    for i,tag in enumerate("PN"):
        if i:
            block("Negative jaw","Shared power negative.",
                  "K and V must close on the post.", "Only floating, compatible packs.")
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
    block("Board feed","No switched return or starter bypass.",
          "J101 is an internal termination.", "Verify polarity before insertion.")
    for i,tag in enumerate("PN"):
        pair("X101"+str(i+1),"JBAT_"+tag,"PORT_"+tag,value="J101."+str(i+1)+" captive")
        p(7840+i,"PORT_"+tag,"J101."+str(i+1))
        cable("PORT_"+tag,10,65,"battery")
        cable("JBAT_"+tag,10,85,"boot",note="No takeoff before R9670")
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


def start():
    sheet("Start","Momentary power and pilot selection",
          "Press START to energize control power only    •    PB9 maintains AUX_HOLD    •    No automatic close on boot or restart")
    block("Local START","Normally open momentary contact.",
          "Switches the remote input to PGND.", "Verify actual contact load and leakage.")
    button(9672,"START_N","START_RETURN","Momentary START",code="D2F-01")
    p(7845,"START_N","S9672.1")
    p(7846,"START_RETURN","S9672.3")
    item("Start actuator","C3-START-PLUNGER","Insulated return-spring operator, position and overtravel pending")
    block("Pilot appointment","The pilot alone precharges a dark bus.",
          "The physical key selects the clock master.", "No grant from a key on its own.")
    add("S9685","Cam","Pilot appoint",D2,"COM NC NO","WET MEMBER_OK PILOT_OK")
    c(31200,"MEMBER_OK","S9685.2")
    c(7650,"PILOT_OK","S9685.3")
    item("Pilot token","C3-PILOT","One physical S02 token in the assembled kit",group="Kit")
    block("Resistor thermal loop","Normally closed switches in series.",
          "Loss of the loop drops FAULT_N.", "A slow case switch cannot clear a short.")
    for n,a,b in [(414,"TH2","COOL_TEST"),(415,"COOL_TEST","COOL_A"),
                  (503,"COOL_A","COOL_B"),(504,"COOL_B","TH3")]:
        cutoff(n,a,b,"R"+str(n)+"   /   NC")
    item("Pair R415","C3-RH050-PAIR","Pulse load to Power, short paired 18 AWG leads, 90 mm each, verify heat and inductance")
    for n in (414,503,504):
        item(f"Pair R{n}","C3-RH025-PAIR","Chassis resistor lead pair to Power, two 20 AWG leads, 90 mm each")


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
    for j,s in enumerate(["F501","F1101",None,"Spreader","C502","P2 socket"]):
        if s is None:
            continue  # TH2 to TH3 is the four-resistor thermal chain.
        cutoff(9410+j,nodes[j],nodes[j+1],s+"   /   NC")
    c(7601,"FAULT_N","TS9415.2")
    item("Thermal clips","C3-THERM-FIX","Independent dielectric case clamp, steel keeper and insulation",8)
    item("Panel restraint","C3-PANEL-GUARD","Service-key capture, separate E-stop ring, hinge and captive screw")


def fuses():
    sheet("Branches","Two external cartridges and permanent tee",
          "Power OUT_F → FH501 deep → BUS_TAP → FH1101 deep at TEE_F → J7843 → J7844 → P1    •    No circuit may bypass either link")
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
        ref="J"+side+"9105"
        block(ref+"   /   face "+side, "Power and signal inserts in one keyed guard.",
              "PP pair fitted. S5/6 and S9/10 empty.", "Empty cavities at S11 and S12." if not j else "S11 and S12 are local TX only.")
        nets=["P1","AP2_METAL" if not j else "P2","CANH","CANL","LOAD_EN","LOAD_RET",
              NC,NC,"INTERLOCK_"+side,"INTERLOCK_R",NC,NC]
        nets+=["TX_Y","TX_Z"] if j else [NC,NC]
        ids=["P1","P2"]+["S"+str(k) for k in range(1,13)]
        add(ref,"Plug","Station   /   "+side,[REC,HDR][j],"BUS48 P2 CANH CANL ENABLE RETURN - - LOOP RET - - Y Z",nets,ids=ids)
        pp(ref)
        item(ref+" signals",[FEMALE,MALE][j],"Micro-Fit AWG24 single conductor crimp",6+2*j)
        item(ref+" guard","C3-RAIL-"+side,"PP floating carrier, keyed guide, stop, pre-entry shutter and captive fastening")
        for k in [0,1]:
            r=f"J{9193+k-2*j}"
            add(r,"Pilot","P2 challenge" if not k else "C4 challenge",FLAT if j else SPRING,"Q",
                [(["AC_P2","AC_REF"],["P2","CLK_R_B"])[j][k]])
    for net in ["AP2_METAL","P2"]:
        cable(net,10,56,"pitch",note="Actual A conductor threads L32000")
    # A and B use a continuous hot conductor with a protected tee.
    cable("PITCH_P1",10,112,"pitch",note="JA9105.P1 → W9601.P1 → JB9105.P1. Separate branch to Power")
    block("CAN and load enable","S1 through S4 pass straight through.",
          "Only the keyed master drives S3/S4.", "Leave the return free of any harness bond.")
    for n,sig,dest in [(7403,"CANH","S1"),(7402,"CANL","S2"),
                       (2611,"LOAD_EN","S3"),(2613,"LOAD_RET","S4"),
                       (7411,"TX_Y","B.S11"),(7412,"TX_Z","B.S12")]:
        c(n,sig,"J"+dest[0]+"9105"+dest[1:] if "." in dest else "Tee."+dest)
        cable(sig,24,110 if n in (7411,7412) else 145,"trunk")
    block("Passive interlock","Master taps S7 before both latches.",
          "Seat, lock, stop and 2k20 at inverter.", "S8 returns directly to the master.")
    for i,net in enumerate(["INTERLOCK_B","INTERLOCK_R"]):
        c(90070+i,net,"Tee.S"+str(7+i))
        cable(net,24,145 if i else 65,"trunk")
    button(90071,"INTERLOCK_B","INTERLOCK_MID","B latch")
    button(90072,"INTERLOCK_MID","INTERLOCK_A","A latch")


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


def build():
    board_pairs()
    battery()
    clips()
    start()
    controls()
    fuses()
    trunk()
    clocks()
    transfers()
    tail()
    for which,rows in tables.items():
        missing={(which,pad) for pad in rows}-set(board)-set(locally)
        assert not missing,missing
    assert not(set(board)&set(locally))
    return parts


if __name__=="__main__":
    build()
    print(len(parts),len(pages),len(board),len(locally))
