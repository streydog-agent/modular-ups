"""Compare the S4/R1 fit fixtures to the original electrical revision, without changing it."""
import argparse
import csv
from hashlib import sha256
import io
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from station_catalog import FAMILIES

REV = "d6ce2fb3622350455bbe7709ee9eb83b5bb525a4"
FILES = (
    ("distribution/SharedStation/Parts", "Ref Package Units_per_station Candidate_MPN Role"),
    ("distribution/Assembly/Population", "Project Ref Compact_new Reason"),
    ("distribution/Pins", "ref value dnp"),
    ("interfaces/Envelopes", "Assembly Ref L_mm W_mm H_mm Function"),
)


def project(source, fields):
    raw = subprocess.check_output(["git", "show", f"{REV}:electronics/{source}.csv"], cwd=HERE)
    rows = csv.DictReader(io.StringIO(raw.decode()))
    name = source.split("/")[-1]
    out = io.StringIO()
    writer = csv.DictWriter(out, fields.split(), extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    roots = {}
    for r in rows:
        if name == "Population" and r["Project"] not in FAMILIES:
            continue
        if name == "Pins":
            if r["project"] != "SharedStation" or r["sheet"] != "SharedStation.kicad_sch":
                continue
            pair = r["value"], r["dnp"]
            if r["ref"] in roots:
                assert roots[r["ref"]] == pair
                continue
            roots[r["ref"]] = pair
        if name == "Envelopes":
            if r["Assembly"] not in FAMILIES or float(r["Compact_qty"]) <= 0:
                continue
            if not r["Ref"].startswith("INT"):
                r["Function"] = ""
        writer.writerow(r)
    return HERE / (name + ".csv"), out.getvalue().encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    for dest, blob in [project(*entry) for entry in FILES]:
        if args.write:
            dest.write_bytes(blob)
        if dest.read_bytes() != blob:
            raise SystemExit(f"Historical input differs from {REV} in {dest}")
        print(sha256(blob).hexdigest(), dest.name)
