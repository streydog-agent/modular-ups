"""Read-only checks for purchasing caches, cell coverage and native worksheet features."""
from argparse import ArgumentParser
from collections import Counter
from datetime import date
import json
from pathlib import Path
from string import ascii_uppercase
from xml.etree import ElementTree as ET
from zipfile import ZipFile

XL = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def text(element):
    return "".join(t.text or "" for t in element.iter(XL+"t"))


def value(c, shared):
    node = c.find(XL+"v")
    t = c.get("t")
    assert t != "e", (c.get("r"), c.findtext(XL+"v"))
    if t == "inlineStr":
        return text(c)
    if node is None or node.text is None:
        return None
    if t == "s":
        return shared[int(node.text)]
    if t in ("str", "d"):
        return node.text
    return float(node.text)


def matches(got, expected):
    if isinstance(expected, date):
        if isinstance(got, str):
            return got[:10] == expected.isoformat()
        return got == (expected-date(1899, 12, 30)).days
    if type(expected) in (float, int):
        return isinstance(got, (float, int)) and abs(got-expected) < .000001
    if expected is None:
        return got is None or got == ""
    return expected == got


def verify(filename, engine=False):
    meta = json.loads(Path("meta.json").read_text())["sheets"]
    data = json.loads(Path("data.json").read_text())
    with ZipFile(filename) as z:
        assert z.testzip() is None
        shared = [text(e) for e in ET.fromstring(z.read("xl/sharedStrings.xml"))] if "xl/sharedStrings.xml" in z.namelist() else []
        book = ET.fromstring(z.read("xl/workbook.xml"))
        styles = ET.fromstring(z.read("xl/styles.xml"))
        titles = [s.get("name") for s in book.find(XL+"sheets")]
        assert titles == ["Summary", "Parts", "RFQs", "Cuts", "Demand", "Catalog", "Shop", "START.HERE"]
        assert set(meta) == set(titles)
        counts = Counter()
        cells = {}
        for i, sheet in enumerate(titles, 1):
            config = meta[sheet]
            path = "xl/worksheets/sheet%d.xml" % i
            root = ET.fromstring(z.read(path))
            by_id = {c.get("r"): c for c in root.iter(XL+"c")}
            c = cells[sheet] = {ref: value(cell, shared) for ref, cell in by_id.items()}
            counts["sheets"] += 1
            assert c["B3"] == sheet
            for ref, cell in by_id.items():
                f = cell.find(XL+"f")
                if f is not None:
                    counts["formulas"] += 1
                    assert "#REF!" not in (f.text or "")
                    if not engine:
                        assert "ISNUMBER(" not in (f.text or "").upper()
                if ref[0] == "A" and ref[1:].isdigit():
                    assert c[ref] in (None, "", "x")
            if engine:
                continue
            if config["freeze"]:
                pane = root.find(".//"+XL+"pane")
                assert pane is not None and pane.get("state") == "frozen"
                assert (int(pane.get("xSplit")), int(pane.get("ySplit"))) == (config["lock"], config["freeze"])
                assert pane.get("topLeftCell") == "C8"
            if config["filter"]:
                assert root.find(XL+"autoFilter").get("ref") == config["filter"]
            if config["links"]:
                rel = ET.fromstring(z.read("xl/worksheets/_rels/sheet%d.xml.rels" % i))
                targets = {k.get("Id"): k.get("Target") for k in rel if k.get("TargetMode") == "External"}
                incoming = {x.get("ref"): targets[x.get(RID)] for x in root.iter(XL+"hyperlink")}
                assert incoming == config["links"], sheet
                counts["links"] += len(incoming)
                for ref in incoming:
                    cell = by_id[ref]
                    assert c[ref] is not None
                    xf = styles.find(XL+"cellXfs")[int(cell.get("s"))]
                    font = styles.find(XL+"fonts")[int(xf.get("fontId"))]
                    assert font.find(XL+"u") is not None, (sheet, ref)
            counts["validations"] += sum(1 for _ in root.iter(XL+"dataValidation"))
            counts["format rules"] += sum(1 for _ in root.iter(XL+"cfRule"))
            assert not list(root.iter(XL+"mergeCell"))
    assert counts["formulas"] > 4000
    if not engine:
        assert counts["validations"] >= 9 and counts["format rules"] >= 14
    errors = []

    def check(s, ref, expect):
        if not matches(cells[s].get(ref), expect):
            errors.append((s, ref, cells[s].get(ref), expect))

    def check_row(s, i, values):
        for col, v in zip(ascii_uppercase[1:], values):
            check(s, col+str(i), v)

    for i, r in enumerate(data["items"], 8):
        for name, field in {"B": "Article", "C": "Need", "D": "Unit", "E": "Need", "F": "Packs",
                            "H": "CashUSD", "I": "Status", "J": "Supplier", "K": "SKU", "L": "Group",
                            "M": "FittedUSD", "N": "TrimUSD", "O": "ExcessUSD", "P": "ExcessQty",
                            "Q": "Fitted", "R": "Pack", "S": "MOQ", "T": "Step", "AA": "Stock",
                            "Z": "Advice", "AG": "Purpose"}.items():
            check("Parts", f"{name}{i}", r[field])
        check("Parts", "G"+str(i), r["ListedUSD"] if r["Status"] == "Listed" else None)
    for i, r in enumerate(data["cuts"], 8):
        reserve = (r["trial"]+(r["tolerance"] or 0))*r["count"]
        check_row("Cuts", i, [r["key"], r["awg"], r["owner"], r["piece"], r["count"],
                              r["trial"], r["tolerance"], r["final"], r["count"], reserve,
                              r["ends"], r["source"]])
    for i, r in enumerate(data["rfqs"], 8):
        check_row("RFQs", i, [r["Code"], r["Scope"], "Need quote", None, int(r["Quantity"]),
                              r["Unit"], int(r["Quantity"]), r["Scale"], *([None]*5),
                              r["Group"], r["Basis"], r["Reference"], r["Rows"]])
    for i, r in enumerate(data["demand"], 8):
        check_row("Demand", i, [r["key"], r["owner"], r["operation"], r["unit"], r["qty"], r["fitted"],
                                r["group"], r["source"], r["article"], r["spec"], r["reference"]])
    seen = date.fromisoformat(data["date"])
    check("Summary", "H5", seen)
    i = 7
    for r in data["offers"]:
        tiers = [(int(q), float(v)) for q, v in (pair.split("@") for pair in r["USD"].split())]
        for j, (q, v) in enumerate(tiers):
            i += 1
            end = tiers[j+1][0]-1 if j+1 < len(tiers) else max(q, int(r["Stock"]))
            check_row("Catalog", i, [r["Article"], r["Supplier"], r["SKU"], float(r["Pack"]), int(r["MOQ"]),
                                     int(r["Step"]), int(r["Stock"]), q, end, v, seen, r["MPN"], r["Maker"],
                                     r["Form"], r["Source"], "Open item" if j == 0 else None, r["Note"]])
    assert i == meta["Catalog"]["last"]
    i = 7
    for r in data["tools"]:
        i += 1
        q, v = r["USD"].split()[0].split("@")
        check_row("Shop", i, [r["Article"], r["Supplier"], r["SKU"], "Tool purchase", int(r["Stock"]),
                              1, int(q), float(v), seen, r["Maker"], r["Basis"]])
    for r in data["library"]:
        i += 1
        check_row("Shop", i, [r["Article"], "JLCPCB", r["SKU"], "Basic" if r["Line"] == "base" else "Extended",
                              "In stock" if r["Availability"] == "InStock" else "Out of stock",
                              r["Kit"], r["Break"], r["Unit"], seen, r["Maker"]])
    assert i == meta["Shop"]["last"]
    summary = {"C5": 1, "F5": 2000, "I5": "HOLD", "C15": 261, "D15": 200, "E15": 61, "F15": 2721.69,
               "G15": 15.43, "H15": 3053.92, "I15": 5791.04, "C19": 61, "D19": 38, "E19": 2571.67,
               "F19": 3219.37, "G19": None, "H19": 5791.04, "I19": "Unknown", "C20": 61, "D20": 39,
               "F20": None, "H20": 2571.67, "I20": "Unknown", "C21": 2737.12, "E21": 2000, "G21": 737.12,
               "I21": 8, "B25": "CQB50W8-36S12N", "F25": "Alpha 6719 Red", "I25": 456.62,
               "G31": 363, "G32": 38080.3065, "G34": 43001.4, "G35": 713918.6, "G36": 756920,
               "I32": 163.21, "I33": 15.4, "I34": 178.61, "I35": 3040.76, "I36": 3219.37,
               "C38": 38, "D38": 38, "E38": None}
    for ref, v in summary.items():
        check("Summary", ref, v)
    assert not errors, (len(errors), errors[:12])
    print(filename, dict(counts), "Verified 261 articles, 137 wire rows, 39 lots, 996 requirements,",
          meta["Catalog"]["last"]-7, "price breaks, 110 shop references and the summary.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("xlsx", type=Path)
    parser.add_argument("--recalculated", action="store_true", help="only check financial results on a different engine's export")
    args = parser.parse_args()
    verify(args.xlsx, args.recalculated)
