"""Offline divider and precharge sensitivity study. No hardware interface."""
import csv
import math
from pathlib import Path

OUT = Path(__file__).resolve().with_name("Divider.csv")
R = 22.22
HOLD = .100
TIME = 32.0
ABS_MAX = min(.100, .0045 * 21.78)
BUDGET = .001
# Name, input V, fixed path drop V, other mA, closed 22k paths,
# resistance envelope %, signed meter error bound mV, node pF, input leakage nA.
CASES = [
    ("ideal dividers", 32, 0, 0, 0, 0, 10, 10, 0),
    ("light load", 32, 0, .4, 0, .1, 10, 10, 1),
    ("diode sensitivity", 32, 1.2, .4, 0, .1, 10, 10, 1),
    ("low input", 12, .8, .4, 0, .1, 10, 10, 1),
    ("1 mA other", 32, 0, 1, 0, .1, 10, 10, 1),
    ("3 mA other", 32, 0, 3, 0, .1, 10, 10, 1),
    ("4 mA other", 32, 0, 4, 0, .1, 10, 10, 1),
    ("single bleed fault", 32, 0, .4, 1, .1, 10, 10, 1),
    ("two bleed faults", 32, 0, .4, 2, .1, 10, 10, 1),
    ("meter baseline", 32, 0, 2.4, 0, .1, 10, 10, 1),
    ("meter sensitivity", 32, 0, 2.4, 0, .1, 15, 10, 1),
    ("one rated leakage proxy", 32, 0, 2.21, 0, .1, 10, 10, 1),
    ("six rated leakage proxies", 32, 0, 13.26, 0, .1, 10, 10, 1),
    ("twenty rated leakage proxies", 32, 0, 44.2, 0, .1, 10, 10, 1),
    ("matched parts", 32, 0, .4, 0, .01, 10, 10, 1),
    ("input leakage", 32, 0, .4, 0, .1, 10, 10, 10),
    ("added capacitance", 32, 0, .4, 0, .1, 10, 100, 1),
    ("heavy filtering", 32, 0, .4, 0, .1, 10, 1000, 1),
]


def screen(n, total, cap_mf, case):
    name, vin, drop, other, stuck, pct, err, pf, bias = case
    tol = pct / 100
    # Minimum total resistance maximizes loading. D is a fixed downstream
    # drop. The LV divider sees Vbus + D. The HV and tee paths see Vbus.
    rd = total * (1 - tol)
    g = (2 * n + 2) / rd + stuck / 22000
    v0 = vin - drop
    tau = R * cap_mf / 1000 / (1 + R * g)
    i_end = (v0 * g + drop / rd + other / 1000) / (1 + R * g)
    final = R * i_end
    bus = v0 - final
    divider = (bus * (2 * n + 2) + drop) / rd
    assert math.isclose(i_end, divider + other / 1000 + stuck * bus / 22000)
    lim = ABS_MAX - 2 * err / 1000
    at_start = final + (v0 - final) * math.exp(-(TIME - HOLD) / tau)
    finish = tau * math.log((v0 - final) / (lim - final)) + HOLD if final < lim else math.inf
    assert (finish <= TIME) == (at_start <= lim)

    # Separate worst-case error and delay bounds. Resistances may be in
    # different corners from the current calculation. No RSS assumptions.
    top, low = .95 * total, .05 * total
    gains = [20 * low * (1 + e) / (top * (1 - e) + low * (1 + e))
             for e in (-tol, tol)]
    rth = .95 * low * (1 + tol)
    bias_v = bias * 1e-9 * rth * 20
    err51 = 51 * max(abs(k - 1) for k in gains) + bias_v
    vtrip = (51 + bias_v) / min(gains)
    rc_us = rth * pf * 1e-6
    delay = rc_us * math.log(4 / (52 - vtrip)) if vtrip < 52 else math.inf
    return {
        "Divider kOhm":total / 1000, "Stations":n, "Reachable mF":cap_mf,
        "Scenario":name, "Input V":vin, "Fixed diode drop V":drop, "Other mA":other,
        "Closed 22k bleeds":stuck, "Resistor tolerance percent":pct,
        "Residual error bound mV":err, "True limit mV":lim * 1000,
        "Divider mA at equilibrium":divider * 1000, "Total drain mA":i_end * 1000,
        "Margin to 1 mA":(BUDGET - i_end) * 1000,
        "Equilibrium residual mV":final * 1000, "Residual at 31.9 s mV":at_start * 1000,
        "Proof margin at 31.9 s mV":(lim - at_start) * 1000, "Hold complete s":finish,
        "Timing only": "inside" if finish <= TIME else "deny",
        "Tap pair loss at 48 V all stations mW":2 * n * 48 ** 2 / rd * 1000,
        "Node pF":pf, "Input leakage nA":bias, "Max Rth kOhm":rth / 1000,
        "Bias bound rail mV":bias_v * 1000, "Ratio plus bias at 51 V mV":err51 * 1000,
        "Latest static threshold V":vtrip, "RC time constant us":rc_us,
        "Settle to 0.1 percent us":rc_us * math.log(1000),
        "48 to 52 V crossing delay us":delay,
        "Remaining of 10 us":10 - delay,
    }


def main():
    rows = [screen(n, r, c, case) for r in (200000, 2000000)
            for n in (1, 3, 14, 16) for c in (50, 160, 180) for case in CASES]
    assert len(rows) == 432
    for n, expected in zip((1, 3, 14, 16), (14.2145, 28.4163, 106.3017, 120.4219)):
        ref = screen(n, 200000, 180, CASES[0])
        assert abs(ref["Equilibrium residual mV"] - expected) < .0001
    for row in rows:
        if row["Other mA"] >= 4:
            assert row["Timing only"] == "deny"
    with OUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v, 7) if isinstance(v, float) else v for k,v in row.items()})
    print(len(rows), "analytical cases. All power permissions remain off.")


if __name__ == "__main__":
    main()
