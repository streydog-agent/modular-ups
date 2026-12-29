"""Independent C2 pin expectations, fail-open nodes and Power reciprocity."""
from collections import defaultdict
from copy import deepcopy
import re
from circuit import HERE, ROOT, REVIEW, G, V, S, F, I, X, rows, terminals
from native import export
from behavior import ohms


def guard(b):
    blocked={"R91501","R91601","R91701","JP602","R535","R546","R8619","R31319"}
    assert {r for r,v in b.assembly.items() if v=="DNP"}==blocked
    retired="R8405 R8408 U8210 U8211 U8220 U8221 Q561 Q562 R8400 U507 U534 U537 U538 J7615"
    retired+=" J560 J561 J562 J563 J564 J565 J566 J567 J568 J678 J7451 J7452 J7453 J7454 D501 C551 C552 C553"
    retired+=" U2600 U2607 U2608 U90112 U90118 U2609 U2709 K90013 K90014 K90072 K90073 U1907 U1908"
    retired+=" J2612 J2711 J2712 J2713 J90061 J90062 J90072 J90073 U90200 U90201 U90202 U90203"
    assert not set(retired.split())&b.wires.keys()
    assert all(q not in ("TAP_OK","L_IN","BRANCH_TRIP","CLK5_ISO") for t in b.wires.values() for q in t.values())
    obsolete="RUN15 RUN_RET RUN_OK S3_B S3_A S5_T S6_T S9_T S10_T XFER_ARM HEALTH_A HEALTH_B DOCK_OK WAKE_PROVED ISO_POST_OK FRONT_REQ BANK_PRE_REQ ALLOW_A ALLOW_B MAIN_FB K_OUT_FB BR_HOT"
    assert set(obsolete.split()).isdisjoint(n for pins in b.wires.values() for n in pins.values())
    assert all(b[f"U1802.{i}"]==X for i in (27,31,32,49,85,86,89))
    assert {r:m for r,m in b.models.items() if re.search("ATtiny|ATmega|STM32|LCMXO|PIC[0-9]|MSP430|iCE40",m,re.I)}=={
        "U701":"STM32G474RET6","U1802":"LCMXO2-1200HC-6TG100I"}
    assert {r:m for r,m in b.models.items() if m.startswith(("TPS621","TPS552","EC2SA"))}=={
        "U740":"TPS62147RGXR","U750":"TPS62147RGXR","U8201":"TPS552892RYQR",
        "U1811":"EC2SA-12S05N"}
    # Exact wire membership makes a parallel strap, extra driver or second pull visible.
    retired="U708 U712 U1401 U1402 U1403 U532 U724 U734 U8290 U8202 K1840 K1841 U1842 U1848 R729 R7643 J7643"
    retired+=" U31000 U31001 U31002 U31100 U31101 U31102 U31300 U32000 U32010 U32020"
    assert not set(retired.split())&b.wires.keys()
    removed="FLOW_OK FLOW_WET FAN_ALIVE FAN_TACH BR_REF TX_SAFE PROBE_OK PROBE_CAN PROBE_CLOCK PROBE_NOK RET_OK ARF_Y AP2_Y BOND_Y WITNESS_5 V10_STAGE"
    assert set(removed.split()).isdisjoint(n for pins in b.wires.values() for n in pins.values())
    exact={
        "S3_T":"J2611.1 K2601.6",
        "S4_T":"J2613.1 K2602.6",
        "S7_T":"J90070.1 K90070.6",
        "S8_T":"J90071.1 K90071.6",
        "LOAD_LIMIT":"K2601.4 R2607.2",
        "END_SENSE":"K90070.4 R90100.2 TP90101.1 U9012.3 U9012.6",
        "LOAD_K":"K2601.2 K2602.2 Q2601.3",
        "ENDS_K":"K90070.2 K90071.2 Q90059.3",
        "B5_EN":"R91501.2 R91502.1 U740.8",
        "B33_EN":"R91601.2 R91602.1 U750.8",
        "GATE_EN":"R91701.2 R91702.1 U8201.1",
        "BR_PK_REF":"R535.2 R536.1 TP1212.1 U530.4",
        "MAIN_PK_REF":"R546.2 R547.1 TP1213.1 U530.6",
        "AGND":"J677.1 TP8202.1",
        "VHV_A":"C7525.1 J7525.1 R8525.1 TP7525.1 U701.13",
        "VLV_A":"C7524.1 J7524.1 R8524.1 TP7524.1 U701.12",
        "VBUS_A":"C7526.1 J7526.1 R8526.1 TP7526.1 U701.14",
        "VRAW_A_IN":"C7522.1 J7522.1 R8522.1 TP7522.1 U701.9",
        "POST_ADC":"C721.1 R721.2 TP8408.1 U701.10",
        "PACK_DAC":"R541.1 R8403.1 TP8403.1 U701.18",
        "BR_ADC":"C723.1 R723.2 TP1224.1 U701.22",
        "SET_ADC":"C722.1 R722.2 TP8406.1 U701.17",
        "FAST_TRIP":"J682.1 TP1216.1 U1802.15 U1856.3 U531.1",
        "LEG_OK":"J684.1 R1856.1 U1857.2",
        "REF_TEST":"J1801.1 J1802.1 R1813.2 R1824.1 R1826.1",
        "TX_Y":"J7411.1 U1801.11",
        "TX_Z":"J7412.1 U1801.12",
        "CLK_DE":"R1878.1 TP1806.1 U1801.5 U1874.4",
        "POST_I":"R721.1 TP8407.1 U530.10 U530.7 U531.3 U8401.5",
        "BR_I":"R723.1 TP1211.1 U505.5 U530.5 U530.8",
        "FAN12":"F1401.2 J1401.1 TP1401.1",
        "FDCAN_TX":"R725.1 TP7409.1 U701.46 U707.3",
        "P_WINDOW_OK":"U31003.1 U31003.2 R31230.2 R31232.1 U31210.1 TP31210.1",
        "N_WINDOW_OK":"U31003.13 U31003.14 R31231.2 R31233.1 U31210.3 TP31211.1",
        "P_T":"R31014.2 J31003.1 C31014.1 U31003.5 U31003.6 TP31001.1",
        "N_T":"R31114.2 J31103.1 C31114.1 U31003.9 U31003.10 TP31101.1",
        "P_COM":"J31004.1 R31015.1 TP31002.1",
        "N_COM":"J31104.1 R31115.1 TP31102.1",
        "CLIPS_SEATED":"U31210.4 R31319.1",
        "CLIP_P_OK":"U701.38 R31232.2",
        "CLIP_N_OK":"U701.39 R31233.2",
    }
    for net,points in exact.items():
        b.require(net,points,only=True)
    for r in "R1960 R1961 R1963 R91502 R91602 R91702 R536 R547 R8620 R8309 R8220 R701 R703 R1926 R1927 R1928 R1929 R772 R775 R769 R31320 R8305 R8322 R8323".split():
        assert b[r+".2"]==G and b.assembly[r]=="FIT"
    for n,post,remote in ((2611,3,"LOAD_EN"),(2613,4,"LOAD_RET"),(90070,7,"INTERLOCK_B"),(90071,8,"INTERLOCK_R")):
        assert terminals[f"J{n}.1"][1:4]==[f"S{post}_T",f"Tee.S{post}",remote]
    for r,n in {"R2607":510,"R90100":2200,"R90101":1e4,"R90102":2200,"R90103":1e4,"R90104":4700,
                "R760":110000,"R761":1e4,"R762":120000,"R763":1e4,
                "R2611":560,"R2612":560,"R90070":560,"R90071":560,
                "R701":1e4,"R772":1e4,"R775":1e4,"R8223":33,"R8220":1e4,"R8309":1e4,
                "R1960":4700,"R1961":4700,"R1962":330,"R1963":10000,"R19610":154000,
                "R1920":4700,"R1921":4700,"R1922":4700,"R1923":4700,
                "R8305":100000,"R7642":120,"R31014":20000,"R31114":20000,"R31015":100,"R31115":100}.items():
        assert ohms(b.values[r])==n,(r,n)
    assert b.models["U505"]=="INA241A2IDDFR" and b.models["U8401"]=="INA241A3IDDFR"
    assert b.models["U1857"]=="SN74LVC1G17DCKR"
    assert b.models["U1961"]=="LTC6993IS6-1#TRMPBF"
    assert b["U701.6"]==X
    assert b.pin_types["U1802"][88]=="input"
    for ref,order in {
            "U1855":"BR_PEAK STOP_N MAIN_PEAK PGND STOP_N BR_REVERSE STOP_N V3V3_LOCAL",
            "U1856":"MAIN_REVERSE STOP_N FAST_TRIP PGND STOP_N INPUT_LOSS STOP_N V3V3_LOCAL",
            "U1801":"V3V3_LOCAL PGND CLK_RX PGND CLK_DE CLK_D NC PGND CLK_R_ISO NC TX_Y TX_Z CLK_B CLK_A CLK_R_ISO ISO5",
            "U8401":"MAIN_N PGND PGND PGND POST_I V3V3_LOCAL V3V3_LOCAL MAIN_P",
            "U505":"BR_IN_N PGND PGND PGND BR_I V3V3_LOCAL V3V3_LOCAL BR_IN_P",
            "U531":"FAST_TRIP PGND POST_I PACK_SET V3V3_LOCAL",
            "U530":"MAIN_PEAK BR_PEAK V3V3_LOCAL BR_PK_REF BR_I MAIN_PK_REF POST_I BR_I BR_REV_REF POST_I MAIN_REV_REF PGND MAIN_REVERSE BR_REVERSE",
            "U707":"V3V3_LOCAL PGND FDCAN_TX NC FDCAN_RX NC NC PGND CLK_R_ISO CLK_R_ISO ISO5 CANL CANH NC CLK_R_ISO ISO5",
            "JP602":"PWM_DRV EN_PWM",
            "R1801":"SYNC_GATE SYNCIN",
            "R8403":"PACK_DAC PGND",
            "R541":"PACK_DAC PACK_SET",
            "R721":"POST_I POST_ADC",
            "R722":"PACK_SET SET_ADC",
            "R723":"BR_I BR_ADC",
            "R8401":"SNS_HI MAIN_P",
            "R8402":"SNS_LO MAIN_N",
            "R530":"OUT_KP BR_IN_P",
            "R531":"OUT_KN BR_IN_N",
            "R8619":"RUN_RAW FIRST_OK",
            "U1873":"K1_NO PGND K2_NO KEY_HW V3V3_LOCAL SOURCE_OK",
            "U1874":"KEY_HW PGND DE_REQ CLK_DE V3V3_LOCAL CHAIN_HW",
            "K2601":"LIGHT_S3 LOAD_K NC LOAD_LIMIT NC S3_T",
            "K2602":"LIGHT_S4 LOAD_K NC PGND NC S4_T",
            "K90070":"LIGHT_S7 ENDS_K NC END_SENSE NC S7_T",
            "K90071":"LIGHT_S8 ENDS_K NC PGND NC S8_T",
            "Q2601":"LOAD_DRIVE PGND LOAD_K",
            "Q90059":"KEY_HW PGND ENDS_K",
            "R2611":"V5_LOCAL LIGHT_S3",
            "R2612":"V5_LOCAL LIGHT_S4",
            "R90070":"V5_LOCAL LIGHT_S7",
            "R90071":"V5_LOCAL LIGHT_S8",
            "R2602":"LOAD_REQUEST PGND",
            "R2603":"LOAD_DRIVE PGND",
            "R2607":"V5_LOCAL LOAD_LIMIT",
            "R90100":"V5_LOCAL END_SENSE",
            "R90101":"V5_LOCAL END_HI",
            "R90102":"END_HI END_LO",
            "R90103":"END_LO PGND",
            "R90104":"V3V3_LOCAL INTERLOCK_OK",
            "C9012":"V5_LOCAL PGND",
            "U704":"RAILS_OK PGND UV_V5 OV_V5 V3V3_LOCAL RAILS_OK",
            "R760":"V5 UV_V5",
            "R761":"UV_V5 PGND",
            "R762":"V5 OV_V5",
            "R763":"OV_V5 PGND",
            "U9012":"INTERLOCK_OK END_LO END_SENSE PGND END_HI END_SENSE INTERLOCK_OK V5_LOCAL",
            "R31319":"CLIPS_SEATED CLIP_OK",
            "U31003":"P_WINDOW_OK P_WINDOW_OK V3V3_LOCAL T_MIN P_T P_T T_MAX T_MIN N_T N_T T_MAX PGND N_WINDOW_OK N_WINDOW_OK",
            "U31210":"P_WINDOW_OK PGND N_WINDOW_OK CLIPS_SEATED V3V3_LOCAL CHECK_SEAT",
            "F1401":"V12_LOCAL FAN12",
            "U714":"RAILS_OK PGND UV_V3V3 OV_V3V3 V3V3_LOCAL RAILS_OK",
            "U8200":"BIAS_OK PGND AUX_UV AUX_OV V3V3_LOCAL BIAS_OK",
            "U781":"V5_LOCAL PGND V5_LOCAL RAILS_OK FEED_0_ILIM V5",
            "U782":"V3V3_LOCAL PGND V3V3_LOCAL RAILS_OK FEED_1_ILIM V3V3",
            "U1881":"RAILS_OK PORT_LOCKED CLIP_OK CHECK_SEAT FAULT_N EXT_OK PGND SUPPLY_N NC NC AUX_HOLD LEG_VALID NC V3V3_LOCAL",
        }.items():
        assert b.wires[ref]==dict(enumerate(order.split(),1)),(ref,b.wires[ref])
    b.require("V3V3","U782.6 J6809.1 R764.1 R766.1")
    b.require("V5","U781.6 J6801.1 R760.1 R762.1")
    for pin,r in (("J1871","R1879"),("J1874","R1880")):
        assert b[pin+".1"]==b[r+".2"] and b[r+".1"]==S and ohms(b.values[r])==220
    b.require("V10_AUX","U8201.11 U8201.12 U8201.13 J670.1 R8203.1 C91710.1")
    b.require("CLIP_OK","U1881.3 R31319.2 R31320.1")
    b.require("SUPPLY_OK","U1802.17")
    b.require("STATUS_P","U1802.99 U701.20")
    b.require("PWM_DRV","U617.8 JP602.1")
    b.require("EN_PWM","J673.1 JP602.2 U1802.60")
    b.require("TEST_REQ","J7636.1 R1962.2 R1963.1 U1802.88")
    b.require("TEST_DRIVE","R1962.1")
    b.require("MAIN_VERIFIED","U701.25 U1802.13")
    b.require("OUT_VERIFIED","U701.26 U1802.21")
    b.require("CMD_PWM","U701.42 U1802.87 R8220.1")
    b.require("CMD_DIG","J676.1 U1802.67 R8223.2")
    b.require("MR_OK","U1850.4 J683.1")
    b.require("STOP_N","U1855.7 U1856.7 R1855.2")
    b.require("COMP_OK","U701.61 R701.1")
    b.require("CLK_FB","U1802.8")
    b.require("LINK_OK","U1816.3 U1802.84")
    b.require("RECOVERED","U701.33 U1802.35")
    b.require("ADC_PROGRESS","U701.30 U1802.38")
    b.require("RAILS_OK","U781.4 U782.4 U750.7 U1881.1 U736.1 U736.6 U704.1 U714.1")
    b.require("BIAS_OK","U8201.3 U8200.1 U8200.6 U1802.36")
    for out in ("TEST_DRIVE","PRE_REQ","MAIN_REQ","JOIN_REQ","K_OUT_REQ","UVLO_D","CMD_DIG","MR_OK"):
        b.require(out,"")
        assert sum(b.pin_types[r][int(i)]=="output" for r,i in (p.split(".") for p in b.points(out))) + (out=="CMD_DIG")==1


def domains(b):
    """Galvanic partition with all switch contacts closed. Component insulation remains an assumption."""
    nets={v:{v} for pins in b.wires.values() for v in pins.values() if v!=X}
    for ref,pins in b.wires.items():
        if ref.startswith("J") or b.assembly[ref]!="FIT":
            continue
        cut=None
        if ref in ("U1801","U707"):
            cut=range(1,9)
        elif ref=="U1811":
            cut=(1,2,3)
        elif ref=="U1816":
            cut=(1,2)
        elif b.models[ref].startswith("TLP2361"):
            cut=(1,3)
        elif ref.startswith("K"):
            cut=(1,2)
        for part in ([True,False] if cut else [True]):
            subset=[v for i,v in pins.items() if v!=X and (not cut or (i in cut)==part)]
            group=set().union(*(nets[q] for q in subset))
            for wire in group:
                nets[wire]=group
    ids={G:"Station",F:"C4","AGND":"AGND departure"}
    for net in ids:
        assert set(ids)&nets[net]=={net},(net,set(ids)&nets[net])
    for ret,test in ((G,"V5_LOCAL V3V3_LOCAL V12_LOCAL P_COM N_COM COMP_OK CLK_FB PWM_DRV S3_T S4_T S7_T S8_T"),
                     (F,"ISO5 REF_TEST CLK_A TX_Z CANH")):
        assert set(test.split())<=nets[ret]
    return {net:next((label for ret,label in ids.items() if ret in group),"Dry contact")
            for net,group in nets.items()}


def mutations(b):
    board=deepcopy(b)
    # Each pin of these devices has an independent pin-order contract above.
    critical = "U530 U531 U1855 U1856 U505 U8401 U1801 U707 U31003 U31210 U1881 U781 U782 U8200 U1873 U1874 U9012 U704 U714 K2601 K2602 K90070 K90071 JP602 R31319 F1401"
    tests=[f"{r}.{pin}" for r in critical.split() for pin in board.wires[r]]
    tests.extend(("U701.10 U701.13 U701.42 U701.61 U1802.87 U1802.67 U1802.13 U1802.21 U1802.88 "
                  "U617.8 U1850.4 R8401.2 R8223.2 Q2601.3 R90104.1 R1801.2 R91502.2 "
                  "J7636.1 R1962.2 U1802.99 U701.20 J31003.1 J31104.1 U1802.35 U1802.38").split())
    for item in tests:
        ref,k=item.split(".")
        board.wires[ref][int(k)]="wrong"
        try:
            guard(board)
        except AssertionError:
            pass
        else:
            raise AssertionError(("Undetected break",item))
        board.wires[ref][int(k)]=b[item]
    open_set={r for r,p in b.assembly.items() if p=="DNP"}
    for r in open_set:
        board.assembly[r]="FIT"
        try:
            guard(board)
        except AssertionError:
            pass
        else:
            raise AssertionError(("Undetected closure",r))
        board.assembly[r]="DNP"
    print(f"{len(tests)} wrong pins and {len(open_set)} unauthorized closures rejected")


def peers(b,tmp):
    c1=HERE.parent/"Power"
    xml=export(tmp,c1,erc=False)
    power={f"{n.get('ref')}.{n.get('pin')}":t.get("name").split("/")[-1]
           for t in xml.findall("nets/net") for n in t.findall("node")}
    owners={a["Mate"][8:]:a for a in rows(c1/"Endpoints.csv") if a["Mate"].startswith("Control.")}
    signed={r["Control"]:r for r in rows(ROOT/"docs/relay-pairs.csv")}
    assert set(owners)==set(signed)=={q for q,d in terminals.items() if d[-1]=="C1"}
    assert len(signed)==31
    assert {f"{r}.{i}" for r,p in b.wires.items() for i in p if re.fullmatch("J[0-9]+",r)}=={
        p for p in terminals if p.startswith("J")}
    for pad,data in terminals.items():
        assert data[1]==b[pad],(pad,data)
    for pad,r in owners.items():
        assert b[pad]==r["Remote_net"] and r["Net"]==power[r["Power"]]
        assert terminals[pad][2:5]==["Power."+r["Power"],r["Net"],r["Link"]]
        desired=signed[pad]
        assert (r["Power"],r["Net"],b[pad],r["Direction"])==tuple(
            desired[k] for k in ("Power","Net_P","Net_C","At_Power"))
    print(f"{len(signed)} native Power pairs verified, {len(terminals)-len(signed)} other C3 endpoints")
