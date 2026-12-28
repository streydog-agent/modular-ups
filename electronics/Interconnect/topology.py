"""Whole-chain continuity from actual nets, including dark stations and signal shorts.
The graph represents copper and declared low-impedance closures, not a dielectric model.
"""
from collections import defaultdict
from assembly import *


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


def base(f,boards,mat,*,missing=(),force=True,stops=True,boot=True,grounded=False):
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
                g.join(key+"."+str(a),key+"."+str(b))
        for ref in ("W101","W102","W9515","W9516","X1011","X1012","W9680","F101","F9672","F501","F1101"):
            through(ref)
        for j,r in enumerate(("FH501","FH1101")):
            through(r,1+j,"D")
            through(r,"C",2-j)
        for ref in ("L32000","L32010","L32020"):
            through(ref,5,6)
            through(ref,3,4)
            through(ref)
        for ref in ("T32000","T32010","T32020"):
            through(ref)
            through(ref,3,4)
        for i in (1,2):
            through("JAW"+str(i))
            for k in (3,4):
                through("JAW"+str(i),1,k)
        # Panel contacts and unpowered optocoupler LED directions are
        # separately tested below. Passive dark CAN and clock remain copper.
        if stops:
            for n in range(90071,90075):
                through("S"+str(n),1,3)
            for n in (90013,90014):
                through("Control.K"+str(n),4,6)
        if force:
            for leg in (11,21):
                through("S0",leg,leg+1)
            for n in (8101,8102):
                through("Power.K"+str(n),3,4)
            through("Power.R9670",1,4)
        if grounded:
            g.join(site+".BT101.2","external")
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
    p("K8101",{3:"RAW_POST_PWR",4:"BAT_RAW"})
    p("K8102",{3:"PORT_N",4:"PGND"})
    p("R401",{1:"SH_C",2:"SNS_HI",3:"SNS_LO",4:"PROT"})
    p("R502",{1:"OUT_AN",2:"OUT_KP",3:"OUT_K",4:"OUT_KN"})
    p("D504",{1:"HV_LOCAL",2:"OUT_AN",3:"HV_LOCAL"})
    for n,node in [(501,"OUT_F"),(502,"RES_HI")]:
        p("K"+str(n),{1:"LOCAL_SW",2:node,3:"COIL12"})
    p("R503",{1:"RES_HI",2:"RES_MID"})
    p("R504",{1:"RES_MID",2:"OUT_F"})
    p("D8102",{1:"COM_CLAMP",2:"COIL12"})
    p("U8101",{9:"COM_CLAMP",11:"BANK_K",12:"OUT_K_LOW",13:"BYP_K",14:"PRE_K"})
    p("U31706",{1:"EQ_LED",2:"EQ_K",4:"EQ_IN",6:"EQ_OUT"})
    p("R31753",{1:"OUT_F",2:"EQ_IN"})
    p("R31754",{1:"EQ_OUT",2:"LOCAL_SW"})
    for j,(a,b) in enumerate([("PRE_R","LV_IN"),("RES_HI","OUT_F"),("OUT_AN","HV_LOCAL")]):
        p(f"U{31700+j}",{1:"GAP_BIAS",2:b,3:a,5:"GAP_BIAS"})
    for j,s in enumerate(("L","B")):
        p(f"Q{31730+j*10}",{1:s+"_LOAD",2:"PGND",3:s+"_LOAD4"})
    p("U31705",{1:"EQ_REQ",2:"ALLOW_A",13:"ALLOW_B",12:"EQ_DRIVE"})
    for j,tag in enumerate("PN"):
        n=31000+j*100
        q(f"U{n}",{1:"V3V3",6:"PGND",9:"V5",10:"PGND",11:tag+"_COM",13:tag+"_COM",15:tag+"_COM"})
        q(f"U{n+2}",{6:tag+"_V",7:tag+"_T",10:tag+"_J",11:tag+"_K"})
    q("R31319",{1:"RAW_CHECK",2:"PROBE_OK"})
    q("U31200",{1:"PRE_TRIP",2:"PGND",3:"PRE_SENSE",4:"PRE_REF",5:"V5_LOCAL"})
    q("U31205",{2:"DIAG_N",3:"PRE_TRIP",5:"TEST_START",9:"PRE_LIMIT",11:"BR_CLEAR",12:"TEST_VALID"})
    q("U1801",{2:"PGND",9:"CLK_R_ISO",11:"TX_Y",12:"TX_Z",13:"CLK_B",14:"CLK_A"})
    q("U90112",{1:"S3_B",3:"S3_A",4:"PGND"})
    q("U90118",{1:"S5_B",3:"S5_A",4:"PGND"})
    i("U2201",{2:"P2",9:"CLK_R_ISO",13:"CANH",12:"CANL"})
    i("R2207",{1:"REF_TEST",2:"CLK_R_ISO"})
    for j,letter in enumerate("AB"):
        i(f"U{9122+j}",{1:"RUN_"+letter+"_P",3:"RUN_"+letter+"_N",4:"P2"})
    for j,(r,net) in enumerate([("AP2","P2"),("BOND","P2"),("ARF","CLK_R_A")]):
        n=32000+10*j
        q("U"+str(n),{1:"AC12",2:r+"_HI",3:r+"_LO",4:"PGND",5:"PGND",6:"STRIKE"})
        q("U"+str(n+1),{1:r+"_UP",2:"PICK_HI",3:r+"_S",5:"PICK_LO",6:r+"_S",7:r+"_DN"})


def check_signals(g):
    # Short only the low-side line transceiver and TVS pins together.
    # Crucially, no isolation barriers or station ground cross that short.
    for h in SITES:
        pins=[f"{h}.J9105A.S{i}" for i in range(1,11)]+[f"{h}.J1801.C{i}" for i in range(1,5)]
        pins+=[f"{h}.J9105B.S{i}" for i in range(1,13)]
        pins.extend([h+".J9193.1",h+".J9194.1"])
        # The two pilot tips are not part of the low-side line fault. Test
        # single pilot-barrier losses independently below.
        g.join(*pins[:-2])
    for h in SITES:
        assert not g.same(h+".J9105A.S1",h+".Power.J554.1")
        assert not g.same(h+".J9105A.S1","INV.J9106.P2")
        assert not g.same(h+".J9105A.S1",h+".J9105A.P1")


def audit(f,native,mat,out):
    coverage(native)
    rows=[]
    def test(group,name,actual,expected,detail):
        assert bool(actual)==expected,(group,name,actual,expected)
        rows.append([group,name,"joined" if actual else "separate",detail,HOLD])
    g=base(f,native,mat)
    for s in SITES:
        same=lambda a,b:g.same(s+"."+a,s+"."+b)
        for arm,a,b in [("positive","BT101.1","Power.J7840.1"),("negative","BT101.2","Power.J7841.1"),
                        ("PGND","Power.J554.1","J9105B.P2"),("return","Power.J554.1","J9105A.P2"),
                        ("P1","Power.J7844.1","J9105B.P1"),("fuses","Power.J7842.1","Power.J7843.1")]:
            test(s,arm,same(a,b),True,a+" to "+b)
        for a,b in [("TP1202.1","J7822.1"),("TP1203.1","J7821.1"),("TP8401.1","J7819.1"),("TP8402.1","J7820.1")]:
            test(s,a,same("Control."+a,"Power."+b),True,"Remote Kelvin, never the power pad")
        for k in (1,2):
            test(s,f"passive CAN {k}",g.same(s+f".J9105A.S{k}","Cap.J9107.S"+str(k)),True,"Even dark tap")
        for k in range(1,5):
            test(s,f"clock {k}",g.same(s+f".J1802.C{k}","INV.JINV1.C"+str(k)),True,"Control copper or unsplit pickup")
        for k in (3,5):
            test(s,f"no RUN bypass {k}",same(f"J9105A.S{k}",f"J9105B.S{k}"),False,"One real series LED per station")
            test(s,f"straight return {k+1}",same(f"J9105A.S{k+1}",f"J9105B.S{k+1}"),True,"No case tie")
        for k in (7,8,9,10):
            test(s,f"health and dock {k}",g.same(s+f".J9105B.S{k}","INV.J9106.S"+str(k)),True,"Both latches seated")
        for k in (11,12):
            test(s,f"fold TX{k}",g.same(s+f".J9105B.S{k}","INV.JINV1.C"+str(k-9)),s=="S03","Physical cap only")
        for node in ("Control.J1801.4","Control.J31004.1","Control.J31104.1","Control.J7402.1"):
            test(s,"isolated "+node,same(node,"Power.J554.1"),False,"C4, jaw or CAN does not use P2")
        for lost in ("F501","F1101"):
            bad=base(f,native,mat,missing=[s+"."+lost])
            test(s,"missing "+lost,bad.same(s+".Power.J7842.1",s+".Power.J7843.1"),False,"No route around either FEC")
        for lost in ("Control.K90013","Control.K90014","S90071","S90072"):
            bad=base(f,native,mat,missing=[s+"."+lost])
            test(s,"stop "+lost,bad.same("S03.J9105B.S7","INV.J9106.S7"),False,"S7 drops even when keyed")
        for lost in ("S90073","S90074"):
            bad=base(f,native,mat,missing=[s+"."+lost])
            test(s,"dock "+lost,bad.same("S03.J9105B.S9","INV.J9106.S9"),False,"S9 drops separately")
        for lost in ("J9105A.P2","L32000","L32010","J1801.C4","L32020"):
            bad=base(f,native,mat,missing=[s+"."+lost],force=False)
            lower=s+".Power.J554.1"
            far="INV.J9106.P2"
            if lost in ("J1801.C4","L32020"):
                lower=s+".Control.J1801.4"
                far="INV.JINV1.C4"
            test(s,"sever "+lost,bad.same(lower,far),False,"Physical open even at zero instantaneous current")
            if "C4" not in lost and lost!="L32020":
                check_signals(bad)
                test(s,"line short with "+lost,bad.same(lower,far),False,"All S and C contacts cross-shorted, no PGND bypass")
    dark=base(f,native,mat,force=False,stops=False)
    for s in SITES:
        test(s,"live neighbor P1",dark.same("INV.J9106.P1",s+".Power.J7844.1"),True,"Dark tap remains hot up to pair B")
        test(s,"dark cell",dark.same("INV.J9106.P1",s+".Power.J7843.1"),False,"No permanent P1 tie around opposed B")
        test(s,"negative cold",dark.same("INV.J9106.P2",s+".BT101.2"),False,"Raw side isolated at both cuts")
        test(s,"cold optics",dark.same(s+".J9105A.S7",s+".J9105B.S7"),False,"Health stops open")
    off=base(f,native,mat,boot=False)
    test("zero","boots absent",off.same("S01.BT101.2","INV.J9106.P2"),False,"Even if S0 and both mains remain closed")
    test("zero","fused positive absent",off.same("S01.BT101.1","S01.Power.J7840.1"),False,"Physical absence of all twelve wires")
    # Negative control: two unauthorized outside bonds CAN carry return.
    bad=base(f,native,mat,missing=["S02.J9105A.P2"])
    test("excluded","no outside bonds",bad.same("S01.Power.J554.1","S02.Power.J554.1"),False,"Separated P2 at site 2")
    bad.join("S01.BT101.2","S02.BT101.2")
    test("excluded","two charger returns",bad.same("S01.Power.J554.1","S02.Power.J554.1"),True,"Unsafe bypass, isolation is a mandatory premise")
    bad=base(f,native,mat,missing=["S02.J9105A.P2"])
    bad.join("S01.Power.J554.1","S01.J1801.C4")
    test("excluded","one probe reference",bad.same("S01.Power.J554.1","S02.Power.J554.1"),False,"One foreign ground alone")
    bad.join("S02.Power.J554.1","S02.J1801.C4")
    test("excluded","two probe references",bad.same("S01.Power.J554.1","S02.Power.J554.1"),True,"C4 becomes the unsafe return through two bonds")
    for row in read(FIT/"Keys.csv"):
        if row["pair"] in ("JA_Key","JB_Key"):
            test("legacy",row["pair"]+" "+row["entry"],float(row["stop_margin_mm"])<=0,False,
                 "Registered stop trial only. Bare inserts remain hazardous")
    out("Continuity","Site Challenge Copper Observation State",rows)
    return len(rows)
