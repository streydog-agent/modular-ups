"""Reproduce the head output and station pickup screens. No release authority."""
import argparse
import csv
import io
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "verification/shared"


def read(name):
    with (DATA / name).open(newline="", encoding="utf8") as f:
        return list(csv.DictReader(f))


def monitor(tol, mid_tol):
    # Published full-temperature negative limits already include hysteresis.
    # Bound both inputs by 25 nA and sum their absolute top-arm errors.
    a, b, c = 16200, 33.2, 619
    al, ah = a * (1 - tol), a * (1 + tol)
    bl, bh = b * (1 - mid_tol), b * (1 + mid_tol)
    cl, ch = c * (1 - tol), c * (1 + tol)
    i = 50e-9 * (ah + bh)
    return (.387 * (1 + al / (bh + ch)) - i,
            .404 * (1 + ah / (bl + cl)) + i,
            .396 * (1 + (al + bl) / ch) - i,
            .404 * (1 + (ah + bh) / cl) + i)


def screen():
    rows = [r for r in read("Segments.csv") if float(r["pole_mohm"]) == 1]
    load = {(r["case"], r["rail"]): r for r in read("Feeders.csv")}
    prior = {r["monitor"]: (float(r["UV_rise_max_V"]), float(r["OV_rise_min_V"]))
             for r in read("Thresholds.csv")}
    # Divider ohms, reference, FB loading in A and incremental launch / station resistance.
    stages = [("SYS5", "U704", 9000, 1000, .50, 100e-9, .001, .003),
              ("SYS3V3", "U714", 5690, 1000, .50, 100e-9, .001, .003),
              ("SYS10V5", "U8200", 9420, 1200, 1.2, 400e-9, .004, .012)]
    for rail, detector, top, bot, ref, bias, launch, local in stages:
        for case, tol, loss in [("legacy", .0005, 1), ("selected", .0005, 1),
                                ("aged", .001, 1), ("double_path_R", .0005, 2),
                                ("two_mohm_poles", .0005, 1)]:
            if detector != "U8200" and case == "legacy":
                continue
            low, uv, ov, high = monitor(tol, .004)
            if detector != "U8200" or case == "legacy":
                uv, ov = prior[detector]
                low = high = None
            lo = .99 * ref * (1 + top * (1 - tol) / (bot * (1 + tol))) - bias * top * (1 + tol)
            hi = 1.01 * ref * (1 + top * (1 + tol) / (bot * (1 - tol))) + bias * top * (1 + tol)
            results = []
            for row in rows:
                d = float(row[rail + "_drop_mV"]) * (.002 if case == "two_mohm_poles" else .001)
                demand = load[row["case"], rail]
                s = loss * (launch * float(demand["nominal_A"]) + local * float(demand["trunk_A"]) / 3)
                # Do not count series resistance as relief in the upper-bound case.
                results.append((lo - d - s - uv, ov - hi + d))
            u, o = (1000 * min(x) for x in zip(*results))
            if case == "selected":
                assert min(u, o) > 0, (rail, case, u, o)
                if low is not None:
                    assert 9.975 < low and high < 11.025
            if case == "legacy":
                assert min(u, o) < 0
            yield [rail, case, ref * (1 + top / bot), lo, hi, low, uv, ov, high,
                   u, o, "inside DC screen" if min(u, o) > 0 else "outside", "HOLD"]


def main():
    args = argparse.ArgumentParser(description=__doc__)
    mode = args.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    stream = io.StringIO()
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(["rail", "case", "target_V", "source_min_V", "source_max_V", "uv_fall_min_V",
                  "uv_rise_max_V", "ov_rise_min_V", "ov_rise_max_V", "UV_room_mV", "OV_room_mV",
                  "result", "status"])
    for row in screen():
        out.writerow([f"{v:.6f}" if isinstance(v, float) else v for v in row])
    target = HERE / "Windows.csv"
    if args.parse_args().write:
        target.write_text(stream.getvalue(), encoding="utf8")
    if target.read_text(encoding="utf8") != stream.getvalue():
        raise SystemExit("SharedHead voltage window register mismatch")
    print("Shared head voltage screens reproduced. Engineering HOLD.")


if __name__ == "__main__":
    main()
