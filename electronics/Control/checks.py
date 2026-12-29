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
    exact={
        "TEST_MODE":"R1960.1 TP1960.1 U1802.78 U1960.3 U1963.1 U1965.11",
        "TEST_FIRE":"R1961.1 TP1961.1 U1802.83 U1960.11 U1963.3 U1966.10",
        "TEST_REQ":"J7636.1 R1962.2 R1963.1 TP1964.1 U1802.88",
        "TEST_DRIVE":"R1962.1 TP1963.1 U1967.4",
        "TEST_WINDOW":"TP1962.1 U1961.6 U1962.3 U1963.5 U1967.3",
        "TEST_CAPTURE":"U1962.12 U1962.5 U1967.6",
        "PULSE_DONE":"TP1965.1 U1962.9 U1968.2",
        "WINDOW_N":"U1962.11 U1963.6 U1964.5",
        "FIRED":"U1960.9 U1961.1 U1962.2",
        "NOT_FIRED":"U1960.8 U1966.2 U1969.4",
        "TEST_STROKE":"U1960.5 U1969.13",
        "TEST_SAFE":"U1882.10 U1966.9",
        "TEST_SAFE_N":"U1882.11 U1965.8",
        "OUTPUT_OK":"U1965.1 U1968.6",
        "PILOT_LOCAL":"U1964.8 U1968.4",
        "FOLLOW_LOCAL":"U1966.11 U1968.5",
        "NORMAL_UNLOCK":"U1964.1 U1968.3",
        "NORMAL_PERMIT":"U1916.1 U1964.6 U1966.4",
        "JOIN_PERMIT":"U1922.11 U1966.6",
        "PRE_PERMIT":"U1921.11 U1966.3",
        "PULSE_ENABLE":"U1962.1 U1966.8 U1967.1",
        "IDLE_LOW":"U1921.12 U1921.3 U1941.9",
        "NO_PRE_PIN":"U1963.10 U1969.1",
        "NO_JOIN_PIN":"U1963.12 U1969.2",
        "NO_OUT_PIN":"U1963.8 U1966.13",
        "COLD_IDLE":"U1861.12 U1969.8",
        "S3_T":"J2611.1 K2601.6",
        "S4_T":"J2613.1 K2602.6",
        "S7_T":"J90070.1 K90070.6",
        "S8_T":"J90071.1 K90071.6",
        "LOAD_LIMIT":"K2601.4 R2607.2",
        "END_SENSE":"K90070.4 R90100.2 TP90101.1 U9012.3 U9012.6",
        "LOAD_K":"K2601.2 K2602.2 Q2601.3",
        "ENDS_K":"K90070.2 K90071.2 Q90059.3",
        "LOAD_REQUEST":"R2602.1 TP2601.1 U1802.20 U1883.11 U31201.5",
        "LOAD_DRIVE":"Q2601.1 R2603.1 TP2602.1 U1883.8",
        "LOAD_IDLE":"U1965.12 U1969.11 U31201.6",
        "CMD_FRESH":"R775.1 U1802.30 U701.44",
        "MON_CMD_OK":"U701.58 U712.14",
        "CS_N_P":"J7504.1 R782.2 TP7542.1 U1802.96 U31000.2 U701.24 U708.6",
        "SCLK_P":"J7501.1 R7520.1 TP7541.1 U1802.97 U31000.3 U701.19",
        "DIN_P":"J7503.1 R7521.1 U1802.98 U31000.4 U701.21",
        "CMD_OK":"R1810.1 U1802.58 U1890.1 U712.6",
        "INTERLOCK_OK":"R90104.2 TP90102.1 U1802.12 U1883.4 U1911.1 U9012.1 U9012.7",
        "B5_EN":"R91501.2 R91502.1 U740.8",
        "B33_EN":"R91601.2 R91602.1 U750.8",
        "GATE_EN":"R91701.2 R91702.1 U8201.1",
        "BR_PK_REF":"R535.2 R536.1 TP1212.1 U530.4",
        "MAIN_PK_REF":"R546.2 R547.1 TP1213.1 U530.6",
        "FIRST_OK":"R8619.2 R8620.1 TP1957.1 U1883.5 U1941.2",
        "EN_PWM":"J673.1 JP602.2 R8309.1 TP1947.1 U1854.5 U1860.5",
        "CMD_PWM":"R8220.1 TP1942.1 U1802.87 U1854.4 U1860.3 U1940.3 U701.42",
        "CMD_DIG":"J676.1 R8223.2 TP8200.1 U1802.67",
        "PWM_AND":"R8223.1 TP1948.1 U1854.6",
        "AGND":"J677.1 TP8202.1",
        "COMP_OK":"R701.1 TP7308.1 U1854.1 U1854.9 U701.61",
        "MR_OK":"J683.1 U1850.4",
        "FPGA_SAFE_KICK":"R1850.1 U1802.39 U1859.1",
        "WD_KICK":"R772.1 TP7307.1 U1802.29 U701.43",
        "SEQUENCE_OK":"R1805.1 TP1204.1 U1802.54 U1880.12",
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
        "PRE_CMD":"R1920.1 U1802.1 U1860.13 U1921.5",
        "MAIN_CMD":"R1921.1 U1802.2 U1922.1",
        "K_OUT_CMD":"R1922.1 U1802.4 U1923.3",
        "JOIN_CMD":"R1923.1 U1802.62 U1860.1 U1923.2",
        "PRE_REQ":"J7632.1 TP1953.1 U1921.8 U1924.1 U1963.11",
        "MAIN_REQ":"J7633.1 TP1954.1 U1922.12 U1922.3",
        "K_OUT_REQ":"J7634.1 TP1956.1 U1923.6 U1923.9 U1963.9 U1964.10 U711.8",
        "JOIN_REQ":"J7612.1 TP1955.1 U1923.12 U1924.4 U1963.13 U712.2",
        "PERMIT":"TP1952.1 U1883.3 U1916.8 U1922.5 U1925.2 U1925.9 U1941.11 U1941.5 U1964.13 U1966.1 U1969.5 U712.8",
        "RET_OK":"J7614.1 R770.1 TP7651.1 U1802.17 U1881.12 U31211.13 U31304.12 U31306.6 U617.5",
        "UVLO_CMD":"R1935.1 U1802.52 U1914.13",
        "UVLO_D":"J672.1 R8322.1 TP1951.1 U1862.13 U1914.12 U1914.5",
        "CK_WD_OK":"TP1939.1 U1802.10 U1803.5 U1911.9 U617.2",
        "CLK_FB":"TP1941.1 U1802.8 U1803.2 U1807.6",
        "REF_TEST":"J1801.1 J1802.1 R1813.2 R1824.1 R1826.1",
        "TX_Y":"J7411.1 U1801.11",
        "TX_Z":"J7412.1 U1801.12",
        "KEY_HW":"Q90059.1 R1812.1 R1875.1 TP1873.1 U1840.1 U1841.1 U1873.4 U1874.1 U1883.10 U1911.2",
        "LOAD_SAFE":"U1883.6 U1883.9",
        "COMMAND_GOOD":"TP1889.1 U1853.11 U1864.10 U1864.5 U1890.12 U1916.3",
        "CMD_HELD":"U1864.8 U1889.4",
        "CLOCK_ARM":"R8308.1 TP8316.1 U1802.40 U1911.4 U1914.10 U1935.1 U701.53",
        "HARD_OK":"R1808.1 TP1304.1 U1802.57 U1916.5 U712.11",
        "RAILS_OK":"R768.2 TP7403.1 TP762.1 TP766.1 TP8208.1 U1401.14 U1802.28 U1881.1 U31211.2 U31306.5 U617.10 U704.1 U704.6 U714.1 U714.6 U724.1 U724.6 U734.1 U734.6 U736.1 U736.6 U750.7 U781.4 U782.4 U8290.1 U8290.6",
        "BIAS_OK":"R8206.2 TP8207.1 U1802.36 U1890.4 U1914.2 U8200.1 U8200.6 U8201.3 U8202.14",
        "CLK_DE":"R1878.1 TP1806.1 U1801.5 U1874.4",
        "AUX_HOLD":"J7635.1 R703.1 TP1222.1 U1802.45 U1863.4 U1889.2 U31302.1 U31306.3 U701.62",
        "LV_MATCH":"R1926.1 U1802.59 U1922.2 U701.8",
        "OUT_MATCH":"R1927.1 U1802.64 U1923.4 U701.11",
        "MAIN_VERIFIED":"R1928.1 TP1315.1 TP1933.1 U1802.13 U1922.4 U1924.2 U701.25",
        "OUT_VERIFIED":"R1929.1 TP1314.1 TP1934.1 U1802.21 U1923.10 U1924.5 U1964.11 U701.26",
        "POST_I":"R721.1 TP8407.1 U530.10 U530.7 U531.3 U8401.5",
        "BR_I":"R723.1 TP1211.1 U505.5 U530.5 U530.8",
        "PILOT_OK":"J7650.1 R7650.1 U1802.66 U31206.2 U31207.2 U31208.1 U711.6",
        "MEMBER_OK":"J31200.1 R31205.1 U1802.63 U31206.1 U31207.12 U31208.3",
        "ROLE_HELD_2":"U1889.1 U31208.9 U31209.3",
        "NO_RAMP":"U1916.12 U1925.12 U1941.1",
        "IDLE_OK":"U1923.13 U1941.8 U1965.6",
        "PROBE_OK":"R31319.2 R31320.1 TP31308.1 U31208.11",
    }
    for net,points in exact.items():
        b.require(net,points,only=True)
    for r in "R1960 R1961 R1963 R91502 R91602 R91702 R536 R547 R8620 R8309 R8220 R701 R703 R1926 R1927 R1928 R1929 R772 R775 R769 R770 R8305 R8322 R8323".split():
        assert b[r+".2"]==G and b.assembly[r]=="FIT"
    for n,post,remote in ((2611,3,"LOAD_EN"),(2613,4,"LOAD_RET"),(90070,7,"INTERLOCK_B"),(90071,8,"INTERLOCK_R")):
        assert terminals[f"J{n}.1"][1:4]==[f"S{post}_T",f"Tee.S{post}",remote]
    for r,n in {"R2607":510,"R90100":2200,"R90101":1e4,"R90102":2200,"R90103":1e4,"R90104":4700,
                "R760":110000,"R761":1e4,"R762":120000,"R763":1e4,
                "R2611":560,"R2612":560,"R90070":560,"R90071":560,
                "R701":1e4,"R772":1e4,"R775":1e4,"R8223":33,"R8220":1e4,"R8309":1e4,
                "R1960":4700,"R1961":4700,"R1962":330,"R1963":10000,"R19610":154000,
                "R1920":4700,"R1921":4700,"R1922":4700,"R1923":4700,
                "R8305":100000,"R7642":120,"R7643":150}.items():
        assert ohms(b.values[r])==n,(r,n)
    assert b.models["U505"]=="INA241A2IDDFR" and b.models["U8401"]=="INA241A3IDDFR"
    assert b.models["U1857"]=="SN74LVC1G17DCKR"
    assert b.models["U1961"]=="LTC6993IS6-1#TRMPBF"
    assert b["U701.6"]==X
    assert b.pin_types["U1802"][88]=="input"
    for ref,order in {
            "U1960":"CLK_RST_N V3V3_LOCAL TEST_MODE V3V3_LOCAL TEST_STROKE NOT_TEST PGND NOT_FIRED FIRED V3V3_LOCAL TEST_FIRE V3V3_LOCAL CLK_RST_N V3V3_LOCAL",
            "U1961":"FIRED PGND T1961_SET T1961_DIV V3V3_LOCAL TEST_WINDOW",
            "U1962":"PULSE_ENABLE FIRED TEST_WINDOW V3V3_LOCAL TEST_CAPTURE NC PGND NC PULSE_DONE V3V3_LOCAL WINDOW_N TEST_CAPTURE CLK_RST_N V3V3_LOCAL",
            "U1963":"TEST_MODE NO_MODE TEST_FIRE NO_FIRE TEST_WINDOW WINDOW_N PGND NO_OUT_PIN K_OUT_REQ NO_PRE_PIN PRE_REQ NO_JOIN_PIN JOIN_REQ V3V3_LOCAL",
            "U1964":"NORMAL_UNLOCK NO_MODE NORMAL_READY NO_FIRE WINDOW_N NORMAL_PERMIT PGND PILOT_LOCAL PILOT_HELD K_OUT_REQ OUT_VERIFIED NORMAL_READY PERMIT V3V3_LOCAL",
            "U1965":"OUTPUT_OK MAIN_READY PINS_IDLE NO_PRE NO_JOIN IDLE_OK PGND TEST_SAFE_N NC NC TEST_MODE LOAD_IDLE NC V3V3_LOCAL",
            "U1966":"PERMIT NOT_FIRED PRE_PERMIT NORMAL_PERMIT NO_PRE JOIN_PERMIT PGND PULSE_ENABLE TEST_SAFE TEST_FIRE FOLLOW_LOCAL MEMBER_HELD NO_OUT_PIN V3V3_LOCAL",
            "U1967":"PULSE_ENABLE PGND TEST_WINDOW TEST_DRIVE V3V3_LOCAL TEST_CAPTURE",
            "U1968":"ORDINARY PULSE_DONE NORMAL_UNLOCK PILOT_LOCAL FOLLOW_LOCAL OUTPUT_OK PGND NC PGND PGND NC PGND PGND V3V3_LOCAL",
            "U1969":"NO_PRE_PIN NO_JOIN_PIN NOT_TEST NOT_FIRED PERMIT ORDINARY PGND COLD_IDLE NO_FIRE NO_MODE LOAD_IDLE PINS_IDLE TEST_STROKE V3V3_LOCAL",
            "U1882":"CONFIG_N CONFIG_OK SUPPLY_N SUPPLY_OK COLD_N COLD_PROOF PGND ORDER_OK ORDER_N TEST_SAFE TEST_SAFE_N NC PGND V3V3_LOCAL",
            "U1850":"PGND AUX_EN PGND MR_OK V5_LOCAL",
            "U1852":"CLR_OK COLD_D AUX_ARM V3V3_LOCAL ARMED NC PGND WAS_MEMBER WAS_KEY V3V3_LOCAL BR_CLEAR K1_NO CLK_RST_N V3V3_LOCAL",
            "U1854":"COMP_OK QUALIFIED CLR_OK CMD_PWM EN_PWM PWM_AND PGND EARLY_PB8 COMP_OK EARLY_HW LIVE CLR_OK ARMED V3V3_LOCAL",
            "U1807":"SYNCOUT PGND NFAULT_D DRIVE_OK V3V3_LOCAL CLK_FB",
            "U1803":"PGND CLK_FB CLK_RST_N PGND CK_WD_OK WD_C WD_RC V3V3_LOCAL",
            "U617":"PWM_GATE CK_WD_OK DRIVE_AUTH EXT_OK RET_OK PORT_READY PGND PWM_DRV PORT_READY RAILS_OK DRIVE_ENABLE DRIVE_ENABLE DRIVE_OK V3V3_LOCAL",
            "U708":"JAW_DOUT_P STATUS_P NC PGND DOUT_P CS_N_P PGND V3V3_LOCAL",
            "U8401":"MAIN_N PGND PGND PGND POST_I V3V3_LOCAL V3V3_LOCAL MAIN_P",
            "U505":"BR_IN_N PGND PGND PGND BR_I V3V3_LOCAL V3V3_LOCAL BR_IN_P",
            "U531":"FAST_TRIP PGND POST_I PACK_SET V3V3_LOCAL",
            "U530":"MAIN_PEAK BR_PEAK V3V3_LOCAL BR_PK_REF BR_I MAIN_PK_REF POST_I BR_I BR_REV_REF POST_I MAIN_REV_REF PGND MAIN_REVERSE BR_REVERSE",
            "U1855":"BR_PEAK STOP_N MAIN_PEAK PGND STOP_N BR_REVERSE STOP_N V3V3_LOCAL",
            "U1856":"MAIN_REVERSE STOP_N FAST_TRIP PGND STOP_N INPUT_LOSS STOP_N V3V3_LOCAL",
            "U1801":"V3V3_LOCAL PGND CLK_RX PGND CLK_DE CLK_D NC PGND CLK_R_ISO NC TX_Y TX_Z CLK_B CLK_A CLK_R_ISO ISO5",
            "U707":"V3V3_LOCAL PGND TX_SAFE NC FDCAN_RX NC NC PGND CLK_R_ISO CLK_R_ISO ISO5 CANL CANH NC CLK_R_ISO ISO5",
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
            "R31319":"RAW_CHECK PROBE_OK",
            "U1921":"NO_GATE NO_REQUEST IDLE_LOW NO_JOIN PRE_CMD PRE_ONLY PGND PRE_REQ PRE_ONLY EN_LOW PRE_PERMIT IDLE_LOW PA8_LOW V3V3_LOCAL",
            "U1922":"MAIN_CMD LV_MATCH MAIN_REQ MAIN_VERIFIED PERMIT MAIN_READY PGND JOIN_ARM MEMBER_HELD MAIN_READY JOIN_PERMIT MAIN_REQ MAIN_SAFE V3V3_LOCAL",
            "U1923":"JOIN_ARM JOIN_CMD K_OUT_CMD OUT_MATCH OUT_SAFE K_OUT_REQ PGND BOTH_READY K_OUT_REQ OUT_VERIFIED MAIN_READY JOIN_REQ IDLE_OK V3V3_LOCAL",
            "U1924":"PRE_REQ MAIN_VERIFIED PRE_OR_HELD JOIN_REQ OUT_VERIFIED JOIN_OR_HELD PGND OUTPUT_PATH PILOT_HELD FOLLOW_PATH NC PGND PGND V3V3_LOCAL",
            "U1925":"PRE_OR_HELD PERMIT MAIN_SAFE JOIN_OR_HELD JOIN_ARM FOLLOW_PATH PGND OUT_SAFE PERMIT OUTPUT_PATH RUN_RAW NO_RAMP BOTH_READY V3V3_LOCAL",
            "U1941":"NO_RAMP FIRST_OK LATE_OK_HW PRIOR_LOW PERMIT DRIVE_AUTH PGND IDLE_OK IDLE_LOW EN_LOW PERMIT LATE_OK_HW PWM_REQ V3V3_LOCAL",
            "U1861":"NO_JOIN NO_PRE PA8_LOW NO_GATE EN_LOW NO_REQUEST PGND COLD_N NC NC BR_CLEAR COLD_IDLE NC V3V3_LOCAL",
            "U1889":"ROLE_HELD_2 AUX_HOLD IN_TIME CMD_HELD COMM_HELD LOCK_HELD PGND ORDER_N NC NC NO_STALE LOCK_DUE_OK NC V3V3_LOCAL",
            "U1916":"NORMAL_PERMIT NO_PRE COMMAND_GOOD CLOCK_READY HARD_OK OPERATING PGND PERMIT STOP_N LIVE OPERATING NO_RAMP NO_JOIN V3V3_LOCAL",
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
    b.require("V3V3","U782.6 J6809.1 J7541.1 J7543.1")
    b.require("V5","U781.6 J6801.1 J7542.1 J7544.1")
    for pin,r in (("J1871","R1879"),("J1874","R1880")):
        assert b[pin+".1"]==b[r+".2"] and b[r+".1"]==S and ohms(b.values[r])==220
    for r in ("U1848",):
        assert b.pin_names[r]=={1:"A",3:"K",4:"GND",5:"Y_N",6:"VCC"}
    for out in ("TEST_DRIVE","PERMIT","PRE_REQ","MAIN_REQ","JOIN_REQ","K_OUT_REQ","UVLO_D","CMD_DIG","MR_OK"):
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
    tests=("U701.10 U701.13 U701.42 U701.61 U1802.62 U1802.87 U1802.67 U1802.54 U1802.13 U1802.21 "
           "U617.3 U617.5 U617.13 U1852.1 U1852.3 U1854.1 U1854.4 U1854.5 U1854.6 U1803.2 "
           "U1807.3 U1801.11 U707.12 U1850.5 U1850.4 U1941.10 R8401.2 R8223.2 U8401.3 U505.7 "
           "U1914.13 U1925.2 Q2601.3 K2601.4 K2602.4 J7614.1 K90070.4 K90071.4 U9012.6 U9012.8 C9012.1 R90104.1 R90100.1 R90101.1 U704.5 U1802.58 U1802.20 U1802.30 U1883.4 R1801.2 JP602.2 R91502.2").split()
    tests.extend(k for k,t in terminals.items() if t[-1]=="C1" and t[1]!="PGND" and b.points(t[1]) and t[1] in (
                 "JOIN_REQ","PRE_REQ","MAIN_REQ","K_OUT_REQ","AUX_HOLD","FAST_TRIP","VRAW_A_IN"))
    tests.extend("U1802.78 U1802.83 U1802.88 U1960.3 U1960.11 U1961.1 U1961.6 U1962.1 U1962.11 "
                 "U1962.12 U1963.5 U1964.8 U1965.1 U1966.6 U1967.4 U1968.2 U1969.9 J7636.1 R1962.2 R1963.2".split())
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
