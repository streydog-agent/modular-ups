"""Reproduce A2 source, converter, launch and return screens. All cases are inhibited."""
import argparse
import csv
import io
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
V = ROOT / "verification"
ETA = 0.80  # separate trials for the regulated loads and for the isolated main module
COMMON, AUX = .080, .053 + .020  # post to split, then TPS26630 + all other branch impedance
GUARD, AFTER, PRE = .050, .002, .001  # measured BREF and eFuse bias, then upstream allowance
CAP = .0027 * 2


def read(file):
    with file.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


# Use actual stationary load rows (one unit, not the three-unit total).
demand = {row["load"]: row for row in read(V / "shared/Demand.csv")}
feeders = {(r["case"], r["rail"]): float(r["each_station_W"])
           for r in read(V / "shared/Feeders.csv")}


def load(rail, *names):
    return sum(float(demand[name][rail]) for name in names)


def stage(state, leader, witness=False):
    fan = load("SYS12", "Fan")
    coils = load("SYS12", "Coils and drivers")
    other = load("SYS12", "Other station actuators RFQ")
    assert math.isclose(feeders["pickup", "SYS12"], feeders["run", "SYS12"] + fan * 2 + coils)
    direct = feeders["run", "SYS12"] - fan - coils - other
    levels = {  # fan, U404, other actuators, gate (port and tee allowances active from idle)
        "idle": (0, 0, 0, 0), "fan_start": (3, 0, 0, 0), "pickup": (1, 2, 1, 1),
        "run": (1, 1, 1, 1), "overlap": (3, 2, 1, 1), "stall": (3, 1, 1, 1),
    }
    f, c, a, g = levels[state]
    direct += f * fan + c * coils + a * other
    # Replace the old U707 and head clock bus power. Keep the 0.4 W dead-test reserve.
    p5 = feeders["run", "SYS5"] - load("SYS5", "CAN_5V") + .050 + .020  # ISO6742F + end switches
    p3 = feeders["run", "SYS3V3"] + .050
    gate = feeders["run", "SYS10V5"] * g
    if leader:
        direct += load("SYS12", "DOCK12", "HEALTH12")
        p5 += load("SYS5", "RUN5_A", "RUN5_B", "DOCK12", "HEALTH12")
        p3 += load("SYS3V3", "CLK_RAW")
    # 5 V isolated comms. Stress rows use loaded/dynamic clock and DC dominant CAN.
    iso_a = (.162 if leader else .0045) + .0734 + 5.29 / (110 * .99)
    if witness:
        iso_a += .020 if leader else .010
    iso_in = 12 * .030 + 5.29 * iso_a / .70
    secondary = direct + iso_in + (p5 + p3 + gate) / ETA
    return direct, p5, p3, gate, iso_a, iso_in, secondary


def post(volts, secondary, main=0, common=COMMON, eta=ETA):
    """Solve Vmodule = Vpost - Rcommon * Itotal - Raux * Iaux for a constant power load."""
    available = volts - common * (main + GUARD + AFTER + PRE)
    power = secondary / eta
    disc = available**2 - 4 * (common + AUX) * power
    if disc < 0 or available <= 0:
        raise ValueError("no static solution")
    pin = (available + math.sqrt(disc)) / 2
    aux = power / pin
    total = main + GUARD + AFTER + PRE + aux
    loss = common * total**2 + AUX * aux**2
    assert math.isclose(volts * total, power + loss + (main + GUARD + AFTER + PRE) * (pin + AUX * aux))
    return pin, aux, total, loss


def stages():
    yield ("role", "state", "post_V", "R401_A_trial", "12_direct_W", "5_W", "3V3_W",
           "gate_W", "ISO5_A", "ISO12_in_W", "12_total_W", "12_A", "module_in_V",
           "module_in_A", "post_A", "post_W", "path_loss_W", "module_loss_W",
           "converter_screen", "permission")
    for lead in (False, True):
        values = {s: stage(s, lead)
                  for s in ("idle", "fan_start", "pickup", "run", "overlap", "stall")}
        for state, loads in values.items():
            for volts in ((11, 18, 24, 29.2) if state in ("pickup", "run", "overlap") else (24,)):
                main = 9 if state in ("run", "stall") else 0
                w = loads[-1]
                pin, aux, total, loss = post(volts, w, main)
                assert loads[1] / 5 < 2 and loads[2] / 3.34 < 2 and loads[4] < .4
                ok = pin >= 9 and aux < 4.185 and w < 50
                yield ("leader" if lead else "follower", state, volts, main, *loads, w / 12,
                       pin, aux, total, volts * total, loss, w * (1 / ETA - 1),
                       "inside static trial" if ok else "reject", "HOLD")


def rails():
    yield ("rail", "candidate", "source_min_V", "source_max_V", "rise_needed_V", "ov_earliest_V",
           "max_load_A", "UV_room_mV_at_source", "OV_room_mV_at_source", "permission")
    monitor = {r["rail"]: r for r in read(ROOT / "electronics/distribution/SharedHead/Windows.csv")
               if r["case"] == "selected"}
    _, w5, w3, gate, *_ = stage("run", True)
    for rail, part, ref, upper, lower, tol, leak, current in (
        ("SYS5", "TPS62147", .700, 43000, 7000, .001, 70e-9, w5 / 5),
        ("SYS3V3", "TPS62147", .700, 26400, 7000, .001, 70e-9, w3 / 3.34),
        ("SYS10V5", "TPS552892", 1.2, 9420, 1200, .0005, 400e-9, gate / 10.62),
        ("SYS10V5", "TPS7B8601", .650, 15320, 1000, .001, 10e-9, gate / 10.608)):
        def corner(sign):
            top, bottom = upper * (1 + sign * tol), lower * (1 - sign * tol)
            error = .006 if part == "TPS7B8601" else ref * .01
            return (ref + sign * error) * (1 + top / bottom) + sign * leak * top

        low, high = corner(-1), corner(1)
        rise = float(monitor[rail]["uv_rise_max_V"])
        ov = float(monitor[rail]["ov_rise_min_V"])
        yield (rail, part, low, high, rise, ov, current,
               1000 * (low - rise), 1000 * (ov - high), "HOLD")


def launch():
    yield ("post_V", "launch_charge_peak_A", "one_R_short_A", "max_cap_J", "charge_99_s",
           "cap_min_V_trial", "available_ms_trial", "switch_voltage_screen",
           "XB5_FIRE_A_trial","XB5_available_ms_trial","permission")
    for v in (11, 18, 24, 29.2):
        # Two 68-ohm 5% series resistors, one in each pole. Model capacitance and
        # leakage separately from early reforming. No claim for cold or hot electrolytics.
        rmin, rmax = 136 * .95, 136 * 1.05
        cmin, cmax = CAP * .8 * .75, CAP * 1.2
        leakage = 2 * .01 * 2700 * 35 * 1e-6
        vcap = .99 * (v - 1.0 - leakage * rmax)
        # 1.0 V steering diode, 10-ohm inrush resistor, 5.5 V at the LDO.
        time = max(0, vcap - 1 - GUARD * 10 - 5.5) * cmin / (GUARD + leakage)
        yield (v, v / rmin, 2 * v / rmin, .5 * cmax * v**2, -math.log(.01) * rmax * cmax,
               vcap, time * 1000, "reject 7205" if v > 28 else "check contact stress",
               v / (56 * .99), 1000 * max(0, vcap - 1 - GUARD * 56 * 1.01 - 5.5) * cmin /
               (GUARD + leakage), "HOLD")


def connectivity(edges, start, end):
    """DC galvanic reachability only. An open path does not bound displacement current."""
    found = {start}
    while True:
        grown = found | {b for a, b in edges if a in found} | {a for a, b in edges if b in found}
        if grown == found:
            return end in found
        found = grown


def adverse():
    # S0 positive welded, S0 negative open, both local main negatives open.
    # Q9674 and the two main positive cuts are challenged as conducting.
    base = [("B+", "R9670"), ("R9670", "POST"), ("POST", "main"), ("main", "PGND"),
            ("POST", "PORT_N"), ("PGND", "P2-local"), ("P2-far", "neighbor"),
            ("P2-far", "earth"), ("earth", "service"), ("service", "PGND"),
            ("CAN_L", "CAN_REF"), ("CLK_B", "CAN_REF"), ("CAN_REF", "dark-clamp")]
    assert not connectivity(base, "B+", "B-")
    assert connectivity(base, "P2-local", "P2-far")  # the grounded lead already replaces P2
    isolated = [e for e in base if e != ("service", "PGND")]
    assert not connectivity(isolated, "P2-local", "P2-far")
    assert connectivity(isolated + [("PGND", "CAN_REF"), ("dark-clamp", "P2-far")],
                        "P2-local", "P2-far")
    assert connectivity(base + [("B-", "earth")], "B+", "B-")
    # With a welded negative and a broken main negative, a non-isolated pre-cut
    # converter returns full power current by its small negative. Remove its loads
    # and the intended main return to test just that conductive shortcut.
    force = [("B-", "PORT_N"), ("PGND", "P2-local")]
    assert not connectivity(force, "B-", "PGND")
    assert connectivity(force + [("PORT_N", "PGND")], "B-", "PGND")
    # The live neighbor has P1 -> feeder leakage -> PGND and a grounded service
    # lead. Positive open must still prevent any path from the battery positive.
    positive_open = base[1:] + [("B-", "PORT_N"), ("P1", "PGND")]
    assert not connectivity(positive_open, "B+", "B-")
    assert connectivity(positive_open + [("B+", "POST")], "B+", "B-")
    assert connectivity(positive_open, "P1", "P2-far")
    # A ground lead is not the only alternative. A finite impedance to P1
    # at each end can fool a high-impedance return continuity detector.
    blind = isolated + [("PGND", "P1"), ("P1", "P2-far")]
    assert connectivity(blind, "P2-local", "P2-far")
    assert not connectivity(blind, "B+", "B-")
    # S0+ open, charge capacitor present. A damaged overlapping switch can feed
    # the guard and bypass the post shunt with S0 open. Legitimate positions cannot.
    charge = [("B+", "C+"), ("B-", "C-")]
    fire = [("C+", "guard+"), ("C-", "PORT_N")]
    for position in ([], charge, fire):
        assert not connectivity(position, "B+", "guard+")
    assert connectivity(charge + fire, "B+", "guard+")
    assert connectivity(charge + fire, "B-", "PORT_N")
    # A severe common drop can violate regulation even while above turn-off UVLO.
    w = stage("run", True)[-1]
    pin, *_ = post(11, w, main=9, common=.150)
    assert 8.2 < pin < 9, pin
    print(f"Rejected 11 V, 9 A main, 150 mOhm common: {pin:.3f} V at the module")
    try:
        post(11, w, main=9, common=.500)
    except ValueError:
        pass
    else:
        raise AssertionError("accepted a collapsed line")


def start_screen():
    # Independent of timing or logic. TPS26630 §§6.5, 8.3; Cincon CQB50W8 §§1-3.
    slopes = [g * i * 1e-6 / (47e-9 * c) for g, i, c in
              ((23.5, 1.775, 1.1), (26, 2.225, .9))]
    cap = 2 * 180e-6 * 1.2
    print(f"29.2 V eFuse charge: {29.2e3/slopes[1]:.2f}–{29.2e3/slopes[0]:.2f} ms, "
          f"{1000*cap*slopes[1]:.1f} mA, {cap*29.2**2/2:.4f} J (external caps)")
    # Fixed-input pulse controller and gate bias. The 24 V coil lacks a PFM bound.
    def limits(ref, dr, top, bot, tol, ib):
        return [(ref + s * dr) * (1 + top * (1+s*tol) / (bot * (1-s*tol)))
                + s * ib * top * (1+s*tol) for s in (-1, 1)]

    for part, values in (
        ("UV release (PWM)", limits(.795, .016, 287000, 10000, .01, 200e-9)),
        ("eFuse UVLO", limits(1.2, .024, 72000, 10000, .001, 150e-9)),
        ("eFuse PGTH", limits(1.2, .024, 71000, 10000, .001, 150e-9))):
        print(f"{part} {values[0]:.3f}–{values[1]:.3f} V")
    # Illustrative counterexamples. Unrevised guard delay and a full-load hot
    # pickup are both genuine vetoes under these stated assumptions.
    assert list(launch())[1][6] < 200
    assert (3 * 2.76 + .06 + 2 * 2.4) / 12 > .95
    assert 12 * (1 - .03) - .15 < 1 + 10.608
    for role in (False, True):
        run = stage("run", role)[-1]
        assert stage("pickup", role)[-1] < stage("overlap", role)[-1]
        extra = stage("run", role, witness=True)
        assert extra[4] < .4 and extra[-1] > run
        print(f"Optional A3 witness: {extra[4]:.6f} A isolated, {extra[-1]:.4f} W total at 12 V")
        print(f"Run @12 V {'leader' if role else 'follower'}: {run:.4f} W. "
              f"Primary module loss at 80%: {run*(1/ETA-1):.3f} W")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Assertions required")
    adverse()
    start_screen()
    for name, rows in (("Stages", stages), ("Rails", rails), ("Launch", launch)):
        stream = io.StringIO()
        writer = csv.writer(stream, lineterminator="\n")
        for row in rows():
            writer.writerow(f"{v:.6f}" if isinstance(v, float) else v for v in row)
        path = HERE / f"{name}.csv"
        if args.write:
            path.write_text(stream.getvalue(), encoding="utf-8")
        assert path.read_text(encoding="utf-8") == stream.getvalue(), f"stale {path}"
    print("A2 power screens and adverse paths replayed. HOLD, no physical qualification.")


if __name__ == "__main__":
    main()
