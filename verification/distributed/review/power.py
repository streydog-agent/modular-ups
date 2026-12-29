"""Read-only two-relay station audit following native C1, C2 and C3 checks.

The prior P01–P53 review script remains in Git at b539b03. These checks are
independent of the drawing generators. Never interpret ADC resolution or
agreement with a modeled circuit as permission to close a contact.
"""
import csv
from math import exp, isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def read(name):
    with (ROOT / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def audit():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    power, control, wires = ("electronics/" + board + "/" for board in
                             ("Power", "Control", "Interconnect"))
    pins = {(r["Ref"], int(r["Pin"])): r["Net"] for r in read(power+"Pins.csv")
            if r["Pin"].isdigit()}
    parts = {r["Ref"]: r for r in read(power+"BOM.csv")}
    assert not parts.keys() & {"D503", "D504", "D507", "K502"}
    assert {k for k in parts if k.startswith("K")} == {"K402", "K501"}
    assert {r["Ref"] for r in read(power+"Population.csv") if r["Population"] == "DNP"} == {
        "JP401", "R91701", "R97700", "R97701", "R97702", "R90188", "R90190", "R90198"}
    # Follow both contact bypasses using the drain and source pins, not labels
    # on a symbol body. The second pair shares the export current shunt.
    for ref, terminals, nodes in (
        ("R9670", (1,3), ("PORT_P","BAT_F")),
        ("R415", (1,2), ("L_IN","TEST_D")),
        ("Q415", (5,4,1), ("TEST_D","TEST_G","PGND")),
        ("R97702", (1,2), ("TEST_REQ","TEST_IN")),
        ("U415", (1,4,5,6), ("V12_LOCAL","PGND","PGND","TEST_IN")),
        ("K402", (3,4), ("BAT_F","LV_IN")),
        ("Q90007", (5,1), ("BAT_F","A_SRC")),
        ("Q90008", (1,5), ("A_SRC","PRE_R")),
        ("R414", (1,2), ("PRE_R","LV_IN")),
        ("K501", (1,2), ("HV_LOCAL","OUT_AN")),
        ("Q90009", (5,1), ("HV_LOCAL","B_SRC")),
        ("Q90010", (1,5), ("B_SRC","RES_HI")),
        ("R503", (1,2), ("RES_HI","RES_MID")),
        ("R504", (1,2), ("RES_MID","OUT_AN")),
        ("R502", (1,3), ("OUT_AN","OUT_F")),
        ("F9671", (1,2), ("BAT_F","AUX_B")),
        ("D9671", (2,1), ("AUX_B","BRICK_IN")),
        ("F9673", (1,2), ("P1","AUX_P")),
        ("D9673", (2,1), ("AUX_P","BRICK_IN")),
    ):
        assert tuple(pins[ref,p] for p in terminals) == nodes, ref
    expected = read("docs/relay-pairs.csv")
    actual = read(wires+"Pairs.csv")
    assert len(expected) == len(actual) == 31
    assert [{k:r[k] for k in expected[0]} for r in actual] == expected
    c = {r["pad"]:r["net"] for r in read(control+"MCU.csv")}
    for pad, name in dict(PA0="VLV_A", PA1="VHV_A", PA2="VBUS_A", PC1="VRAW_A_IN",
                          PC2="POST_ADC", PC4="BR_ADC", PB9="AUX_HOLD").items():
        assert c[pad] == name
    amp = {r["Ref"]:r["Candidate_MPN"] for r in read(control+"BOM.csv")}
    assert (amp["U505"],amp["U8401"]) == ("INA241A2IDDFR","INA241A3IDDFR")
    assert parts["R502"]["Value"] == "WSK25125L000DEA"
    assert parts["R9670"]["Value"] == "WSK25122L000DEA"
    res = sum(float(parts[k]["Value"].split("R")[0]) for k in ("R503","R504"))
    assert res == 164
    trials = [r for r in read(wires+"Charge.csv") if r["Mode"]=="join"]
    assert {float(r["Sink_mA"]) for r in trials} >= {0,1,5}
    for r in trials:
        floor = res*float(r["Sink_mA"])/1000
        tau = res*float(r["Total_uF"])*1e-6
        gap = floor + (float(r["Initial_gap_V"])-floor)*exp(-float(r["Time_s"])/tau)
        assert isclose(float(r["Gap_mV"]),gap*1000,rel_tol=1e-6,abs_tol=1e-8)
    # One counterexample to using the shunt as a precision match detector.
    # 250 mV is only an illustration. No accepted closing criterion exists.
    lsb = 3.3/4096/(20*0.005)
    counts = 0.250/res/lsb
    assert 0 < counts < 0.2 and 0.005*res > 0.250
    print(f"Contact bypasses, pulse load, supply legs, 31 pairs and {len(trials)} RC cases agree.")
    print(f"250 mV across {res:g} ohms gives {counts:.3f} ideal ADC count. "
          "Current alone cannot demonstrate match. HOLD.")


if __name__ == "__main__":
    audit()
