"""Make complete review packages in an empty destination. No hardware or network I/O."""
import argparse
import io
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import freeze
from freeze import ROOT, HERE, DESIGN, FREEZE, cli, digest, read_csv, write_csv

BOARDS = ("Power", "Control", "Inverter")
MANIFEST = "SHA256SUMS"


def checksums(items):
    return "".join(f"{digest(data)}  {path}\n" for path, data in sorted(items.items())).encode()


def zip_items(path, items, seal=False):
    with ZipFile(path, "w", compression=ZIP_DEFLATED, compresslevel=6) as z:
        for key, data in sorted(items.items()):
            z.writestr(key, data)
        if seal:
            z.writestr(MANIFEST, checksums(items))
    with ZipFile(path) as z:
        assert len(z.namelist()) == len(items)+seal
        assert all(z.read(key) == data for key, data in items.items())


def folder_items(folder):
    return {f.relative_to(folder).as_posix(): f.read_bytes() for f in folder.rglob("*") if f.is_file()}


def validate_manifest(contents):
    data = {k: v for k, v in contents.items() if k != MANIFEST}
    assert contents[MANIFEST] == checksums(data)


def verify(directory):
    """Read every outer archive and each nested CAM or foil without extracting paths."""
    items = folder_items(directory)
    validate_manifest(items)
    assert {key for key in items if key.endswith(".zip")} == {n+"-review.zip" for n in BOARDS}
    inputs = read_csv(directory/"Freeze/Inputs.csv") + read_csv(directory/"Freeze/Tools.csv")
    for r in inputs:
        source = (ROOT/r["Repository_path"]).resolve()
        assert source.is_relative_to(ROOT)
        assert digest(source.read_bytes()) == r["SHA256"], r["Repository_path"]
    for n in BOARDS:
        with ZipFile(directory/(n+"-review.zip")) as z:
            archive = {key: z.read(key) for key in z.namelist()}
            assert len(z.namelist()) == len(archive)
            validate_manifest(archive)
        board = f"physical/{n}/{n}.kicad_pcb"
        assert archive["Source/"+board] == (ROOT/board).read_bytes()
        assert sum(key.endswith(".kicad_pcb") for key in archive) == 1
        assert archive[n+"-fabrication.pdf"].startswith(b"%PDF-")
        with ZipFile(io.BytesIO(archive[n+"-bare-CAM.zip"])) as bare:
            assert not bare.testzip()
            assert len(bare.namelist()) == (11 if n == "Inverter" else 15)
            for side in ("FB" if n == "Power" else "F"):
                with ZipFile(io.BytesIO(archive[f"{n}-stencil-{side}.zip"])) as foil:
                    assert sorted(foil.namelist()) == sorted([n+"-Edge_Cuts.gbr", f"{n}-{side}_Paste.gbr"])
                    assert all(foil.read(key) == bare.read(key) for key in foil.namelist())
        print(n, "archive contents and nested artwork verified")


def source(name, folder):
    """Pair copies of the live schematic hierarchy with the exact routed PCB project."""
    base = ROOT/"physical"/name
    sch = ROOT/"electronics"/name
    target = folder/"Source/physical"/name
    target.mkdir(parents=True)
    for origin in (base/f"{name}.kicad_pcb", base/f"{name}.kicad_pro", base/f"{name}.step",
                   base/"fp-lib-table", *base.glob("*.pretty/*.kicad_mod"), *base.glob("Shapes/*.step"),
                   sch/"sym-lib-table", *sch.glob("*.kicad_sch"), *sch.glob("*.kicad_sym")):
        tail = origin.relative_to(base) if origin.is_relative_to(base) else origin.name
        (target/tail).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, target/tail)
    extras = [ROOT/"electronics/Footprints-COPYRIGHT"]
    if name == "Inverter":
        extras += list(sch.glob("C4.pretty/*.kicad_mod"))
    if name == "Power":
        extras += list(sch.glob("Shapes/*.step"))
    for origin in extras:
        p = folder/"Source"/origin.relative_to(ROOT)
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, p)


def guide(name, folder, stats, counts):
    foil = "F and B" if name == "Power" else "F only"
    (folder/"README.txt").write_text(f"""DISTRIBUTED 450  /  {name.upper()}  /  OFFLINE REVIEW ONLY
HOLD     0 serialized units     0 J
No release for procurement, fabrication, assembly, programming, service or power.
JLCPCB is a proposed process. No supplier approval, upload or order has occurred.

FIRST OPEN {name}-fabrication.pdf
Page 1 gives the order settings and copper sequence. Page 2 gives inspection
points. The remaining sheets show references and plots from the archived CAM.
The design requires {counts['Kit']} of these boards per kit. Commercial minimum
order quantities, overage and trial samples are separate.

PHOTO DATA
{name}-bare-CAM.zip contains a single unpanelized design. X2 is metric absolute
4.6. The routed centreline defines the edge. Read every layer through the front,
including the rear. Files share a datum at the upper-left outline corner, with
X right and Y up. All features therefore have Y <= 0. Drill files are metric
decimal Excellon, plated and unplated separately. PTH dimensions are finished
sizes. Preserve routed plated slots where present. Never plot maps as artwork.
Use the X2 FileFunction fields and Evidence/Layers.csv for stack order.

ASSEMBLY
The separate stencil sets ({foil}) contain paste and profile only. Review
100 µm and 125 µm foil area ratios in Evidence/Stencil.csv. They describe
individual apertures. Process qualification must cover filled area, reductions,
voiding, release and actual paste. Do not add paste on an excluded site.
The checked minima at 100 and 125 µm are {stats['min_area_ratios_100_125_um'][0]:.4f} and {stats['min_area_ratios_100_125_um'][1]:.4f}.

Assembly/SMT-BOM.csv and SMT-CPL.csv are paired drafts for {counts['SMT']} SMT
parts on ONE board. Candidate MPNs need procurement review, exact LCSC mapping
and assembly-house rotation confirmation. The CPL uses the original KiCad
placement anchor, X right and Y up in mm, nominal KiCad rotation modulo 360.
Do not mirror the bottom a second time. Confirm first-article rotation against
Pin-1.csv, component markings and the actual feeder library.

Inspection CSVs instead use X right, Y DOWN through the front and signed angles.
All-sites.csv partitions every site. Per_board counts board-mounted components.
Per_kit also counts remote chassis parts. Assembly.csv gives body budgets.
Hand-fit.csv covers through-hole or chassis parts. Hand-joints.csv lists wire
joints only. Empty schedules have just headers. Open-and-excluded.csv includes
DNP, leads, probes, targets and holes. Check Pad-map.csv and Terminals.csv for
individual contact locations. Keep intentional opens open. As drawn,\nthe station cannot deliver power. Never improvise links.

CHECKS AND SOURCE
Evidence has the drill maps, nominal measurements, aperture list, effective
design rules and fresh KiCad reports. Two raster resolutions recovered
{stats['x2_groups']} isolated X2 net groups after drilling. This supplements the
exact copper artwork comparison and native checks. It cannot certify electrical
operation, physical fit, insulation, thermal safety or manufactured quality.

Native snapshot {DESIGN}
Schematic baseline {FREEZE}
Use Source/physical/{name}/{name}.kicad_pro with KiCad 9.0.2 and the stock
symbol and footprint libraries. Preserve the Source tree. For parity the live
schematics and symbol libraries are copied alongside the physical project.
The STEP is an occupied model with package proxies. Inspect the mechanical
and electrical release records in the complete design before use.
Selected KiCad Community footprints are locally adapted for legend or model
references under CC BY-SA 4.0 with the KiCad exception. See
Source/electronics/Footprints-COPYRIGHT.
Validate this package after extraction with sha256sum -c SHA256SUMS.
""")


def packet(name, work, delivery, live):
    import pcbnew as k
    import preflight
    import population
    from drawings import Proof
    print(name, "checking rules, parity and images", flush=True)
    folder = work/"package"/name
    evidence = folder/"Evidence"
    evidence.mkdir(parents=True)
    path, raw = preflight.plot(name, work, evidence)
    pcb = k.LoadBoard(str(path))
    assert pcb
    rules = preflight.project(name, path, pcb, work)
    (evidence/"Effective-rules.json").write_text(json.dumps(rules, indent=2)+"\n")
    shutil.copyfile(delivery/f"Freeze/{name}-ERC.json", evidence/"ERC.json")
    for plated in ("NPTH", "PTH"):
        f = raw/f"{name}-{plated}-drl_map.pdf"
        shutil.copyfile(f, evidence/f.name)
    archive = folder/(name+"-bare-CAM.zip")
    artwork = {p.name: p.read_bytes() for p in [*raw.glob("*.gbr"), *raw.glob("*.drl")]}
    zip_items(archive, artwork)
    sites = population.build(name, pcb, live, folder/"Assembly", raw)
    images, holes, stats = preflight.inspect(name, pcb, archive, evidence, sites)
    for side in "FB":
        if images[side+"_Paste"].flashes:
            names = [name+"-Edge_Cuts.gbr", f"{name}-{side}_Paste.gbr"]
            zip_items(folder/f"{name}-stencil-{side}.zip", {f: artwork[f] for f in names})
    counts = {"Board": name, "Kit": population.KIT[name], **population.EXPECTED[name]}
    source(name, folder)
    guide(name, folder, stats, counts)
    pages = Proof(folder, name, images, holes, sites, stats).draw()
    assert pages == {"Power": 14, "Control": 12, "Inverter": 9}[name]
    zip_items(delivery/(name+"-review.zip"), folder_items(folder), seal=True)
    print(name, "clean native checks,", pages, "pages,", stats["x2_groups"], "X2 groups", flush=True)
    return (name, counts["Kit"], len(sites), counts["SMT"], counts.get("Through-hole", 0),
            counts.get("Chassis", 0), counts.get("DNP", 0), len(read_csv(folder/"Assembly/Hand-joints.csv")),
            stats["tracks"], len(holes), stats["holes"]["via"], stats["x2_groups"],
            stats["front_paste"], stats["back_paste"], pages)


def produce(work, delivery):
    os.environ["HOME"] = str(work)
    os.environ["XDG_CONFIG_HOME"] = str(work/".config")
    assert cli("version").startswith("9.0.2")
    live = freeze.check(work, delivery/"Freeze")
    rows = [packet(n, work, delivery, live[n]) for n in BOARDS]
    assert [sum(r[i]*r[1] for r in rows) for i in (3, 4, 5, 6)] == [1460, 30, 12, 45]
    write_csv(delivery/"Checks.csv", "Board Kit Sites SMT THT Chassis DNP Hand_joints Traces Bores "
              "Vias Copper_groups Front_paste Rear_paste PDF_pages", rows)
    shutil.copyfile(HERE/"README.md", delivery/"README.md")
    write_csv(delivery/"Freeze/Tools.csv", "Repository_path SHA256",
              ((str(f.relative_to(ROOT)), digest(f.read_bytes()))
               for f in sorted([*HERE.glob("*.py"), HERE/"README.md"])))
    (delivery/MANIFEST).write_bytes(checksums(folder_items(delivery)))
    verify(delivery)
    changed = folder_items(delivery) | {"Checks.csv": b"changed"}
    freeze.require_failure(lambda: validate_manifest(changed), "altered check summary")


def main():
    if not __debug__:
        raise SystemExit("Python assertions must be enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path, help="new or empty destination directory")
    mode.add_argument("--check", action="store_true", help="run full build and verification in temporary storage")
    mode.add_argument("--verify", type=Path, help="verify existing package digests and nested archives")
    options = parser.parse_args()
    if options.verify:
        verify(options.verify.resolve())
        return
    dest = options.output
    if dest and dest.exists() and any(dest.iterdir()):
        raise SystemExit("Choose a new or empty output directory.")
    with TemporaryDirectory() as scratch:
        work = Path(scratch)
        delivery = work/"Boards"
        produce(work, delivery)
        if dest:
            shutil.copytree(delivery, dest, dirs_exist_ok=True)
            verify(dest)


if __name__ == "__main__":
    main()
