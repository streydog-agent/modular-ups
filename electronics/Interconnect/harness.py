"""One station plus the separately identified passive key. Components outside both PCBs.
Separate detachable contacts from continuous conductors and stationary tees.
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
CLAMPS=("BU-111-2","BU-111-0")
HOLDER="01500603Z"
SPLICE="19164-0077"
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
        style={570:"bias status",571:"bias status",577:"PA8",576:"PA8",7801:"5 V",7802:"5 V",7815:"12 V",
               7816:"12 V",7819:"R9670",7820:"R9670",7821:"R502",7822:"R502"}.get(n,"local")
        cable(net,gauge,80,style,note="Dedicated pair" if style!="local" else "Guarded board pair")
    for which,rows in tables.items():
        for pad,t in rows.items():
            if t["Link"].startswith("Copper"):
                locally[which,pad]=t["Mate"]


def battery():
    sheet("Battery","Guarded battery posts and common return",
          "External battery    •    Keep the unused jaw insulated on each clip    •    Separate sensor pairs on page 5    •    Power bonds negative to P2")
    block("Positive clamp","Guard the unfused 14 AWG tail from JAW1.",
          "FH101   01500603Z   /   one 14 AWG loop.",
          "FUSED_P   /   SP101   19164-0077   /   A 14 AWG to B 10 AWG.")
    add("BT101","Battery","Qualified floating pack",LAND,"PLUS MINUS",["POST_P","POST_N"],
        "External, no pack entitlement",qty=0)
    for i,tag in enumerate("PN"):
        if i:
            block("Negative clamp","Shared power negative.",
                  "No electrical sensor tap on the post.", "Only floating, compatible packs.")
        add("JAW"+str(i+1),"Jaw",CLAMPS[i]+("   black" if i else "   red"),CLAMPS[i],"POST FORCE",
            ["POST_"+tag,"TOOTH_"+tag],"Single cabled arm. Insulate the opposite terminal and the separate temperature sensor")
        if not i:
            pair("F101","TOOTH_P","FUSED_P","Fuse","20 A   /   in-line","0314020.MXP",
                 "In FH101 after the unfused 14 AWG tail. No clearing credit upstream",1)
            item("FH101",HOLDER,"Littelfuse in-line 3AB holder including both 14 AWG tails from one loop")
            item("SP101",SPLICE,"Molex sealed step-down splice on FUSED_P. A to holder, B to W101")
        wire="FUSED_P" if not i else "TOOTH_N"
        pair("W"+str(101+i),wire,"CABLE_"+tag,value="10 AWG   /   650 mm stock")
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
    item("JBAT lock","C3-BOOT-6","Indexed shroud with two power contacts and four sensor contacts, prevent older boots mating")


def clips():
    sheet("Clips","Temperature at each battery clamp",
          "Insulate both beads and all four wires from the posts    •    Two dedicated wires per sensor    •    No voltage tap on either clamp")
    left=[NC]*10
    right=[NC]*10
    for j,tag in enumerate("PN"):
        block(("Positive" if not j else "Negative")+" clamp",
              "Insulate the 10 kΩ bead on the cable arm.",
              "One 4.99 kΩ resistor in each lead at the bead.",
              "Keep the sensor pair clear of the power contact.")
        pair("RT"+str(101+j),"RT_H_"+tag,"RT_L_"+tag,"NTC","10k   /   jaw "+tag,NTC,
             "Insulated independent sensor",1)
        for k,side in enumerate("HL"):
            idx=5*j+3+k
            name=left[idx]="CLIP_"+tag+"_T"+side
            right[idx]=tag+("_T" if k==0 else "_COM")
            resist(10106+10*j+k,"4k99 0.1%","RT_"+side+"_"+tag,name,"PTF564K9900BYEK",
                   "Thermal lead at jaw, series drift included")
    block("J102 + J103   /   one shell","Fit only pins 4, 5, 9 and 10 on both halves.",
          "J110 moving, J102 and J103 share one fixed shell.", "Keep empty cavities free of metal.")
    add("J110","Plug","Moving   /   ten-way","43020-1000","- - - TH+ TL+ - - - TH- TL-",left)
    add("J102","Plug","Fixed    /   P","43025-1000","- - - TH+ TL+",right[:5])
    add("J103","Plug","Fixed    /   N",MATE,"- - - TH- TL-",right[5:],ids=range(6,11),qty=0)
    block("Direct Control inputs","Both sense circuits reference Control ground.",
          "No contact to the battery jaws or a shield.", "Check insulation and open or shorted leads.")
    for j,net in enumerate(right):
        r=("J102." if j<5 else "J103.")+str(j+1)
        joints.append(("J110."+str(j+1),r,"boot"))
        if net!=NC:
            c(31000+100*(j//5)+j%5,net,r)
            cable(left[j],24,650,"jaw "+net[0])
            cable(net,24,115,"internal jaw "+net[0])
    item("Clip pins",MALE,"Moving boot, verify gauge and insulation",4)
    item("Clip sockets",FEMALE,"Fixed boot, verify gauge and insulation",4)
    item("Breakout","C3-CLIP-SLEEVE","Insulated bead mount, jacket and split per pole. Include positive chafe tube and removable wrap per pair",2)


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
    sheet("Panel","Fan power, stop and temperature cutoffs",
          "Fan power only    •    The nine temperature switches share a normally closed stop loop    •    Release does not prove a dead fuse bay")
    block("Fan and ambient sensor", "Insulate speed and PWM leads separately.",
          "Only 12 V and ground reach the motor.", "Verify full speed with the PWM lead open.")
    add("B1401","Plug","12 V fan","9GA0412P6G001","PLUS GND TACH PWM","MOTOR MOTOR_N NC NC")
    for i,n in enumerate(["MOTOR","MOTOR_N"]):
        c(1401+i,n,"B1401."+str(i+1))
    pair("RT1401","AIR_T","AIR_N","NTC","Ambient   /   10k",NTC,"Insulated local air probe",1)
    c(7527,"AIR_T","RT1401.1")
    c(7528,"AIR_N","RT1401.2")
    item("Motor caps","C3-PWM-SLEEVE","Insulate each unused fan lead separately",2)
    block("Manual and independent stop","Local 3V3 wetting only.",
          "Opening the second NC asserts INPUT_LOSS.", "Test both halves and deliberate rearm.")
    c(7642,"WET","S9400.11")
    add("S9400","EStop","Latched stop","XB5AS8442","NC1 NC1 NC2 NC2","WET LOCAL_NC PANEL_N INPUT_LOSS",ids=[11,12,21,22])
    item("S9400 extra","ZBE102","Second NC contact block, verify stack and wetting")
    c(7616,"INPUT_LOSS","S9400.22")
    c(7618,"PANEL_N","S9400.21")
    button(9401,"WET","BR_CLEAR","Fresh reset")
    c(7617,"BR_CLEAR","S9401.3")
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
    item("Thermal clips","C3-THERM-FIX","Independent dielectric case clamp, steel keeper and insulation",9)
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
          "J104.2 stays bonded to P2 through W9601.", "No test winding or switch in either P2 leg.")
    pair("W9515","BUS_TAP_1","BUS_TAP",value="T15   /   14 AWG")
    pair("W9516","BUS_TAP","BUS_TAP_2",value="T16   /   14 AWG")
    add("J104","Plug","Captive taps","C3-TAP-2","FUSED RETURN","BUS_TAP J104_N")
    p(554,"J104_N","J104.2")
    pair("W9603","J104_N","P2",value="Permanent branch return")
    add("W9601","Tee","Permanent tap","C3-CU-TAP","P1 P2","P1 P2",ids=["P1","P2"])
    p(7844,"P1","W9601.P1")
    cable("BUS_TAP_1",14,65,"export")
    cable("BUS_TAP_2",14,65,"export")
    cable("P1",14,120,"export",1,"Branch to permanent hot tee")
    cable("J104_N",14,120,"export",note="J104.2 to W9601.P2, continuous 14 AWG")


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
    pair("W9602","AP2_METAL","P2",value="Unswitched 10 AWG return")
    # AP2_METAL is the existing inverter-facing pin name. W9602 represents one length of copper.
    cable("AP2_METAL",10,56,"pitch",note="A contact to W9601.P2, unswitched")
    cable("P2",10,56,"pitch",note="W9601.P2 to B contact, unswitched")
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
    sheet("Clock","Differential clock and cap position",
          "C1 and C4 passive only    •    C2 and C3 are the differential pair    •    PGND returns only on P2")
    for j,key in enumerate(["A","B"]):
        ref="J180"+str(j+1)
        block(ref+"   /   face "+key,"Four independent clock positions.",
              "C4 is a spare. No ground bond.", "No line shield or auxiliary current.")
        ids=["C"+str(k) for k in range(1,5)]
        nets=["TEST_"+key,"CLK_P_"+key,"CLK_N_"+key,"CLK_R_B" if j else "ARF_METAL"]
        add(ref,"Plug","Clock   /   "+key,"C3-CUP-"+key,"REF A B ISO_R",nets,ids=ids)
        item(ref+" contacts",SPRING if j else FLAT,"Clock spring" if j else "Clock flush target",4)
        for k,(net,pin) in enumerate(zip(nets,ids),1):
            c(ref+"."+str(k),net,ref+"."+pin)
            cable(net,24,60,"clock",note="Direct lead to Control")
    block("Dual cap position   /   local wetting","Positive NC and NO indications.",
          "No end-cap power or shared wetting.", "A single moving switch cannot appoint.")
    for j,n in enumerate([9671,9673]):
        nets=[f"K{j+1}_"+s for s in ("WET","NC","NO")]
        add("S"+str(n),"Cam","Cap test "+str(j+1),D2B,"COM NC NO",nets)
        for k,net in enumerate(nets):
            c(1871+3*j+k,net,f"S{n}.{k+1}")
    item("End proof","C3-CAM-ADJ","Individual adjustable stop and switch keeper",2)
    item("Face guard","C3-Y172-BLIND","Insulate inverter targets with a dielectric blank at Y172 on face A")


def tail():
    sheet("Cap","Single passive cap   /   B at the last station",
          "Only S1, S2, S11, S12, C2 and C3 have metal    •    No P1 or return contacts    •    Two independent operating cams")
    block("J9107   /   keyed blind end","Two deep dielectric wells.",
          "S3…10 have no crimps.", "Protect unused B contacts.")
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
    item("Cap shroud","C3-END-2","Wells, key, captive rail, insulating caps over C1 and C4")
    item("Cap actuator","C3-CAM-K","Independent operating cam, captive adjuster and lock",2)


def build():
    board_pairs()
    battery()
    clips()
    start()
    controls()
    fuses()
    trunk()
    clocks()
    tail()
    for which,rows in tables.items():
        missing={(which,pad) for pad in rows}-set(board)-set(locally)
        assert not missing,missing
    assert not(set(board)&set(locally))
    return parts


if __name__=="__main__":
    build()
    print(len(parts),len(pages),len(board),len(locally))
