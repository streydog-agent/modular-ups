"""Partition fitted, manually installed and excluded sites. Check both faces and pin 1."""
from collections import Counter, defaultdict
import math
import os
from pathlib import Path
import re
import shutil

import pcbnew as k

from freeze import ROOT, DNP, read_csv, write_csv, require_failure
from preflight import dimensions, local, match

KIT = {"Power": 3, "Control": 3, "Inverter": 1}
THROUGH = set("C502 C9652 C9653 C9654 D501 K402 K501 L501 L502 U9652".split())
CHASSIS = set("R414 R415 R503 R504".split())
EXPECTED = {
    "Power": {"SMT": 218, "Through-hole": 10, "Chassis": 4, "DNP": 8,
              "Mount": 4, "Wire": 39, "Probe": 9},
    "Control": {"SMT": 267, "DNP": 7, "Mount": 4, "Wire": 65, "Probe": 116},
    "Inverter": {"SMT": 5, "Mount": 4, "Wire": 13, "Target": 2}
}
CAUTIONS = {
    "DNP": "Keep open and free of paste. Reject bridges.",
    "Through-hole": "Manual fit after reflow. Confirm finished bore, orientation and retention.",
    "Chassis": "Body off board. Wire ends only. Verify insulation and thermal mounting.",
    "Wire": "Single formed joint. No paste. Confirm gauge, tinning and strain relief.",
    "Probe": "Bare test land. Keep accessible. No installed part.",
    "Target": "Bare rear target. No paste, wire or component.",
    "Mount": "Unplated mounting hole. Hardware under mechanical control."
}


def natural(ref):
    m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
    return m[1], int(m[2])


def classify(name, ref, row, joints):
    if row["Population"] == "FIT":
        return "Through-hole" if name == "Power" and ref in THROUGH else "SMT"
    if row["Population"] == "DNP":
        return "DNP"
    if row["Population"] == "CHASSIS":
        assert name == "Power" and ref in CHASSIS
        return "Chassis"
    if ref.startswith("H"):
        return "Mount"
    assert row["Population"] == "LAND"
    if name == "Inverter" and ref in {"J9191", "J9192"}:
        return "Target"
    if ref in joints:
        return "Wire"
    assert ref.startswith("TP"), ref
    return "Probe"


def pins_one(name, fp, row, pos, library):
    """Rotate the unplaced library pin independently, including B.Cu reflection."""
    lib, part = row["Footprint"].split(":")
    if row["Footprint"] not in library:
        folder = ROOT/"physical"/name/(lib+".pretty")
        if not folder.is_dir():
            assert name == "Inverter"
            folder = (ROOT/"electronics/Inverter" if lib == "C4" else
                      Path(os.getenv("KICAD9_FOOTPRINT_DIR", "/usr/share/kicad/footprints")))/(lib+".pretty")
        original = k.FootprintLoad(str(folder), part)
        assert original
        library[row["Footprint"]] = [(p.GetPosition().x/1e6, p.GetPosition().y/1e6)
                                     for p in original.Pads() if p.GetNumber() == "1"]
    angle = math.radians(float(row["Rotation_deg"]))
    c, s = round(math.cos(angle)), round(math.sin(angle))
    expected = []
    for u, v in library[row["Footprint"]]:
        if row["Side"] == "B":
            v = -v
        expected.append((round(float(row["X_mm"])+c*u+s*v, 6), round(float(row["Y_mm"])-s*u+c*v, 6)))
    actual = [pos(p.GetPosition()) for p in fp.Pads() if p.GetNumber() == "1"]
    assert expected and sorted(actual) == sorted(expected), (row["Ref"], expected, actual)
    return actual


def position(r, raw):
    assert r["Ref"] == raw["Ref"] and raw["Val"] == r["Value"]
    assert raw["Package"] == r["Footprint"].split(":")[1]
    assert raw["Side"] == ("top" if r["Side"] == "F" else "bottom")
    assert (float(raw["PosX"]), -float(raw["PosY"]), float(raw["Rot"])) == (
        float(r["X_mm"]), float(r["Y_mm"]), float(r["Rotation_deg"])), r["Ref"]


def table(rows, folder, keys, output):
    header = keys.split()
    write_csv(folder/output, header, ([r[k] for k in header] for r in rows))


def validate_machine(folder, sites):
    smt = {r["Ref"]: r for r in sites if r["Operation"] == "SMT"}
    cpl = read_csv(folder/"SMT-CPL.csv")
    parts = read_csv(folder/"SMT-BOM.csv")
    match(smt.keys(), (r["Designator"] for r in cpl), "placement list")
    match(smt.keys(), (ref for p in parts for ref in p["Designator"].split(",")), "SMT bill")
    for p in parts:
        assert len(p["Designator"].split(",")) == int(p["Quantity"])
        for ref in p["Designator"].split(","):
            r = smt[ref]
            assert (p["Comment"], p["Footprint"], p["Manufacturer Part Number"]) == (
                r["Value"], r["Footprint"].split(":")[1], r["MPN"])
    for p in cpl:
        r = smt[p["Designator"]]
        assert p["Layer"] == ("Top" if r["Side"] == "F" else "Bottom")
        assert (float(p["Mid X"]), -float(p["Mid Y"]), float(p["Rotation"])) == (
            float(r["X_mm"]), float(r["Y_mm"]), float(r["Rotation_deg"]) % 360)


def build(name, board, live, folder, raw):
    folder.mkdir(parents=True, exist_ok=True)
    src = ROOT/"physical"/name
    ledger = sorted(read_csv(src/"Assembly.csv"), key=lambda r: natural(r["Ref"]))
    bom = {r["Ref"]: r for r in read_csv(ROOT/"electronics"/name/"BOM.csv")}
    terminals = read_csv(src/"Terminals.csv")
    joints = {t["Ref"] for t in terminals}
    native = read_csv(raw/"Placement.csv")
    placement = {p["Ref"]: p for p in native}
    assert len(native) == len(placement)
    assert set(placement) == {r["Ref"] for r in ledger if r["Population"] == "FIT"}
    assert {r["Ref"] for r in ledger if r["Population"] == "DNP"} == DNP[name]
    if name == "Power":
        assert set(placement) | CHASSIS == set(bom)
    elif name == "Control":
        assert set(placement) == set(bom)
    else:
        assert set(placement) == {r for r, v in bom.items() if v["Footprint"] and v["Population"] == "FIT"}
    pos = local(board)
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    match(fps.keys(), (r["Ref"] for r in ledger), "ledger")
    assert len(fps) == len(board.GetFootprints())
    _, refs, pins = live
    on_board = {r for r, v in refs.items() if "exclude_from_board" not in v}
    assert set(fps) & set(refs) == on_board
    sites, orientation, cpl, padlog, lands = [], [], [], [], {}
    order, library = defaultdict(list), {}
    observed = {}
    for row in ledger:
        ref = row["Ref"]
        fp = fps[ref]
        op = classify(name, ref, row, joints)
        side = row["Side"]
        assert (fp.GetValue(), fp.GetFPIDAsString()) == (row["Value"], row["Footprint"]), ref
        assert fp.IsDNP() == (op == "DNP")
        assert fp.IsExcludedFromPosFiles() == (ref not in placement)
        assert fp.IsFlipped() == (side == "B")
        assert fp.GetOrientationDegrees() == float(row["Rotation_deg"])
        assert pos(fp.GetPosition()) == (float(row["X_mm"]), float(row["Y_mm"])), ref
        if ref in refs:
            c = refs[ref]
            assert (row["Value"], row["Footprint"]) == (c["Value"], c["Footprint"]), ref
            assert row["Population"] == c.get("Population", row["Population"])
        if op in ("SMT", "Through-hole", "Chassis"):
            assert row["MPN"] and row["MPN"] == refs[ref]["MPN"] == bom[ref]["Candidate_MPN"]
            assert bom[ref]["State"] == "HOLD" and int(bom[ref]["Kit"]) == KIT[name]
        note = CAUTIONS.get(op, "")
        if name == "Inverter" and ref == "W8":
            note = "20 AWG stop-chain toe on nominal 24 AWG land. Form and pull qualification open."
        elif ref == "R415":
            note = "5.6 ohm RH050 chassis load. RH025_Wire denotes two lead ends only."
        elif ref in {"D501", "D506"}:
            note = "Cathode tab at L_IN on 2. Both anodes to PGND. Insulate live tab."
        elif ref in {"R591", "R592"}:
            note = "1 milliohm R part. Force 1,4 and sense 2,3. Ignore K suffix in library name."
        elif ref in {"R502", "R9670"}:
            note = "WSK Kelvin part. Force 1,3 and sense 2,4. Match distinct end geometry."
        elif ref == "K501":
            note = "Two positive 1 and two switched 2 terminals. Coil +3 and -4. Keep underside clear."
        elif ref in {"U740", "U750"}:
            note = "Three mask-defined bars. Nine centre stencil slots and eight perimeter windows."
        elif ref == "U9122":
            note = "Pin 1 LOAD_EN at LED dot. Pin 2 LOAD_RET. Isolated RC2 at 3 and RC1 at 4."
        if ref in placement:
            p = placement[ref]
            position(row, p)
            ones = pins_one(name, fp, row, pos, library)
            for x, y in ones:
                orientation.append((ref, side, row["Rotation_deg"], x, y, pins[ref, "1"][0],
                                    pins[ref, "1"][1], note))
            if op == "SMT":
                cpl.append((ref, p["PosX"], p["PosY"], p["Side"].title(), float(p["Rot"]) % 360))
                order[row["Value"], p["Package"], row["MPN"]].append(ref)
        sites.append(row | {"Operation": op, "Per_board": int(op in ("SMT", "Through-hole")),
                            "Per_kit": KIT[name] if op in ("SMT", "Through-hole", "Chassis") else 0,
                            "Note": note, "State": "HOLD"})
        for pad in fp.Pads():
            number = pad.GetNumber()
            if not number:
                continue
            xy = pos(pad.GetPosition())
            wh = dimensions(pad)
            net = pad.GetNetname()
            key = ref, number
            if ref in on_board:
                assert pins[key][0] == net, (key, net, pins[key])
                observed[key] = net
            if ref in joints:
                assert key not in lands
                lands[key] = (side, net if name == "Power" else net.rsplit("/", 1)[-1], *xy, *wh)
            padlog.append((ref, number, net, side, *xy, *wh, op))
    assert observed == {p: v[0] for p, v in pins.items() if p[0] in on_board}
    assert Counter(r["Operation"] for r in sites) == EXPECTED[name]
    assert Counter(r["Side"] for r in sites if r["Operation"] == "SMT") == {
        "Power": {"F": 72, "B": 146}, "Control": {"F": 267}, "Inverter": {"F": 5}}[name]
    assert len(lands) == len(terminals)
    for t in terminals:
        assert lands.pop((t["Ref"], t["Pin"])) == (
            t["Side"], t["Net"], *(float(t[field]) for field in ("X_mm", "Y_mm", "Width_mm", "Height_mm"))), t
    by_ref = {r["Ref"]: r for r in sites}
    hand = [t | {"Operation": by_ref[t["Ref"]]["Operation"]} for t in terminals
            if by_ref[t["Ref"]]["Operation"] != "Target"]
    assert len(hand) == {"Control": 71, "Power": 47, "Inverter": 13}[name]
    assert all(t["Operation"] in {"Chassis", "Wire"} for t in hand)
    table(hand, folder, "Ref Pin Net Side X_mm Y_mm Width_mm Height_mm Operation", "Hand-joints.csv")
    header = ("Ref Operation Side X_mm Y_mm Rotation_deg Value MPN Footprint Population "
              "Per_board Per_kit Note State")
    table(sites, folder, header, "All-sites.csv")
    table([s for s in sites if s["Operation"] in ("Through-hole", "Chassis")], folder, header, "Hand-fit.csv")
    table([s for s in sites if s["Operation"] in ("DNP", "Wire", "Probe", "Target", "Mount")],
          folder, header, "Open-and-excluded.csv")
    write_csv(folder/"Pad-map.csv", "Ref Pin Net Side X_mm Y_mm Width_mm Height_mm Operation", sorted(padlog))
    assert len(orientation) == len(placement) + int(name == "Power")
    write_csv(folder/"Pin-1.csv", "Ref Side Rotation_deg Pad1_X_mm Pad1_Y_mm Net Function Note", orientation)
    write_csv(folder/"SMT-BOM.csv",
              ["Comment", "Designator", "Footprint", "Manufacturer Part Number", "Quantity"],
              ((value, ",".join(items), fp, mpn, len(items)) for (value, fp, mpn), items in order.items()))
    write_csv(folder/"SMT-CPL.csv", ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"], cpl)
    validate_machine(folder, sites)
    ref = cpl[0][0]
    r = next(r for r in ledger if r["Ref"] == ref)
    require_failure(lambda: position(r, placement[ref] | {"Rot": "31"}), "wrong rotation")
    require_failure(lambda: position(r, placement[ref] | {"Side": "reversed"}), "wrong face")
    for file in (src/"Terminals.csv", src/"Assembly.csv", src/"Polarity.csv", src/"Harness.csv"):
        if file.exists():
            shutil.copyfile(file, folder/file.name)
    if name in ("Power", "Control"):
        shutil.copyfile(ROOT/"physical/Power/Pairs.csv", folder/"Pairs.csv")
    return sites
