"""Independent electrically critical pin/pad assertions on C1 KiCad exports."""
from collections import Counter
from pathlib import Path
import os
import re

from ports import HERE, ports

DNP = {"JP401", "R97700", "R97701", "R90188", "R90190", "R90198"}
RETIRED = {"J552", "J553", "J589", "J578", "J579", "J580", "Q9671", "Q9672", "U9671", "J9671",
           "U307", "U308", "U409", "R501", "Q561", "Q562", "K90008", "U90095", "U90134"}

# Independent expected terminal sequences. X denotes an explicit no-connect.
CRITICAL = """
R9670 DIR_P AKP PRE_P AKN
Q9673 PORT_P PORT_P PORT_P ADG DIR_P
Q9674 RAW_POST_PWR RAW_POST_PWR RAW_POST_PWR AHG PRE_P
U9670 ADG PORT_P DIR_P DIR_P RAW_BLOCK POST_EN PORT_N AHG RAW_POST_PWR DIR_P CAP9670 DIR_P X
R97700 POST_GATED POST_EN
R97701 REL_DRIVE REL_EN
R10710 POST_EN PORT_N
R10730 BREF RAW_BLOCK
R9662 REL_EN PORT_N
R9664 REL_SINK PORT_N
U9672 BREF X PG_RAW PORT_N BIAS_EN X DELAY_RAW BIAS_IN PORT_N
U97000 AIN PORT_N PORT_N PORT_N AI BREF REF3 AIP
U97002 HEALTH HEALTH BREF AI I_SET NEG AI RAW_UV V_CELL V_CELL RAW_OV PORT_N HEALTH HEALTH
F9673 PRE_P BIAS_F
R9683 BIAS_F BIAS_R
D9683 BIAS_IN BIAS_R
D9667 CHARGE_D CHARGE_F
D9668 BIAS_IN FIRE_R
D9660 RELEASE_24 RELEASE_K
Q9660 REL_SINK PORT_N RELEASE_K
U97320 BREF PORT_N POWER_LIVE WAKE_RAW EDGE_RAW PERMIT_RAW BREF PORT_N PGND SYS5 LOCAL_PERMIT EDGE_KEEP WAKE_PROVED ISO_POST_OK PGND SYS5
U97330 PORT_N X PORT_N M_AI M_V_CELL V_POST M_REF3 BREF RAW_D RAW_C
U97331 BREF RAW_D RAW_C PORT_N PGND RAW_SCL RAW_SDA V3V3
F9671 RAW_POST_PWR TAP_F
Q9661 TAP_F TAP_F TAP_F EF_BG EF_IN
Q9662 EF_DRV TAP_F EF_BG
U9640 EF_IN EF_IN EF_BG EF_DRV TAP_F EF_UV PORT_N PORT_N EF_DV EF_LIM X EF_SHDN X EF_FLT_N EF_PGTH EF_PG BRICK_IN BRICK_IN X X X X X X PORT_N
U9652 BRICK_IN REMOTE_N PORT_N PGND PGND X V12_LOCAL V12_LOCAL
Q9650 BRICK_GO PORT_N REMOTE_N
Q401 HG BAT_RAW MID
Q402 DG SH_C MID
R401 SH_C SNS_HI SNS_LO PROT
U401 DG MID X UV OV EN_FRONT VS X TMR X ILIM FRONT_OK PGND HG_DRV MID PGND X SH_C SNS_LO CS_P X VS CAP SH_C X
JP401 LV_IN L_IN
R414 PRE_R LV_IN
D501 PGND L_IN PGND
D506 PGND L_IN PGND
R591 L_IN B1_K A1_K L1_IN
R592 L_IN B2_K A2_K L2_IN
R571 A1_K CSA_PROT
R572 B1_K CSB_PROT
R671 A2_K CSA2_PROT
R672 B2_K CSB2_PROT
U5801 LEG1_N PGND PGND PGND LEG1_I SYS5 LEG_2V5 LEG1_P
U5802 LEG2_N PGND PGND PGND LEG2_I SYS5 LEG_2V5 LEG2_P
U5803 LEG_OK LEG_OK SYS5 LEG1_I LEG_HI LEG_LO LEG1_I LEG2_I LEG_HI LEG_LO LEG2_I PGND LEG_OK LEG_OK
U5804 X LEG_OK PGND NFAULT_D SYS5
R5810 B1_K LEG1_P
R5811 A1_K LEG1_N
R5820 B2_K LEG2_P
R5821 A2_K LEG2_N
R5812 MR_OK PGND
U7803 PERMIT PGND MR_OK X SYS5 SYS5
U311 BUF_1 PGND DIV_1 BUF_1 V3V3
U312 BUF_2 PGND DIV_2 BUF_2 V3V3
U313 BUF_3 PGND DIV_3 BUF_3 V3V3
R315 L_IN MID_1
R318 HV_LOCAL MID_2
R321 P1 MID_3
R502 OUT_AN OUT_KP OUT_K OUT_KN
Q90007 A_G1 OUT_K A_SRC
Q90008 A_G2 LOCAL_SW A_SRC
Q90009 B_G1 TEE_F B_SRC
Q90010 B_G2 P1 B_SRC
D8102 COM_CLAMP COIL12
C8103 COM_CLAMP PGND
C8104 COM_CLAMP PGND
K501 LOCAL_SW OUT_F COIL12 OUT_K_LOW
K502 LOCAL_SW RES_HI COIL12 BANK_K
R503 RES_HI RES_MID
R504 RES_MID OUT_F
U90137 A_EN PXA V3V3 PGND A_SRC A_MID A_HIGH A_DRV
U90138 B_EN PXB V3V3 PGND B_SRC B_MID B_HIGH B_DRV
R90188 EXPORT_ARM ISO_EN
R90189 ISO_EN PGND
R90190 DRIVE_A A_EN
R90198 DRIVE_B B_EN
R90200 A_EN PGND
R90210 B_EN PGND
U8101 P_DRIVE N_DRIVE PRE_DRIVE MAIN_DRIVE K_OUT_DRV BANK_DRV PGND PGND COM_CLAMP X BANK_K OUT_K_LOW BYP_K PRE_K MAIN_N_K MAIN_P_K
U5903 GAP_BIAS LV_IN PROT PGND GAP_BIAS LOCAL_GAP V12_LOCAL X
U5904 GAP_BIAS OUT_F LOCAL_SW PGND GAP_BIAS BANK_GAP V12_LOCAL X
U5922 GAP_REF_B OUT_F LOCAL_SW PGND GAP_REF_B GAP_B V12_LOCAL X
U5902 GAP_BIAS GAP_BIAS GAP_MID V12_LOCAL LOCAL_GAP LOC_FB LOC_G4 BANK_G4 BANK_FB BANK_GAP PGND PGND GAP_SPARE GAP_SPARE
U5905 LOCAL_PRE_OK LOCAL_PRE_OK V12_LOCAL LOC_G4 LOC_HI LOC_LO LOC_G4 BANK_G4 BANK_HI BANK_LO BANK_G4 PGND BANK_PRE_OK BANK_PRE_OK
U5923 B_BUF PGND B2_ATTN B_BUF V3V3
U5924 B_G4 PGND GAP_B B_FB V12_LOCAL
R5925 B_FB GAP_REF_B
R5928 BANK_G4 BANK_FB
R5929 BANK_FB GAP_BIAS
R5930 LOC_G4 LOC_FB
R5931 LOC_FB GAP_BIAS
"""


def critical(pins):
    assert not RETIRED & pins.keys()
    for spec in CRITICAL.strip().splitlines():
        ref, *names = spec.split()
        expect = {str(i): name if name!="X" else "NC" for i, name in enumerate(names, 1)}
        assert pins.get(ref) == expect, (ref, pins.get(ref), expect)
    for ref, a, b, sink in [("K8101", "RAW_POST_PWR", "BAT_RAW", "MAIN_P_K"),
                            ("K8102", "PORT_N", "PGND", "MAIN_N_K"),
                            ("K401", "PROT", "PRE_R", "PRE_K"),
                            ("K402", "PROT", "LV_IN", "BYP_K")]:
        assert pins[ref] == dict(zip("134568", ["COIL12", a, b, b, a, sink])), ref
    assert pins["U9660"] == dict(A1="BREF", A2="PORT_N", B1="REL_FB", B2="REL_SW", C1="REL_EN", C2="RELEASE_24")
    for ref in ["C551", "C552", "C553"]:
        assert pins[ref] == {"1":"L_IN", "2":"PGND"}
    for pin, net in [("1", "CSA2_PROT"), ("2", "CSB2_PROT"), ("35", "CSB_PROT"), ("36", "CSA_PROT")]:
        assert pins["U501"][pin] == net
    for ref, row in ports.items():
        assert pins[ref] == {"1": row["Net"]}, ref
    assert set(ports) == {k for k in pins if re.fullmatch(r"J\d+", k)}
    for i in range(8110, 8116):
        assert pins[f"R{i}"] == {"1": pins["U8101"][str(i-8109)], "2":"PGND"}
    for i in range(8130, 8138):
        assert pins[f"R{i}"]["2"] == "PGND"


def mutations(pins):
    adverse = [
        ("U7803", "3", "SYS5"), ("R5812", "2", "SYS5"), ("U9670", "13", "PORT_N"),
        ("U401", "25", "PGND"), ("U9670", "7", "PGND"), ("D9683", "1", "PRE_P"),
        ("R9670", "3", "AKN"), ("R502", "4", "OUT_K"), ("R401", "2", "SNS_LO"),
        ("U97320", "10", "BREF"), ("U97331", "5", "PORT_N"), ("U97330", "4", "M_REF3"),
        ("U9660", "B1", "RELEASE_24"), ("Q9660", "2", "PGND"), ("U9640", "11", "PORT_N"),
        ("U9652", "3", "PGND"), ("U9652", "7", "PGND"), ("K8102", "3", "PGND"),
        ("K401", "5", "PROT"), ("K402", "6", "LV_IN"), ("C552", "1", "LV_IN"),
        ("D506", "3", "NC"), ("D501", "1", "L_IN"), ("R591", "2", "A1_K"),
        ("R672", "2", "CSA2_PROT"), ("U5802", "7", "PGND"), ("U5804", "4", "NC"),
        ("R318", "1", "P1"), ("R321", "1", "OUT_F"), ("U312", "4", "PGND"),
        ("Q90009", "3", "A_SRC"), ("U90138", "5", "PGND"), ("U90137", "1", "ALLOW_A"),
        ("K501", "4", "K_OUT_FB"), ("K502", "2", "OUT_F"), ("R503", "1", "LOCAL_SW"),
        ("R504", "2", "TEE_F"), ("U8101", "6", "BANK_PRE_REQ"), ("U8101", "11", "PRE_K"),
        ("U5924", "4", "GAP_B"), ("R5929", "2", "PGND"), ("U5905", "8", "BANK_GAP"),
        ("U5904", "2", "LOCAL_SW"), ("U5922", "3", "OUT_F"), ("J7809", "1", "SYS5"),
        ("J584", "1", "V3V3"), ("J7811", "1", "WAKE_PROVED"), ("J554", "1", "PORT_N"),
    ]
    for ref, pin, net in adverse:
        try:
            critical({**pins, ref:{**pins[ref], pin:net}})
        except AssertionError:
            continue
        raise AssertionError((ref, pin, net))
    return len(adverse)


def package_checks(actual, components):
    table = (HERE/"fp-lib-table").read_text()
    standard = Path(os.getenv("KICAD9_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
    checked = {}
    rows = []
    for ref, component in sorted(components.items()):
        fp = component.findtext("footprint")
        lib, name = fp.split(":")
        assert lib in table, lib
        if fp not in checked:
            f = Path(lib + ".pretty")/(name + ".kicad_mod")
            path = (HERE/f) if (HERE/f).is_file() else standard/f
            assert path.is_file(), fp
            body = path.read_text()
            ids = re.findall(r'\(pad\s+"([^"]+)"', body)
            checked[fp] = (Counter(ids), body)
        ids, text = checked[fp]
        assert set(ids) == set(actual[ref]), (ref, ids, actual[ref])
        if ref in {"F9671","F9673","F8101"}:
            assert fp == "C1:Littelfuse_324_Axial" and sum(ids.values()) == 2
        if ref in {"R9670", "R502", "R401", "R591", "R592"}:
            areas = {i:float(a)*float(b) for i,a,b in re.findall(
                r'\(pad "(\d+)" smd rect \(at [^)]+\) \(size ([.\d]+) ([.\d]+)\)', text)}
            assert len(areas) == 4
            assert {k for k,v in areas.items() if v > 3} == ({"1","3"} if ref in {"R502","R9670"} else {"1","4"})
        if ref in {"K501", "K502"}:
            assert ids == Counter(["1", "1", "2", "2", "3", "4"])
        if ref in {"K401", "K402", "K8101", "K8102"}:
            assert ids == Counter("134568")
        rows.append((ref, fp, len(ids), sum(ids.values()), "local" if (HERE/(lib+".pretty")).is_dir() else "KiCad 9", "HOLD"))
    return rows
