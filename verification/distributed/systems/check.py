"""A1 functional allocation and prerequisite replay. No timing or safety credit."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = "26fc20b35c18c2f14d08493c9752dbcb4cdce60b"
SOURCES = {
    "H": "head/results/HeadLines.csv",
    "A": "distribution/Assembly/Handoff.csv",
    "T": "distribution/Assembly/Trunk.csv",
    "S": "distribution/Assembly/StartPair.csv",
    "X": "distribution/Assembly/changes.csv",
    "C": "Control/Endpoints.csv",
    "P": "Power/Endpoints.csv",
    "K": "Carrier/Pads.csv",
    "D": "ClockHead/Leads.csv",
    "L": "Tail/parts.csv",
    "M": "Supervisor/Pins.csv",
    "N": "distribution/Pins.csv",
}


def records(source):
    return list(csv.DictReader(StringIO(source)))


def evidence(historical):
    def read(path):
        if historical:
            return subprocess.check_output(["git", "show", f"{BASE}:{path}"], cwd=ROOT, text=True)
        return (ROOT / path).read_text(encoding="utf-8")

    # Pin the ordering because row ranges refer to the inhibited reference.
    rows, digest, units, refs = {}, sha256(), Counter(), set()
    for code, name in SOURCES.items():
        for i, row in enumerate(records(read("electronics/" + name)), 2):
            if code == "M" and not (row["reference"] == "U2202" or row["reference"].startswith("J")):
                continue
            if code == "N" and row["ref"] not in {"J93011", "J9106", "J9601"}:
                continue
            if code == "H":
                units[row["Function"]] += int(row["Units"])
                for ref in row["Refs"].split():
                    key = row["Project"], ref
                    assert key not in refs, key
                    refs.add(key)
                row = {k: row[k] for k in ("Project", "Refs", "Function", "Units", "Part")}
            key = f"{code}{i}"
            rows[key] = row
            digest.update(f"{key} {tuple(row.items())}\n".encode())
    assert digest.hexdigest() == "aa1522be8eb1ac87ddbe62f7642562b34dc1065e2979c99321dd35ff72c6534a", (
        "A1 reference rows changed. Reconcile the new endpoints separately. "
        "Use --historical only for the frozen 26fc20b study.")
    summary = {r["Scope"]: int(r["Units"]) for r in records(read("electronics/head/results/HeadUses.csv"))}
    assert summary.pop("total") == sum(units.values()) == 1545 and units == summary

    # Cross-check both directions of the actual board-to-board mating table.
    def pairs(code, side, peer):
        return {(r[side], r["Net"], r["Mate"].removeprefix(peer + "."),
                 r["Remote_net"], r["Link"]) for key, r in rows.items()
                if key[0] == code and r["Mate"].startswith(peer + ".")}

    forward = pairs("C", "Control", "Power")
    reverse = pairs("P", "Power", "Control")
    assert len(forward) == 12 and forward == {(c, cn, p, pn, link) for p, pn, c, cn, link in reverse}
    return rows, read


def allocate(rows):
    allocation = records((HERE / "Allocation.csv").read_text())
    names = {r["Function"] for r in allocation}
    assert len(names) == len(allocation)
    assert {"Raw release", "Keepalive", "Cap role", "Outlet isolation"} <= names
    assigned = {}
    for row in allocation:
        assert None not in row and all(row.values()) and re.fullmatch(r"[ABC]\d #1\d\d", row["Owner"]), row
        assert row["Action"] in {"move", "retain", "remove", "add"}, row
        if row["Action"] == "remove":
            assert all(row[k] == "absent" for k in ("Off", "Wake", "Run", "Fault")), row
        if row["Rows"] == "NEW":
            assert row["Action"] == "add"
            continue
        for token in row["Rows"].split():
            lo, _, hi = token[1:].partition("-")
            assert int(lo) <= int(hi or lo)
            for i in range(int(lo), int(hi or lo) + 1):
                key = token[0] + str(i)
                assert key in rows and key not in assigned, (key, row["Function"])
                assigned[key] = row
    assert rows.keys() == assigned.keys(), rows.keys() - assigned.keys()
    return allocation, assigned


def inherited_conflicts(rows, read):
    # Tie each old obstacle to the actual receivers, producers and population.
    controls = {r["Ref"]: dict(p.split("=", 1) for p in r["Pin_nets"].split())
                for r in records(read("electronics/Control/Netlist.csv"))
                if r["Ref"] in {"U1801", "U1802", "U1808", "U707"}}
    tee = {r["Pin"]: r["Net"] for r in records(read("electronics/interfaces/Pins.csv"))
           if r["Assembly"] == "Tee" and r["Ref"] == "U90094"}
    omitted = {(r["Project"], r["Ref"]) for r in records(read(
        "electronics/distribution/Assembly/Population.csv")) if r["Compact_new"] == "0"}
    assert [tee[k] for k in "1364"] == ["RET_PG", "OVPG_A", "OVPG_B", "RET_OK"]
    assert {("Tee", x) for x in ("U90088", "U90091", "F90010", "F90011")} <= omitted
    assert {("Control", x) for x in ("JP602", "R535", "R546", "R8405", "R8408")} <= omitted
    assert [controls["U1801"][k] for k in "3456"] == ["CLK_RX", "PGND", "PGND", "PGND"]
    assert controls["U707"]["2"] == "PGND" and rows["C25"]["Net"] == "CANL"
    assert rows["C72"]["Mate"] == "SharedStation.U97320.13"
    assert controls["U1808"]["3"] == rows["C72"]["Net"] == "COLD_CLEAR"
    assert controls["U1808"]["4"] == controls["U1802"]["47"] == "TAP_PARK"
    assert rows["A68"]["Net"] == "PX_DATA" and "framed" in rows["A68"]["Requirement"]
    assert rows["C81"]["Net"] == "CLK_RX" and rows["C78"]["Net"] == "CLK_OK"
    rtl = read("firmware/consolidated/control.v")
    for signal, dependency in (("POWER_OK", "RET_OK"), ("HARD_OK", "TAP_PARK"), ("CLK_OK", "UVLO_D")):
        assert re.search(rf"assign\s+{signal}\s*=[^;]*\b{dependency}\b", rtl), signal


def reachable(graph, inputs):
    """AND prerequisites, starting dark. An unsupported cycle cannot seed itself."""
    seen = set(inputs)
    while True:
        new = {k for k, deps in graph.items() if deps <= seen} - seen
        if not new:
            return seen
        seen |= new


def replay():
    facts = records((HERE / "Dependencies.csv").read_text())
    graph = {r["Effect"]: set(r["Requires"].split()) for r in facts}
    assert len(graph) == len(facts) and all(all(r.values()) for r in facts)
    externals = set.union(*graph.values()) - graph.keys()
    assert all(x.startswith("?") for x in externals), externals
    shut = {"?fault_or_loss", "?local_veto", "?all_source_cuts", "?local_cuts",
            "?stored_margin", "?actual_zero", "?island_discharge", "?rebound"}
    start = externals - shut
    nominal, stopped = reachable(graph, start), reachable(graph, shut)
    assert "outlet" in nominal and "cold_locked" in stopped
    assert not nominal & stopped
    assert graph.keys() <= nominal | stopped
    assert not reachable(graph, set())

    # Every hypothetical observation must block its dependent path if absent.
    for lost in externals:
        goal, inputs = ("cold_locked", shut) if lost in shut else ("outlet", start)
        assert goal not in reachable(graph, inputs - {lost}), lost

    reset = reachable(graph, start - {"?station_code", "?fpga", "?end_code", "?end_supply", "?keepalive"})
    assert {"logic", "return", "end_id"} <= reset
    assert not reset & {"proof", "leader", "clk_rx", "pilot_grant", "front", "bank", "outlet"}
    print("Reset + dark end: hardware wake only. No driver, pilot or load.")
    for missing, last, denied in [
        ("?end_supply", "bank", "end_bias"), ("?fresh_end", "end_bias", "transfer"),
        ("?feedback", "uvlo", "pilot"), ("?p2_continuity", "logic", "leader"),
        ("?passive_end", "logic", "leader"), ("?one_key", "logic", "leader"),
        ("?all_stations", "logic", "leader"), ("?dead_proof", "dc_main", "outlet"),
        ("?local_cuts", "station_trip", "extinct"), ("?rebound", "extinct", "cold_locked"),
    ]:
        inputs = shut if missing in shut else start
        result = reachable(graph, inputs - {missing})
        assert last in result and denied not in result, missing

    # Reinsert a single bad design dependency at a time, retaining the other proofs.
    for target, extra in [
        ("raw", "logic"), ("post", "proof"), ("return", "power_ok"), ("pilot_grant", "measurement"),
        ("end_id", "end_bias"), ("permits", "guard"), ("uvlo", "clk_ok"), ("end_bias", "dc_main"),
        ("return", "retired_OVPG_A_B"), ("proof", "PX2_frame"),
        ("clk_rx", "receive_only_U1801"),
    ]:
        amended = {**graph, target: graph[target] | {extra}}
        result = reachable(amended, start)
        assert target not in result and "outlet" not in result, (target, extra)
        print(f"Rejected {target} requiring {extra}")
    print(f"{len(graph)} effects, {len(externals)} missing-input cases. "
          "Structural replay only. Installed power authority remains zero.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical", action="store_true", help="read old circuits from Git at 26fc20b")
    parser.add_argument("--trace", action="store_true", help="emit per-source reconciliation as CSV")
    args = parser.parse_args()
    rows, read = evidence(args.historical)
    allocation, assigned = allocate(rows)
    inherited_conflicts(rows, read)
    if args.trace:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(["Source", "Record", "Original", *allocation[0]])
        for key, record in rows.items():
            trace = " ".join(f"{k}={v}" for k, v in record.items())
            writer.writerow([SOURCES[key[0]], key[1:], trace, *assigned[key].values()])
        return
    print(f"{BASE[:7]} reference. {len(allocation)} functions, {len(rows)} unique assignments, "
          "1545 head units and 12 reciprocal board links.")
    replay()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    main()
