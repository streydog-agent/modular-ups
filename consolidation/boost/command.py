"""Bound the analog ISETA pin request in an offline, positive-current sensitivity model.

No hardware control or release. No DAC, dynamic slew, reverse or small-signal accuracy model.
"""
import csv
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


def pin_limit_uv(low, high, requested, *, battery=10., auxiliary=.8):
    """A positive result is a modeling limit in microvolts at U501.45, before pin error."""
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
    uv = pin_limit_uv(low, high, requested, battery=battery, auxiliary=auxiliary)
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
    for args in [(10.399, 12, 9), (11, 31.501, 9), (15, 12, 9), (11, 15, -1),
                 (11, 15, 0), (math.nan, 12, 9), (11, math.inf, 9), (11, 15, math.nan)]:
        assert pin_limit_uv(*args) == 0
    assert pin_limit_uv(11, 12, 9, battery=.9) == 0
    assert pin_limit_uv(11, 12, 9, auxiliary=-1.) == 0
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
