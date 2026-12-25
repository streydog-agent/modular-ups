"""Reproducible synthetic transitions and single-proof removals."""
import csv
from dataclasses import replace
from pathlib import Path
from supervisor import Basis, Evidence, Kit, LINE, ROUTES, State, advance, required

ROOT = Path(__file__).resolve().parent
NORMAL = "COLD_PROOF RESET ARM TAIL DC_CHECK DC_READY WAIT AC_STABLE LOCAL_RESET CLOSED SAMPLE"
RECOVER = "INSPECT DECAY DEAD COLD_PROOF RESET"
KITS = (Kit.COMPACT, Kit.UPGRADE)


def snapshot(s, event):
    """Construct deliberately ideal review records. No relation to actual measurements."""
    upgrade = s.kit == Kit.UPGRADE
    ac = s.phase in LINE
    proofs = required(s, event) if (s.phase, event) in ROUTES else frozenset()
    if ac:
        proofs |= {"waveform_in_window"}
    return Evidence(proofs=proofs, code=s.kit.value, blank=not upgrade, pod=upgrade,
                    session=s.session + (event == "COLD_PROOF"), cap_mf=145 if upgrade else 45,
                    leakage_ma=0.8, elapsed_ms=1200 if event == "WAIT" else 5000,
                    stable_ms=1500, pulse_age_ms=15, status_age_ms=190, upstream_ac=ac,
                    current_ma=8, hold_ms=250, contact_ms=90, local_v=0.4)


def nominal(kit, sequence=NORMAL):
    s = State(kit, Basis.HYPOTHESIS)
    for event in sequence.split():
        x = snapshot(s, event)
        new, why = advance(s, event, x)
        if why:
            raise ValueError((kit, event, why))
        yield s, event, x, new
        s = new


def crosscheck():
    directory = ROOT.parent / "electrical"
    with (directory / "verification/interfaces.csv").open() as src:
        interfaces = {row["KiCad project"]: row for row in csv.DictReader(src)}
    with (directory / "population.csv").open() as src:
        population = {row["Ref"]: row for row in csv.DictReader(src)}
    for k, variant, count, model in (
            (Kit.COMPACT, "Schematic", 6, "NTS-450-148"),
            (Kit.UPGRADE, "Upgrade", 20, "NTS-1700-148"),
            (Kit.FIXTURE, "Instrument", 0, "absent")):
        row = interfaces[k.value]
        if (row["Inverter candidate"], int(row["Bank elements"]), row["Topology checks"]) != (
                model, count, "PASS"):
            raise ValueError(k)
        for ref in "JP401 JP601 JP602 K8104 S3401 JP3401 R8924 R8925 R8926 C3601".split():
            present = ((ref.startswith("R") and k == Kit.FIXTURE)
                       or (ref == "C3601" and k == Kit.UPGRADE))
            if population[ref][variant] != ("review" if present else "omit"):
                raise ValueError((k, ref))


def write(name, header, records):
    with (ROOT / name).open("w", newline="") as dst:
        writer = csv.writer(dst, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(records)
    print(f"{name}   {len(records)} rows")


def main():
    crosscheck()
    traces, faults, guards = [], [], []

    def record(case, state, event, x, expected):
        new, why = advance(state, event, x)
        if new.phase != expected or bool(why) != (expected == "TRIPPED"):
            raise ValueError((state, event, why, expected))
        traces.append([state.kit.value, state.basis.value, case, state.phase, event,
                       new.phase, new.session, new.attempt, why, new.first_fault, 0, "NO"])
        return new

    for k in Kit:
        record("population hold", State(k), "COLD_PROOF", snapshot(State(k), "COLD_PROOF"),
               "TRIPPED")
    for k in KITS:
        for phase, event in sorted(ROUTES):
            s = State(k, Basis.HYPOTHESIS, phase, session=1)
            x = snapshot(s, event)
            dest, why = advance(s, event, x)
            if why or dest.phase != ROUTES[phase, event][0]:
                raise ValueError((phase, event, why))
            guards.append([k.value, phase, event, dest.phase, " ".join(sorted(x.proofs))])
            for missing in sorted(x.proofs):
                result, why = advance(s, event, replace(x, proofs=x.proofs - {missing}))
                if result.phase != "TRIPPED" or not why:
                    raise ValueError((k, phase, event, missing))
                faults.append([k.value, phase, event, missing, result.phase, why, 0, "NO"])
        for case, seq in (("empty", "EMPTY_PROOF COLD_RECHECK"),
                          ("orderly stop", NORMAL + " STOP DECAY DEAD")):
            for s, event, x, dest in nominal(k, seq):
                record(case, s, event, x, dest.phase)
        for s, event, x, dest in nominal(k):
            record("restart study", s, event, x, dest.phase)
        lost = replace(snapshot(dest, "SAMPLE"), pulse_age_ms=40)
        s = record("watchdog expiry", dest, "SAMPLE", lost, "TRIPPED")
        for volts in (49, 50, 51):
            s = record(f"upstream recovery at {volts} V DC assumed", s, "INSPECT",
                       replace(snapshot(s, "INSPECT"), upstream_ac=True), "TRIPPED")
        for event in RECOVER.split():
            s = record("inspected and cold again", s, event, snapshot(s, event),
                       ROUTES[s.phase, event][0])
        cold = State(k, Basis.HYPOTHESIS)
        for label, change in (("wrong pod", {"pod": k == Kit.COMPACT}),
                              ("wrong blank", {"blank": k == Kit.UPGRADE})):
            record(label, cold, "COLD_PROOF", replace(snapshot(cold, "COLD_PROOF"), **change),
                   "TRIPPED")
        for event in ("EXCHANGE", "UNLOCK", "REORDER", "RESET"):
            record("live request denied", dest, event, Evidence(), "TRIPPED")
    write("Transitions.csv", ["Kit", "Basis", "Scenario", "From", "Event", "To", "Session",
                              "Attempt", "Rejection", "First fault", "Released W", "Unlock"], traces)
    write("Guards.csv", ["Synthetic kit", "From", "Event", "To", "Positive proofs at boundary"],
          guards)
    write("Injections.csv", ["Synthetic kit", "From", "Event", "Withdrawn proof", "Result",
                             "Cause", "Released W", "Unlock"], faults)


if __name__ == "__main__":
    main()
