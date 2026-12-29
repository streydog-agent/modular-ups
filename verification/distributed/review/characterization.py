"""Read-only pulse measurement examples. No start, gate, current or relay commands."""
from dataclasses import dataclass, replace
from math import isclose, isfinite

from power import read


@dataclass(frozen=True)
class Window:
    # Aligned, calibrated window means supplied by a future acquisition layer.
    # u_v and u_a are absolute error bounds on each mean, not standard deviations.
    v: float
    a: float
    u_v: float
    u_a: float
    valid: bool = True


def resistance(before, during, after):
    """Enclose effective ohms. This never produces a permitted current."""
    for w in (before, during, after):
        if (not w.valid or not all(map(isfinite, (w.v, w.a, w.u_v, w.u_a)))
                or w.u_v <= 0 or w.u_a <= 0 or w.v <= w.u_v or w.a < -w.u_a):
            return None
    # A failed-on load or changing auxiliary source invalidates the trial.
    if abs(after.a - before.a) > before.u_a + after.u_a:
        return None
    if after.v - after.u_v <= during.v + during.u_v:
        return None
    dv, di = before.v - during.v, during.a - before.a
    ev, ei = before.u_v + during.u_v, before.u_a + during.u_a
    if dv <= ev or di <= ei:
        return None
    return (dv-ev)/(di+ei), (dv+ev)/(di-ei)


def check():
    if not __debug__:
        raise SystemExit("Assertions required")
    c1 = {r["Ref"]:r for r in read("electronics/Power/BOM.csv")}
    c2 = {r["Ref"]:r for r in read("electronics/Control/BOM.csv")}
    assert c1["R415"]["Candidate_MPN"] == "RH0505R600FE02"
    assert c2["U530"]["Candidate_MPN"] == "TLV9024PWR"
    timer = next(r for r in read("electronics/Control/Timers.csv") if r["Ref"] == "U1961")
    assert timer["Mode"] == "single" and timer["Evidence"] == "TEST_WINDOW"
    duration = float(timer["Nominal_us"])*1e-6
    assert isclose(duration, 32768 * (154/50) * 1e-6)
    pc = {r["Pin"]:float(r["Unit_per_LSB"]) for r in read("electronics/Control/Pickup.csv")}
    vstep, istep = pc["PC1"],pc["PC2"]
    assert .026 < vstep < .027 and .008 < istep < .009
    # Sensitivity only. One count per mean is an example, not a calibration.
    # A laptop replay cannot verify alignment, completed pulses or temperatures.
    before = Window(24.214, .6, vstep, istep)
    delta_i = 24/5.6
    during = replace(before, v=before.v - delta_i*.050, a=before.a + delta_i)
    lo,hi = resistance(before, during, before)
    assert lo < .050 < hi
    print(f"24 V at load, {duration*1e3:.3f} ms, {delta_i:.3f} A, {24*delta_i*duration:.3f} J")
    print(f"50 mOhm example: {lo*1000:.2f} to {hi*1000:.2f} mOhm with assumed +/-1 code per mean")
    # The temporal regression must not grant a low resistance for a weak step.
    for broken in (replace(during,v=before.v-delta_i*.010), replace(during,a=before.a),
                   replace(during,valid=False), replace(during,v=float('nan')),
                   replace(during,a=-1), replace(during,u_a=-1)):
        assert resistance(before, broken, before) is None
    assert resistance(before,during,during) is None
    assert resistance(before,during,replace(before,v=during.v)) is None
    assert resistance(before,during,replace(before,a=1.2)) is None
    # Independent forward-precharge check. P1 has no source in this example.
    rc = {float(r["Assumed_mA"]):r for r in read("electronics/Interconnect/EmptyBus.csv")
          if float(r["Bus_mF"]) == 20}
    assert 15.3 < float(rc[0]["Crossing_s"]) < 15.4
    assert rc[2]["Crossing_s"] == "no crossing" and float(rc[2]["Floor_V"]) == .328
    assert float(rc[0]["Isolated_charge_share_V"]) < 1.22
    print("Unresolved step, bad samples, failed recovery and forward-bus counterexamples passed. HOLD.")


if __name__ == "__main__":
    check()
