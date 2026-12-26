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
consolidation/review/geometry.json l32/mechanical/source/syncfit.py
compact-kit/Packed.csv compact-kit/Deployed.csv compact-kit/model.py compact-kit/build.py compact-kit/Lands.csv
studies/source-wiring/loom.py studies/source-floorplan/models.py
studies/source-floorplan/Additions.FCStd studies/source-floorplan/Added.csv
housings/*/Assembly.FCStd housings/*/Inventory.csv housings/*/Parts.csv
l32/mechanical/source/base.py l32/mechanical/source/case.py l32/mechanical/source/dock.py
l32/mechanical/source/harness.py l32/mechanical/source/layout.py l32/mechanical/source/head.py
l32/mechanical/source/inverter.py l32/mechanical/source/bank.py
manufacturing/kit-hardware/spec.py
consolidation/tail/Tail.FCStd consolidation/interfaces/Carrier/Installed.step
consolidation/interfaces/Carrier/Installed.csv
consolidation/source-integration/Index.csv consolidation/source-integration/Pins.csv
firmware/kit/Pins.csv firmware/kit/topology.py firmware/kit/phase_hold.v
firmware/kit/README.md l32/clock/Profiles.csv l32/clock/phase.v
engineering/controls/*.h engineering/controls/current.c engineering/controls/monitor.c
engineering/controls/receive.c consolidation/phase/verify.py consolidation/phase/station_tb.sv
consolidation/phase/station.v consolidation/phase/parts.json consolidation/phase/station.lpf
consolidation/head/ClockHead.kicad_* consolidation/review/Nets.csv
studies/clock-validation/Budget.csv studies/safety-rails/Loads.csv
dual-phase/magnetics/**/* dual-phase/mechanical/Case.csv
dual-phase/sync/**/* dual-phase/analysis/stage.py dual-phase/analysis/power.py
"""
CONTEXT = """
dual-phase/mechanical/README.md dual-phase/review/README.md dual-phase/analysis/README.md
studies/thermal-design/README.md l32/thermal/Sources.csv studies/design-to-cost/hardware/Prices.csv
studies/source-floorplan/README.md studies/source-wiring/README.md compact-kit/README.md
studies/clock-validation/README.md studies/controls-integration/README.md
studies/apl90-mount/README.md studies/apl90-mount/Retention.csv
studies/kit-tolerances/README.md studies/shunt-selection/README.md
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
    name='DP2-'+kind
    print('Indexing',name,flush=True)
    src=files(input_patterns)
    payload={str(p.relative_to(ROOT)):p for p in src}
    for label in ('DP2-Review.pdf','DP2-Source.png'):
        if (out/label).exists():payload[label]=out/label
    entry={
        'Direct-Mount':"""Start with DP2-Review.pdf and direct-mount/README.md.
All new engineering files are under direct-mount/. Other directories are
selected historical dependencies. The earlier dual-phase files supply the
inherited electrical and timing models. Use the DP2 project pair in
direct-mount/kicad/ for this variant.""",
        'KiCad':"""Use KiCad 9 and its stock libraries. See direct-mount/kicad/README.md.
Open direct-mount/kicad/Power/Power.kicad_pro for the expanded card.
Open direct-mount/kicad/Control/Control.kicad_pro for the unchanged DP1 Control.
Keep each project directory together. The drawings/ directory includes
schematics, all copper layers and the Power mounting plot.
Use DP2-Direct-Mount for assembly files and full offline verification.""",
        'FreeCAD':"""Open direct-mount/mechanical/Source.FCStd in FreeCAD 1.0.
Toggle the Power, Supports and Cooling decks. Use Review.B2 in the spreadsheet
to spread the groups from 0 to 45 mm for inspection. Reset to 0 for measurement.
Packed and Deployed are the kit assemblies. Nest and review/Gauge.FCStd are
separate tooling studies. See direct-mount/mechanical/README.md and
direct-mount/review/README.md for limitations. Each native model has a STEP.
Use DP2-Direct-Mount for both PCB projects and offline verification."""
    }[kind]
    payload['00-OPEN.txt']=f"""MODULAR UPS   /   DP2   /   OFFLINE ENGINEERING REVIEW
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
    for required in (DP/'README.md',DP/'mechanical/README.md',DP/'review/README.md',out/'DP2-Source.png',out/'DP2-Review.pdf'):
        if not required.exists():raise FileNotFoundError(required)
    full=build(out,'Direct-Mount','direct-mount/**/* '+SUPPORT+CONTEXT)
    k=build(out,'KiCad','direct-mount/kicad/**/*')
    m=build(out,'FreeCAD','direct-mount/mechanical/**/* direct-mount/review/*.csv direct-mount/review/README.md direct-mount/review/Gauge.FCStd direct-mount/review/Gauge.step')
    deliverables=[out/'DP2-Review.pdf',out/'DP2-Source.png',full,k,m]
    (out/'DP2-SHA256SUMS.txt').write_text(''.join(f'{sha(p.read_bytes())}  {p.name}\n' for p in deliverables))

if __name__=='__main__':main()
