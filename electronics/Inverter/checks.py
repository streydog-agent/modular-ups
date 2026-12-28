"""Independent high-energy and safety pin checks on KiCad XML, including anti-alias tests."""
from copy import deepcopy
from circuit import G,V,S,I,W,F,X,ROOT,rows
from schedule import csvfile
from behavior import ohms


def pins(b,ref,nets):
    pairs=nets.split()
    for i,k in enumerate(pairs,1):
        if k!="-":
            assert b[f"{ref}.{i}"]==k,(ref,i,k,b[f"{ref}.{i}"])


def verify(b):
    for ref,n in b.wires.items():
        if len(n)==2:
            assert len(set(n.values()))==2,(ref,n)
    # Pin numbers and force routes are intentionally independent of the generator.
    exact={
        "P1":"J9106.P1 TP9101.1 F2101.1 J9200.1",
        "SUM_HI":"F2101.2 R2101.1 TP2101.1",
        "BUS48":"R2101.4 R2102.1 F2501.1 TP2102.1 F2111.1 F2112.1 F2113.1 F2114.1 F2115.1 F2116.1 R2160.1 R2163.1 R2124.1 R2127.1",
        "LOAD_BUS":"R2102.4 F2401.1","LOAD_F":"F2401.2 TP2104.1 K2101.1",
        "LOAD_P":"K2101.2 K2401.1 TP2401.1 R27700.1 J9247.1",
        "FEED_P":"K2401.2 TP2402.1 Q98705.9 Q98706.9 D2430.1 R27710.1 J9248.1",
        "BETWEEN":"Q98707.9 Q98708.9 D2430.2 Q98709.9 Q98710.9 D2431.1",
        "INV_C":"TP2403.1 K2402.1 K2403.1 Q98711.9 Q98712.9 D2431.2 U2700.3 U2720.3 U2751.4 R27720.1",
        "PRE_P_INV":"K2402.2 R2401.1","PRE_R":"R2401.2 R2404.1 TP2404.1",
        "INV48_N":"K2102.1 TP2406.1 U98713.4 U2744.4 R2777.2 U2775.2 U2775.7 U2775.8 C27754.2 C27755.2 C27756.2 C27757.2 R2805.2 U2796.2 INV90001.DCN J9252.1",
        "INV48_P":"K2403.2 R2404.2 R2402.1 R2403.1 TP2405.1 R2703.2 D2700.1 D2700.2 C2700.2 U2701.2 U2701.7 U2701.8 C27014.2 C27015.2 C27016.2 C27017.2 R2723.2 D2720.1 D2720.2 C2720.2 U2721.2 U2721.7 U2721.8 C27214.2 C27215.2 C27216.2 C27217.2 R2775.1 INV90001.DCP J9251.1",
        "AUX_IN":"F2501.2 R2501.1",
        "AUX_F":"R2501.4 TP2105.1 Q2501.1 Q2501.2 Q2501.3 Q2502.2 C2500.1 R2510.1 R2512.1 U2502.5",
        "AUX_REV":"Q2501.5 C2501.1 U2502.1 U2502.2",
        "AUX_OUT":"C2502.1 R2514.1 U2502.17 U2502.18 R2517.1 C2504.1 C2505.1 U2501.1 TP2501.1",
        "INV_RET":"NT91001.2 U2501.4 U2501.5 C2506.2 C2507.2 TP2503.1",
        F:"JINV1.C4 R2207.2 J9192.1 U2530.7 C2532.2 R2535.2 TP2532.1 U2201.9 U2201.10 U2201.15 C2214.2 C2215.2 C2216.2 R2545.2 R2547.2 U2544.2 C2544.2 Q2544.2 J9215.1",
        "CANH":"J9106.S1 R2205.1 U2201.13 J9202.1","CANL":"J9106.S2 R2205.2 U2201.12 J9203.1",
        "HC_IN":"S9150.12 R9115.1 R9117.1 J9219.1",
        "HEALTH_R":"J9106.S8 R9115.2 U9121.3 J9209.1",
        "END_SHUNT":"R9117.2 U9121.4",
        "DC_IN":"S9151.12 R9116.1 J9223.1","DOCK_R":"J9106.S10 R9116.2 J9211.1",
        "RC1":"INV90001.R1 J402.1 K90002.3 K90002.5 K90004.3 K90004.5 J9253.1",
        "RC2":"INV90001.R2 J402.2 K90002.4 K90002.6 K90004.4 K90004.6 J9254.1",
        "OEM_L":"INV90001.L J90002.1 QF90001.1","OEM_N":"INV90001.N J90002.2 QF90001.3",
        "SRC_L":"QF90001.2 R30000.1 R30100.1 U3100.1 J9255.1",
        "LA":"K90005.7 U3100.2","NA":"K90005.9 U3110.2","LB":"K90005.8 K90006.7","NB":"K90005.10 K90006.9",
        "L_OUT":"K90006.8 J90001.1 R30200.1 R30300.1 R30400.1 J9257.1",
        "PE_HEAD":"INV90001.PE INV90001.FG J90002.3 W90001.1 PE90001.1 R3301.2 J9259.1"}
    def amplifier(n):
        return f"R{10*n+5}.2 C{10*n+8}.2 U{n}.2 U{n}.7 U{n}.8 "+" ".join(f"C{10*n+i}.2" for i in range(4,8))
    exact["PE"]="W90001.2 J90001.3 R3302.1 J9260.1 "+amplifier(3040)+" "+amplifier(3050)
    exact["SRC_N"]="QF90001.4 U3110.1 J9256.1 "+amplifier(3000)+" "+amplifier(3010)
    exact["N_OUT"]="K90006.10 J90001.2 R30500.1 J9258.1 "+amplifier(3020)+" "+amplifier(3030)
    for name,points in exact.items():
        b.require(name,points,only=True)
    b.require(G,"K2102.2 J9106.P2 J9191.1 NT91001.1 U2501.3")
    b.require("FEED_K","K2401.8 Q2452.5")
    b.require("DC_COIL","K2101.3 K2102.3 K2401.7 K2402.3 K2403.3 Q2442.2")
    for i in range(6):
        n=2111+i
        assert b.models[f"F{n}"]=="0324010.MXP" and b.models[f"C{n}"]=="LLS1K103MELC"
        assert ohms(b.values[f"R{n}"])==22000
        b.require(f"CAN_{i+1}",f"C{n}.1 F{n}.2 R{n}.1 TP{n}.1 R{(2140+i)*10}.1",only=True)
        b.require(G,f"C{n}.2 R{n}.2 TP{n+10000}.1")
    for r in (2101,2401):
        assert b.models[f"F{r}"]=="0324020.MXP"
    assert b.models["F2501"]=="0324003.MXP"
    pins(b,"U2501","AUX_OUT BRICK_N P2 INV_RET INV_RET NC V12 V12")
    pins(b,"U2502","AUX_REV AUX_REV B_GATE EF_DRV AUX_F UVLO OVP P2 DVDT ILIM NC NC NC BRICK_GO PGTH BRICK_GO AUX_OUT AUX_OUT NC NC NC NC NC NC P2")
    pins(b,"Q2502","EF_DRV AUX_F B_GATE")
    pins(b,"Q2503","BRICK_GO P2 EN_Q_N")
    # The folded gates retain channel separation and both service polarities.
    for j,key in enumerate("AB"):
        for r in [2602+10*j,2802+10*j]:
            assert b.models[f"U{r}"]=="SN74LVC2G14DCKR"
        pins(b,f"U{2602+10*j}",f"PULSE_{key} P2 MIN_{key} LONG_{key} V3V3 FALL_{key}")
        pins(b,f"U{2802+10*j}",f"AC_{key}_N P2 RC_{key}_N REMOTE_{key} V3V3 OPEN_{key}")
    assert b.models["U3074"]=="SN74LVC1G02DCKR" and b.models["U3131"]=="SN74LVC00APWR"
    pins(b,"U3074","LIMIT_A LIMIT_B P2 TEST_BOTH V3V3")
    pins(b,"U3131","VO_A_UP LOAD_MINUS REV_POS_N VO_B_DN LOAD_PLUS REV_NEG_N P2 "
         "BACKFEED REV_POS_N REV_NEG_N POLARITY_OK BACKFEED BACKFEED V3V3")
    pins(b,"TP3130","BACKFEED")
    assert b["U2640.3"]=="INV_REQ" and b.points("NO_INV")=={"U2640.4","U2642.2","U2822.6"}
    pins(b,"U2822","MATCHED P2 BLEED_LIT LOAD_TEST V3V3 NO_INV")
    pins(b,"U2103","V_BUS I_SRC I_LOAD I_AUX NC NC P2 CS_N ADC_DI ADC_DO SCLK P2 REF3 V3V3")
    pins(b,"U2130","REF3 P2 VETO_DIV V_OK V5")
    pins(b,"U2201","V3V3 P2 H_TX NC H_RX NC NC P2 CLK_R_ISO CLK_R_ISO ISO5 CANL CANH NC CLK_R_ISO ISO5")
    pins(b,"U2450","POS_GO PRE_GO RC_A_BOT AC_A_BOT P2 P2 P2 P2 COM_A NC NC NC AC_A_K RC_A_K PRE_K POS_K")
    pins(b,"U2451","NEG_GO MAIN_GO RC_B_BOT AC_B_BOT P2 P2 P2 P2 COM_B NC NC NC AC_B_K RC_B_K MAIN_K NEG_K")
    for j,key in enumerate("AB"):
        pins(b,f"D{2450+j}",f"COM_{key} ACT12")
        pins(b,f"U{2430+j}",f"{key}_EN {key}_PX V3V3 P2 {key}_SRC {key}_MID {key}_HIGH {key}_DRV")
        for k in range(4):
            ref=f"Q{98705+4*j+k}"
            assert b.models[ref]=="IPT015N10N5ATMA1"
            pins(b,ref,f"{key}_G{k} "+(f"{key}_SRC "*7))
        pins(b,f"K{90002+2*j}",f"RC_{key}_H RC_{key}_K RC1 RC2 RC1 RC2 FLOAT_{key} RC_{key}_MID RC_{key}_MID RC_{key}_LAST")
        pins(b,f"K{90005+j}",f"AC_{key}_H AC_{key}_K FLOAT_{key} AC_{key}_MID AC_{key}_MID AC_{key}_LAST")
        n=2700+20*j
        pins(b,f"U{n}",f"LED{n} LED{n}_K INV_C GAP_{key}_PICK")
        assert b[f"U{n+1}.7"]=="INV48_P"
        assert b[f"U{n+7}.3"]=="DWELL_"+key
        assert b[f"U{n+8}.1"]=="PRE_TOKEN"
        for q,which in ((1,"P"),(3,"N")):
            t=b[f"U{9122+j}.{q}"]
            assert t==f"RUN_{key}_{which}" and b[f"J9106.S{q//2+3+2*j}"]==t
    assert b["J9106.S11"]==b["J9106.S12"]==X
    assert b["JINV1.C1"]==b["R2207.1"]=="REF_TEST"
    assert b["JINV1.C2"]==b["R2206.1"]=="CLK_A"
    assert b["JINV1.C3"]==b["R2206.2"]=="CLK_B"
    for n,v in ((2205,120),(2206,120),(2207,330),(9115,2200),(9116,3320),(9117,330)):
        assert ohms(b.values[f"R{n}"])==v
    pins(b,"U9121","END_LED END_SINK HEALTH_R END_SHUNT")
    pins(b,"Q9119","END_A END_MID END_SINK")
    pins(b,"Q9118","END_B P2 END_MID")
    for j,(n,ref,key) in enumerate(((2101,2120,"SUM"),(2102,98611,"LOAD"),(2501,2122,"AUX"))):
        pins(b,f"U{ref}",f"{key}_KN_F P2 P2 P2 {key}_RAW V3V3 REF3 {key}_KP_F")
        assert b.models[f"U{ref}"]==("INA241A5IDDFR" if j==1 else "INA241A3IDDFR")
        assert b.models[f"R{n}"]==("CSS4J-4026K-2L00F" if j==2 else "CSS4J-4026R-L200F")
        for i,sign in enumerate("PN"):
            wire=key+"_K"+sign
            guard=2150+2*j+i
            b.require(wire,f"R{n}.{2+i} F{guard}.1",only=True)
            assert b.models[f"F{guard}"]=="0324001.MXP" and b[f"F{guard}.2"]==wire+"_F"
    for i,base in enumerate(("VS_A","VS_B","VO_A","VO_B","V_LE","V_NE")):
        n=3000+10*i
        source,ret=[("SRC_L","SRC_N"),("SRC_L","SRC_N"),("L_OUT","N_OUT"),("L_OUT","N_OUT"),
                    ("L_OUT","PE"),("N_OUT","PE")][i]
        for k in range(5):
            ref=f"R{10*n+k}"
            assert ohms(b.values[ref])==442000 and b[ref+".1"]==source
            source=b[ref+".2"]
        assert b[f"U{n}.6"]==source==b[f"R{10*n+5}.1"]
        assert b[f"U{n}.7"]==ret and b[f"U{n}.14"]=="AC_DIAG"
    # Explicit test for placing a summing junction on the upstream amplifier output.
    for ref,mpn in b.models.items():
        if mpn!="OPA388IDBVR":
            continue
        assert len(set(b.wires[ref].values()))==5
        nodes=[]
        for i in (3,4):
            net=b[f"{ref}.{i}"]
            members=b.points(net)
            assert len(members)==3 and len([k for k in members if k.startswith("R")])==2,(ref,net,members)
            nodes.extend([b[k.split(".")[0]+".1"] for k in members if k.startswith("R")])
        assert len(set(nodes))==4 and b[ref+".1"] in nodes,(ref,nodes)
    assert b.models["INV90001"]=="NTS-450-148GFCI" and b.models["QF90001"]=="2CDS272337R0064"
    assert b.models["U2202"]=="STM32G474RET6" and "U2101" not in b.wires
    revised={4:"INV_D",23:"OUT_V_ADC",24:"COLD_OK",25:"OUT_I_ADC",34:"END_REQ",
             38:"GAPS_VALID",39:"PAIR_PROOF",40:"TRANSFER_D",41:"DC_READY",55:"LOAD_FIELD",59:"AC_D",60:"A_PROVED"}
    b4={int(k):n for row in rows(ROOT/"verification/distributed/startup/Pins.csv") if row["device"]=="U2202"
        for k,n in zip(row["pins"].split(),row["nets"].split())}
    assert len(b4)==64 and b.wires["U2202"]=={str(k):revised.get(k,n) for k,n in b4.items()}
    omitted={r for r,v in b.assembly.items() if v=="DNP"}
    assert omitted=={"R2504","R2522","R2532","R90001","R90006","R90086","R90100","R90087","R90101"}
    for ref in omitted-{"R2504"}:
        node=b[ref+".2"]
        assert any(b[r+".1"]==node and b[r+".2"]==G for r in b.wires if r.startswith("R") and r not in omitted)
    assert b["R2504.2"]==b["U2501.2"]=="BRICK_N"


def mutation_test(b):
    cases=[]
    for point,net,label in [
            ("U2201.10",G,"CAN return bridge"),("U2744.4",G,"Negative challenge bypass"),
            ("R21303.1","SUM_HI","Comparator reference shorted to collector"),
            ("R30010.2","VS_A_M","Differential summing junction alias"),
            ("J9106.S11","CLK_A","Clock injection"),("U9121.4","HC_IN","Active code bypass"),
            ("K90005.8","L_OUT","Bypassed second line cut"),("K90006.9","NA","Cut neutral bypass"),
            ("W90001.2",G,"Earth tied to P2"),("K2403.2","FEED_P","Direct uncontrolled bypass"),
            ("U2202.40","LOCK_OK","Stale precharge map"),("U2707.3",V,"False dwell"),
            ("U2451.9","ACT12","Reduced release clamp"),("Q98711.1","A_G1","Shared driver"),
            ("U2775.7",G,"Meter bridges return"),("F2111.2","BUS48","Fuse bypass"),
            ("U2103.3","I_AUX","Meter sign and order"),
            ("U2602.3","MIN_B","Crossed pulse timers"),("U2612.1","PULSE_A","Lost RUN B"),
            ("U2802.1","RC_A_N","False AC mirror"),("U2812.3","RC_A_N","Shared remote witness"),
            ("U2822.6",V,"Inverter request ignored during bypass proof"),
            ("U3074.2","LIMIT_A","Single comparator proves both"),
            ("U3131.10","REV_POS_N","Reverse quadrant bypass"),("U3131.13",G,"Stuck polarity grant")]:
        r,i=point.split(".")
        old=b.wires[r][i]
        assert old!=net
        b.wires[r][i]=net
        try:
            verify(b)
        except AssertionError:
            cases.append([point,old,net,label,"Rejected"])
        else:
            raise AssertionError("Uncaught change "+label)
        finally:
            b.wires[r][i]=old
    verify(b)
    return csvfile("Pin,Native,Substituted,Fault,Result",cases)
