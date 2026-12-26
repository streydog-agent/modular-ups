"""Recompute DP1 magnetics selection tables from reviewed facts, offline."""
import argparse
import csv
import io
import re
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path

HERE = Path(__file__).resolve().parent
SELECTED = "AGP2923-103KL"
BRIDGE = "BSC035N10NS5ATMA1"
SHUNT = "CSS4J-4026K-5L00F"


def read(name):
    with (HERE / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def verify_land():
    """Check stagger and center pitch in the manufacturer's recommended board view."""
    terminals = read("Terminals.csv")
    assert len(terminals) == 6
    for r in terminals:
        pin = r["pin"]
        x, y = D(r["x_right_mm"]), D(r["y_down_mm"])
        dims = [D(r[key]) for key in ("lead_x_mm", "lead_y_mm", "opening_x_mm",
                                      "opening_y_mm", "projection_nom_mm", "projection_tol_mm")]
        if pin in ("1", "2"):
            side = -1 if pin == "1" else 1
            assert r["shape"] == "rect"
            assert 2 * x == side * D("16.51") and 2 * y == side * D("5.23")
            assert dims == list(map(D, "3.81 0.76 4.83 1.54 3.3 0.5".split()))
        else:
            assert pin in {"M1", "M2", "M3", "M4"} and r["shape"] == "round"
            assert 2 * abs(x) == D("15.90") and 2 * abs(y) == D("11.38")
            assert dims == list(map(D, "1.22 1.22 2.24 2.24 3.3 0.5".split()))
    assert len({r["pin"] for r in terminals}) == 6
    assert len({(D(r["x_right_mm"]), D(r["y_down_mm"])) for r in terminals}) == 6


def verify_parts(priced):
    """Tie the three-line estimate to the populated reference designators."""
    parts = {(row["board"], row["reference"]): row
             for row in read(HERE.parents[1] / "electronics/Parts.csv")}
    counts = {row["MPN"]: row["per_source"] for row in priced}
    # Q7801 is the dump switch, outside the price for the two bridges.
    for mpn, refs in ((SELECTED, ("L501", "L502")),
                      (BRIDGE, ("Q502", "Q503", "Q602", "Q603")),
                      (SHUNT, ("R501", "R591", "R592"))):
        assert counts[mpn] == len(refs)
        for ref in refs:
            part = parts["Control" if ref == "R501" else "Power", ref]
            assert part["value"].split()[0] == mpn, (ref, part["value"], mpn)
            assert part["dnp"] == "0" and part["release"] == "HOLD", ref


def price(o, qty):
    tiers = [t.split("@") for t in o["tiers_USD"].split()]
    assert int(o["MOQ"]) <= qty <= int(o["stock"])
    assert len({int(q) for q, _ in tiers}) == len(tiers)
    minimum, unit = max((int(q), D(p)) for q, p in tiers if int(q) <= qty)
    assert unit > 0
    total = (qty * unit).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return minimum, unit, total


def costs(offers, coils):
    """One price per line with explicit choice, no blend of stepped unit prices."""
    for o in offers:
        mpn = o["MPN"]
        main = (mpn == SELECTED or (mpn == BRIDGE and o["vendor"] == "Mouser"))
        per_source = 2 if mpn in coils else {BRIDGE: 4, SHUNT: 3}[mpn]
        needed = 3 * per_source
        for qty in ([9, 10] if mpn == SHUNT else [needed]):
            tier, unit, total = price(o, qty)
            yield dict(basis="DP1" if main or mpn == SHUNT and qty == 10 else "alternative",
                       MPN=mpn, vendor=o["vendor"], SKU=o["SKU"], per_source=per_source,
                       kit_need=needed, priced_qty=qty, extra=qty-needed, break_qty=tier,
                       unit_USD=unit, line_USD=total, stock=o["stock"], authorized_qty=0)


def compare(coils, lines):
    fixed = sum(r["line_USD"] for r in lines if r["basis"] == "DP1" and r["MPN"] not in coils)
    for mpn, c in coils.items():
        line = next(r for r in lines if r["MPN"] == mpn)
        low = D(c["L_uH"]) * (1 - D(c["tol_pct"]) / 100)
        dcr = D(c["DCR25_max_mohm"]) * (1 + D("0.00393") * (100 - 25))
        yield dict(MPN=mpn, basis=line["basis"], L_uH=c["L_uH"], zero_low_uH=low,
                   trial_uH=low * D("0.90"), Isat10_minus_27_A=D(c["Isat10_A"])-27,
                   Isat10_scaled90_minus_27_A=D(c["Isat10_A"])*D("0.90")-27,
                   DCR100_proxy_mohm=dcr, pair_6Arms_each_copper_W=2*6**2*dcr/1000,
                   pair_mass_g=2*D(c["mass_g"]), unit_USD=line["unit_USD"],
                   pair_USD=2*line["unit_USD"], six_USD=line["line_USD"],
                   three_lines_USD=fixed+line["line_USD"], release="HOLD")


def table(name, rows, write):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    if write:
        (HERE / name).write_text(buf.getvalue(), encoding="utf-8")
    elif (HERE / name).read_text(encoding="utf-8") != buf.getvalue():
        raise SystemExit(f"Mismatch in {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true", help="default")
    write = parser.parse_args().write
    verify_land()
    offers, docs = read("Offers.csv"), read("Sources.csv")
    coils = {c["MPN"]: c for c in read("Windings.csv")}
    assert {r["id"] for r in docs} == {"A", "S", "B", "F", "R", "R19", "R21"}
    assert {r["document"] for r in coils.values()} == {"A", "S", "B"}
    assert len(coils) == 7 and len(offers) == len({o["SKU"] for o in offers}) == 12
    assert {o["MPN"] for o in offers} == set(coils) | {SHUNT, BRIDGE}
    assert all(re.fullmatch("[a-f0-9]{64}", r["sha256"]) for r in offers + docs)
    for o in offers:
        assert o["source"] == "https://www.trustedparts.com/en/search/" + o["MPN"]
        assert o["vendor_url"].startswith("https://") and o["MOQ"] == "1"
        if o["MPN"] in coils:
            assert o["SKU"] == "994-" + o["MPN"] and o["maker"] == "Coilcraft"
    lines = list(costs(offers, coils))
    comparison = list(compare(coils, lines))
    priced = [r for r in lines if r["basis"] == "DP1"]
    assert len(priced) == 3 and sum(r["line_USD"] for r in priced) == D("98.90")
    assert {r["priced_qty"]:r["line_USD"] for r in lines if r["MPN"] == SHUNT} == {
        9: D("21.69"), 10: D("16.04")}
    assert {r["L_uH"]:r["six_USD"] for r in comparison if r["MPN"].startswith("AGP2923-")} == {
        "4.7":D("50.34"), "10":D("57.30"), "15":D("50.34")}
    verify_parts(priced)
    table("Cost.csv", lines, write)
    table("Comparison.csv", comparison, write)
    print("Magnetics HOLD | 7 inductors, 12 offers, 6 pin positions | 3 lines USD 98.90 | authorized 0")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    main()
