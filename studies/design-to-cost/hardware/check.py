"""Read-only arithmetic, coverage and nesting audit. --write regenerates Coverage.csv only."""
from collections import Counter, defaultdict
import csv
from decimal import Decimal as D, ROUND_HALF_UP
from itertools import combinations
from io import StringIO
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
P01 = ROOT / "manufacturing/purchasing"


def read(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(rows, key):
    mapped = {row[key]: row for row in rows}
    require(len(mapped) == len(rows), f"Duplicate {key}")
    return mapped


def cents(x):
    return x.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def tally(prices, basket):
    return sum(D(p["total_usd"]) for p in prices.values() if p["basket"] == basket)


def grade(prices):
    # Joint pricing for shared stock. Prices must be summed by unique id.
    groups = defaultdict(list)
    for pid, p in prices.items():
        require(p["observed"] == "2026-12-26" and p["url"].startswith("https://")
                and len(p["page_sha256"]) == 64, pid)
        qty, buy, pack, moq, usd = (D(p[k]) for k in ("qty", "buy", "pack", "moq", "unit_usd"))
        require(min(qty, pack, moq, usd) > 0 and buy >= max(qty, moq)
                and buy % pack == 0 and buy - pack < max(qty, moq), f"Pack {pid}")
        require(cents(buy * usd) == D(p["total_usd"]), f"Total {pid}")
        require(p["status"] in {"LIST", "LIMITED"}, pid)
        require(p["status"] == "LIMITED" or p["stock"] == "In stock"
                or D(p["stock"]) >= buy, f"Stock {pid}")
        if all("+" in part for part in p["usd_tiers"].split(" / ")):
            tiers = [part.split("+ ") for part in p["usd_tiers"].split(" / ")]
            require(usd == max((D(n), D(rate)) for n, rate in tiers if D(n) <= buy)[1],
                    f"Tier {pid}")
        require((p["scenario"], p["basket"]) in {
            ("BASE", "EXACT"), ("OPTION", "MATERIALS"), ("OPTION", "COMPARE"), ("OPTION", "TOOLS")
        }, f"Basket {pid}")
        for key in p["scope"].split():
            groups[key].append(pid)
    require(len({p["mpn"] for p in prices.values()}) == len(prices), "Repeated MPN")
    return groups


def assigned_group(row):
    if row["owner"] == "Harness":
        return row["assembly"]
    k = row["ref"]
    if k.startswith(("S", "B")):
        return "Source"
    if k.startswith("D"):
        return "Dock"
    if k.startswith(("H", "F", "M")):
        return "Head" if k.startswith("H") else "Shared"
    if k.startswith(("T", "G")):
        return "Tail & guards"
    if k.startswith("A"):
        return "AC carrier"
    require(k.startswith(("C", "P", "L")), k)
    return "Case & tray"


def coverage(prices):
    groups = grade(prices)
    allocations = [a for a in read(P01 / "Allocation.csv") if a["owner"] in {"Harness", "K01"}]
    require(Counter(a["owner"] for a in allocations) == {"K01": 139, "Harness": 66}, "Design count")
    orders = unique(read(P01 / "Order.csv"), "line")
    sites = defaultdict(list)
    for a in allocations:
        require(a["release_qty"] == "0" and a["status"] == "HOLD", a["id"])
        sites[a["line"]].append(a)
    require(len(sites) == 200, "Master count")
    rows = []

    def append(key, bucket, location, name, qty, unit, old, areas):
        pids = groups.get(key, [])
        exact, material, other = ([pid for pid in pids if prices[pid]["basket"] == b]
                                  for b in ("EXACT", "MATERIALS", "COMPARE"))
        require(not (exact and material) and len(exact) <= 1, key)
        if exact:
            offer = prices[exact[0]]
            require(offer["mpn"] == orders[key]["candidate"]
                    and offer["unit"] == unit and D(offer["qty"]) == D(qty), key)
        rows.append(dict(scope=key, ledger=bucket, assembly=areas, sites=location, item=name,
                         qty=qty, unit=unit, p01_usd=old, exact_id=" ".join(exact),
                         option_ids=" ".join(material), compare_ids=" ".join(other),
                         tool_ids=" ".join(pid for pid in pids if prices[pid]["basket"] == "TOOLS"),
                         coverage="CATALOG" if exact else "PARTIAL" if material else "OPEN",
                         release_qty=0, status="HOLD"))

    for key, refs in sorted(sites.items()):
        o = orders[key]
        require(set(o["sites"].split()) == {a["id"] for a in refs}
                and sum(D(a["kit"]) for a in refs) == D(o["kit_required"])
                and o["status"] == "HOLD" and o["release_qty"] == "0", key)
        areas = " ".join(sorted({assigned_group(a) for a in refs}))
        append(key, "Product", o["sites"], o["description"], o["kit_required"],
               o["unit"], o["kit_USD"], areas)
    reserve = unique(read(P01 / "Gaps.csv"), "line")["Gap.M3501"]
    append(reserve["line"], "Gap", reserve["sites"], reserve["description"], reserve["kit_required"],
           reserve["unit"], reserve["kit_USD"], "Head")
    for b in read(P01 / "Bench.csv"):
        if b["id"] in {"K-AD1", "K-AD2", "K-AD3", "K-AD4", "K-TR1", "K-RET", "TOOL-CR"}:
            append(b["id"], "Support", b["id"], b["description"], b["kit"], b["unit"],
                   b["kit_USD"], "Support")
    require(len(rows) == 208 and groups.keys() <= {r["scope"] for r in rows}, "Owner mismatch")
    return rows


def nest():
    # Rotatable stock rectangles only. No credit for drawing tolerances or flanges.
    counts = Counter()
    source = {}
    for r in read(ROOT / "compact-kit/Deployed.csv"):
        if r["item"]:
            sizes = sorted(round(float(r[k+"1"]) - float(r[k+"0"]), 3) for k in "xyz")
            source[r["item"]] = tuple(sizes[1:])
    blocks = unique(read(HERE / "Nest.csv"), "blank")
    positions = {}
    for key, item in blocks.items():
        code = key.split(".")[0]
        counts[code] += 1
        x, y, w, h = (int(item[k+"_mm"]) for k in ("x", "y", "w", "h"))
        require(min(x, y) >= 5 and max(x+w, y+h) <= 1214, key)
        expected = {"C02-L": (204, 314), "C02-S": (204, 280),
                    "P04-L": (88, 306), "P04-S": (88, 272)}
        dims = expected.get(code, source.get(code))
        require(dims and all(b-a >= 16 for a, b in zip(dims, sorted((w,h)))), key)
        positions[key] = (x, y, w, h)
    for i, j in combinations(positions, 2):
        x,y,w,h = positions[i]
        u,v,a,b = positions[j]
        require(x+w+3 <= u or u+a+3 <= x or y+h+3 <= v or v+b+3 <= y, f"Overlap {i} {j}")
    require(counts == dict(C01=1, L03=1, P03=1, P05=1, S01=3, S02=3, S03=6,
                           S04=3, S05=3, S13=3, H01=1, H02=1, H03=1, H04=1, H05=1, H06=1,
                           **{"C02-L":2, "C02-S":2, "P04-L":2, "P04-S":2}), "Nest coverage")
    area = sum(w*h for x,y,w,h in positions.values())
    print(f"39 rough blanks, {area} mm², {area / 1219.2**2:.1%} utilization")


def wire():
    looms = read(ROOT / "manufacturing/harnesses/Fanouts.csv")
    signal = [D(r["Core_estimate_mm"]) for r in looms if r["Core"] != "F"]
    force = [D(r["Core_estimate_mm"]) + D(r["Separate_jumper_mm"]) for r in looms if r["Core"] == "F"]
    require(len(signal) == 30 and max(signal) * 3 < 2000 and len(force) == 6, "Lead schedule")
    cuts = read(ROOT / "manufacturing/harnesses/Cuts.csv")
    lengths = Counter()
    for r in cuts:
        lengths[r["Section"]] += D(r["Target_mm"]) * (3 if r["Repeat"] == "source" else 1)
    print(f"Signal {sum(signal)} mm, force {sum(force)} mm incl. red jumpers, cuts {dict(lengths)}")


def main():
    prices = unique(read(HERE / "Prices.csv"), "id")
    rows = coverage(prices)
    product = [r for r in rows if r["ledger"] == "Product"]
    for state in ("CATALOG", "PARTIAL", "OPEN"):
        group = [r for r in product if r["coverage"] == state]
        print(state, len(group), sum(D(r["p01_usd"]) for r in group))
    require(sum(D(r["p01_usd"]) for r in product) == D("12643.74"), "P01")
    require(sum(D(r["p01_usd"]) for r in product if r["exact_id"]) == D("1197.50"), "P01 match")
    for basket, target in [("EXACT","303.27"),("MATERIALS","676.88"),("TOOLS","508.28")]:
        require(tally(prices,basket) == D(target), basket)
    refs = Counter(key for r in rows for key in r["option_ids"].split())
    print("Multiple allocations", {k: v for k,v in sorted(refs.items()) if v>1})
    print("Material prices",len(refs),"scope links",sum(refs.values()))
    identifiers = {pid for r in rows for field in ("exact_id","option_ids","compare_ids","tool_ids")
                   for pid in r[field].split()}
    require(identifiers == set(prices) == {f"H{i:03}" for i in range(1,54)}, "Unmapped offer")
    for key in ("H050","H051","H052","H053"):
        require(prices[key]["basket"] == "COMPARE", "Overlapping option")
    require(len(refs)==31 and sum(refs.values()) == 82, "Option count")
    require({r["compare_ids"] for r in rows if r["exact_id"] and r["compare_ids"]}
            == {"H050", "H051", "H052", "H053"}, "Overlap")
    require({key for key in prices if prices[key]["basket"]=="MATERIALS"}
            == {f"H{n:03}" for n in [13,*range(15,45)]}, "Materials")
    require(sum(D(p["total_usd"]) for p in prices.values() if p["basket"]=="MATERIALS"
                and p["status"]=="LIMITED") == D("502.45"), "Stock caveats")
    require(prices["H016"]["buy"] == "20" and prices["H016"]["unit_usd"] == "2.499", "Kit increments")
    nest()
    wire()
    buf = StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path = HERE / "Coverage.csv"
    if sys.argv[1:] == ["--write"]:
        path.write_bytes(buf.getvalue().encode())
    require(path.read_bytes() == buf.getvalue().encode(), "Coverage changed")
    print("Arithmetic and mappings only. HOLD.")


if __name__ == "__main__":
    main()
