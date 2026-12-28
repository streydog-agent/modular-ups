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
    obsolete="RUN15 RUN_RET RUN_OK S3_B S3_A S5_T S6_T S9_T S10_T XFER_ARM HEALTH_A HEALTH_B DOCK_OK"
    assert set(obsolete.split()).isdisjoint(n for pins in b.wires.values() for n in pins.values())
    assert all(b[f"U1802.{i}"]==X for i in (13,21,49,78,83,88))
    assert {r:m for r,m in b.models.items() if re.search("ATtiny|ATmega|STM32|LCMXO|PIC[0-9]|MSP430|iCE40",m,re.I)}=={
        "U701":"STM32G474RET6","U1802":"LCMXO2-1200HC-6TG100I"}
    assert {r:m for r,m in b.models.items() if m.startswith(("TPS621","TPS552","EC2SA"))}=={
        "U740":"TPS62147RGXR","U750":"TPS62147RGXR","U8201":"TPS552892RYQR",
        "U1811":"EC2SA-12S05N"}
    # Exact wire membership makes a parallel strap, extra driver or second pull visible.
    exact={
        "S3_T":"J2611.1 K2601.6","S4_T":"J2613.1 K2602.6",
        "S7_T":"J90070.1 K90070.6","S8_T":"J90071.1 K90071.6",
        "LOAD_LIMIT":"R2607.2 K2601.4","END_SENSE":"R90100.2 K90070.4 U9012.3 U9012.6 TP90101.1",
        "LOAD_K":"Q2601.3 K2601.2 K2602.2","ENDS_K":"Q90059.3 K90070.2 K90071.2",
        "LOAD_REQUEST":"R2602.1 U1802.20 U1883.11 U31713.5 TP2601.1",
        "LOAD_DRIVE":"R2603.1 U1883.8 Q2601.1 TP2602.1","LOAD_IDLE":"U31713.6 U1861.12",
        "CMD_FRESH":"U701.44 U1802.30 R775.1","MON_CMD_OK":"U712.14 U701.58",
        "CS_N_P":"U701.24 U1802.96 R782.2 J7504.1 U708.6 U31000.2 TP7542.1",
        "SCLK_P":"U701.19 U1802.97 R7520.1 J7501.1 U31000.3 TP7541.1",
        "DIN_P":"U701.21 U1802.98 R7521.1 J7503.1 U31000.4",
        "CMD_OK":"U1802.58 R1810.1 U1890.1 U712.6",
        "INTERLOCK_OK":"U9012.1 U9012.7 R90104.2 U1802.12 U1883.4 U1911.1 TP90102.1",
        "B5_EN":"U740.8 R91501.2 R91502.1","B33_EN":"U750.8 R91601.2 R91602.1",
        "GATE_EN":"U8201.1 R91701.2 R91702.1","BR_PK_REF":"R535.2 R536.1 U530.4",
        "BR_RMS_REF":"R546.2 R547.1 U530.6","FIRST_OK":"R8619.2 R8620.1 TP8620.1 U1941.4",
        "EN_PWM":"U1860.5 U1854.5 JP602.2 R8309.1 J673.1 TP1947.1",
        "CMD_PWM":"U701.42 U1802.87 U1860.3 U1854.4 R8220.1 U1940.3 TP1942.1",
        "CMD_DIG":"U1802.67 R8223.2 J676.1 TP8200.1","RAW_SDA":"U1802.85 J685.1",
        "RAW_SCL":"U1802.86 J686.1","BANK_GAP_A":"U701.8 J7521.1 R8521.1 C7521.1 TP7521.1 U8601.3 U8601.6",
        "PWM_AND":"U1854.6 R8223.1 TP1948.1","AGND":"J677.1 TP8202.1"}
    for net,points in exact.items():
        b.require(net,points,only=True)
    for r in "R91502 R91602 R91702 R536 R547 R8620 R8309 R8220 R701 R772 R775 R769 R770 R8305 R8322 R8323".split():
        assert b[r+".2"]==G and b.assembly[r]=="FIT"
    for n,post,remote in ((2611,3,"LOAD_EN"),(2613,4,"LOAD_RET"),(90070,7,"INTERLOCK_B"),(90071,8,"INTERLOCK_R")):
        assert terminals[f"J{n}.1"][1:4]==[f"S{post}_T",f"Tee.S{post}",remote]
    for r,n in {"R2607":510,"R90100":2200,"R90101":1e4,"R90102":2200,"R90103":1e4,"R90104":4700,
                "R760":110000,"R761":1e4,"R762":120000,"R763":1e4,
                "R2611":560,"R2612":560,"R90070":560,"R90071":560,
                "R701":1e4,"R772":1e4,"R775":1e4,"R8223":33,"R8220":1e4,"R8309":1e4,
                "R8600":16200,"R8601":1150,"R8602":10200,"R8603":5110,
                "R8605":22000,"R8606":22000,"R8305":100000,"R7642":120,"R7643":150}.items():
        assert ohms(b.values[r])==n,(r,n)
    for ref,order in {
            "U1850":"PGND WD_KICK EDGE_KEEP PGND LOCAL_GO LOCAL_PERMIT PGND MR_OK AUX_EN PGND NC PGND V5_LOCAL V5_LOCAL",
            "U1851":"WAKE_EDGE FRESH_D NC PGND ARMED CLR_OK V3V3_LOCAL V3V3_LOCAL",
            "U1854":"COMP_OK QUALIFIED CLR_OK CMD_PWM EN_PWM PWM_AND PGND EARLY_PB8 COMP_OK EARLY_HW LIVE CLR_OK ARMED V3V3_LOCAL",
            "U1808":"ISO_POST_OK PGND WAKE_PROVED WAKE_EDGE V3V3_LOCAL POST_VALID",
            "U1807":"SYNCOUT PGND NFAULT_D DRIVE_OK V3V3_LOCAL CLK_FB",
            "U1803":"PGND CLK_FB CLK_RST_N PGND CK_WD_OK WD_C WD_RC V3V3_LOCAL",
            "U617":"PWM_GATE CK_WD_OK DRIVE_AUTH EXT_OK RET_OK PORT_READY PGND PWM_DRV PORT_READY RAILS_OK DRIVE_ENABLE DRIVE_ENABLE DRIVE_OK V3V3_LOCAL",
            "U708":"JAW_DOUT_P STATUS_P NC PGND DOUT_P CS_N_P PGND V3V3_LOCAL",
            "U8401":"MAIN_N PGND BR_BIAS PGND POST_I V3V3_LOCAL BR_BIAS MAIN_P",
            "U505":"BR_IN_N PGND BR_BIAS PGND BR_I V5_LOCAL BR_BIAS BR_IN_P",
            "U531":"FAST_TRIP PGND POST_AVG PACK_SET V3V3_LOCAL",
            "U8601":"GAP_B_OK GAP_LO BANK_GAP_A PGND GAP_HI BANK_GAP_A GAP_B_OK V3V3_LOCAL",
            "U1801":"V3V3_LOCAL PGND CLK_RX PGND CLK_DE CLK_D NC PGND CLK_R_ISO NC TX_Y TX_Z CLK_B CLK_A CLK_R_ISO ISO5",
            "U707":"V3V3_LOCAL PGND TX_SAFE NC FDCAN_RX NC NC PGND CLK_R_ISO CLK_R_ISO ISO5 CANL CANH NC CLK_R_ISO ISO5",
            "JP602":"PWM_DRV EN_PWM","R1801":"SYNC_GATE SYNCIN","R8403":"PACK_DAC PGND",
            "R541":"PACK_DAC PACK_SET","R721":"POST_AVG POST_ADC","R722":"PACK_SET SET_ADC",
            "R8401":"SNS_HI MAIN_P","R8402":"SNS_LO MAIN_N","R530":"OUT_KP BR_IN_P","R531":"OUT_KN BR_IN_N",
            "U1873":"K1_NO PGND K2_NO KEY_HW V3V3_LOCAL SOURCE_OK",
            "U1874":"KEY_HW PGND DE_REQ CLK_DE V3V3_LOCAL CHAIN_HW",
            "K2601":"LIGHT_S3 LOAD_K NC LOAD_LIMIT NC S3_T","K2602":"LIGHT_S4 LOAD_K NC PGND NC S4_T",
            "K90070":"LIGHT_S7 ENDS_K NC END_SENSE NC S7_T","K90071":"LIGHT_S8 ENDS_K NC PGND NC S8_T",
            "Q2601":"LOAD_DRIVE PGND LOAD_K","Q90059":"KEY_HW PGND ENDS_K",
            "R2611":"V5_LOCAL LIGHT_S3","R2612":"V5_LOCAL LIGHT_S4",
            "R90070":"V5_LOCAL LIGHT_S7","R90071":"V5_LOCAL LIGHT_S8",
            "R2602":"LOAD_REQUEST PGND","R2603":"LOAD_DRIVE PGND",
            "R2607":"V5_LOCAL LOAD_LIMIT","R90100":"V5_LOCAL END_SENSE",
            "R90101":"V5_LOCAL END_HI","R90102":"END_HI END_LO","R90103":"END_LO PGND",
            "R90104":"V3V3_LOCAL INTERLOCK_OK","C9012":"V5_LOCAL PGND",
            "U704":"RAILS_OK PGND UV_V5_LOCAL OV_V5_LOCAL V3V3_LOCAL RAILS_OK",
            "R760":"V5_LOCAL UV_V5_LOCAL","R761":"UV_V5_LOCAL PGND",
            "R762":"V5_LOCAL OV_V5_LOCAL","R763":"OV_V5_LOCAL PGND",
            "U9012":"INTERLOCK_OK END_LO END_SENSE PGND END_HI END_SENSE INTERLOCK_OK V5_LOCAL"}.items():
        assert b.wires[ref]==dict(enumerate(order.split(),1)),(ref,b.wires[ref])
    for net,points in {
            "COMP_OK":"U701.61 U1854.1 U1854.9 R701.1",
            "WAKE_EDGE":"U1808.4 U1851.1 U1802.47","POST_VALID":"U1808.6 U1802.45 U1863.2",
            "ISO_POST_OK":"J7620.1 U1808.1","WAKE_PROVED":"J7621.1 U1808.3",
            "LOCAL_PERMIT":"U1850.6 J7623.1","EDGE_KEEP":"U1850.3 J7622.1","MR_OK":"U1850.8 J683.1",
            "FPGA_SAFE_KICK":"U1802.39 U1859.1","WD_KICK":"U701.43 U1850.2 U1802.29",
            "SEQUENCE_OK":"U1802.54 U1880.12 R1805.1","RAW_SDA":"U1802.85 J685.1",
            "VHV_A":"J7525.1 U701.13 U8610.3","VLV_A":"J7524.1 U701.12 U8611.3",
            "VBUS_A":"J7526.1 U701.14","POST_ADC":"R721.2 U701.10","PACK_DAC":"R541.1 U701.18",
            "BR_ADC":"R723.2 U701.22","SET_ADC":"R722.2 U701.17","BR_BIAS":"U533.1 U8401.3 U505.3",
            "FAST_TRIP":"J682.1 U1856.3 U1802.15 U531.1","LEG_OK":"J684.1 U1857.2",
            "BANK_PRE_OK":"J688.1 U1926.4 R8607.1","BANK_VALID":"R8607.2 U1802.31",
            "LOCAL_PRE_OK":"J7638.1 U1802.63 U1921.9","K_OUT_CMD":"U1802.4 U1923.11",
            "ALLOW_A_CMD":"U1802.32 U1925.2","ALLOW_B_CMD":"U1802.62 U1925.4",
            "PRE_CMD":"U1802.1 R1920.1","BANK_PRE_CMD":"U1802.27 R1923.1",
            "MAIN_FB":"U1802.59 J7604.1","K_OUT_FB":"U1802.64 J7606.1","FRONT_MADE":"U1802.66 U1920.6",
            "PERMIT":"U1916.8 J7611.1","RET_OK":"U617.5 J7614.1 U1881.12 U1802.17 R770.1",
            "UVLO_CMD":"U1802.52 U1914.13","UVLO_D":"U1914.12 J672.1 R8322.1",
            "CK_WD_OK":"U1802.10 U617.2 U1803.5","CLK_FB":"U1802.8 U1803.2 U1807.6",
            "REF_TEST":"J1801.1 J1802.1 R1813.2","TX_Y":"J7411.1 U1801.11","TX_Z":"J7412.1 U1801.12",
            "KEY_HW":"U1873.4 U1883.10 U1911.2 Q90059.1",
            "LOAD_SAFE":"U1883.6 U1883.9","EXPORT_MADE":"U1925.8 U1883.5",
            "COMMAND_GOOD":"U1890.12 U1916.3 U1853.11","CMD_HELD":"U1864.11 U1889.4",
            "CLOCK_ARM":"U701.53 U1802.40 U1911.4 U1935.1 U1914.10",
            "HARD_OK":"U1802.57 U1916.5","RAILS_OK":"U704.1 U714.1 U781.4 U782.4 U617.10 U1881.1",
            "BIAS_OK":"U8201.3 U8202.14 U8200.1 U1802.36","CLK_DE":"U1801.5 U1874.4"}.items():
        b.require(net,points)
    b.require("V3V3","U782.6 J6809.1 J7541.1 J7543.1")
    b.require("V5","U781.6 J6801.1 J7542.1 J7544.1")
    for pin,r in (("J1871","R1879"),("J1874","R1880")):
        assert b[pin+".1"]==b[r+".2"] and b[r+".1"]==S and ohms(b.values[r])==220
    for r in ("U1848",):
        assert b.pin_names[r]=={1:"A",3:"K",4:"GND",5:"Y_N",6:"VCC"}
    for out in ("PERMIT","ALLOW_A","ALLOW_B","UVLO_D","CMD_DIG","LOCAL_PERMIT","MR_OK"):
        b.require(out,"")
        assert sum(b.pin_types[r][int(i)]=="output" for r,i in (p.split(".") for p in b.points(out))) + (out=="CMD_DIG")==1


def domains(b):
    """Galvanic partition with all switch contacts closed. Component insulation remains an assumption."""
    nets={v:{v} for pins in b.wires.values() for v in pins.values() if v!=X}
    for ref,pins in b.wires.items():
        if ref.startswith("J") or b.assembly[ref]!="FIT":
            continue
        cut=None
        if ref in ("U1801","U707","U31001","U31101"):
            cut=range(1,9)
        elif ref in ("U31000","U31100"):
            cut=range(1,11)
        elif ref=="U1811":
            cut=(1,2,3)
        elif ref=="U1816":
            cut=(1,2)
        elif b.models[ref].startswith("TLP2361"):
            cut=(1,3)
        elif ref.startswith("K"):
            cut=(1,8) if ref in ("K1840","K1841") else (1,2)
        for part in ([True,False] if cut else [True]):
            subset=[v for i,v in pins.items() if v!=X and (not cut or (i in cut)==part)]
            group=set().union(*(nets[q] for q in subset))
            for wire in group:
                nets[wire]=group
    ids={G:"Station",F:"C4","AGND":"AGND departure","P_COM":"Jaw P","N_COM":"Jaw N"}
    for net in ids:
        assert set(ids)&nets[net]=={net},(net,set(ids)&nets[net])
    for ret,test in ((G,"V5_LOCAL V3V3_LOCAL V12_LOCAL RET_OK COMP_OK CLK_FB PWM_DRV S3_T S4_T S7_T S8_T"),
                     (F,"ISO5 REF_TEST CLK_A TX_Z CANH")):
        assert set(test.split())<=nets[ret]
    return {net:next((label for ret,label in ids.items() if ret in group),"Dry contact")
            for net,group in nets.items()}


def mutations(b):
    board=deepcopy(b)
    tests=("U701.10 U701.13 U701.42 U701.61 U1802.85 U1802.87 U1802.67 U1802.54 U1802.32 U1802.27 "
           "U617.3 U617.5 U617.13 U1851.1 U1851.6 U1854.1 U1854.4 U1854.5 U1854.6 U1803.2 "
           "U1807.3 U1808.4 U1801.11 U707.12 U1850.5 U1850.8 U1941.4 R8401.2 R8223.2 U8601.3 "
           "U1914.13 U1925.2 Q2601.3 K2601.4 K2602.4 J7614.1 K90070.4 K90071.4 U9012.6 U9012.8 C9012.1 R90104.1 R90100.1 R90101.1 U704.5 U1802.58 U1802.20 U1802.30 U1883.4 R1801.2 JP602.2 R91502.2").split()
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
    signed={r["control"]+".1" for r in rows(REVIEW/"Pairs.csv")}
    extra={f"J{i}.1" for i in range(31700,31711)}
    assert set(owners)==signed|extra and signed.isdisjoint(extra)
    assert signed=={q for q,d in terminals.items() if d[-1]=="C1"}
    assert {q for q in extra if terminals[q][-1]=="C3"}==extra
    assert len(signed)==44
    assert {f"{r}.{i}" for r,p in b.wires.items() for i in p if re.fullmatch("J[0-9]+",r)}=={
        p for p in terminals if p.startswith("J")}
    for pad,data in terminals.items():
        assert data[1]==b[pad],(pad,data)
    for pad,r in owners.items():
        assert b[pad]==r["Remote_net"] and r["Net"]==power[r["Power"]]
        assert terminals[pad][2:5]==["Power."+r["Power"],r["Net"],r["Link"]]
    for p,s in {"U97320.14":"ISO_POST_OK","U97320.13":"WAKE_PROVED","U501.42":"ISETD",
                "J7808.1":"VHV_A","J7839.1":"BANK_GAP_A","J7830.1":"CONTACT_ARM"}.items():
        assert power[p]==s,(p,s,power[p])
    print(f"{len(signed)} B8 and {len(extra)} C3 pairs verified, {len(terminals)-len(signed)-len(extra)} other C3 endpoints")
