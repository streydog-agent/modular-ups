"""B2 fault and admission trials. No positive operating or protection authority."""
import argparse
import csv
import importlib.util
import io
import itertools
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location("b1", HERE.parent / "limits/check.py")
b1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b1)
a2 = b1.bias

# B5 15 V proof pairs plus B2 added signal-power allowance at the 12 V rail.
ADD = {True: .820 + .175, False: .078 + .175}
AUX = .053 + .048 + .020
GUARD = .050 + .012  # raw ADS1015, isolated I2C and loaded wire allowance
R502 = .005 * 1.0115
V = 26.8
MAIN = b1.cmd(640) * b1.GAIN_MAX
POST = 12.60
WD_MIN = 256 * .99 * .956 * .989
WD_MAX = 256 * 1.01 * 1.044 * 1.011
RAW_US, FRONT_US = 9., 12.
RMS_TOP = 70600.


def reference():
    def pins(sheet):
        return {r["Ref"]: dict(k.split("=") for k in r["Pin_nets"].split())
                for r in b1.read(ROOT / f"electronics/{sheet}/Netlist.csv")}

    power, ctrl = pins("Power"), pins("Control")
    tap = {r["Ref"]: r["Pin_order"].split()
           for r in b1.read(ROOT / "electronics/distribution/SharedStation/TapPins.csv")}
    force = {(r["Ref"], r["Pin"]): r["Net"] for r in b1.read(ROOT / "electronics/interfaces/Pins.csv")}
    assert [force["R401", i] for i in "1234"] == ["SH_C", "SNS_HI", "SNS_LO", "PROT"]
    assert [force["R502", i] for i in "1234"] == ["OUT_AN", "OUT_KP", "OUT_K", "OUT_KN"]
    assert [t.split("/")[-1] for t in tap["R9670"]] == ["DIR_P", "AKP", "PRE_P", "AKN"]
    assert [t.split("/")[-1] for t in tap["U97002"][3:11]] == [
        "AI", "I_SET", "NEG", "AI", "UV", "V_CELL", "V_CELL", "OV"]
    assert [p.split("/")[-1] for p in tap["U97320"][2:6]] == ["POST_GATED", "PARK_OK", "ON_LIVE", "ON_ZERO"]
    assert ctrl["U531"] == dict(zip("12345", ("FAST_TRIP", "PGND", "POST_AVG", "PACK_SET", "V3V3")))
    assert ctrl["U701"]["18"] == "PACK_DAC" and ctrl["U701"]["43"] == "WD_KICK"
    assert ctrl["U8401"]["3"] == ctrl["U8401"]["7"] == "PGND"
    assert ctrl["U505"]["3"] == ctrl["U505"]["7"] == "BR_BIAS"
    assert all(x not in ctrl for x in ("R501", "Q561", "Q562", "U8210", "U8211", "R8400"))
    assert power["R591"]["2"] == "B1_K" and power["R592"]["3"] == "A2_K"
    assert power["U501"]["27"] == power["Q570"]["3"] == power["Q7804"]["3"] == "NFAULT_D"
    assert power["U501"]["39"] == power["U501"]["43"] == power["Q7805"]["3"] == "EN_PWM"
    assert power["D503"]["2"] == power["D507"]["2"] == power["D504"]["1"] == "HV_LOCAL"
    assert power["U7803"]["3"] == "SYS5" and power["U7803"]["1"] == "PERMIT"
    for r in b1.read(ROOT / "electronics/Control/Netlist.csv"):
        if r["Ref"] in ("R535", "R546"):
            assert r["Population"] == "DNP"
    assert WD_MIN > 145 and WD_MAX < 275
    assert all(ctrl["U1802"][k].startswith("unconnected-") for k in ("39", "85", "86"))
    assert all("J"+str(n) not in pins for pins, start in ((power, 583), (ctrl, 683))
               for n in range(start, start+4))


def transitions():
    """Post-acquisition obligation, including held start. No relay timing implied."""
    yield ("case", "event", "MCU_fresh", "FPGA_fresh", "local_OK", "raw_OK",
           "latch", "Q401_conducts", "Q9674_conducts", "battery_forward",
           "post_guard_requested", "clearance")
    for name, stuck, bad in (("R401 Kelvin open MCU stalled", "Q401", "cpu"),
                             ("Q9674 short FPGA frozen", "Q9674", "fpga"),
                             ("R9670 false zero phase trip", "Q401", "local"),
                             ("Q401 short raw only", "Q401", "raw")):
        latch = False
        edge_consumed = False
        for event in ("cold acquisition", "expiry or fault", "inputs return START held"):
            cpu, fpga, local, raw = (fault != bad or event != "expiry or fault"
                                     for fault in ("cpu", "fpga", "local", "raw"))
            # Raw sees the independent timer and isolated local permissive.
            # Local sees the actual raw guard loss independently of PWM.
            local_ok = local and fpga
            raw_ok = cpu and local_ok and raw
            if not (local_ok and raw_ok):
                latch = False
            elif not edge_consumed and event == "cold acquisition":
                latch, edge_consumed = True, True
            q401 = (latch and local_ok and raw_ok) or stuck == "Q401"
            q9674 = (latch and raw_ok) or stuck == "Q9674"
            # Ignore relief from either contact gap or PWM cessation.
            assert (q401 and q9674) == (event == "cold acquisition")
            yield (name, event, *map(int, (cpu, fpga, local, raw, latch, q401, q9674,
                                           q401 and q9674, latch and raw_ok)), "HOLD")


def threshold(top, bottom, zero, vref, offset, scale, ratio_tol=.001,
              ref_tol=.001, additive=0):
    """All extrema, correlated reference, independent installed residuals."""
    for a, b, c, d, e in itertools.product((-1, 1), repeat=5):
        ref = vref * (1 + a*ref_tol)
        r, s = top * (1 + b*ratio_tol), bottom * (1 + c*ratio_tol)
        out = ref * (s/(r+s) - zero) + d * offset
        for sign in (-1, 1):
            yield (out / scale[e] + sign*additive)


def dac_bounds(code):
    # New centered main channel. Keep B1 14 mV assumption, add 3 mV bias error.
    return tuple((v*(code+sign*23)/4095 - .250 + sign*.017) /
                 (.1*(1-sign*.0275)*(1-sign*.00021))
                 for v, sign in ((b1.VREF_MIN, -1), (b1.VREF_MAX, 1)))


def screens():
    yield ("path", "top_ohm", "bottom_ohm", "center_ratio", "nominal_V_per_A",
           "residual_mV", "signed_min_A", "signed_max_A", "clearance")
    for name, top, bot, center, slope, error, gain in (
        ("leg positive", 2050., 10000., .5, .05, .006, .0275),
        ("leg reverse", 12700., 10000., .5, .05, .006, .0275),
        ("main reverse", 24000., 1000., .1, .1, .014, .0275),
        ("export crest", 1800., 10000., .1, .25, .012, .0115),
        ("export reverse", 24000., 1000., .1, .25, .012, .0115),
        ("export RMS revised", RMS_TOP, 10000., 0, .05, .0075, .0115),
        ("export RMS original shunt", RMS_TOP, 10000., 0, .05, .0075, .035),
        ("export RMS worse residual", RMS_TOP, 10000., 0, .05, .014, .0115)):
        scale = {k: slope*(1+gain*k)*(1+.00021*k) for k in (-1, 1)}
        if "RMS" in name:
            for k in scale:
                scale[k] *= (1+.002*k)*(1+.007*k)
        bounds = list(threshold(top, bot, center, 2.5, error, scale))
        yield (name, top, bot, center, slope, error*1000, min(bounds), max(bounds), "HOLD")
    spread, intrinsic = b1.raw_offsets()
    terms = list(threshold(10000., 9530., .5, 3., .0063,
                           {k: 50*(1+.00021*k) for k in (-1, 1)},
                           .005, .003, spread+intrinsic))
    neg = [v/(.002*(1+k*.035)) for k in (-1, 1) for v in terms]
    yield ("R9670 reverse", 10000, 9530, .5, .1, 6.3, min(neg), max(neg), "HOLD")
    yield ("R9670 forward", 590, 10000, .5, .1, 6.3, *b1.key(0), "HOLD")


def operation():
    yield ("profile", "role", "ticks", "main_lo_A", "main_hi_A", "post_hi_A",
           "before_raw_trip_A", "DAC_code", "main_trip_early_A", "main_trip_late_A",
           "branch_RMS_hi_A", "before_RMS_trip_A", "R502_hot_W", "R9670_hot_W",
           "output_min_W", "station_loss_max_W", "body_max_C_trial", "kit_AC_W_at_eta85",
           "wire_plus_trunk_W", "clearance")
    early = next(row[6] for row in screens() if row[0] == "export RMS revised")
    for profile, ticks in (("low", 540), ("high", 590), ("high", 600), ("high", 640),
                           ("upper", 600), ("full", 600)):
        lo, hi = b1.cmd(ticks)*b1.GAIN_MIN, b1.cmd(ticks)*b1.GAIN_MAX
        v, rec = b1.BINS[profile][:2]
        rms = math.hypot(hi*rec/b1.VBRANCH_MIN, b1.BRANCH_AC)
        roles = {role: [b1.solve(vs, amps, role) for amps in (lo, hi) for vs in (v, rec)]
                 for role in b1.ROLE}
        minimum = {role: min(r["net"] for r in cases) for role, cases in roles.items()}
        wire = .002*(1+4+9)*rms**2 + .0004*(3*rms)**2 + 1.5*.020*(450/.85/45)**2
        delivered = .85*(2*minimum[False]+minimum[True]-22-wire)
        for role, cases in roles.items():
            total = max(r["total"] for r in cases)
            code = max(k for k in range(4096) if dac_bounds(k)[1] + total-hi <= 15.)
            temp = 25 + b1.temperatures(max(cases, key=lambda r: r["loss"]), seam=3*rms)[1]["body"]
            yield (profile, b1.ROLE[role], ticks, lo, hi, total,
                   b1.key(0)[0] - total - b1.RIPPLE_PEAK, code, *dac_bounds(code), rms,
                   early-rms, R502*rms**2, .00207*(total**2+.09),
                   minimum[role], max(r["loss"] for r in cases), temp, delivered, wire, "HOLD")


def stages():
    yield ("case", "post_V", "R401_A", "common_ohm", "aux_ohm", "12_out_W", "module_V",
           "eFuse_A", "post_A", "path_W", "eFuse_margin_A", "brick_margin_V", "clearance")
    old, guard_old = a2.AUX, a2.GUARD
    for state, v, i, rc, orig in (
            ("overlap", 11., 9., .12, True), ("overlap", 11., 9., .12, False),
            ("fan_start", 11., 0., .12, False), ("pickup", 11., 0., .12, False),
            ("stall", 11., 9., .12, False), ("run", 11., 9., .12, False),
            ("overlap", 12.8, 9., .08, False), ("stall", 12.8, 9., .08, False),
            ("overlap", 25.6, MAIN, .08, False), ("stall", 25.6, MAIN, .08, False),
            ("run", 25.6, MAIN, .08, False)):
        a2.AUX = old if orig else AUX
        a2.GUARD = guard_old if orig else GUARD
        power = a2.stage(state, True, True)[-1]+(0 if orig else ADD[True])
        pin, aux, total, loss = a2.post(v, power, i, rc, .80)
        if orig:
            assert math.isclose(aux, 4.2084, abs_tol=.0001) and math.isclose(pin, 9.1014, abs_tol=.0001)
        yield (state + ("_A2" if orig else ""), v, i, rc, a2.AUX, power, pin, aux, total,
               loss, 4.185-aux, pin-9, "HOLD")
    a2.AUX, a2.GUARD = old, guard_old


def apply_b2():
    # Isolated process, no change to the stored A2 or B1 models. B1.solve uses
    # RAW_R in the branch alone. Its common path is fixed at 80 milliohms.
    b1.RAW_R = R502
    a2.AUX = AUX
    a2.GUARD = GUARD
    for role in b1.ROLE:
        b1.PRIMARY[role] = a2.stage("run", role, True)[-1] + ADD[role]


def cut_sets():
    """Dry post-acquisition cut challenge. One means a conductive path remains."""
    yield ("faults_after_inhibit", "forward_main", "reverse_main", "brick_feed",
           "raw_guard", "separate_charge", "clearance")
    for faults in ((), ("Q401",), ("Q9674",), ("K8101P", "K8101N"),
                   ("S0P",), ("S0N",), ("S0P", "S0N"),
                   ("S0P", "earth"), ("S0P", "S0N", "Q9674", "eFuse"),
                   ("S0P", "earth", "Q9674", "K8101P", "Q401", "K401"),
                   ("S0P", "S0N", "Q9674", "K8101P", "K8101N", "Q401", "K402"),
                   ("S0P", "S0N", "Q9673", "K8101P", "K8101N", "Q402", "K402"),
                   ("CHARGE",)):
        fault = set(faults)
        src = "S0P" in fault
        raw = src and ("S0N" in fault or ("earth" in fault and "K8101N" in fault))
        main = (src and ({"S0N", "K8101N"} <= fault or "earth" in fault)
                and "K8101P" in fault and bool({"K401", "K402"} & fault))
        # Each healthy off-state ideal diode still admits one sign.
        fwd = main and {"Q401", "Q9674"} <= fault
        rev = main and {"Q402", "Q9673"} <= fault
        aux = raw and {"Q9674", "eFuse"} <= fault
        charge = "CHARGE" in fault
        if len(faults) <= 1 and not charge:
            assert not any((fwd, rev, aux, raw))
        yield ("+".join(faults) or "all requests lost", int(fwd), int(rev), int(aux),
               int(raw), int(charge), "HOLD")


def interruption():
    """Constant-demand energy to a *hypothetical* actual gap. No arc-time claim."""
    yield ("path", "volts", "amps", "to_gap_us", "source_J", "A2s", "five_mOhm_contact_mJ",
           "thirty_mOhm_contact_mJ", "clearance")
    for name, v, i, dt in (
            ("post guard", V, POST, RAW_US),
            ("R401 blind Q401 short MCU stopped", V, POST, WD_MAX + RAW_US),
            ("Q9674 short main only", V, MAIN+.6, WD_MAX + FRONT_US),
            ("G2R hypothetical nominal release", V, POST, WD_MAX + 5000),
            ("both electronic cuts lost", V, POST, 30000),
            ("both contact gaps failed one second", V, POST, 1e6),
            ("welded auxiliary", V, 1.26, 1e6),
            ("guard only dual S0 weld", V, GUARD+.001, 1e6),
            ("reverse under fuse", 52.5, 1., 30000),
            ("reverse sustained one second", 52.5, 1., 1e6),
            ("6 A link at twice rating", V, 12., 15e6),
            ("10 A export link at twice rating", 52.5, 20., 15e6),
            ("20 A post link at twice rating", V, 40., 30e6)):
        a2s = dt*1e-6*i*i
        yield (name, v, i, dt, dt*1e-6*v*i, a2s, 5*a2s, 30*a2s, "HOLD")


def startup():
    yield ("case", "source_V", "bank_uF", "current0_A", "resistor_W0", "resistor_J",
           "delay_ms", "residual_V", "clearance")
    for v, cap in itertools.product((12.8, V, 29.2), (125.21, 1059.41, 1059.41+40800)):
        rmax, rmin, farad = 22*1.01, 22*.99, cap*1.2e-6
        delay = .240
        yield ("precharge", v, 1.2*cap, v/rmin, v*v/rmin, v*v*farad/2,
               delay*1e3, v*math.exp(-delay/(rmax*farad)), "HOLD")
    for r, name, delay in ((22*.99, "R414 hard short", .285),
                           (10*.99, "R9683 hard short", .285),
                           (68*.95, "one charge arm short", 1.),
                           (136*.95, "held charge cap short", 1.)):
        yield (name, V, 0, V/r, V*V/r, delay*V*V/r, delay*1e3, V, "HOLD")


def weld(case, n, inductance, capacitance, lead, trigger, step=.01):
    """uH, uF, us. Integrate source i, n equal leg currents j, capacitor v.

    Keep the measured-domain crossing independent of extrapolated extrema.
    Source-side current includes 1.26 A of auxiliary burden until opening.
    """
    aux, rc, rs, rw, re = 1.28, .08, .08+.015+.0128+.0010275+.005, .016, .020
    v0, j0 = V-rc*aux, 10./n
    i, j, u = 10., j0, v0-10.*rs
    opened, extinguish, leg_stop = None, None, None
    cross, phase, ipk, post_cross, limit = (None,)*5
    src_peak, leg_peak, clamp_peak = 0., 0., 0.
    src_uJ = gap_uJ = source_a2us = wire_uJ = leg_a2us = tail_a2us = 0.
    initial = .5*(lead*i*i+n*inductance*j*j+capacitance*u*u)

    def slope(x, y, z, gap):
        # Once the FET opens, the line inductance commutates into the input
        # TVS. No source current then reaches the tank. Track D501 separately.
        bus = max(-.65, z + re*((0 if gap else x)-n*y))
        if gap:
            di = 0. if x <= 0 else (V-x*rc-gap)/lead
        else:
            di = (v0-x*rs-bus)/lead
        return di, (bus-rw*y)/inductance, (bus-z)/(re*capacitance), bus

    for tick in range(int(3000/step)):
        now = tick*step
        if post_cross is None and i+aux >= 15:
            post_cross = now
        if cross is None and i+aux >= b1.key(0)[1]:
            cross = now
        if phase is None and j >= 17.119:
            phase = now
        if ipk is None and j >= 25.220:
            ipk = now
        if limit is None and j >= 29.6:
            limit = now
        if opened is None:
            if trigger == "expired":
                if now >= WD_MAX+RAW_US:
                    opened = now
            elif trigger == "phase":
                if phase is not None and now >= phase+RAW_US:
                    opened = now
            elif trigger == "blind phase sensor":
                if cross is not None and now >= cross+FRONT_US:
                    opened = now
            elif cross is not None and now >= cross+RAW_US:
                opened = now
        gap = 36.7 if opened is not None else 0.
        a, b, c, _ = slope(i, j, u, gap)
        x, y, z = max(0., i+a*step/2), j+b*step/2, u+c*step/2
        a, b, c, node = slope(x, y, z, gap)
        if gap and x == 0 and i > 0:
            a = -i/step
        dc = (node-z)/re
        diode = max(0., n*y + dc - (0 if gap else x))
        src_peak, leg_peak, clamp_peak = max(src_peak, x+aux), max(leg_peak, y), max(clamp_peak, diode)
        src_uJ += (V if gap else v0)*x*step
        gap_uJ += gap*x*step
        source_a2us += x*x*step
        leg_a2us += y*y*step
        tail_a2us += diode*diode*step
        wire_uJ += (x*x*(rc if gap else rs)+n*y*y*rw+dc*dc*re+.65*diode)*step
        i, j, u = max(0., i+a*step), j+b*step, u+c*step
        if gap and i == 0 and extinguish is None:
            extinguish = now+step
        if extinguish and j <= 0:
            leg_stop = now+step
            break
    assert extinguish and leg_stop and limit and cross
    final = .5*(lead*i*i+n*inductance*j*j+capacitance*u*u)
    err = initial + src_uJ - gap_uJ - wire_uJ - final
    assert abs(err) < .0004*(src_uJ+initial), err
    return (case, n, inductance, capacitance, lead, cross, post_cross, phase, ipk,
            limit, opened, extinguish, src_peak, leg_peak, clamp_peak, leg_stop,
            initial/1000, src_uJ/1000, gap_uJ/1000, source_a2us/1e6, leg_a2us/1e6,
            tail_a2us/1e6, err, "HOLD")


def welds():
    yield ("case", "welds", "leg_uH", "tank_uF", "source_uH", "raw_late_us",
           "post_15A_us", "leg_17A119_us", "leg_25A22_us", "leg_29A6_us",
           "gap_start_us", "source_zero_us", "post_peak_A", "each_leg_peak_A",
           "D501_peak_A", "first_leg_zero_us", "initial_mJ", "net_source_mJ", "line_TVS_mJ",
           "line_A2s", "each_leg_A2s", "D501_A2s", "energy_error_uJ", "clearance")
    cases = [("raw", count, leg, cap, lead, "raw") for count, leg, cap, lead in
             itertools.product((1, 2), (8.1, 11.), (63.72, 137.04), (1., 5.))]
    for n in (1, 2):
        cases.extend([("phase to raw", n, 8.1, 137.04, 1., "phase"),
                      ("raw to front Q9674 welded", n, 8.1, 137.04, 1., "blind phase sensor")])
    cases.append(("missed raw and welded Q401", 1, 8.1, 137.04, 1., "expired"))
    for case in cases:
        row = weld(*case)
        if case == cases[0] or case == cases[-1]:
            fine = weld(*case, step=.005)
            assert all(abs(row[k]-fine[k]) < .005*fine[k] for k in (12, 13, 17, 18))
        yield row


def hard_short():
    """Post-split short, cable L and common R only, 36.7 V trial turnoff."""
    yield ("source_V", "R_mOhm", "lead_uH", "post_I0_A", "DC_prospective_A",
           "raw_cross_us", "remaining_to_15A_us", "delay_us", "post_peak_A",
           "source_zero_us", "source_J", "A2s", "clamp_J", "clearance")
    for r, l, delay in itertools.product((.08, .12), (1., 5., 20.), (RAW_US, WD_MAX+RAW_US)):
        initial, bound, tau = 11.25, V/r, l/r

        def crossing(i):
            return -tau*math.log((bound-i)/(bound-initial))

        def integral(length, start, asymptote):
            delta = start-asymptote
            v = -math.expm1(-length/tau)
            q = asymptote*length + delta*tau*v
            a2us = (asymptote**2*length + 2*asymptote*delta*tau*v
                    + delta**2*tau/2*(-math.expm1(-2*length/tau)))
            return q, a2us

        cross = crossing(b1.key(0)[1])
        opened = cross+delay
        peak = bound+(initial-bound)*math.exp(-opened/tau)
        final = (V-36.7)/r
        tail = tau*math.log((peak-final)/-final)
        q1, heat1 = integral(opened, initial, bound)
        q2, heat2 = integral(tail, peak, final)
        assert math.isclose(.5*l*initial**2+V*(q1+q2), 36.7*q2+r*(heat1+heat2))
        yield (V, 1000*r, l, initial, bound, cross, crossing(15.)-cross, delay, peak,
               opened+tail, V*(q1+q2)/1e6, (heat1+heat2)/1e6, 36.7*q2/1e6, "HOLD")


def backfeed():
    yield ("case", "CH_uF", "CL_uF", "loop_mOhm", "L_uH", "peak_reverse_A",
           "to_peak_us", "zero_us", "LV_at_zero_V", "HV_at_zero_V", "initial_HV_J",
           "first_reverse_mJ", "clearance")
    for high, low, r in itertools.product((945.21, 125.21), (114.2, 63.72), (.04, .12)):
        # D503 or D507 short AND high MOSFET short, HV_LOCAL floating from P1.
        # Differential series loop between the two banks. Ignore other clamps.
        l, hv, lv = 8.1, 52.5, V
        c = low*high/(low+high)
        a = r/(2*l)
        w = math.sqrt(1/(l*c)-a*a)
        t, z = math.atan2(w,a)/w, math.pi/w
        peak = (hv-lv)/(l*w)*math.exp(-a*t)*math.sin(w*t)
        q = (hv-lv)*c*(1+math.exp(-a*z))
        # V * uF = uC. Source bank minus residual bank energy.
        lo_end, hi_end = lv+q/low, hv-q/high
        assert abs(high*(hv-hi_end)-low*(lo_end-lv)) < 1e-7
        yield ("bulk to local", high, low, 1000*r, l, -peak, t, z, lo_end, hi_end,
               .5e-6*high*hv**2, .0005*high*(hv*hv-hi_end**2), "HOLD")


def reverse_clamp():
    """D503 short and high leg conducting continuously. One optional clamp."""
    yield ("start_LV_V", "start_HV_V", "CL_uF", "CH_uF", "knee_V", "dynamic_mOhm",
           "LV_max_V", "phase_reverse_A", "to_1mA_us", "clamp_peak_A", "clamp_J",
           "loop_A2s", "clearance")
    dt = .01
    for lo, low, (knee, rd) in itertools.product(
            (12.8, V), (63.72, 114.2), ((100., 1.), (36.7, .024), (44.55, .1419))):
        high, h, l, i, r, inductance = 945.21, 52.5, lo, 0., .040, 8.1
        peak = top = max_clamp = uJ = a2us = 0.

        def diode(x):
            return max(0., (x-knee)/rd)

        for tick in range(400000):
            mid = i + dt/2*(h-l-r*i)/inductance
            vh, vl = h-dt/2*i/high, l+dt/2*(i-diode(l))/low
            i += dt*(vh-vl-r*mid)/inductance
            h -= dt*mid/high
            l += dt*(mid-diode(vl))/low
            peak, top, max_clamp = max(peak, mid), max(top, vl), max(max_clamp, diode(vl))
            uJ += dt*vl*diode(vl)
            a2us += dt*mid*mid
            if i < .001 and peak > 1:
                break
        assert i < .001
        released = (high*(52.5**2-h*h) + low*(lo**2-l*l) - inductance*i*i)/2
        assert math.isclose(released, uJ+r*a2us, rel_tol=.0001)
        # Only after opening at first zero or 1 mA, discharge low-side
        # excess into the clamp. No continued feed or commutation assumed.
        uJ += .5*low*max(0., l*l-knee*knee)
        yield (lo, 52.5, low, high, knee, 1000*rd, top, -peak, (tick+1)*dt, max_clamp,
               uJ/1e6, a2us/1e6, "HOLD")


def stale():
    yield ("ticks", "initial_V", "sample_ms", "extra_inhibit_us", "total_ms", "export_W",
           "tail_J", "local_proxy_V", "to_OVPA_ms", "relative_ms", "clearance")
    row = next(r for r in b1.pending() if r[0] == .8 and r[8] == 48. and r[10] == 1.55)
    c, extra, residual, ov = .03264, row[10], row[6], row[12]
    for ticks, initial, us in itertools.product((600, 640), (48., 50.),
                                                (0., WD_MAX+FRONT_US, 5000.)):
        power = 3*V*(b1.cmd(ticks)*b1.GAIN_MAX+.60)
        duration = 2.998+us/1000
        local = math.sqrt(initial**2+2*(power*duration/1000+residual)/c)+extra
        room = (.5*c*((ov-extra)**2-initial**2)-residual)*1000/power
        yield (ticks, initial, 2.998, us, duration, power, residual, local, room,
               room-duration, "HOLD")


def save(name, data, write):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    cols = next(data)
    writer.writerow(cols)
    n = 0
    for row in data:
        assert len(row) == len(cols) and row[-1] == "HOLD"
        writer.writerow(f"{v:.6f}" if isinstance(v, float) else v for v in row)
        n += 1
    dest = HERE / (name+".csv")
    if write:
        dest.write_text(buffer.getvalue())
    elif not dest.exists() or dest.read_text() != buffer.getvalue():
        sys.exit(f"stale {dest.name}")
    print(f"{name}: {n} scenarios")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--write", action="store_true")
    write = parser.parse_args().write
    reference()
    save("Stages", stages(), write)
    apply_b2()
    for name, fn in (("Cuts", cut_sets), ("Transitions", transitions), ("Thresholds", screens),
                     ("Trials", operation), ("Precharge", startup),
                     ("Interruption", interruption), ("HardShort", hard_short), ("Weld", welds),
                     ("Reverse", backfeed), ("Clamp", reverse_clamp), ("Expiry", stale)):
        save(name, fn(), write)
    print(f"LTC6993-2 sensitivity {WD_MIN:.3f} to {WD_MAX:.3f} us")
    print("Connectivity and arithmetic only. All protection claims held.")


if __name__ == "__main__":
    main()
