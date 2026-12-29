"""Reverse the six permitted footprint-name substitutions and compare the owner freeze."""
import csv
import io
from pathlib import Path
import subprocess
import tarfile


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "electronics/Control"
FREEZE = "7abdb79ac80eb8f229a7bb1286c9587209930d1a"
WIRES = {"J6815", "J6816"}
RELAYS = {"K2601", "K2602", "K90070", "K90071"}
LANDS = {
    "C1:Wire18": ("WireHands:SolderWirePad_1x01_SMD_1x2mm", WIRES),
    "C2:VO14642AABTR": ("Package_DIP:SMDIP-6_W7.62mm", RELAYS),
}


def check():
    files = ["*.kicad_sch", "Control.kicad_sym", "BOM.csv", "Netlist.csv",
             "Pinout.csv", "Endpoints.csv", "MCU.csv", "FPGA.csv"]
    original = subprocess.check_output(
        ["git", "archive", FREEZE, "--", *["electronics/Control/"+s for s in files]],
        cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(original)) as data:
        frozen = {Path(e.name).name: data.extractfile(e).read() for e in data if e.isfile()}
    assert len(frozen) == 24
    assert {p.name for p in SOURCE.glob("*.kicad_sch")} == {
        n for n in frozen if n.endswith(".kicad_sch")}
    for name, prior in frozen.items():
        actual = (SOURCE/name).read_bytes()
        for new, (old, refs) in LANDS.items():
            n = len(refs)
            required = {"Netlist.csv": n, "Pinout.csv": n*(6 if refs == RELAYS else 1),
                        "BOM.csv": n if refs == RELAYS else 0,
                        "Load.kicad_sch" if refs == RELAYS else "Secondary.kicad_sch": n}
            assert actual.count(new.encode()) == required.get(name, 0), (new, name)
            actual = actual.replace(new.encode(), old.encode())
        assert actual == prior, ("Differences outside approved land substitutions", name)
    with (SOURCE/"Netlist.csv").open() as f:
        current = list(csv.DictReader(f))
    assert len(current) == 455
    for lid, (_, refs) in LANDS.items():
        assert {p["Ref"] for p in current if p["Footprint"] == lid} == refs
    assert {p["Ref"] for p in current if p["Footprint"] == "C2:RGX0011A"} == {"U740", "U750"}
    print("17 native sheets, symbols and six registers match", FREEZE, "after six land substitutions.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Python assertions required")
    check()
