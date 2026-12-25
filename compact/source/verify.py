"""Cross-check the two FreeCAD audit reports and lead lengths with the size budget."""
import csv, math, zipfile
from pathlib import Path
from budget import CASE, REF
ROOT = Path(__file__).resolve().parents[1]

def rows(filename):
    with (ROOT / "review" / (filename + ".csv")).open(newline="") as handle:
        return list(csv.DictReader(handle))

def leads(state):
    return {(r["Harness"],r["Pole"]):float(r["Loom length including boot mm"])
            for r in rows(state + "_routing")}

for state, count in [("Packed",524), ("Deployed",450)]:
    with zipfile.ZipFile(ROOT / "models" / ("C3_" + state + ".FCStd")) as z:
        assert z.testzip() is None and {"Document.xml","GuiDocument.xml"} <= set(z.namelist())
    assert (ROOT / "models" / ("C3_" + state + ".step")).read_bytes().rstrip().endswith(b"END-ISO-10303-21;")
    audit = rows(state+"_audit")
    assert [r["Reload"] for r in audit] == ["FreeCAD","STEP"]
    total = next(r for r in rows(state+"_extents") if r["Group"]=="Total")
    size = tuple(float(total[k+"span"]) for k in "XYZ")
    assert int(sum(int(r["Solids"]) for r in rows(state+"_inventory"))) == count
    for r in audit:
        assert int(r["Solids"]) == count and int(r["Source overlaps >1e-5 mm3"]) == 0
        assert tuple(float(r[k+" mm"]) for k in ("Width","Depth","Height")) == size
    if state == "Packed":
        assert size == CASE and math.prod(size) < 20e6
        assert all(d < ref for d,ref in zip(sorted(size),sorted(REF)))
    print(state, size, count, "solids")
a,b = leads("Packed"),leads("Deployed")
assert a.keys() == b.keys() == {("Harness"+str(i),p) for i in (1,2,3) for p in "PN"}
delta = max(abs(a[k]-b[k]) for k in a)
assert delta < .002,delta
print("Max change in lead length between poses %.6f mm" % delta)
