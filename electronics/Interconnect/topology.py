"""Whole-chain continuity from actual nets, including dark stations and signal shorts.
The graph represents copper and declared low-impedance closures, not a dielectric model.
"""
from collections import defaultdict
from assembly import *


THERMALS=("TS9410","TS9411","TS414","TS415","TS503","TS504","TS9413","TS9414","TS9415")


class Graph:
    def __init__(self):
        self.leader={}

    def root(self,v):
        old=self.leader.setdefault(v,v)
        if old!=v:
            self.leader[v]=self.root(old)
        return self.leader[v]

    def join(self,*members):
        base=self.root(members[0])
        for b in members[1:]:
            self.leader[self.root(b)]=base

    def same(self,a,b):
        return self.root(a)==self.root(b)


def base(f,boards,mat,*,missing=(),force=True,stops=True,boot=True,grounded=False,start=False):
    g=Graph()
    skip=set(missing)
    def add(scope,wires):
        groups=defaultdict(list)
        for pin,net in wires.items():
            if net!=NC:
                groups[net].append(scope+"."+pin)
        for contacts in groups.values():
            g.join(*contacts)
    add("INV",boards["Inverter"])
    for site in SITES:
        add(site,{i:n for i,n in f.items() if parts[i.split(".")[0]].scope=="Station"})
        for which in ("Power","Control"):
            add(site+"."+which,boards[which])
        for (which,pad),(ref,net,dest) in board.items():
            g.join(site+"."+ref+".1",site+"."+which+"."+pad)
        def through(r,a=1,b=2):
            key=site+"."+r
            if key not in skip:
                pair=(key+"."+str(a),key+"."+str(b))
                assert all(point in g.leader for point in pair),pair
                g.join(*pair)
        for ref in ("W101","W102","W9515","W9516","W9602","W9603","X1011","X1012","F101","F501","F1101"):
            through(ref)
        for j,r in enumerate(("FH501","FH1101")):
            through(r,1+j,"D")
            through(r,"C",2-j)
        for i in (1,2):
            through("JAW"+str(i))
        if stops:
            through("S9400",11,12)
            through("S9400",21,22)
            for n in (90071,90072):
                through("S"+str(n),1,3)
        # Explicitly select only the far end. These are ideal relay contact
        # states for tracing, not evidence that the master can actually arm.
        if site=="S03":
            for n in (90070,90071):
                through("Control.K"+str(n),4,6)
            if force:
                for n in (2601,2602):
                    through("Control.K"+str(n),4,6)
        # Low-resistance shunts conduct without firmware or auxiliary power.
        # 1/3 are the force terminals on both WSK2512 packages. Never use
        # the sense terminals as an artificial return in the continuity model.
        through("Power.R9670",1,3)
        through("Power.R502",1,3)
        if force:
            through("Power.K402",3,4)
            through("Power.K501",1,2)
        # The normally open switch can only request control power.
        if start:
            through("S9672",1,3)
        for ref in THERMALS:
            through(ref)
        if grounded:
            g.join(site+".BT101.2","external")
    if stops:
        for r in ("INV.S90007","INV.S90008","INV.S9150"):
            if r not in skip:
                g.join(r+".11",r+".12")
    add("Cap",{i:n for i,n in f.items() if parts[i.split(".")[0]].scope=="Cap"})
    for kind,left,a,x,right,b,y,active,_ in mat:
        if kind=="boot" and not boot:
            continue
        if active=="contact" and left+"."+a not in skip and right+"."+b not in skip:
            g.join(left+"."+a,right+"."+b)
    return g


def require(native,project,ref,expected):
    for pin,node in expected.items():
        actual=native[project][ref+"."+str(pin)]
        assert actual==node,(project,ref,pin,actual,node)


def coverage(native):
    p=lambda r,e:require(native,"Power",r,e)
    q=lambda r,e:require(native,"Control",r,e)
    i=lambda r,e:require(native,"Inverter",r,e)
    p("J554",{1:"PGND"})
    for r,e in {
        "J7840":{1:"PORT_P"}, "J7841":{1:"PGND"}, "J7842":{1:"OUT_F"},
        "J7843":{1:"P1"}, "J7844":{1:"P1"}, "J7845":{1:"START_N"}, "J7846":{1:"PGND"},
        "R9670":{1:"PORT_P",2:"SNS_HI",3:"BAT_F",4:"SNS_LO"},
        "R502":{1:"OUT_AN",2:"OUT_KP",3:"OUT_F",4:"OUT_KN"},
        "K402":{3:"BAT_F",6:"BAT_F",4:"LV_IN",5:"LV_IN"},
        "R415":{1:"L_IN",2:"TEST_D"}, "R97702":{1:"TEST_REQ",2:"TEST_IN"},
        "Q415":{1:"PGND",2:"PGND",3:"PGND",4:"TEST_G",5:"TEST_D"},
        "U415":{1:"V12_LOCAL",4:"PGND",5:"PGND",6:"TEST_IN"},
        "D415":{1:"TEST_D",2:"PGND"},
        "JP401":{1:"LV_IN",2:"L_IN"}, "K501":{1:"HV_LOCAL",2:"OUT_AN"},
        "Q90007":{1:"A_SRC",5:"BAT_F"}, "Q90008":{1:"A_SRC",5:"PRE_R"},
        "Q90009":{1:"B_SRC",5:"HV_LOCAL"}, "Q90010":{1:"B_SRC",5:"RES_HI"},
        "R414":{1:"PRE_R",2:"LV_IN"}, "R503":{1:"RES_HI",2:"RES_MID"},
        "R504":{1:"RES_MID",2:"OUT_AN"}, "F9671":{1:"BAT_F",2:"AUX_B"},
        "F9673":{1:"P1",2:"AUX_P"}, "D9671":{1:"BRICK_IN",2:"AUX_B"},
        "D9673":{1:"BRICK_IN",2:"AUX_P"}
    }.items():
        p(r,e)
    for pair in read(ROOT/"docs"/"relay-pairs.csv"):
        for which,label in [("Power","Net_P"),("Control","Net_C")]:
            pin=pair[which]
            assert native[which][pin]==pair[label],(which,pin,native[which][pin],pair[label])
    assert not any(pin.partition(".")[0] in {"D503","D504","D507","K401","K502","U9670","U401"}
                   for pin in native["Power"])
    # The only electrical path out of each insulated bead is its sensor pair.
    w=lambda r,e:require(native,"Interconnect",r,e)
    w("B1401",{1:"MOTOR",2:"MOTOR_N",3:NC,4:NC})
    w("S9400",{11:"WET",12:"LOCAL_NC",21:"PANEL_N",22:"INPUT_LOSS"})
    w("W9602",{1:"AP2_METAL",2:"P2"})
    w("W9603",{1:"J104_N",2:"P2"})
    w("J1801",dict(C1="TEST_A",C2="CLK_P_A",C3="CLK_N_A",C4="ARF_METAL"))
    w("BT101",{1:"POST_P",2:"POST_N"})
    w("F101",{1:"TOOTH_P",2:"FUSED_P"})
    w("W101",{1:"FUSED_P",2:"CABLE_P"})
    w("W102",{1:"TOOTH_N",2:"CABLE_N"})
    w("JBAT1",{1:"CABLE_P",2:"CABLE_N"})
    w("JBAT2",{1:"JBAT_P",2:"JBAT_N"})
    for pad,net in ((1401,"FAN12"),(1402,"PGND"),(7601,"FAULT_N"),(7616,"INPUT_LOSS"),
                    (7618,"PGND"),(7642,"WITNESS_V"),(7527,"T_AMB"),(7528,"PGND")):
        q(f"J{pad}",{1:net})
    for ref in ("B1402","XCJ1403P1","R9401","D9401","J9191","J9192","J9193","J9194",
                "L32000","L32010","L32020","T32000","T32010","T32020"):
        assert not any(pin.startswith(ref+".") for pin in native["Interconnect"]),ref
    for j,tag in enumerate("PN"):
        n=31000+j*100
        w(f"JAW{j+1}",{1:"POST_"+tag,2:"TOOTH_"+tag})
        w(f"RT{101+j}",{1:"RT_H_"+tag,2:"RT_L_"+tag})
        for k,side in enumerate("HL"):
            net="CLIP_"+tag+"_T"+side
            contact=5*j+4+k
            signal=tag+("_T" if k==0 else "_COM")
            w(f"R{10106+10*j+k}",{1:"RT_"+side+"_"+tag,2:net})
            w("J110",{contact:net})
            w(f"J{102+j}",{contact:signal})
            q(f"J{n+3+k}",{1:signal})
        for contact in range(1+5*j,4+5*j):
            w("J110",{contact:NC})
            w(f"J{102+j}",{contact:NC})
        q(f"R{n+14}",{1:"V3V3_LOCAL",2:tag+"_T"})
        q(f"R{n+15}",{1:tag+"_COM",2:"PGND"})
    q("U31003",{1:"P_WINDOW_OK",2:"P_WINDOW_OK",3:"V3V3_LOCAL",4:"T_MIN",5:"P_T",
                6:"P_T",7:"T_MAX",8:"T_MIN",9:"N_T",10:"N_T",11:"T_MAX",12:"PGND",
                13:"N_WINDOW_OK",14:"N_WINDOW_OK"})
    q("F1401",{1:"V12_LOCAL",2:"FAN12"})
    q("U1802",{18:"CLIP_OK",34:"CHECK_SEAT",42:"FAULT_N",58:"N_WINDOW_OK",16:"PORT_LOCKED",17:"RAILS_OK"})
    q("U530",{10:"POST_I",11:"MAIN_REV_REF",13:"MAIN_REVERSE"})
    q("U1856",{1:"MAIN_REVERSE",6:"INPUT_LOSS",7:"STOP_N"})
    for first,mid in ((31220,"T_MIN"),(31222,"T_MAX")):
        q(f"R{first}",{1:"V3V3_LOCAL",2:mid})
        q(f"R{first+1}",{1:mid,2:"PGND"})
    q("R31319",{1:"P_WINDOW_OK",2:"CLIP_OK"})
    q("R31320",{1:"CLIP_OK",2:"PGND"})
    q("U1801",{2:"CLK_RX",3:"PGND",4:"CLK_DE",5:"CLK_D",6:"PGND",7:"PGND",9:"TX_Y",
                10:"TX_Z",11:"CLK_B",12:"CLK_A",13:"V3V3_LOCAL",14:"V3V3_LOCAL"})
    q("U707",{1:"FDCAN_TX",2:"PGND",3:"V5_LOCAL",4:"FDCAN_RX",5:"V3V3_LOCAL",
               6:"CANL",7:"CANH",8:"PGND"})
    for n,k,contact,source in [(2611,3,2601,"LOAD_LIMIT"),(2613,4,2602,"PGND"),
                               (90070,7,90070,"END_SENSE"),(90071,8,90071,"PGND")]:
        q(f"J{n}",{1:f"S{k}_T"})
        q(f"K{contact}",{4:source,6:f"S{k}_T"})
    i("J9106",dict(P1="P1",P2="P2",S1="CANH",S2="CANL",S3="LOAD_EN",S4="LOAD_RET",
                    S5=NC,S6=NC,S7="INTERLOCK",S8="INTERLOCK_R",S9=NC,S10=NC,S11=NC,S12=NC))
    for j in (1801,1802):
        q(f"J{j}",{1:"REF_TEST",2:"CLK_A",3:"CLK_B",4:"CLK_R_ISO"})
    q("R90100",{1:"V3V3_LOCAL",2:"END_SENSE"})
    q("R90101",{1:"END_SENSE",2:"END_ADC"})
    q("U701",{11:"END_ADC",36:"OUT_MATCH",37:"INTERLOCK_OK"})
    i("R2207",{1:"REF_TEST",2:"CLK_R_ISO"})
    i("U9122",{1:"LOAD_EN",2:"LOAD_RET",3:"RC2",4:"RC1"})
    i("J402",{1:"RC1",2:"RC2"})
    i("INV90001",{"R1":"RC1","R2":"RC2","DCP":"INV48_P","DCN":"P2"})
    i("F2101",{1:"P1",2:"INV48_P"})
    i("S90007",{11:"INTERLOCK",12:"SEAT"})
    i("S90008",{11:"SEAT",12:"LOCK"})
    i("S9150",{11:"LOCK",12:"STOP"})
    i("R9115",{1:"STOP",2:"INTERLOCK_R"})
    # The only CAN and phase terminators are at the two physical ends.
    w("R1801",{1:"END_H",2:"END_L"})
    w("R1802",{1:"END_Y",2:"END_Z"})
    i("R2205",{1:"CANH",2:"CANL"})
    i("R2206",{1:"CLK_A",2:"CLK_B"})
    for pair in ({"CANH","CANL"},{"CLK_A","CLK_B"}):
        for pin,net in native["Control"].items():
            if net in pair and pin.startswith("R") and pin.endswith(".1"):
                assert native["Control"][pin[:-1]+"2"] not in pair-{net},pin


def check_signals(g):
    master_return=g.same("S03.Power.J554.1","INV.J9106.P2")
    # Deliberately short the populated line contacts. Only the selected
    # master can reference the returned pairs to its own PGND.
    for h in SITES:
        pins=[f"{h}.JA9105.S{i}" for i in (1,2,3,4,7,8)]+[f"{h}.J1801.C{i}" for i in range(1,5)]
        pins+=[f"{h}.JB9105.S{i}" for i in (1,2,3,4,7,8,11,12)]
        g.join(*pins)
    for h in SITES:
        assert g.same(h+".JA9105.S1","S03.Power.J554.1")
        assert g.same(h+".JA9105.S1","INV.J9106.P2")==master_return
        assert not g.same(h+".JA9105.S1",h+".JA9105.P1")


def audit(f,native,mat,out):
    coverage(native)
    rows=[]
    def test(group,name,actual,expected,detail):
        assert bool(actual)==expected,(group,name,actual,expected)
        rows.append([group,name,"joined" if actual else "separate",detail,HOLD])
    g=base(f,native,mat)
    paths={3:("S03.Control.K2601.4","INV.U9122.1"),4:("S03.Control.J2613.1","INV.U9122.2"),
           7:("S03.Control.K90070.4","INV.R9115.1"),8:("S03.Control.J90071.1","INV.R9115.2")}
    # Open the driven contacts to check the two returns separately. When
    # enabled both returns meet only at S03 PGND, never on the harness.
    passive=base(f,native,mat,force=False)
    for pair,local,remote in (("CAN","R1801","R2205"),("clock","R1802","R2206")):
        for pin in (1,2):
            src=f"Cap.{local}.{pin}"
            dest=f"INV.{remote}.{pin}"
            test("chain",f"{pair} end {pin}",passive.same(src,dest),True,"Permanent end resistors on one continuous pair")
            test("chain",f"{pair} split {pin}",passive.same(src,f"INV.{remote}.{3-pin}"),False,"No copper short across the pair")
    for k,(src,end) in paths.items():
        test("chain",f"S{k} complete",g.same(src,end),True,"From keyed S03 to physical load")
        for j,(_,other) in paths.items():
            if j>k:
                test("chain",f"S{k} separate S{j}",passive.same(end,other),False,"No harness bridge")
        for rc in ("INV.J402.1","INV.J402.2"):
            test("chain",f"S{k} isolated {rc}",g.same(end,rc),False,"PhotoMOS barrier")
    for lost in ("INV.S90007","INV.S90008","INV.S9150"):
        bad=base(f,native,mat,missing=[lost])
        test("chain",lost,bad.same(*paths[7]),False,"One open inverter contact breaks S7")
    for n in (2601,2602,90070,90071):
        bad=base(f,native,mat,missing=[f"S03.Control.K{n}"])
        k={2601:3,2602:4,90070:7,90071:8}[n]
        test("chain",f"K{n} open",bad.same(f"S03.Control.K{n}.4",paths[k][1]),False,"Master contact opens")
    cold=base(f,native,mat,missing=[f"S03.Control.K{j}" for j in (2601,2602,90070,90071)])
    for s in SITES:
        same=lambda a,b:g.same(s+"."+a,s+"."+b)
        for arm,a,b in [("positive","BT101.1","Power.J7840.1"),("negative","BT101.2","Power.J7841.1"),
                        ("PGND","Power.J554.1","JB9105.P2"),("return","Power.J554.1","JA9105.P2"),
                        ("P1","Power.J7844.1","JB9105.P1"),("fuses","Power.J7842.1","Power.J7843.1")]:
            test(s,arm,same(a,b),True,a+" to "+b)
        for a,b in [("TP1202.1","J7822.1"),("TP1203.1","J7821.1"),("TP8401.1","J7819.1"),("TP8402.1","J7820.1")]:
            test(s,a,same("Control."+a,"Power."+b),True,"Remote Kelvin, never the power pad")
        for k in (1,2):
            test(s,f"passive CAN {k}",g.same(s+f".JA9105.S{k}","Cap.J9107.S"+str(k)),True,"Even dark tap")
        for k in range(1,5):
            test(s,f"clock {k}",g.same(s+f".J1802.C{k}","INV.JINV1.C"+str(k)),True,"Direct field leads and Control copper")
        for k,(src,end) in paths.items():
            test(s,f"passive S{k}",passive.same(s+f".JB9105.S{k}",end),True,"Seated without station power")
            bad=base(f,native,mat,missing=[s+f".JA9105.S{k}"])
            test(s,f"sever S{k}",bad.same(src,end),False,"No substitute conductor")
        for k in (5,6,9,10):
            for face in "AB":
                assert f[f"J{face}9105.S{k}"]==NC
        for n in (2601,2602,90070,90071):
            # The contacts are modeled open on followers. A harness bypass
            # could still reach the master through common PGND. Check in
            # isolation before closing any master contact.
            test(s,f"isolated tap K{n}",cold.same(s+f".Control.K{n}.4",s+f".Control.K{n}.6"),False,"No bypass around open pole")
        for k in (11,12):
            test(s,f"fold TX{k}",g.same(s+f".JB9105.S{k}","INV.JINV1.C"+str(k-9)),s=="S03","Physical cap only")
        for node in ("Control.J1801.4","Control.J7402.1"):
            test(s,"no copper bond "+node,same(node,"Power.J554.1"),False,"No direct copper return. Bus pin clamps not modeled")
        for j,tag in enumerate("PN"):
            for k in (0,1):
                lead=f"R{10106+10*j+k}.2"
                pad=f"Control.J{31003+100*j+k}.1"
                test(s,tag+" "+lead,same(lead,pad),True,"Insulated lead through its assigned contact")
                test(s,tag+" isolated "+lead,same(lead,f"JAW{j+1}.1"),False,"No direct post or force-to-sense copper")
                lost=base(f,native,mat,missing=[s+f".J110.{4+5*j+k}"])
                test(s,"open "+lead,lost.same(s+"."+lead,s+"."+pad),False,"No alternate lead around open contact")
        for pin in (1,2):
            test(s,f"fan power {pin}",same(f"B1401.{pin}",f"Control.J{1400+pin}.1"),True,"Two motor conductors only")
        test(s,"stop return",same("Control.J7618.1","Control.J7616.1"),True,"Second NC contact returns INPUT_LOSS to PGND")
        test(s,"thermal permission",same("Control.J7642.1","Control.J7601.1"),True,"First NC contact feeds nine cutoffs")
        manual=base(f,native,mat,missing=[s+".S9400"])
        for name,left,right in [("stop thermal",7642,7601),("stop direct",7618,7616)]:
            test(s,name,manual.same(f"{s}.Control.J{left}.1",f"{s}.Control.J{right}.1"),False,"Independent stop pole opens")
        for lost in ("F501","F1101"):
            bad=base(f,native,mat,missing=[s+"."+lost])
            test(s,"missing "+lost,bad.same(s+".Power.J7842.1",s+".Power.J7843.1"),False,"No route around either FEC")
        for lost in ("S90071","S90072"):
            bad=base(f,native,mat,missing=[s+"."+lost])
            test(s,"unlatch "+lost,bad.same(*paths[7]),False,"Single series break upstream of the end code")
        for lost in ("JA9105.P2","W9602","W9603","J1801.C4"):
            bad=base(f,native,mat,missing=[s+"."+lost],force=False)
            lower=s+".Power.J554.1"
            far="INV.J9106.P2"
            if lost=="J1801.C4":
                lower=s+".Control.J1801.4"
                far="INV.JINV1.C4"
            test(s,"sever "+lost,bad.same(lower,far),False,"Physical open even at zero instantaneous current")
            if lost!="J1801.C4":
                check_signals(bad)
                test(s,"line short with "+lost,bad.same(lower,far),False,"No metallic bypass with line pins shorted. IC fault currents unmodeled")
    dark=base(f,native,mat,force=False,stops=True)
    wake=base(f,native,mat,force=False,start=True)
    for s in SITES:
        test(s,"live neighbor P1",dark.same("INV.J9106.P1",s+".Power.J7844.1"),True,"P1 is live up to K501 and branch fuse")
        test(s,"open output",dark.same("INV.J9106.P1",s+".Power.K501.1"),False,"No permanent copper bypass around K501")
        test(s,"closed output",g.same("INV.J9106.P1",s+".Power.K501.1"),True,"K501 through R502 and both fuses")
        test(s,"open input",dark.same(s+".BT101.1",s+".Power.K402.4"),False,"No permanent copper bypass around K402")
        test(s,"closed input",g.same(s+".BT101.1",s+".Power.K402.4"),True,"K402 downstream of battery shunt")
        test(s,"DNP block",g.same(s+".BT101.1",s+".Power.JP401.2"),False,"Physical inhibit stays open")
        test(s,"load behind JP401",g.same(s+".BT101.1",s+".Power.R415.1"),False,"No bypass around physical cut")
        test(s,"pulse request",g.same(s+".Control.J7636.1",s+".Power.J7836.1"),True,"Dedicated 3.3 V request")
        test(s,"pulse inhibit",g.same(s+".Control.J7636.1",s+".Power.U415.6"),False,"R97702 remains open")
        test(s,"thermal chain",g.same(s+".S9400.12",s+".Control.J7601.1"),True,"All nine thermal contacts closed")
        for ref in THERMALS:
            thermal=base(f,native,mat,missing=[s+"."+ref])
            test(s,"load heat" if ref=="TS415" else "open "+ref,
                 thermal.same(s+".Control.J7642.1",s+".Control.J7601.1"),False,
                 ref+" interrupts FAULT_N even while the E-stop remains closed")
        test(s,"start released",dark.same(s+".Power.J7845.1",s+".Power.J7846.1"),False,"Control power request released")
        test(s,"start pressed",wake.same(s+".Power.J7845.1",s+".Power.J7846.1"),True,"Momentary START to PGND")
        test(s,"wake alone",wake.same(s+".BT101.1",s+".Power.K402.4"),False,"Actuating START cannot directly close K402")
        cut=base(f,native,mat,missing=[s+".F101"])
        test(s,"in-line fuse",cut.same(s+".BT101.1",s+".Power.F9671.1"),False,"No direct takeoff around F101")
        test(s,"downstream cable",cut.same(s+".BT101.1",s+".JBAT1.1"),False,"Open F101 separates the positive plug from its post")
        test(s,"unfused tail",cut.same(s+".BT101.1",s+".F101.1"),True,"JAW1 and its first 14 AWG leg remain connected to the post")
        for missing,pin,source in [("R9670","F9671.1",s+".BT101.1"),("R502","K501.1","INV.J9106.P1")]:
            broken=base(f,native,mat,missing=[s+".Power."+missing])
            test(s,"loss of "+missing,broken.same(source,s+".Power."+pin),False,"No parallel copper or sense bypass")
        test(s,"negative cold",dark.same("INV.J9106.P2",s+".BT101.2"),True,"Intentional common negative while attached")
        test(s,"cold loop",dark.same(s+".JA9105.S7",s+".JB9105.S7"),True,"Seated latches are passive")
    off=base(f,native,mat,boot=False)
    test("zero","boots absent",off.same("S01.BT101.2","INV.J9106.P2"),False,"Even with both relays modeled closed")
    test("zero","fused positive absent",off.same("S01.BT101.1","S01.Power.J7840.1"),False,"Boot removed, both power contacts and all four sensor leads open")
    # A second unintended ground bond is consequential. Keep this adverse
    # result separate from the single-open checks with intact insulation.
    for k in (4,8):
        bad=base(f,native,mat,missing=["S02.JA9105.P2"])
        bad.join("S01.Power.J554.1",f"S01.JB9105.S{k}")
        test("excluded",f"second S{k} ground",bad.same("S01.Power.J554.1","S02.Power.J554.1"),True,
             "Follower return contact welded or conductor grounded, bypasses broken P2")
    # Negative control: two unauthorized outside bonds CAN carry return.
    bad=base(f,native,mat,missing=["S02.JA9105.P2"])
    test("excluded","no outside bonds",bad.same("S01.Power.J554.1","S02.Power.J554.1"),False,"Separated P2 at site 2")
    bad.join("S01.BT101.2","S02.BT101.2")
    test("excluded","two charger returns",bad.same("S01.Power.J554.1","S02.Power.J554.1"),True,"Unsafe bypass, isolation is a mandatory premise")
    # Two accidental grounds exchange the roles of the power return and the
    # isolated link reference. The same pair of bonds can mask either open.
    for missing in ("JA9105.P2","W9603","J1801.C4"):
        bad=base(f,native,mat,missing=["S02."+missing],force=False)
        if missing=="J1801.C4":
            pair=("S03.Control.J1802.4","INV.R2207.2")
            detail="Broken spare C4 bypasses gap via two P2 faults"
        else:
            pair=("S02.Power.J554.1","INV.J9106.P2")
            detail="Station return now runs through the C4 spare"
        for count in range(3):
            if count:
                bad.join(f"S0{count}.Power.J554.1",f"S0{count}.J1801.C4")
            test("excluded",f"open {missing} and {count} C4 grounds",bad.same(*pair),count==2,
                 detail if count==2 else "No parallel copper with fewer than two bonds")
        test("excluded",f"clock conductors remain with open {missing}",
             all(bad.same(f"S03.Control.J1802.{pin}",f"INV.JINV1.C{pin}") for pin in (2,3)),
             True,"Differential pair continuity cannot certify either return")
    for row in read(FIT/"Keys.csv"):
        if row["pair"] in ("JA_Key","JB_Key"):
            test("legacy",row["pair"]+" "+row["entry"],float(row["stop_margin_mm"])<=0,False,
                 "Registered stop trial only. Bare inserts remain hazardous")
    out("Continuity","Site Challenge Copper Observation State",rows)
    return len(rows)
