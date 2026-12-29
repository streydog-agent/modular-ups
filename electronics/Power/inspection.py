"""Independent electrically critical pin/pad assertions on C1 KiCad exports."""
from collections import Counter
from pathlib import Path
import os
import re

from ports import HERE, ports

DNP = {"JP401", "R97700", "R97701", "R97702", "R90188", "R90190", "R90198", "R91701"}
RETIRED = {"J552", "J553", "J589", "J578", "J579", "J580", "Q9671", "Q9672", "U9671", "J9671",
           "U307", "U308", "U409", "R501", "Q561", "Q562", "K90008", "U90095", "U90134"}

RETIRED |= set("D503 D504 D507 K401 K502 K8101 K8102 U401 U9670 U9640 U9660 R401 U31706".split())

RETIRED |= set(("U8200 C8200 C8201 R8202 R8203 R8204 R8205 TP8205 TP8206 L91701 R91703 R91707 "
                "C91701 C91702 C91703 C91704 C91705 C91707 C91708 C91711 C91712 C91713 C91714").split())

# Independent full pad order from the interface and component pinouts.
CRITICAL = """
R9670 PORT_P SNS_HI BAT_F SNS_LO
F9671 BAT_F AUX_B
F9673 P1 AUX_P
D9671 BRICK_IN AUX_B
D9673 BRICK_IN AUX_P
C9652 BRICK_IN PGND
C9653 BRICK_IN PGND
U9652 BRICK_IN REMOTE_N PGND PGND PGND X V12_LOCAL V12_LOCAL
R97700 START_N REMOTE_N
R9655 AUX_HOLD HOLD_G
R9656 HOLD_G PGND
Q9650 HOLD_G PGND START_N
U8201 V10_AUX BG_FB BIAS_OK GATE_EN PGND BG_IN PGND
D8201 BG_IN V12_LOCAL
R91701 MR_OK GATE_EN
R91702 GATE_EN PGND
R91705 V10_AUX BG_FB
R91706 BG_FB PGND
C91706 BG_IN PGND
C91710 V10_AUX PGND
TP8209 V10_AUX
R8206 V3V3 BIAS_OK
K501 HV_LOCAL OUT_AN V12_LOCAL OUT_K_LOW
R502 OUT_AN OUT_KP OUT_F OUT_KN
R97701 MAIN_REQ COIL_G0
R90188 K_OUT_REQ COIL_G1
R8110 COIL_G0 PGND
R8111 COIL_G1 PGND
Q8101 COIL_G0 PGND BYP_K
Q8102 COIL_G1 PGND OUT_K_LOW
D8101 V12_LOCAL BYP_K
D8102 V12_LOCAL OUT_K_LOW
JP401 LV_IN L_IN
R414 PRE_R LV_IN
R97702 TEST_REQ TEST_IN
R419 TEST_IN PGND
U415 V12_LOCAL TEST_RISE TEST_FALL PGND PGND TEST_IN
C415 V12_LOCAL PGND
C416 V12_LOCAL PGND
R416 TEST_RISE TEST_G
R417 TEST_FALL TEST_G
R418 TEST_G PGND
R415 L_IN TEST_D
Q415 PGND PGND PGND TEST_G TEST_D
D415 TEST_D PGND
R503 RES_HI RES_MID
R504 RES_MID OUT_AN
R90190 PRE_REQ A_EN
R90198 JOIN_REQ B_EN
R90200 A_EN PGND
R90210 B_EN PGND
U90137 A_EN PXA V3V3 PGND A_SRC A_MID A_HIGH A_DRV
U90138 B_EN PXB V3V3 PGND B_SRC B_MID B_HIGH B_DRV
Q90007 A_SRC A_SRC A_SRC A_G1 BAT_F
Q90008 A_SRC A_SRC A_SRC A_G2 PRE_R
Q90009 B_SRC B_SRC B_SRC B_G1 HV_LOCAL
Q90010 B_SRC B_SRC B_SRC B_G2 RES_HI
Q503 SW1 SW1 SW1 GH HV_LOCAL
Q603 SW2 SW2 SW2 GH2 HV_LOCAL
U310 BUF_0 PGND DIV_0 BUF_0 V3V3
R312 BAT_F MID_0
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
"""


def critical(pins):
    assert not RETIRED & pins.keys()
    for spec in CRITICAL.strip().splitlines():
        ref, *names = spec.split()
        expect = {str(i): name if name!="X" else "NC" for i, name in enumerate(names, 1)}
        assert pins.get(ref) == expect, (ref, pins.get(ref), expect)
    assert pins["K402"] == dict(zip("134568", "V12_LOCAL BAT_F LV_IN LV_IN BAT_F BYP_K".split()))
    for i in range(4):
        stem = "A" if i < 2 else "B"
        node = f"{stem}_G{1 + i%2}"
        n = 90202 + (10 if i >= 2 else 0) + 2*(i%2)
        assert pins[f"R{n}"] == {"1": stem+"_DRV", "2": node}
        assert pins[f"R{n+1}"] == {"1": node, "2": stem+"_SRC"}
    for terminal, expected in (
            ("MR_OK", {"J583","U7803","R5812","R91701"}), ("GATE_EN", {"U8201","R91701","R91702"}),
            ("BIAS_OK", {"U8201","R8206","J570"}),
            ("BG_IN", {"D8201","C91706","U8201"}), ("BG_FB", {"R91705","R91706","U8201"}),
            ("V10_AUX", {"U8201","R91705","C91710","TP8209","C510","C518","C527",
                         "R510","R511","R621","R7806","U501"}),
            ("TEST_REQ", {"J7836","R97702"}), ("TEST_IN", {"R97702","R419","U415"}),
            ("TEST_D", {"R415","Q415","D415"}), ("TEST_G", {"Q415","R416","R417","R418"}),
            ("PORT_P",{"R9670","J7840"}), ("OUT_F",{"R502","J7842"})):
        assert {ref for ref,p in pins.items() if terminal in p.values()} == expected
    for ref in ["C551", "C552", "C553"]:
        assert pins[ref] == {"1":"L_IN", "2":"PGND"}
    for pin, net in [("1", "CSA2_PROT"), ("2", "CSB2_PROT"), ("35", "CSB_PROT"), ("36", "CSA_PROT")]:
        assert pins["U501"][pin] == net
    assert ports["J7846"]["Mate"] == "S9672.3"
    assert ports["J7836"]["Mate"] == "Control.J7636.1"
    for ref, row in ports.items():
        assert pins[ref] == {"1": row["Net"]}, ref
    assert set(ports) == {k for k in pins if re.fullmatch(r"J\d+", k)}


def mutations(pins):
    # Perturb one pad at a time, including MOSFET gates, Kelvin polarity and landing points.
    adverse = []
    for spec in CRITICAL.strip().splitlines():
        ref = spec.split()[0]
        for pin, net in pins[ref].items():
            adverse.append((ref, pin, "PGND" if net != "PGND" else "V3V3"))
    adverse.extend((r,"1","BROKEN") for r in sorted(ports))
    adverse += [
        ("J570","1","V10_AUX"), ("R91701","1","BIAS_OK"), ("U8201","3","V10_AUX"),
        ("U8201","6","V12_LOCAL"), ("U8201","1","BG_IN"), ("R8206","1","SYS5"),
        ("R415","1","BAT_F"), ("R415","1","LV_IN"), ("Q415","5","L_IN"),
        ("D415","1","L_IN"), ("U415","6","TEST_REQ"), ("R97702","1","MAIN_REQ"),
        ("K402","3","LV_IN"),("K501","2","HV_LOCAL"),("Q90008","5","LV_IN"),
        ("Q90010","5","OUT_AN"),("R502","2","OUT_KN"),("R9670","4","SNS_HI"),
        ("R90190","1","JOIN_REQ"),("R90198","1","PRE_REQ"),("U312","3","DIV_3"),
        ("D9673","1","AUX_P"),("F9673","1","OUT_F"),("U9652","2","START_N"),
        ("Q503","5","LEG_H"),("R90203","2","B_SRC"),("Q90009","4","A_G1"),
    ]
    for ref, pin, net in adverse:
        assert pins[ref][pin] != net
        try:
            critical({**pins, ref: {**pins[ref], pin:net}})
        except AssertionError:
            continue
        raise AssertionError((ref,pin,net))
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
        if ref == "K501":
            assert fp == "C1:G9EJH_1_P_E" and ids == Counter("112234")
            assert text.count('(size 3.0000 3.0000) (drill 1.75)') == 6
            assert '(pad "1" thru_hole rect (at -12.4000 10.2500)' in text
            assert '(pad "1" thru_hole circle (at -12.4000 5.1500)' in text
        if ref == "U9652":
            assert fp == "C1:CQB50W8" and ids == Counter("12345678")
            assert text.count('np_thru_hole circle') == 2
            assert text.count('(size 4.2000 4.2000) (drill 4.2)') == 2
            for pin in '12345678':
                row = next(line for line in text.splitlines() if f'(pad "{pin}" ' in line)
                expected = '(size 2.8000 2.8000) (drill 2.1)' if pin in '48' else '(size 2.5000 2.5000) (drill 1.6)'
                assert expected in row
        if ref in {"J7815", "J7816"}:
            assert fp == "C1:Wire18" and ids == Counter("1")
            assert '(at 0.0000 0.0000) (size 1.8000 3.4000)' in text
            assert '(layers "F.Cu" "F.Mask")' in text and '"F.Paste"' not in text
        if ref in {"C552", "C553", "C554", "C555"}:
            assert fp == "C1:CP_GYC_10x12.5_W" and ids == Counter("12")
            assert actual[ref] == {"1": "L_IN" if ref in {"C552", "C553"} else "HV_LOCAL", "2": "PGND"}
            assert '(pad ""' not in text and text.count('(layers "F.Cu" "F.Mask" "F.Paste")') == 2
            for pin, sign in (("1", "-"), ("2", "")):
                assert f'(pad "{pin}" smd rect (at {sign}4.4500 0.0000) (size 5.6000 4.3000)' in text
        if ref in {"C90193", "C90194", "C90203", "C90204"}:
            assert fp == "C1:C_CKG57K_6x5" and ids == Counter("12")
            for pin, sign in (("1", "-"), ("2", "")):
                assert f'(pad "{pin}" smd rect (at {sign}2.9250 0.0000) (size 1.7500 4.7500)' in text
        if ref in {"U5801", "U5802"}:
            assert fp == "C1:DDF0008A" and ids == Counter("12345678")
            assert component.findtext("value") == "INA241A3IDDFR"
            assert text.count('(roundrect_rratio 0.111111) (layers "F.Cu" "F.Mask" "F.Paste")') == 8
            for i in range(1, 9):
                x = -1.30 if i <= 4 else 1.30
                y = (min(i, 9-i) - 2.5)*.65
                assert f'(pad "{i}" smd roundrect (at {x:.4f} {y:.4f}) (size 1.0500 0.4500)' in text
        if ref == "U8201":
            assert fp == "C1:DRV0006A" and ids == Counter("1234567")
            lands = {p: tuple(map(float, (x,y,w,h))) for p,x,y,w,h in re.findall(
                r'\(pad "(\d)" smd rect \(at ([-.\d]+) ([-.\d]+)\) \(size ([.\d]+) ([.\d]+)\)', text)}
            for i, y in enumerate((-.65, 0, .65)):
                assert lands[str(1+i)] == (-.975, y, .45, .3)
                assert lands[str(6-i)] == (.975, y, .45, .3)
            assert lands["7"] == (0, 0, 1, 1.6)
            assert text.count('(layers "F.Paste")') == 2
        if ref in {"F9671","F9673"}:
            assert fp == "Fuse:Fuse_Littelfuse-NANO2-451_453" and sum(ids.values()) == 2
        if ref in {"R9670", "R502", "R401", "R591", "R592"}:
            areas = {i:float(a)*float(b) for i,a,b in re.findall(
                r'\(pad "(\d+)" smd rect \(at [^)]+\) \(size ([.\d]+) ([.\d]+)\)', text)}
            assert len(areas) == 4
            assert {k for k,v in areas.items() if v > 3} == ({"1","3"} if ref in {"R502","R9670"} else {"1","4"})
        if ref in {"R591", "R592"}:
            # Same numbered Bourns force and Kelvin lands in both local files.
            assert fp == "WireHands:CSS4J_4026_K_Q01"
            assert component.findtext("value") == "CSS4J-4026R-1L00F"
            def contacts(body):
                pads = re.findall(
                    r'\(pad "(\d)" smd rect \(at ([-.\d]+) ([-.\d]+)(?: 0)?\) '
                    r'\(size ([.\d]+) ([.\d]+)\) +\(layers "F.Cu" "F.Mask" "F.Paste"\)', body)
                assert len(pads) == 4
                return {pin: tuple(map(float, geometry)) for pin, *geometry in pads}
            assert contacts(text) == contacts((HERE/"C1.pretty/CSS4J_4026R.kicad_mod").read_text())
        if ref in {"K501", "K502"}:
            assert ids == Counter(["1", "1", "2", "2", "3", "4"])
        if ref in {"K401", "K402", "K8101", "K8102"}:
            assert ids == Counter("134568")
        rows.append((ref, fp, len(ids), sum(ids.values()), "local" if (HERE/(lib+".pretty")).is_dir() else "KiCad 9", "HOLD"))
    return rows
