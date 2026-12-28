"""Regenerate or compare the inhibited C4 inverter and check KiCad's native output."""
import os
from argparse import ArgumentParser
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory
from time import monotonic

import behavior
import checks
import draw
import migration
import native
import schedule
import screens
from circuit import HERE
from module import build


def run(write):
    start=monotonic()
    with TemporaryDirectory() as d:
        version=check_output(["kicad-cli","version"],text=True,env=dict(os.environ,HOME=d)).strip()
    if not version.startswith('9.'):
        raise SystemExit("Use the KiCad 9 schematic and footprint libraries")
    if not __debug__:
        raise SystemExit("Assertions are required")
    build()
    draw.verify(draw.render(),write)
    with TemporaryDirectory() as d:
        board=native.parse(native.export(Path(d)))
    native.check_source(board)
    checks.verify(board)
    data={"Mutation.csv":checks.mutation_test(board)}
    for result in (schedule.assembly(board),screens.run(board),behavior.replay(board),migration.run()):
        assert not data.keys() & result.keys()
        data.update(result)
    for filename,content in data.items():
        target=HERE/filename
        if write:
            target.write_text(content,encoding="utf-8")
        assert target.read_bytes()==content.encode("utf-8"),filename
    assert set(data)=={p.name for p in HERE.glob("*.csv")}
    print(f"KiCad {version} ERC clean, {len(board.wires)} devices, {sum(map(len,board.wires.values()))} pins, {len(data)} schedules")
    print(f"{len(data['Mutation.csv'].splitlines())-1} rewires rejected, {len(data['Adverse.csv'].splitlines())-1} adverse cases, {monotonic()-start:.1f} s, HOLD")


if __name__=="__main__":
    ap=ArgumentParser(description=__doc__)
    action=ap.add_mutually_exclusive_group(required=True)
    action.add_argument("--write",action="store_true")
    action.add_argument("--check",action="store_true")
    run(ap.parse_args().write)
