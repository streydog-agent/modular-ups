"""Normalize the single physical kit. No price data and no requirements from earlier layouts."""
from collections import Counter, defaultdict
import csv
from decimal import Decimal as D
import io
from pathlib import Path
import re
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BOARDS = {"Power": 3, "Control": 3, "Inverter": 1}
GROUPS = ["Appliance", "PCB parts", "Catalog parts", "Wire", "Fasteners", "Consumables"]
THROUGH = set("C502 C9652 C9653 C9654 D501 K402 K501 L501 L502 U9652".split())
NTS = "NTS-450-148GFCI"
SLEEVE = "Alpha FIT-221-3/32 Black"


def read(name):
    with (ROOT/name).open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def rows(name):
    records = read("physical/"+name+".csv")
    for r in records:
        assert r.get("State", "HOLD") == "HOLD", r
    return records


def flat(value):
    return " ".join(re.sub(r"\s*[•·|;]\s*", ", ", value).split())


def use(key, owner, group, operation, article, unit, qty, fitted, spec, ref, source):
    """A source entry is either priced in Parts or included in one RFQ scope."""
    qty = D(qty)
    fitted = None if fitted is None else D(fitted)
    assert key and article and qty > 0 and (fitted is None or 0 < fitted <= qty)
    assert (group in GROUPS) == (fitted is not None), (key, group)
    return dict(key=key, owner=owner, group=group, operation=operation,
                article=flat(article), unit=unit, qty=qty, fitted=fitted,
                spec=flat(spec), reference=flat(ref), source=source)


def board_sites(folder):
    """Cross-check each actual FIT against the native electronics BOM and optional ZIPs."""
    for board, count in BOARDS.items():
        physical = rows(board+"/Assembly")
        fitted = {r["Ref"]: r for r in physical if r["Population"] == "FIT"}
        chassis = {r["Ref"]: r for r in physical if r["Population"] == "CHASSIS"}
        assert len({r["Ref"] for r in physical}) == len(physical)
        assert len(fitted) == {"Power": 228, "Control": 267, "Inverter": 5}[board]
        assert sum(r["Population"] == "DNP" for r in physical) == {"Power": 8, "Control": 7, "Inverter": 0}[board]
        source = [r for r in read(f"electronics/{board}/BOM.csv")
                  if r.get("Population", "FIT") == "FIT" and r["Footprint"]]
        assert {r["Ref"] for r in source} == set(fitted) | set(chassis)
        assert len(source) == len(fitted) + len(chassis)
        for r in source:
            site = (fitted.get(r["Ref"]) or chassis.get(r["Ref"]))
            assert r["Candidate_MPN"] == site["MPN"] and int(r["Kit"]) == count
            assert r["State"] == "HOLD" and r["Footprint"] == site["Footprint"]
        if folder:
            with zipfile.ZipFile(folder/f"{board}-review.zip") as z:
                def exported(name):
                    return list(csv.DictReader(io.StringIO(z.read(f"Assembly/{name}.csv").decode("utf-8-sig"))))
                assert exported("Assembly") == physical
                issued = exported("All-sites")
                assert {r["Ref"]: r["MPN"] for r in issued if r["Population"] == "FIT"} == {
                    k: v["MPN"] for k, v in fitted.items()}
                through = THROUGH if board == "Power" else set()
                assert {r["Ref"] for r in issued if r["Operation"] == "Through-hole"} == through
                assert {r["Designator"] for r in exported("SMT-CPL")} == set(fitted)-through
                assert len(exported("Hand-joints")) == {"Power": 47, "Control": 71, "Inverter": 13}[board]
        if board == "Power":
            assert set(chassis) == {"R414", "R415", "R503", "R504"}
            parts = {r["Article"]: int(r["Demand"]) for r in rows("Station/Purchase") if r["Route"] == "Catalog"}
            for k, n in Counter(r["MPN"] for r in chassis.values()).items():
                assert parts[k] == n*count
        for ref, site in fitted.items():
            op = "Through-hole" if board == "Power" and ref in THROUGH else "SMT"
            footprint = site["Footprint"].split(":")[-1]
            yield use(site["MPN"], board, "PCB parts", op, site["Value"], "ea", count, count,
                      footprint, ref, board+" Assembly")


def wire(owner, item, qty, net, spec, ref, source):
    return use(item, owner, "Wire", "Cut", item, "mm", qty, net, spec, ref, source)


def station_and_harness():
    cuts, fitted = Counter(), Counter()
    blanks_table = rows("Harness/Blanks")
    stop = {r["ID"]: (r["Stock"], r["AWG"]) for r in blanks_table if r["A"].startswith("S9400.")}
    assert stop == {key: ("6713", "22") for key in ["H126", "H066", "H074", "H057"]}
    for r in blanks_table:
        if r["Source"].startswith("Integral "):
            continue
        label = (r["Source"], f'Alpha {r["Stock"]} {r["Color"]}')
        cuts[label] += int(r["Qty"])*(D(r["Rough_mm"])+D(r["PlusMinus_mm"]))
        fitted[label] += int(r["Qty"])*D(r["Installed_mm"])
    station = rows("Station/Purchase")
    assert len(station) == 198
    mp64 = next(r for r in station if r["Jobs"] == "MP-064")
    assert (mp64["Demand"], mp64["Form"], mp64["Article"]) == ("6", "3.5 × 7.5 × 7.5", "unfilled PEEK")
    assert "bond and primer" in mp64["Note"]
    blanks = {r["Job"]: r for r in rows("Station/Blanks")}
    stock_scopes = {"Billet": "ST-CNC", "Mould": "ST-MOLD", "Flat": "ST-FLAT",
                    "Sleeve": "ST-LAP", "Wire": "ST-SPR"}
    for i, r in enumerate(station, 2):
        route, item, qty = r["Route"], r["Article"], D(r["Demand"])
        assert qty == D(r["StationQty"])+D(r["DockQty"])
        source = f"Station Purchase {i}"
        spec = r["Specification"]+", "+r["Form"]
        ref = r["PartIDs"]
        if D(r["DockQty"]):
            ref += f' (dock {r["DockQty"]})'
        if r["PartIDs"] == "C3-FLEX-24":
            assert qty == 211
            assert fitted["Station key", "Alpha 6712 Blue"] + fitted["Station key", "Alpha 6712 Orange"] == D("153.163")
            for color, length in (("Blue", 105), ("Orange", 106)):
                key = "Alpha 6712 "+color
                k = ("Station key", key)
                assert cuts.pop(k) == length
                yield wire("Station", key, length, fitted[k], "24 AWG, key", "C3-FLEX-24", source)
        elif route in ("Catalog", "Fastener", "Dispense"):
            group = {"Catalog": "Catalog parts", "Fastener": "Fasteners", "Dispense": "Consumables"}[route]
            unit = r["Unit"]
            if route == "Dispense":
                assert unit == "mm3"
                qty, unit = qty/1000, "mL"
            if "shorten" in r["Note"]:
                spec += ", gauge and trim"
            if item in ("RH02522R00FE02", "RH02582R00FE02", "RH0505R600FE02"):
                ref = {"RH02522R00FE02": "Power R414", "RH02582R00FE02": "Power R503, R504",
                       "RH0505R600FE02": "Power R415"}[item]
            yield use(item, "Station", group, route, item, unit, qty, qty, spec, ref, source)
        else:
            jobs = r["Jobs"].split(" | ") if r["Jobs"] else []
            if jobs:
                req = sum(D(blanks.pop(job)["Required"]) for job in jobs)
                assert abs(req-qty) <= D(".0001"), (jobs, req, qty)
            yield use(stock_scopes[route], "Station", "Fabrication", route, item,
                      r["Unit"], qty, None, spec, r["Jobs"]+" "+ref, source)
    assert not blanks, blanks.keys()
    harness = rows("Harness/Purchase")
    assert len(harness) == 34
    detail = {r["Part"]: r for r in rows("Harness/BOM")}
    for i, r in enumerate(harness, 2):
        typ, item, qty = r["Type"], r["Part"], D(r["QtyKit"])
        source = f"Harness Purchase {i}"
        net = D(detail[item]["NetKit"])
        ref = r["SitesOrPieces"]+" sites or pieces"
        if typ == "Wire":
            assert qty == cuts.pop(("Bulk", item))
            assert abs(fitted["Bulk", item]-net) < D(".05")
            yield wire("Harness", item, qty, fitted["Bulk", item], r["Specification"], ref, source)
        elif typ == "Detail":
            package = "HA-CU" if r["Specification"].startswith("C11000") else "HA-INS"
            yield use(package, "Harness", "Fabrication", typ, item, r["Unit"], qty, None,
                      r["Specification"]+", "+r["Form"], ref, source)
        else:
            if typ == "Sleeve":
                assert qty == 354 and item == SLEEVE
                # Sleeve expands when recovered. Compare stock with nominal raw cuts.
                net = D(detail[item]["ReserveKit"])
                ref = "27 raw blanks, 13.0 ±0.1 mm each"
            else:
                assert typ == "Process"
            yield use(item, "Harness", "Consumables", typ, item, r["Unit"], qty, net,
                      r["Specification"]+", "+r["Form"], ref, source)
    assert not cuts


def load():
    fitted, demand = Counter(), Counter()
    load_wires = rows("Load/ControlStock")+rows("Load/Bond")
    changed = {r["Piece"]: (r["Series"], r["AWG"]) for r in load_wires if r.get("FrozenAWG") == "24" and r["AWG"] == "20"}
    assert changed == {k: ("6714", "20") for k in ["INTERLOCK", "SEAT", "LOCK", "STOP"]}
    for r in load_wires:
        key = "Alpha 6718 GN/YL" if r["Piece"] == "FG" else f'Alpha {r["Series"]} {r["Colour"]}'
        demand[key] += D(r["TrialBlank_mm"])
        fitted[key] += D(r["Centreline_mm"])
    bill = rows("Load/BOM")
    assert {r["Part"] for r in bill if r["Unit"] == "asm"} == {"C4", "INV", "INVguard", "INVlock", "INVrear"}
    assert len(bill) == 126
    profiles = {r["Part"]: r for r in rows("Load/Stock")}
    for i, r in enumerate(bill, 2):
        part, op, unit, qty = r["Part"], r["Operation"], r["Unit"], D(r["Qty"])
        if unit == "asm":
            continue
        source = f"Load BOM {i}"
        ref, spec = r["Instances"], r["Material"]
        if op == "supplier":
            group = "Appliance" if part == NTS else "Catalog parts"
            if part.startswith(("DIN ", "ISO ")):
                group = "Fasteners"
            yield use(part, "Load", group, op, r["Description"], unit, qty, qty, spec, ref, source)
        elif unit == "mm":
            assert demand.pop(part) == qty
            yield wire("Load", part, qty, fitted[part], spec, ref, source)
        elif op == "solder":
            assert unit == "mm3" and part == "LD-SOL"
            yield use("SAC305", "Load", "Consumables", op, part, "mL", qty/1000,
                      qty/1000, "SAC305 net metal", ref, source)
        else:
            if part in profiles:
                s = profiles[part]
                spec += f' {s["Width_mm"]} × {s["Height_mm"]} × {s["Thickness_mm"]} mm'
                assert (s["Profile"] == "Knife") == (op == "route or knife")
            if op.startswith("laser"):
                package = "LD-MET"
            elif op in ("machine", "turn"):
                package = "LD-CNC"
            elif op in ("route or knife", "cast in fixture", "preform"):
                package = "LD-INS"
            else:
                assert part == "LD-ADH" and op == "shop usage"
                package = "LD-CONS"
            yield use(package, "Load", "Fabrication", op, part, unit, qty, None,
                      spec, r["Description"], source)
    assert not demand


def case():
    cuts = {r["Piece"]: r for r in read("physical/Case/Cuts.csv") if r["State"] == "Packed"}
    profiles = {r["Part"]: r for r in rows("Case/Flats")}
    orders = rows("Case/BOM")
    assert len(orders) == 173 and sum(r["Process"] == "installed reference" for r in orders) == 31
    for i, r in enumerate(orders, 2):
        part, op, unit, qty = r["Part"], r["Process"], r["Unit"], D(r["Qty"])
        source = f"Case BOM {i}"
        if op == "installed reference":
            continue
        if unit == "cuts":
            c = cuts.pop(r["Ref"])
            assert (c["Candidate"], c["Sets"]) == (part, r["Qty"])
            color = r["Item"].split()[0].title()
            if c["Piece"].endswith(("_A", "_B")):
                assert color == ("Blue" if c["Piece"].endswith("_A") else "Orange")
            yield wire("Case", part+" "+color, qty*(D(c["Rough"])+D(c["RoughPlusMinus"])),
                       qty*D(c["Fitted"]), r["Item"], r["Ref"], source)
        elif op == "supplier":
            yield use(part, "Case", "Catalog parts", op, r["Item"], "ea", qty, qty,
                      r["Stock"], r["Ref"], source)
        else:
            if op.startswith("laser"):
                pack = "CK-MET"
            elif op in ("machine", "turn", "form"):
                pack = "CK-CNC"
            elif op in ("mould", "dip mould", "overmould"):
                pack = "CK-MOLD"
            elif op in ("die cut", "cut + bond"):
                pack = "CK-CUT"
            elif op in ("qualify", "sleeve", "wrap", "recover", "encapsulate") or r["Item"] == "Termination consumables":
                pack = "CK-LEAD"
            else:
                assert op in ("bond", "flush coat", "apply")
                pack = "CK-FIN"
            spec = r["Stock"]
            if part in profiles:
                s = profiles[part]
                spec += f' {s["Width_mm"]} × {s["Height_mm"]} × {s["Gauge_mm"]} mm'
            yield use(pack, "Case", "Fabrication", op, part, "ea" if unit == "each" else unit,
                      qty, None, spec, r["Item"], source)
    assert not cuts


def cut_schedule(items):
    """Physical trial blanks for a supplier quote. Do not add these to material demand."""
    cuts = []

    def entry(assembly, key, ref, awg, n, trial, tolerance, final, endpoints, source):
        trial, final, n = D(trial), D(final), int(n)
        tolerance = D(tolerance) if tolerance else None
        assert trial >= final and final > 0 and n > 0
        cuts.append(dict(owner=assembly, key=key, piece=ref, awg=int(awg), count=n,
                         trial=trial, tolerance=tolerance, final=final, ends=endpoints, source=source))

    for row in rows("Harness/Blanks"):
        if row["Source"].startswith("Integral "):
            continue
        who = "Station" if row["Source"] == "Station key" else "Harness"
        entry(who, f'Alpha {row["Stock"]} {row["Color"]}', row["ID"], row["AWG"], row["Qty"],
              row["Rough_mm"], row["PlusMinus_mm"], row["Installed_mm"],
              row["A"]+" to "+row["B"], "Harness Blanks")
    assignments = {r["reference"]: r for r in items if r["owner"] == "Case" and r["group"] == "Wire"}
    for row in read("physical/Case/Cuts.csv"):
        if row["State"] != "Packed":
            continue
        key = assignments.pop(row["Piece"])["key"]
        entry("Case", key, row["Piece"], row["AWG"], row["Sets"], row["Rough"],
              row["RoughPlusMinus"], row["Fitted"], row["MovingPad"]+" to "+row["JawPad"], "Case Cuts")
    assert not assignments
    for table in ["ControlStock", "Bond"]:
        for row in rows("Load/"+table):
            key = "Alpha 6718 GN/YL" if table == "Bond" else f'Alpha {row["Series"]} {row["Colour"]}'
            entry("Load", key, row["Piece"], row["AWG"], 1, row["TrialBlank_mm"], None,
                  row["Centreline_mm"], row["From"]+" to "+row["To"], "Load "+table)
    expected, actual, fit = Counter(), Counter(), Counter()
    for row in items:
        if row["group"] != "Wire":
            continue
        address = row["owner"], row["key"]
        expected[address] += row["qty"]
        fit[address] -= row["fitted"]
    for row in cuts:
        address = row["owner"], row["key"]
        actual[address] += row["count"]*(row["trial"]+(row["tolerance"] or 0))
        fit[address] += row["count"]*row["final"]
    assert expected == actual and sum(actual.values()) == D("43001.4")
    assert all(qty == 0 for qty in fit.values())
    return sorted(cuts, key=lambda r: (r["key"], r["owner"], r["piece"]))


def kit(folder=None):
    lines = list(board_sites(folder))+list(station_and_harness())+list(load())+list(case())
    assert len(lines) == 500+198+1+34+121+142
    totals = Counter()
    grouped = defaultdict(list)
    for r in lines:
        if r["group"] == "Wire":
            totals[r["owner"]] += r["qty"]
        if r["group"] in GROUPS:
            grouped[r["key"]].append(r)
    assert totals == {"Harness": D("28389"), "Station": D(211),
                      "Case": D("10145.4"), "Load": D(4256)}
    assert sum(totals.values()) == D("43001.4")
    assert sum(r["qty"] for r in lines if r["group"] == "PCB parts") == 1490
    assert sum(r["qty"] for r in lines if r["operation"] == "SMT") == 1460
    assert len([g for g in grouped.values() if g[0]["group"] == "PCB parts"]) == 150
    assert len([g for g in grouped.values() if g[0]["group"] == "Wire"]) == 25
    check = {k: sum(t["qty"] for t in v) for k, v in grouped.items()}
    for key, qty in {NTS: 1, "BU-111-2": 3, "BU-111-0": 3, "01500603Z": 3, "0314020.MXP": 4,
                     "19164-0077": 3, "0031.1631": 7, "0031.1613": 7, "NTCLE100E3103JB0": 9,
                     "ZBE102": 4, "261G3-LPBK": 26, "43030-0002": 34, "43031-0002": 42,
                     "RH02582R00FE02": 6, "DIN 7991 M2 x 6": 111, "STM32G474RET6": 3}.items():
        assert check[key] == qty, (key, check[key])
    assert all(len({(t["group"], t["unit"]) for t in rows}) == 1 for rows in grouped.values())
    assert "NTS-450-148US" not in grouped and "QF90001" not in grouped
    return lines, grouped


if __name__ == "__main__":
    import sys
    items, articles = kit(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    print(len(items), "source rows,", len(articles), "stock articles")
    print(Counter(v[0]["group"] for v in articles.values()))
    print(Counter(r["key"] for r in items if r["group"] == "Fabrication"))
