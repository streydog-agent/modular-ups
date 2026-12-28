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
        "OEM_L":"INV90001.L J9301.1 QF90001.1","OEM_N":"INV90001.N J9301.2 QF90001.3",
        "LOAD_L":"QF90001.2 J9302.1","LOAD_N":"QF90001.4 J9302.2",
        "PE_HEAD":"INV90001.PE INV90001.FG J9301.3 W90001.1 PE90001.1",
        "PE_LOAD":"W90001.2 J9302.3",
        "Y_OFF":"S90010.NC J9237.1 R3247.1 U3255.1",
        "Y_ON":"S90010.NO J9238.1 R3248.1 U3255.3"}
    assert b["INV90001.R1"]==b["INV90001.R2"]==X
    assert not set(b.wires)&{"J402","K90002","K90004","K90005","K90006","U2602","U2612","U2623","S2632"}
    assert b.models["J9301"]=="HBL5266C" and b.models["J9302"]=="HBL5269C"
    # AC and PE are field-only. Reject any hidden PCB sensing or return wire.
    for net in ("OEM_L","OEM_N","LOAD_L","LOAD_N","PE_HEAD","PE_LOAD"):
        assert all(not b.footprints[x.split(".")[0]] for x in b.points(net))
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
    # Both raw deadlines are in both hard clears, with separate execution inhibits.
    for j,key in enumerate("AB"):
        n=2600+10*j
        assert b.models[f"U{n}"]==b.models[f"U{n+1}"]=="LTC6993IS6-2#TRMPBF"
        pins(b,f"U{n}",f"WATCH_{key} P2 T{n}_SET T{n}_DIV V3V3 PROGRESS_{key}")
        pins(b,f"U{n+1}",f"PULSE_{key} P2 T{n+1}_SET T{n+1}_DIV V3V3 RECENT_{key}")
        pins(b,f"R{90087+14*j}",f"PROGRESS_{key} EXEC_{key}")
        pins(b,f"R{90086+14*j}",f"ARMED_{key} DC_ARM_{key}")
        pins(b,f"U{2651+10*j}",f"HEALTH_OK LINE_OK DOCK_OK EXEC_{key} RECENT_A RECENT_B P2 - NC NC V_OK NRST NC V3V3")
    assert b["U2202.42"]==X and b.pin_types["U2202"]["30"]=="output"
    pins(b,"U2670","DC_ARM_A P2 DC_ARM_B DC_DEMAND V3V3 LOAD_REQ")
    assert b.models["U2670"]=="SN74LVC1G11DCKR"
    b.require("LOAD_REQ","U2202.30 R22030.1 U2640.1 U2670.6",only=True)
    assert b["R22030.2"]==G and ohms(b.values["R22030"])==10000
    pins(b,"U2822","MATCHED P2 BLEED_LIT LOAD_TEST V3V3 OFF_ONLY")
    pins(b,"U3256","OEM_ON NOT_OFF ON_ONLY OEM_OFF NOT_ON OFF_ONLY P2 NO_CONTACT NOT_OFF NOT_ON ON_LIVE ON_ONLY DC_READY V3V3")
    pins(b,"U3258","MISSING P2 NO_CONTACT NC V3V3 V3V3")
    pins(b,"U2777","PIN_DEAD PIN_DEAD V5 DEAD_LO PIN_V PIN_V DEAD_HI OEM_MIN PIN_V PIN_V CLIP_HI P2 PIN_LIVE PIN_LIVE")
    for n,name in [(3060,"BASE_HALF"),(3062,"DEAD_LO"),(3064,"DEAD_HI"),(3068,"CLIP_HI")]:
        pins(b,f"R{n}",f"REF3 {name}")
        pins(b,f"R{n+1}",f"{name} P2")
    pins(b,"U2103","V_BUS I_SRC I_LOAD I_AUX NC NC P2 CS_N ADC_DI ADC_DO SCLK P2 REF3 V3V3")
    pins(b,"U2130","REF3 P2 VETO_DIV V_OK V5")
    pins(b,"U2201","V3V3 P2 H_TX NC H_RX NC NC P2 CLK_R_ISO CLK_R_ISO ISO5 CANL CANH NC CLK_R_ISO ISO5")
    pins(b,"U2450","POS_GO PRE_GO P2 P2 P2 P2 P2 P2 COM_A NC NC NC NC NC PRE_K POS_K")
    pins(b,"U2451","NEG_GO MAIN_GO P2 P2 P2 P2 P2 P2 COM_B NC NC NC NC NC MAIN_K NEG_K")
    for j,key in enumerate("AB"):
        pins(b,f"D{2450+j}",f"COM_{key} ACT12")
        pins(b,f"U{2430+j}",f"{key}_EN {key}_PX V3V3 P2 {key}_SRC {key}_MID {key}_HIGH {key}_DRV")
        for k in range(4):
            ref=f"Q{98705+4*j+k}"
            assert b.models[ref]=="IPT015N10N5ATMA1"
            pins(b,ref,f"{key}_G{k} "+(f"{key}_SRC "*7))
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
    revised={2:"OFF_ONLY",4:"ON_ONLY",24:"COLD_OK",34:"END_REQ",
             38:"GAPS_VALID",39:"PAIR_PROOF",40:"TRANSFER_D",41:"DC_READY",58:"RECENT_A",62:"RECENT_B",
             **dict.fromkeys([23,25,33,35,36,37,42,43,44,55,59,60],X)}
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
            ("R3068.2","PIN_V","DC clipping reference lost"),
            ("J9106.S11","CLK_A","Clock injection"),("U9121.4","HC_IN","Active code bypass"),
            ("J9302.1","OEM_L","Bypass breaker line"),("J9302.2","OEM_N","Bypass breaker neutral"),
            ("W90001.2",G,"Earth tied to P2"),("K2403.2","FEED_P","Direct uncontrolled bypass"),
            ("U2202.40","LOCK_OK","Stale precharge map"),("U2707.3",V,"False dwell"),
            ("U2451.9","ACT12","Reduced release clamp"),("Q98711.1","A_G1","Shared driver"),
            ("U2775.7",G,"Meter bridges return"),("F2111.2","BUS48","Fuse bypass"),
            ("U2103.3","I_AUX","Meter sign and order"),
            ("U2601.1","PULSE_B","Crossed RUN timers"),("U2611.1","PULSE_A","Lost RUN B"),
            ("U2651.6","RECENT_A","Missing B expiry on arm A"),("U2661.5","RECENT_B","Missing A expiry on arm B"),
            ("R90101.1","PROGRESS_A","Shared execution renewal"),("U2202.12","PULSE_B","Wrong raw capture pin"),
            ("U2822.6",V,"OFF ignored during bypass proof"),("U3258.3",G,"No travel timeout"),
            ("J9302.3","LOAD_N","Earth tied to neutral"),("INV90001.R1",G,"Remote tied to return"),
            ("U2670.6",V,"Bypass master request"),("R22030.2",V,"Load request defaults high"),
            ("U2670.1","DC_ARM_B","Single local arm"),("U2202.30","END_REQ","S7 used as DC grant"),
            ("U3256.13",V,"Early manual switch acceptance"),("U3255.1","Y_ON","Reversed yoke")]:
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
