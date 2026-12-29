"""Build or verify the one-kit purchasing ledger and its offline workbook data."""
import argparse
from collections import Counter
import csv
from datetime import datetime
from decimal import Decimal as D, ROUND_CEILING, ROUND_HALF_UP
import io
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from inventory import HERE, NTS, SLEEVE, GROUPS, kit, rows, cut_schedule

DATE = "2026-12-29"
TOOLS = {
    "63900-4500": "Molex. Confirm 20 AWG 6714 at J9106.S7 and a compatible press.",
    "63901-8800": "Molex. Sort 24 AWG 6712 to 1.10–1.143 mm OD for these contacts.",
    "64001-7400": "Molex. Qualify the exact revision with 19164-0077 and the 14 and 10 AWG splice.",
    "49935": "TE. Confirm the 130191 barrel, dies and flexible 12 and 10 AWG conductors.",
    "K11095": "Klein. For 10–20 AWG stranded wire. Small wires need separate preparation.",
    "1309G3": "Anderson. One candidate for 261G3-LPBK. Resolve the 10 AWG rating first.",
    "1309G8": "Anderson. Alternative to 1309G3. Resolve the 10 AWG rating first.",
}
COLOR = {"Black": "BK", "Red": "RD", "Yellow": "YL", "Slate": "SL", "Orange": "OR",
         "White": "WH", "Blue": "BL", "Violet": "VI", "GN/YL": "GY"}
ROUTES = ["Bare PCBs", "Stencils", "PCB assembly", "Fabrication", "Assembly", "Tooling", "Delivery"]
SLEEVE_COUNT = 27
SLEEVE_LENGTH = D("13.1")
ONE_CENT = D(".01")
MISSING = {
    "25SEPF220M": "Check exact Panasonic family, value and lead form.",
    "C1206C912J5GACTU": "Confirm exact KEMET order code and dielectric.",
    "CKG57KX7R2A225M335JH": "Confirm exact TDK stacked part and terminal finish.",
    "B510C-13-F": "Confirm exact Diodes Inc. code, package and polarity.",
    "0451006.MRL": "Confirm the exact 6 A fuse and ordering suffix.",
    "REF5025EID": "Obtain the selected suffix. REF5025EIDR is a different order code.",
    "XAL5030-152ME": "Check exact Coilcraft ordering code and current rating.",
    "RT0603BRD077KL": "Obtain the exact Yageo value and tolerance.",
    "RC2512FR-07120RL": "Check exact Yageo package, resistance and tolerance.",
    "N0.5-3.7": "Confirm the JST ring and qualifying tooling with the switch supplier.",
}


def money(x):
    return x.quantize(ONE_CENT, rounding=ROUND_HALF_UP)


def ceiling(x):
    return int(x.to_integral_value(rounding=ROUND_CEILING))


def ladder(offer):
    result = [(int(x.split("@")[0]), D(x.split("@")[1])) for x in offer["USD"].split()]
    assert result and all(q > 0 and p > 0 for q, p in result)
    assert [q for q, _ in result] == sorted(set(q for q, _ in result))
    return result


def validate(offers, articles):
    keys = set()
    for row in offers:
        key, mpn = row["Article"], row["MPN"]
        assert key in articles or key in TOOLS
        assert key not in keys
        keys.add(key)
        assert row["Maker"] and row["Maker"] not in ("FUXINSEMI", "UMW")
        assert row["Supplier"] and row["SKU"]
        for field in ("Product", "Evidence"):
            url = urlsplit(row[field])
            assert url.scheme == "https" and url.hostname and not url.username
        assert re.fullmatch("[a-f0-9]{64}", row["SHA256"])
        assert datetime.fromisoformat(row["Observed"].replace("Z", "+00:00")).date().isoformat() == DATE
        assert int(row["Stock"]) >= 0
        assert int(row["MOQ"]) >= ladder(row)[0][0] and int(row["Step"]) > 0
        size = D(row["Pack"])
        if key.startswith("Alpha 67"):
            _, number, color = key.split()
            assert row["Maker"] == "Alpha Wire"
            if key == "Alpha 6714 Black":
                assert mpn == "6714-BK001-INCHES" and size == D("25.4")
                assert int(row["MOQ"]) == 1000 and int(row["Step"]) == 1
            else:
                assert mpn.replace("-", " ") == number+" "+COLOR[color]+"005"
                assert size == 30480 and row["Form"] == "100 ft spool"
        elif key == SLEEVE:
            assert mpn == "FIT2213/32 BK061" and size == D("152.4")
        else:
            normalized = mpn
            if row["Maker"] == "Molex" and re.fullmatch("0[0-9]{9}", mpn):
                normalized = mpn[1:6]+"-"+mpn[6:]
            assert normalized == key and size == 1
        if key == NTS:
            assert row["Supplier"] == "TRC Electronics" and mpn == "NTS-450-148GFCI"
        if key == "STM32G474RET6":
            assert row["Maker"] == "ST" and row["SKU"] == "C521608"
        if key == "AO3400A":
            assert row["Maker"] == "AOS" and row["SKU"] == "C20917"
        if key.startswith("SN74"):
            assert row["Maker"] in ("TI", "Texas Instruments")
    assert keys.issuperset(TOOLS)
    assert set(MISSING) == {k for k, v in articles.items() if k not in keys and
                            v[0]["group"] in ("Appliance", "Catalog parts", "PCB parts")}


def count_packs(key, kits, need, size, minimum, step):
    pieces = ceiling(need/size)
    if key == SLEEVE:
        capacity = int(size // SLEEVE_LENGTH)
        assert capacity > 0
        pieces = max(pieces, ceiling(D(SLEEVE_COUNT*kits)/capacity))
    return ceiling(D(max(pieces, minimum))/step)*step


def material(items, by_key, kits=1):
    """Cash requires adequate observed stock. Never impute a price to an unknown."""
    assert isinstance(kits, int) and kits >= 1
    output = []
    for key, demand in items.items():
        need = sum(d["qty"] for d in demand)*kits
        fitted = sum(d["fitted"] for d in demand)*kits
        group = demand[0]["group"]
        o = by_key.get(key)
        pack = moq = step = packs = stock = tier = price = cash = used = trim = residual = held = None
        status = "Need quote"
        if o:
            pack, moq, step, stock = D(o["Pack"]), int(o["MOQ"]), int(o["Step"]), int(o["Stock"])
            packs = count_packs(key, kits, need, pack, moq, step)
            tier, price = max((q, p) for q, p in ladder(o) if q <= packs)
            assert packs*pack >= need and packs >= moq and packs % step == 0
            if packs <= stock:
                status = "Listed"
                cash = money(price*packs)
                used = money(price*fitted/pack)
                trim = money(price*need/pack)-used
                residual = cash-used-trim
                held = packs*pack-need
                assert min(held, residual, trim, used) >= 0 and cash > 0
            else:
                status = "Stock short"
        first = o or {}
        shared = ", ".join(dict.fromkeys(r["owner"] for r in demand))
        output.append(dict(Article=key, Group=group, Where=shared, Unit=demand[0]["unit"], Fitted=fitted, Need=need,
                           Status=status, Supplier=first.get("Supplier"), SKU=first.get("SKU"),
                           MPN=first.get("MPN"), Pack=pack, MOQ=moq, Step=step, Packs=packs, Stock=stock,
                           Break=tier, ListedUSD=price, CashUSD=cash, FittedUSD=used, TrimUSD=trim,
                           ExcessUSD=residual, ExcessQty=held, Observed=first.get("Observed"),
                           Source=first.get("Product"), State="HOLD"))
    return sorted(output, key=lambda r: (GROUPS.index(r["Group"]), r["Status"] == "Listed",
                                         -(r["CashUSD"] or 0), r["Article"]))


def totals(records):
    return {k: sum(r[k] or 0 for r in records)
            for k in ["CashUSD", "FittedUSD", "TrimUSD", "ExcessUSD"]}


def assembly_catalog(articles):
    """Separate JLCPCB library references, with no retail or assembly cash credit."""
    library = rows("Purchasing/AssemblyOffers")
    assert len({x["SKU"] for x in library}) == len({x["Article"] for x in library}) == len(library) == 103
    for r in library:
        key = r["Article"]
        assert all(row["group"] == "PCB parts" for row in articles[key])
        assert r["Line"] in {"base", "expand"} and r["Availability"] in {"InStock", "OutOfStock"}
        assert re.fullmatch("C[0-9]+", r["SKU"]) and r["Source"] == "https://jlcpcb.com/partdetail/"+r["SKU"]
        assert re.fullmatch("[a-f0-9]{64}", r["SHA256"]) and r["Observed"].startswith(DATE)
        assert ladder(r)[0][0] == 1
        n = sum(row["qty"] for row in articles[key])
        r["Kit"] = n
        r["Break"], r["Unit"] = max((q, p) for q, p in ladder(r) if q <= n)
    controller = next(r for r in library if r["Article"] == "STM32G474RET6")
    assert controller["SKU"] == "C521608" and controller["Unit"] == D("12.9729")
    return library


def guidance(order, use):
    key, group = order["Article"], order["Group"]
    if key in MISSING:
        return MISSING[key]
    if key == NTS:
        return "Intact 48 V DC GFCI appliance. Confirm output setting, mounting and outlet access."
    if key == "19164-0077":
        return "Sealed step splice. Verify 14 and 10 AWG dies, adhesive recovery and pull."
    if key == "01500603Z":
        return "Inline holder. Trim the included tails only to a qualified drawing."
    if key == "0314020.MXP":
        return "Three lead fuses and one inverter fuse. Confirm fault interruption."
    if key == "NTCLE100E3103JB0":
        return "Six sensors in the clip leads and three in the stations."
    if key in ("BU-111-2", "BU-111-0"):
        return "One stock Mueller clip per pair. Confirm termination and post fit."
    if key in ("0031.1631", "0031.1613"):
        return "Six station positions and one inverter position. Match carrier and holder."
    if key.startswith("RH0"):
        return "Chassis part from Station only. Check exact Vishay code and availability."
    if key in ("D2F-01F-D3", "G2R-1A-E DC12", "G9EJH-1-P-E DC12"):
        return "Aratas was Omron Components. Confirm revision and markings."
    if key in ("43030-0002", "43031-0002", "261G3-LPBK"):
        return "Includes mating loads from other assemblies. Resolve insulation and tooling."
    if key == "STM32G474RET6":
        return "C521608. Compare JLCPCB supply before buying the LCSC quantity."
    if group == "Wire":
        if key == "Alpha 6714 Black":
            return "Inches of continuous stock. Confirm put-up and whether a cutting fee applies."
        if key == "Alpha 6718 GN/YL":
            return "100 ft spool. Request a shorter green/yellow protective bond length if available."
        return "100 ft spool. Ask for traceable short stock matching the exact gauge and color in Cuts."
    if group == "Fasteners":
        if key.startswith("DIN 7991"):
            return "Check DIN 7991 head envelope. Require 304 within A2 on pooled lines."
        return use[0]["spec"]+". Check dimensions and quantity breaks."
    if key == SLEEVE:
        return "Allow 27 blanks at 13.1 mm maximum. Confirm recovery and fit."
    if group == "Consumables":
        if key == "SAC305":
            return "Net metal equivalent. Convert a qualified package to usable mL."
        if key == "SI 5607":
            return "Matched 2 to 1 set by volume. Confirm usable mixed mL and losses."
        return "Net volume. Quote usable mL after preparation and process losses."
    if order["Status"] == "Stock short":
        return "Obtain current stock and lead time for the exact manufacturer and suffix."
    if group == "PCB parts":
        return "Allow placement losses in SET-PCB. Confirm the assembly route."
    return use[0]["spec"]


def purpose(order):
    special = {
        NTS: "GFCI inverter", "CQB50W8-36S12N": "12 V converter", "XB5AS8442": "Station stop",
        "D4NS-1BF": "Door interlock", "F20A08005ACFA06E": "Thermal cutoff",
        "G9EJH-1-P-E DC12": "Power relay", "Alpha 6719 Black": "DC return",
        "Alpha 6719 Red": "DC positive", "Alpha 6718 GN/YL": "Frame bond",
        "Alpha 6717 Black": "Station loom", "Alpha 6717 Red": "Station loom",
        "LCMXO2-1200HC-6TG100I": "Control logic", "STM32G474RET6": "Controller",
        "RH0505R600FE02": "Chassis resistor", "PTF564K9900BYEK": "Lead sensing",
        "ZB4BS844": "Inverter stop", SLEEVE: "Loom sleeve",
    }
    return special.get(order["Article"], order["Where"] if len(order["Where"]) <= 15 else order["Group"])


def design_links():
    links = {}
    pattern = {"6470": "SFE-M2-8-A2", "6482": "M2.5 x 4", "6484": "M2.5 x 6",
               "6487": "M2.5 x 12", "8721": "DIN 7984 M3 x 6"}
    for r in rows("Station/Sources"):
        title = r["Drawing"]
        if "20180812" in title:
            links["20180812"] = r["Document"]
        if title in ("LOCTITE EA 9497", "LOCTITE EA E-60HP"):
            links[title] = r["Document"]
        for suffix, key in pattern.items():
            if title.startswith("Accu "+suffix+"-"):
                links[key] = r["Document"]
    for r in rows("Harness/Sources"):
        for key in ["SI 5145", "SI 5607"]:
            if key in r["Document"]:
                links[key] = r["Source"]
    assert len(links) == 10
    for key in MISSING:
        links[key] = "https://www.trustedparts.com/en/search/"+key
    return links


def csv_bytes(records):
    output = io.StringIO()
    w = csv.DictWriter(output, fieldnames=records[0].keys(), lineterminator="\n")
    w.writeheader()
    for row in records:
        w.writerow({k: format(v, "f") if isinstance(v, D) else v for k, v in row.items()})
    return output.getvalue().encode("utf-8")


def quotes(lines):
    scopes = rows("Purchasing/Scopes")
    index = {s["Code"]: s for s in scopes}
    counts = Counter(r["key"] for r in lines if r["group"] == "Fabrication")
    assert len(index) == len(scopes) == 39
    assert set(counts) == {c for c, s in index.items() if s["Group"] == "Fabrication" and c != "ST-BOND"}
    assert sum(counts.values()) == 361
    assert [*dict.fromkeys(r["Group"] for r in scopes)] == ROUTES+["Alternative"]
    assert scopes[-1]["Code"] == "WIRE-KIT"
    for s in scopes:
        assert s["Scale"] in ("Kit", "Run") and int(s["Quantity"]) > 0
        s["Rows"] = counts[s["Code"]]
    return scopes


def serial(x):
    if isinstance(x, D):
        return float(x) if x % 1 else int(x)
    raise TypeError(type(x))


def audit(main, outstanding, by_key):
    assert len(main) == 261
    assert Counter(r["Status"] for r in main) == {"Listed": 200, "Stock short": 8, "Need quote": 53}
    assert len(outstanding) == 61
    assert {r["Article"] for r in main if r["CashUSD"] is None} == {r["Article"] for r in outstanding}
    assert totals(main)["CashUSD"] == D("5791.04")
    wire = [r for r in main if r["Group"] == "Wire"]
    assert len(wire) == 25 and totals(wire)["CashUSD"] == D("3219.37")
    assert sum(r["Need"] for r in wire) == D("43001.4")
    assert sum(r["Fitted"] for r in wire) == D("38080.3065")
    assert sum(r["Pack"]*r["Packs"] for r in wire) == D("756920")
    assert sum(r["ExcessQty"] for r in wire) == D("713918.6")
    assert [r["Packs"] for r in main if r["Article"] == SLEEVE] == [3]
    assert [r["CashUSD"] for r in main if r["Article"] == "STM32G474RET6"] == [D("39.29")]
    # Seven historic lead quotes serve as an input cross-check, never an extra line.
    lead = rows("Case/LeadQuotes")
    assert len(lead) == 7 and sum(D(r["ExtUSD"]) for r in lead) == D("154.89")
    for row in lead:
        o = by_key[row["Item"]]
        assert row["Distributor"] == o["Supplier"] and row["Ordering"] == o["SKU"]
        q = int(row["Qty"])
        br, price = max((b, p) for b, p in ladder(o) if b <= q)
        assert br == int(row["BreakQty"]) and price == D(row["UnitUSD"])
        assert money(price*q) == D(row["ExtUSD"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boards", type=Path, help="directory containing the three board review ZIPs")
    parser.add_argument("--write", action="store_true", help="update the one-kit CSV register and gap list")
    parser.add_argument("--json", type=Path, help="optional intermediate input for workbook.mjs")
    args = parser.parse_args()
    sources, articles = kit(args.boards)
    cuts = cut_schedule(sources)
    library = assembly_catalog(articles)
    scopes = quotes(sources)
    offers = rows("Purchasing/Offers")
    validate(offers, articles)
    by_key = {r["Article"]: r for r in offers}
    records = material(articles, by_key)
    links = design_links()
    gaps = [dict(Article=r["Article"], Group=r["Group"], Unit=r["Unit"], Need=r["Need"],
                 Reason=r["Status"], Stock=r["Stock"], Action=guidance(r, articles[r["Article"]]),
                 Reference=r["Source"] or links.get(r["Article"]), State="HOLD")
            for r in records if r["Status"] != "Listed"]
    audit(records, gaps, by_key)
    for stem, data in [("Register", records), ("Gaps", gaps)]:
        path, raw = HERE/(stem+".csv"), csv_bytes(data)
        if args.write:
            path.write_bytes(raw)
        else:
            assert path.read_bytes() == raw, f"Stale {path.name}. Review inputs, then --write."
    for group in GROUPS:
        block = [r for r in records if r["Group"] == group]
        print(group, sum(r["CashUSD"] is not None for r in block), "of", len(block), totals(block))
    print("Listed only", totals(records), "Open articles", len(gaps))
    print(len(scopes)-1, "open lots plus one alternative wire scope.", len(cuts), "cut rows.")
    if args.json:
        for r in records:
            r["Advice"] = guidance(r, articles[r["Article"]])
            r["Info"] = r["Source"] or links.get(r["Article"])
            r["Purpose"] = purpose(r)
        tools = [dict(**by_key[k], Basis=msg) for k, msg in TOOLS.items()]
        selected = [by_key[r["Article"]] for r in records if r["Article"] in by_key]
        scenarios = {str(n): material(articles, by_key, n) for n in (2, 5)}
        payload = dict(date=DATE, groups=GROUPS, routes=ROUTES, cuts=cuts, items=records,
                       demand=sources, offers=selected, rfqs=scopes, tools=tools, lookup=links,
                       sleeve=SLEEVE, sleeveCount=SLEEVE_COUNT, sleeveLength=SLEEVE_LENGTH,
                       library=library, scenarios=scenarios)
        args.json.write_text(json.dumps(payload, ensure_ascii=False, default=serial), encoding="utf-8")


if __name__ == "__main__":
    main()
