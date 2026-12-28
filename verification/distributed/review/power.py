"""Read-only C1 review. Run electronics/Power/check.py --check before replay.
Use the exported pin map and the existing settled-logic model. No CAD writes.
"""
from collections import Counter
from copy import deepcopy
import csv
from pathlib import Path
import sys

POWER = Path(__file__).resolve().parents[3] / "electronics" / "Power"
sys.path.insert(0, str(POWER))
from sequencing import DeviceGraph, scenarios


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sensing_review(pins, mpn, fitted):
    # P10. Check both divider nodes for other loads before counting five parts.
    def terminals(net):
        return {(ref, pin) for ref, values in pins.items()
                for pin, name in values.items() if name == net}

    assert terminals("PT97054") == {("R97054", "2"), ("R97055", "1")}
    assert terminals("V_POST") == {
        ("R97055", "2"), ("R97056", "1"), ("R97057", "1"),
        ("C97054", "1"), ("U97330", "6")}
    assert pins["U9650"]["1"] == "POST_HIGH" and pins["U9650"]["3"] == "POST_DIV"
    # P38. Two singles operate from the same supply and share a reference.
    assert mpn["U301"] == mpn["U303"] == "TLV9061IDBVR"
    for ref in ("U301", "U303"):
        assert (pins[ref]["5"], pins[ref]["2"]) == ("V3V3", "PGND")
    assert pins["C301"] == pins["C303"] == {"1": "V3V3", "2": "PGND"}
    assert pins["U301"]["1"] == pins["R307"]["2"] == "REF165"
    assert pins["U303"]["3"] == pins["R307"]["1"] == "RAW_P"
    targets = set("R97054 R97055 R97056 R97057 C97054 U301 U303 C301 C303 U8188 C8188".split())
    assert targets <= set(fitted)
    assert len(set(fitted) - targets) + 2 == 668  # one dual amplifier and bypass
    print("P10, P38, P47 combined trial: 677 to 668 if all three qualify without extra parts.")


def bank_test(pins, mpn, omitted):
    # Artificially apply the same analog witnesses as C1's positive replay.
    # A device held in the actual inhibited population cannot reach this state.
    trial = DeviceGraph(pins, mpn, omitted, hypothetical=True)
    trial.fire().transfer().acquire().front().bypass().bank()
    trial.after(20000, train=True).settle(FLOW=True)
    early = deepcopy(trial).settle(BANK_PRE_OK=True, K_OUT_REQ=True)
    trial.after(115000, train=True)
    trial.need(low="K_OUT_DRV BANK_DRV TIMERS_OK")  # flat bus after apparent first flow
    return early.state["K_OUT_DRV"]  # trial of a prematurely valid gap plus a close request


def pilot_test(pins):
    # U8170's two paralleled comparator outputs report FLOW if RES_DIV
    # exceeds both VBUS_A and SLOPE_HI. RISING uses the other two outputs.
    assert [pins["U8170"][str(k)] for k in range(1, 15)] == [
        "FLOW","FLOW","SYS5","VBUS_A","RES_DIV","SLOPE_HI","RES_DIV",
        "SLOPE_LO","VBUS_A","VBUS_A","SLOPE_HI","PGND","RISING","RISING"]
    field = POWER.parent / "Interconnect"
    cases = [r for r in read(field / "Pilot.csv") if r["Scenario"] == "direct sensitivity"]
    hi = 2.5 * 10 / (48.7 + 10)
    above = [r for r in cases if float(r["V114_V"]) > hi * 32.6]
    gap_ok = [r for r in above if float(r["Room_mV"]) > 0]
    assert (len(cases),len(above),len(gap_ok)) == (64,28,21)
    # Ideal sustained pilot-side voltage, bus clamped to zero, both
    # precharge arms intact at -5%. No time or heating guarantee implied.
    low = next(float(r["Value"]) for r in read(field / "Screens.csv")
               if r["Group"] == "trip" and r["Check"] == "low pickup")
    bus = 0.0
    flow = 26.8 / 35.8 > max(bus / 32.6, hi)
    rising = 2.5 * 10 / (392 + 10) < bus / 32.6 < hi
    current = 26.8 / (2 * 3.9 * .95)
    assert flow and not rising and current < low
    print(f"{len(above)}/{len(cases)} illustrative ramps exceed the late upper bound. "
          f"{len(gap_ok)} of those also reach the final gap criterion.")
    print(f"Clamped bus gives FLOW without RISING, {current:.3f} A below {low:.3f} A trial trip.")


def main():
    rows = read(POWER / "Population.csv")
    pins = {r["Ref"]: dict(pair.split("=") for pair in r["Pin_nets"].split())
            for r in read(POWER / "Netlist.csv") if r["Population"] != "REMOVED"}
    mpn = {r["Ref"]: r["Candidate_MPN"] for r in rows}
    omitted = {r["Ref"] for r in rows if r["Population"] == "DNP"}
    fitted = {r["Ref"]: r["Sheet"] for r in rows if r["Fit_per_station"] == "1"}
    assert len(fitted) == 677 and len(omitted) == 6 and set(mpn) == set(pins)
    assert fitted == {r["Ref"]: r["Sheet"] for r in read(POWER / "BOM.csv")}
    page = Counter(fitted.values())
    assert len(page) == 23 and page["Boost"] == 105
    assert page["Permission"] + page["Timeout"] + page["Slope"] == 90
    assert page["PoleTest"] + page["ExportTest"] + page["DeadTests"] == 82
    sensing_review(pins, mpn, fitted)
    pilot_test(pins)
    print(f"{len(fitted)} fitted, {len(fitted)-page['Boost']} outside Boost, {len(page)} circuit sheets.")

    # U8188 has one active AND. Its other outputs are unconnected.
    assert mpn["U8188"] == "SN74LVC08APWR"
    assert [pins["U8188"][str(k)] for k in (1,2,3,6,8,11,7,14)] == [
        "BANK_PRE_OK","SLOPE_OR_SKIP","BANK_AT_MAKE","NC","NC","NC","PGND","V3V3"]
    assert pins["C8188"] == {"1":"V3V3","2":"PGND"}
    expected = scenarios(pins, mpn, omitted)
    assert len(expected) == 48
    assert not bank_test(pins, mpn, omitted)
    for spare in ("U8190","U8162"):
        assert mpn[spare] == "SN74LVC11APWR"
        assert [pins[spare][str(k)] for k in (9,10,11,8,7,14)] == [
            "PGND","PGND","PGND","NC","PGND","V3V3"]
        model, parts = deepcopy(pins), mpn.copy()
        for ref in ("U8188","C8188"):
            del model[ref], parts[ref]
        model[spare].update({"9":"BANK_PRE_OK","10":"SLOPE_OR_SKIP","11":"V3V3","8":"BANK_AT_MAKE"})
        assert scenarios(model, parts, omitted) == expected
        assert not bank_test(model, parts, omitted)
        # Negative control. If the slope input is accidentally tied high,
        # premature closure must be detected, even though gap reads valid.
        model[spare]["10"] = "V3V3"
        assert bank_test(model, parts, omitted), "uncovered early closure"
        print(f"{spare} alternative matches 48 cases plus early and flat bus denials. Bypass caught.")
    print("Same two positions in either alternative. Delays, common failures and physical contacts untested.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    main()
