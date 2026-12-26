"""Bound the analog ISETA pin request in an offline, positive-current sensitivity model.

No hardware control or release. No DAC, dynamic slew, reverse or small-signal accuracy model.
"""
import csv
import io
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "l32/dispatch"))
from rating import Source

R_MIN = .005 * (1 - .013)
GAIN_MAX = .0203
PIN_ERROR_UV = 5_000
TRACKING_A = .10


def pin_limit_uv(request_ma, command_limit_ma):
    """Target before pin error from the host budget. Both arguments are whole mA."""
    if any(type(v) is not int or v <= 0 for v in (request_ma, command_limit_ma)):
        return 0
    if command_limit_ma > 65535:
        return 0
    # 4935 microohms / 20300 microvolts per volt. Round down once.
    return max(0, min(request_ma, command_limit_ma) * 4935 * 1000 // 20300 - PIN_ERROR_UV)


def profile_table():
    """Compare synthetic host limits against the two nominal Control B ranges."""
    def read(path):
        with path.open() as f:
            return list(csv.DictReader(f))

    aux = HERE.parent / "aux"
    trips = read(aux / "Trip.csv")
    early = min(float(r["fold_earliest_V"]) for r in trips)
    late = max(float(r["fold_latest_V"]) for r in trips)
    pins = {int(r["fold_high"]): math.floor(float(r["mean_pin_before_error_V"])*1e6)
            for r in read(aux / "Command.csv") if r["corner"] == "0" and float(r["duty"]) == 1}
    out = io.StringIO()
    write = csv.writer(out, lineterminator="\n").writerow
    write(["case", "command_limit_mA", "profile_pin_limit_uV", "nominal_board_full_scale_uV",
           "limiting_factor_at_nominal", "authorized_W", "release"])
    for r in read(HERE.parents[1] / "engineering/controls/Current.csv"):
        assert r["release"] == "HOLD" and r["authorized_W"] == "0"
        lo, hi = int(r["post_low_mV"])/1000, int(r["upper_mV"])/1000
        # Only compare cases clear of the transition band, including 250 mV path drop.
        assert hi < early or lo - .25 > late
        board = pins[int(lo - .25 > late)]
        cap = int(r["command_limit_mA"])
        target = pin_limit_uv(cap, cap)
        if target:
            upper = (target + PIN_ERROR_UV) * 1e-3 * GAIN_MAX / R_MIN + int(r["tracking_mA"])
            assert upper <= int(r["boost_upper_mA"]) + 1e-8
            assert upper + int(r["aux_high_mA"]) <= int(r["post_limit_mA"]) + 1e-8
            assert upper * hi * int(r["efficiency_high_permille"]) / 1000 <= int(r["branch_mW"]) + 1e-6
        limit = "inhibited" if not target else "board" if board < target else "profile"
        write([r["case"], cap, target, board, limit, 0, "HOLD"])
    return out.getvalue()


def legacy_pin_limit_uv(low, high, requested, *, battery=10., auxiliary=.8):
    """Reproduce the earlier fixed-reserve sensitivity study only."""
    if not all(math.isfinite(v) for v in (low, high, requested, battery, auxiliary)):
        return 0
    if min(battery, requested) <= 0 or auxiliary < 0:
        return 0
    # A profile may impose tighter limits, never a more favorable default.
    profile = Source(low, high, ceiling=min(battery, 10.), other=max(.8, auxiliary),
                     error=TRACKING_A)
    target = min(requested, profile.cap)
    return max(0, math.floor(target * R_MIN / GAIN_MAX * 1e6) - PIN_ERROR_UV)


def example(low, high, requested=9., battery=10., auxiliary=.8):
    cap = Source(low, high, ceiling=min(battery, 10.), other=max(.8, auxiliary)).cap
    uv = legacy_pin_limit_uv(low, high, requested, battery=battery, auxiliary=auxiliary)
    # An inhibited command requires actual isolation proof. No quiescent or fault
    # current is inferred from the arithmetic zero.
    if not uv:
        return
    worst = (uv + PIN_ERROR_UV) * 1e-6 * GAIN_MAX / R_MIN
    assert worst <= min(cap, requested) + 1e-12
    total = worst + TRACKING_A + max(.8, auxiliary)
    watts = (worst + TRACKING_A) * high
    assert total <= min(battery, 10.) + 1e-12
    assert watts <= (216. if high <= 24.4 else 208.) + 1e-12
    return [low, high, round(cap, 7), uv, round(uv * 4e-6, 7),
            round(worst + TRACKING_A, 7), round(total, 7), round(watts, 6), 0, 'HOLD']


if __name__ == "__main__":
    for invalid in (0, None, -1, 1.5, True, math.nan, math.inf):
        assert pin_limit_uv(invalid, 1000) == pin_limit_uv(1000, invalid) == 0
    assert pin_limit_uv(3000, 65536) == 0
    for ma in range(1, 65536):
        uv = pin_limit_uv(65535, ma)
        assert uv == pin_limit_uv(ma, 65535)
        if uv:
            assert (uv + PIN_ERROR_UV) * 20300 <= ma * 4935000
        assert (uv + PIN_ERROR_UV + 1) * 20300 > ma * 4935000
    (HERE / "ProfileCommand.csv").write_text(profile_table())
    print("PASS 65,535 whole-mA pin bounds and synthetic profile comparisons.")
    for args in [(10.399, 12, 9), (11, 31.501, 9), (15, 12, 9), (11, 15, -1),
                 (11, 15, 0), (math.nan, 12, 9), (11, math.inf, 9), (11, 15, math.nan)]:
        assert legacy_pin_limit_uv(*args) == 0
    assert legacy_pin_limit_uv(11, 12, 9, battery=.9) == 0
    assert legacy_pin_limit_uv(11, 12, 9, auxiliary=-1.) == 0
    grid = [m / 1000. for m in range(10400, 31501)]
    cases = [(9., 10., .8), (9., 10., 1.2), (9., 8., .8), (4., 10., .8)]
    for request, battery, auxiliary in cases:
        prev = math.inf
        for v in grid:
            row = example(10.4, v, request, battery, auxiliary)
            assert row and row[3] <= prev
            prev = row[3]
    with (HERE / "Command.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("loaded_lower_V,loaded_upper_V,dispatch_cap_A,pin_target_max_uV,nominal_A,"
                        "boost_worst_tracking_A,total_with_aux_A,boost_input_W,hardware_authorized_A,release".split(","))
        for v in (10.4, 12., 18., 23., 24., 24.4, 24.401, 28., 31.5):
            writer.writerow(example(10.4, v))
    print(f"PASS {len(grid)*len(cases):,} offline pin limits and invalid inputs. Hardware held.")
