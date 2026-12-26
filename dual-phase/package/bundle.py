"""Build portable review archives. Run after brief.py. Uses the standard library only."""
import argparse
import hashlib
import re
import time
import zipfile
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
DP = HERE.parent
ROOT = DP.parent
# The replay subset keeps the same layout as the development checkout.
SUPPORT = """
consolidation/control/schematic.py consolidation/review/geometry.json l32/mechanical/source/syncfit.py
compact-kit/Packed.csv compact-kit/Deployed.csv compact-kit/model.py compact-kit/build.py compact-kit/Lands.csv
studies/source-wiring/loom.py studies/source-floorplan/models.py
studies/source-floorplan/Additions.FCStd studies/source-floorplan/Added.csv
studies/kit-tolerances/Case.csv studies/kit-tolerances/RedlineCase.csv
housings/*/Assembly.FCStd housings/*/Inventory.csv housings/*/Parts.csv
l32/mechanical/source/base.py l32/mechanical/source/case.py l32/mechanical/source/dock.py
l32/mechanical/source/harness.py l32/mechanical/source/layout.py l32/mechanical/source/head.py
l32/mechanical/source/inverter.py l32/mechanical/source/bank.py
manufacturing/kit-hardware/spec.py
consolidation/tail/Tail.FCStd consolidation/interfaces/Carrier/Installed.step
consolidation/interfaces/Carrier/Installed.csv
consolidation/source-integration/Index.csv consolidation/source-integration/Pins.csv
consolidation/source-integration/Control/Shapes/**/*
consolidation/source-integration/Control/Control.kicad_pcb
consolidation/source-integration/Power/**/*
consolidation/source-integration/common.py consolidation/source-integration/power.py
consolidation/power/capture.py consolidation/boost/circuit.json
studies/shunt-selection/Control/**/*
firmware/kit/Pins.csv firmware/kit/topology.py firmware/kit/phase_hold.v
firmware/kit/README.md l32/clock/Profiles.csv l32/clock/phase.v
engineering/controls/*.h engineering/controls/current.c engineering/controls/monitor.c
engineering/controls/receive.c consolidation/phase/verify.py consolidation/phase/station_tb.sv
consolidation/phase/station.v consolidation/phase/parts.json consolidation/phase/station.lpf
consolidation/head/ClockHead.kicad_* consolidation/review/Nets.csv
studies/clock-validation/Budget.csv
"""
# Supporting engineering text. Outbound references from this material can
# point into the complete history, absent from the standalone review archives.
CONTEXT = """
consolidation/mechanical/Formed.csv consolidation/mechanical/README.md
manufacturing/harnesses/Coils.csv manufacturing/harnesses/README.md studies/kit-tolerances/Expansion.step
studies/source-floorplan/README.md studies/source-wiring/README.md
README.md references/Battery_Module_Design_RevD.md compact-kit/README.md
studies/inductance-recheck/README.md studies/clock-validation/README.md
studies/controls-integration/README.md studies/dispatch/README.md
studies/loss-timing/README.md studies/reservoir-ripple/README.md
studies/kit-tolerances/README.md studies/shunt-selection/README.md
consolidation/aux/README.md consolidation/source-integration/README.md
"""

def files(patterns):
    selected=set()
    for pattern in patterns.split():
        found=[p for p in ROOT.glob(pattern) if p.is_file() and
               not re.search(r'(^|/)(~|\.|__pycache__|.*-backups/)|\.(pyc|lck|kicad_prl|FCBak)$',
                             p.relative_to(ROOT).as_posix())]
        if not found:
            raise FileNotFoundError(pattern)
        for path in found:
            assert not path.is_symlink(),path
            selected.add(path)
    return selected

def sha(data):
    return hashlib.sha256(data).hexdigest()

def build(out,kind,input_patterns):
    name='DP1-'+kind
    print('Indexing',name,flush=True)
    src=files(input_patterns)
    payload={str(p.relative_to(ROOT)):p for p in src}
    for label in ('DP1-Review.pdf','DP1-Source.png'):
        if (out/label).exists():payload[label]=out/label
    entry={
        'Dual-Phase':"""Start with DP1-Review.pdf and dual-phase/README.md.
The complete DP1 work lives in dual-phase/. Other folders are historical inputs
to offline replay only. Top-level README.md, if present, is the older project
background. Follow dual-phase/README.md for this variant. Cross-references
outside dual-phase/ may require a full repository checkout.""",
        'KiCad':"""Start with dual-phase/kicad/README.md. Use KiCad 9 and its stock libraries.
Open dual-phase/kicad/Power/Power.kicad_pro and
dual-phase/kicad/Control/Control.kicad_pro. Keep each project tree together.
Use the drawings/ subfolder for schematics and layer plots. This subset has
both native projects and their verification script. See dual-phase/package/
Warnings.csv for extra checks. Keep the two D503 and D504 non-plated holes
under C502 clear of fasteners. The DP1-Dual-Phase
archive includes CAD, costs, analysis, controls and replay dependencies.""",
        'FreeCAD':"""Open dual-phase/mechanical/Source.FCStd in FreeCAD 1.0. Inspect Packed
and Deployed for the kit. Equivalent STEP geometry is included. C02 and
CoolingTrial are separate experiments. The K01 omissions remain. This subset
supports inspection. Use DP1-Dual-Phase for the board projects, analysis,
controls, cross-references and replay dependencies."""
    }[kind]
    payload['00-OPEN.txt']=f"""MODULAR UPS   /   DP1   /   OFFLINE ENGINEERING REVIEW
HOLD. No fabrication, ordering, programming, power or battery connection.
Keep JP602, R535, R546, R8405 and R8408 open. No operating point is released.

{entry}

References outside this subset may require the full project checkout.
Extract the whole directory. Verify checksums before opening or saving files.
From this directory on Linux run    sha256sum --check SHA256SUMS
The list covers every other file in this archive. No external binaries included.
""".encode()
    z=out/(name+'.zip')
    manifest=[]
    with zipfile.ZipFile(z,'w') as archive:
        def add(member,data):
            info=zipfile.ZipInfo(f'{name}/{member}',time.gmtime()[:6])
            info.external_attr=((0o100755 if member.endswith('.sh') else 0o100644)<<16)
            archive.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=5)
        for member,p in sorted(payload.items()):
            data=p if isinstance(p,bytes) else p.read_bytes()
            add(member,data)
            manifest.append(f'{sha(data)}  {member}\n')
        add('SHA256SUMS',''.join(manifest).encode())
    with zipfile.ZipFile(z) as archive:
        assert len(archive.namelist()) == len(set(archive.namelist())) == len(payload)+1
        assert archive.testzip() is None
        for entry in archive.namelist():
            path=PurePosixPath(entry)
            assert not path.is_absolute() and '..' not in path.parts, entry
    print(z,len(payload)+1,'files',z.stat().st_size,'bytes',flush=True)
    return z

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    out=args.out.resolve();out.mkdir(exist_ok=True,parents=True)
    assert not out.is_relative_to(DP)
    for required in (DP/'README.md',DP/'mechanical/README.md',DP/'review/README.md',out/'DP1-Source.png',out/'DP1-Review.pdf'):
        if not required.exists():raise FileNotFoundError(required)
    full=build(out,'Dual-Phase','dual-phase/**/* '+SUPPORT+CONTEXT)
    k=build(out,'KiCad','dual-phase/kicad/**/* dual-phase/package/extra_rules.py dual-phase/package/Warnings.csv')
    m=build(out,'FreeCAD','dual-phase/mechanical/**/*')
    deliverables=[out/'DP1-Review.pdf',out/'DP1-Source.png',full,k,m]
    (out/'DP1-SHA256SUMS.txt').write_text(''.join(f'{sha(p.read_bytes())}  {p.name}\n' for p in deliverables))

if __name__=='__main__':main()
