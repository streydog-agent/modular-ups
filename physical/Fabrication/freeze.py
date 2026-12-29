"""Check current hierarchical KiCad nets, part identities and authorized revisions."""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FREEZE = "7abdb79ac80eb8f229a7bb1286c9587209930d1a"
DESIGN = "32e7c83e22c06070f15f5776a9082f4deca96f47"
# Sheets, components, numbered pins at DESIGN.
COUNTS = {"Power": (10, 290, 706), "Control": (17, 455, 1069),
          "Interconnect": (11, 173, 314), "Inverter": (1, 16, 55)}
DNP = {"Power": set("JP401 R90188 R90190 R90198 R91701 R97700 R97701 R97702".split()),
       "Control": set("JP602 R535 R546 R8619 R31319 R91501 R91601".split()),
       "Inverter": set()}
FOOTPRINTS = {
    "Power": set("C552 C553 C554 C555 C90193 C90194 C90203 C90204 J7815 J7816 R591 R592 U5801 U5802".split()),
    "Control": set("J6815 J6816 K2601 K2602 K90070 K90071".split()),
    "Interconnect": set(), "Inverter": {"U9122"}}
DELETIONS = {"J9301", "J9302", "W90001", "QF90001"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header.split() if isinstance(header, str) else header)
        writer.writerows(rows)


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def cli(*args):
    p = subprocess.run(["kicad-cli", *args], cwd=ROOT, text=True, capture_output=True)
    if p.returncode:
        raise RuntimeError(f"{p.args}\n{p.stdout}\n{p.stderr}")
    return p.stdout.strip()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def require_failure(test, label):
    try:
        test()
    except AssertionError:
        return
    raise AssertionError(f"Undetected mutation in {label}")


def inputs():
    """Lock every native and tabular input. Never include a PCB under electronics."""
    files = [ROOT/"physical/Interface.csv", ROOT/"electronics/Footprints-COPYRIGHT"]
    for n in COUNTS:
        sch = ROOT/"electronics"/n
        files += [*sch.glob("*.kicad_sch"), *sch.glob("*.kicad_sym"),
                  sch/f"{n}.kicad_pro", sch/"sym-lib-table"]
        if n not in DNP:
            continue
        pcb = ROOT/"physical"/n
        files += [sch/"fp-lib-table", sch/"BOM.csv", sch/"Netlist.csv",
                  pcb/f"{n}.kicad_pcb", pcb/f"{n}.kicad_pro", pcb/"fp-lib-table",
                  pcb/"Assembly.csv", pcb/"Terminals.csv", pcb/f"{n}.step"]
        files += [*sch.glob("*.pretty/*.kicad_mod"), *pcb.glob("*.pretty/*.kicad_mod")]
        files += [*(pcb/"Shapes").glob("*.step")]
        if n == "Power":
            files += [*(sch/"Shapes").glob("*.step")]
        assert not (pcb/f"{n}.kicad_dru").exists()
    files += [ROOT/"physical"/s for s in ("Power/Pairs.csv", "Power/Polarity.csv",
                                          "Inverter/Harness.csv")]
    names = sorted(str(p.relative_to(ROOT)) for p in files)
    assert len(names) == len(set(names))
    assert not git("diff", "--name-only", DESIGN, "--", *names), "Review changed board inputs"
    assert set(git("ls-tree", "-r", "--name-only", DESIGN, "--", *names).decode().splitlines()) == set(names)
    return names


def xml(path):
    tree = ET.parse(path)
    refs, pins = {}, {}
    for c in tree.findall("components/comp"):
        ref = c.get("ref")
        assert ref not in refs
        part = {p.get("name"): p.get("value", "yes") for p in c.findall("property")}
        part.update(Value=c.findtext("value"), Footprint=c.findtext("footprint") or "",
                    UUID=c.findtext("tstamps"), Symbol=c.find("libsource").get("part"),
                    Library=c.find("libsource").get("lib"), Sheet=c.find("sheetpath").get("tstamps"))
        refs[ref] = part
    for net in tree.findall("nets/net"):
        for node in net.findall("node"):
            key = (node.get("ref"), node.get("pin"))
            assert key not in pins and key[0] in refs, key
            pins[key] = (net.get("name"), node.get("pinfunction", ""), node.get("pintype"))
    return len(tree.findall("design/sheet")), refs, pins


def compare(name, old, now):
    sheets, refs, pins = now
    n, previous, prior = old
    removed = DELETIONS if name == "Inverter" else set()
    assert (sheets, len(refs), len(pins)) == COUNTS[name] and n == sheets
    assert set(refs) == previous.keys() - removed
    assert set(pins) == {k for k in prior if k[0] not in removed}
    assert len(prior) - len(pins) == (12 if removed else 0)
    for (ref, num), val in pins.items():
        original = prior[ref, num]
        if name == "Inverter" and ref == "INV90001" and num in {"L", "N"}:
            assert original == ("/OEM_" + num, num, "passive")
            original = (*original[:2], "passive+no_connect")
        assert val == original, (name, ref, num, val, original)
    changes = {"Footprint": FOOTPRINTS[name]}
    if name == "Interconnect":
        changes.update(MPN={"JAW1", "JAW2"}, Purpose={"F101", "JAW1", "JAW2"},
                       Value={"JAW1", "JAW2", "W101", "W102", "F101"})
    if name == "Inverter":
        changes.update(MPN={"PE90001"}, Value={"PE90001"},
                       Function={"JINV1", "J9191", "J9192", "R2207", "PE90001", "INV90001"})
    actual = {(ref, f) for ref, record in refs.items() for f in record.keys() | previous[ref].keys()
              if record.get(f) != previous[ref].get(f)}
    assert actual == {(r, f) for f, group in changes.items() for r in group}, (name, actual)
    assert {ref for ref, c in refs.items() if "dnp" in c} == DNP.get(name, set())
    return [(name, ref, field, previous[ref].get(field), refs[ref].get(field))
            for ref, field in sorted(actual)] + [
            (name, ref, "Removed field item", previous[ref]["Value"], "") for ref in sorted(removed)]


def check(work, output):
    names = inputs()
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output/"Inputs.csv", "Repository_path SHA256",
              ((path, digest((ROOT/path).read_bytes())) for path in names))
    sheets, changes, pinlog = [], [], []
    checked = {}
    originals = [p for p in names if p.startswith("electronics/") and (
        p.endswith((".kicad_sch", ".kicad_sym", ".kicad_pro", "sym-lib-table")))]
    # No old PCB or legacy layout is checked out, opened or exported.
    archive = git("archive", FREEZE, "--", *originals)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(work/"original", filter="data")
    for name in COUNTS:
        rel = Path("electronics")/name
        src = ROOT/rel
        before = work/"original"/rel
        current = src/f"{name}.kicad_sch"
        erc = output/f"{name}-ERC.json"
        cli("sch", "erc", "--severity-all", "--exit-code-violations",
            "--format", "json", "-o", erc, current)
        report = json.loads(erc.read_text())
        assert len(report["sheets"]) == COUNTS[name][0]
        assert not any(s["violations"] for s in report["sheets"])
        projects = []
        for stage, folder in (("frozen", before), ("live", src)):
            target = work/f"{name}-{stage}.xml"
            cli("sch", "export", "netlist", "--format", "kicadxml", "-o", target, folder/current.name)
            projects.append(xml(target))
        old, now = projects
        changes.extend(compare(name, old, now))
        checked[name] = now
        for path in sorted(src.glob("*.kicad_sch")):
            a, b = (before/path.name).read_bytes(), path.read_bytes()
            sheets.append((name, path.name, digest(a), digest(b), "same" if a == b else "reviewed"))
        for ref, num in sorted(old[2]):
            a = old[2][ref, num]
            b = now[2].get((ref, num))
            state = "removed" if not b else "same" if a == b else "factory outlet, no kit wire"
            pinlog.append((name, ref, num, *a, *(b or ("", "", "")), state))
        if name in DNP:
            ref = next(iter(now[1]))
            test = now[1] | {ref: now[1][ref] | {"Value": "wrong part"}}
            require_failure(lambda: compare(name, old, (now[0], test, now[2])), "component")
        test = now[2] | {next(iter(now[2])): ("stray", "", "")}
        require_failure(lambda: compare(name, old, (*now[:2], test)), "pin")
        print(name, COUNTS[name], "sheets, refs, pins. ERC 0")
    assert len(sheets) == 39 and sum(r[-1] == "reviewed" for r in sheets) == 11
    write_csv(output/"Sheets.csv", "Project Sheet Frozen_SHA256 Reviewed_SHA256 Result", sheets)
    write_csv(output/"Changes.csv", "Project Ref Field Frozen Reviewed", changes)
    write_csv(output/"Pins.csv", "Project Ref Pin Frozen_net Frozen_function Frozen_type "
              "Reviewed_net Reviewed_function Reviewed_type Result", pinlog)
    return checked


def paired_project(work, name):
    """Native 9.0.2 parity needs a sibling .kicad_sch and its hierarchy."""
    src = ROOT/"electronics"/name
    pcb = ROOT/"physical"/name
    dest = work/"physical"/name
    dest.mkdir(parents=True)
    for file in [pcb/f"{name}.kicad_pcb", pcb/f"{name}.kicad_pro", pcb/"fp-lib-table",
                 src/"sym-lib-table", *src.glob("*.kicad_sch"), *src.glob("*.kicad_sym")]:
        shutil.copyfile(file, dest/file.name)
    for lib in pcb.glob("*.pretty"):
        shutil.copytree(lib, dest/lib.name)
    if name == "Inverter":
        shutil.copytree(src/"C4.pretty", work/"electronics/Inverter/C4.pretty")
    return dest/f"{name}.kicad_pcb"


if __name__ == "__main__":
    from tempfile import TemporaryDirectory
    if not __debug__:
        raise SystemExit("Python assertions must be enabled.")
    with TemporaryDirectory() as folder:
        os.environ["HOME"] = folder
        check(Path(folder), Path(folder)/"Freeze")
