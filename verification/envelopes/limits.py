"""Offline synthetic records for #2. No physical commands or released limits."""
import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PATHS = ("post", "boost", "branch")
PHASES = ("phase1", "phase2")


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def trial():
    return json.loads((HERE / "Trial.json").read_text(encoding="utf-8"))


def allowed(w):
    """Whole mA from mutually valid mean, total RMS and positive crest bounds."""
    if min(w["mean_ma"], w["rms_ma"], w["peak_ma"]) <= 0:
        return 0
    ac, excursion = w["ac_rms_ma"], w["above_mean_ma"]
    if min(ac, excursion) < 0 or w["rms_ma"] <= ac:
        return 0
    return max(0, min(w["mean_ma"], math.isqrt(w["rms_ma"]**2 - ac**2),
                      w["peak_ma"] - excursion))


def sag(p, floor_mv):
    # Same initial point at each horizon. Use the worst valid resistance.
    r = p["resistance_mohm_100ms_1s_10s_long"]
    if len(r) != 4 or min(r) <= 0 or p["post_low_mv"] < floor_mv:
        return 0
    return p["current_low_ma"] + (p["post_low_mv"] - floor_mv) * 1000 // max(r)


def dynamic(x):
    """Voltage recovery to extinction. Current in mA, resistance in mΩ, time in µs."""
    p, w = x["pack"], x["window"]
    horizon = x["environment"]["valid_for_us"] + w["sample_skew_us"] + w["physical_stop_us"]
    drift = (w["unmodeled_slew_mv_s"]*horizon + 999999)//1000000 + w["ring_mv"]
    rise = (p["current_high_ma"]*w["fast_mohm"]+999)//1000
    fall = (max(0, w["event_upper_ma"]-p["current_low_ma"])*w["fast_mohm"]+999)//1000
    return dict(horizon_us=horizon, drift_mv=drift,
                low_mv=p["post_low_mv"]-fall-drift,
                high_mv=p["post_low_mv"]+w["post_span_mv"]+rise+drift)


def screen(x):
    """Checks absent from budget(). Return the first lost prerequisite."""
    p, g, f, env = x["pack"], x["guard"], x["flags"], x["environment"]
    u = x["programmed_ma"]
    if x["scope"] != "synthetic arithmetic only" or x["authorized_W"] != 0:
        return "scope"
    if not f["roster"] or not f["cold_profile"] or not p["profile"]:
        return "identity"
    if not f["calibration"] or not 0 <= env["cal_age_days"] < env["cal_days"]:
        return "calibration"
    if not 0 <= env["profile_age_days"] < env["profile_days"]:
        return "profile_expired"
    if not f["clock"] or env["clock_error_us"] < 0 or env["age_us"] < 0:
        return "timebase"
    if f["reverse"] or not f["independent_protection"]:
        return "direction_or_protection"
    if u == 0:
        return "" if f["isolated"] and not p["current_high_ma"] else "not_isolated"
    if f["isolated"] or not f["phase_witness"]:
        return "isolation_or_phase"
    if not env["min_C"] <= env["temp_C"] - env["temp_error_C"] <= (
            env["temp_C"] + env["temp_error_C"]) <= env["max_C"]:
        return "temperature"
    if not env["min_health_pct"] <= env["capacity_lower_pct"] <= 100:
        return "aged"
    if not env["min_soc_pct"] <= env["soc_lower_pct"] <= 100:
        return "state_of_charge"
    if not 0 < x["path"]["efficiency_low_permille"] <= x["path"]["efficiency_high_permille"] <= 1000:
        return "efficiency"
    if not max(p["min_mv"], p["floor_mv"]) + p["margin_mv"] <= p["delivery_mv"] <= p["post_low_mv"]:
        return "delivery_voltage"
    w, d = x["window"], dynamic(x)
    if (w["current_span_ma"] <= 0 or w["post_span_mv"] <= 0 or
            p["current_high_ma"]-p["current_low_ma"] > w["current_span_ma"]):
        return "readback"
    if min(w.values()) < 0 or not w["fast_mohm"] or w["event_upper_ma"] < g["late_ma"]+g["to_arrest_ma"]:
        return "event_bound"
    if d["low_mv"] < p["delivery_mv"] or d["high_mv"] > p["loaded_high_mv"]:
        return "voltage_window"
    if not sag(p, p["delivery_mv"] + d["drift_mv"]):
        return "sag_data"
    if u is not None and not 0 < u <= min(p["max_ma"], p["characterized_ma"], p["bms_ma"]):
        return "non_reduction"
    if not 0 < g["early_ma"] <= g["late_ma"] or g["to_arrest_ma"] < 0:
        return "pickup"
    if any(not 500 <= x[k]["share_hi_permille"] <= 1000 for k in PHASES):
        return "share"
    if any(not allowed(x[k]) for k in PATHS + PHASES):
        return "waveform"
    return ""


def project(x, slot=0):
    """Map to Node and Evidence (monitor.h) including upstream proof duties."""
    p, h, g, f, env = (x[k] for k in ("pack", "path", "guard", "flags", "environment"))
    reason = screen(x)
    serial = 101 + slot
    ident = dict(serial=serial, pack_id=10001+slot, profile_id=p["profile"], policy_revision=1)
    board = dict(id=45001, power_mode=2 if h["power_mw"] else 1, power_mw=h["power_mw"])
    u = x["programmed_ma"]
    # Explicit host test conditions, shared with controls/replay_path.h.
    path = dict(post_min_mv=10400, post_max_mv=31500, bus_min_mv=46000, bus_max_mv=50000,
                loop_uohm=400, export_mw=2944000, rise_uv=190000, command_us=3000,
                status_ms=60, diagnostic_ms=300)
    node = dict(**ident, board=board, path=path, slot=slot, firmware=1, calibration=1,
                policy=1 if u is None else 2, programmed_ma=u or 0,
                **{k: p[k] for k in ("max_ma", "min_mv", "max_mv")})
    e = dict(**ident, board_id=board["id"], session=1, seq=1,
             age_us=env["age_us"]+env["clock_error_us"], valid_for_us=env["valid_for_us"],
             resistance_high_mohm=max(p["resistance_mohm_100ms_1s_10s_long"], default=0),
             nontrip_ma=max(0, g["early_ma"]-x["post"]["above_mean_ma"]),
             arrest_ma=g["late_ma"]+g["to_arrest_ma"])
    for k in ("verified", "fresh", "revoked", "isolated", "pickup_proven"):
        e[k] = f[k]
    e["verified"] &= not reason
    for k in ("characterized_ma", "bms_ma", "floor_mv", "margin_mv", "post_low_mv",
              "loaded_high_mv", "current_low_ma", "current_high_ma"):
        e[k] = p[k]
    for k in ("wiring_ma", "thermal_ma", "branch_hot_ma", "reachable_command_ma",
              "auxiliary_high_ma", "tracking_ma", "efficiency_high_permille", "branch_floor_mv"):
        e[k] = h[k]
    for k in PATHS:
        board[k] = {v: x[k][v] for v in ("mean_ma", "rms_ma", "peak_ma")}
        e[k] = dict(ac_rms_ma=x[k]["ac_rms_ma"], above_mean_ma=x[k]["above_mean_ma"],
                    verified=True)
    # The C structures have no phase fields. Both legs must fit at high tracking.
    phase_caps = [allowed(x[k])*1000 // max(1, x[k]["share_hi_permille"]) for k in PHASES]
    loaded_cap = max(0, sag(p, p["delivery_mv"] + dynamic(x)["drift_mv"]) -
                     h["auxiliary_high_ma"] - x["post"]["above_mean_ma"])
    e["converter_ma"] = min(*phase_caps, loaded_cap, h["converter_ma"])
    return node, e, reason


def limits(x, slot=0):
    """Independent integer projection. Raw command mirrors budget, final adds inspect."""
    n, e, why = project(x, slot)
    p, h = x["pack"], x["path"]
    result = dict(post_wave_ma=allowed(x["post"]), boost_wave_ma=allowed(x["boost"]),
                  phase1_mean_ma=allowed(x["phase1"]), phase2_mean_ma=allowed(x["phase2"]),
                  converter_ma=e["converter_ma"], delivery_sag_ma=sag(p, p["delivery_mv"]+dynamic(x)["drift_mv"]),
                  nontrip_ma=e["nontrip_ma"], arrest_ma=e["arrest_ma"],
                  battery_ma=0, system_ma=0, post_ma=0, boost_ma=0, command_ma=0,
                  branch_mean_ma=0, branch_mw=0, isolated=False,
                  accepted_ma=0, low_mw=0, upper_mw=0, sustained_ma=0,
                  sustained_mw=0, result="reject")

    def reject(reason):
        result["result"] = "reject_" + reason
        return result

    if why:
        return reject(why)
    if not e["verified"] or not e["fresh"] or e["revoked"] or e["age_us"] >= e["valid_for_us"]:
        return reject("evidence")
    if not n["path"]["post_min_mv"] <= p["min_mv"] <= p["max_mv"] <= n["path"]["post_max_mv"] or not p["max_ma"]:
        return reject("identity")
    if not p["current_low_ma"] <= p["current_high_ma"]:
        return reject("measurement")
    if n["policy"] == 2 and not n["programmed_ma"]:
        result.update(isolated=True, result="isolated")
        return result
    if not p["min_mv"] <= p["post_low_mv"] <= p["loaded_high_mv"] <= p["max_mv"]:
        return reject("voltage")
    if not n["path"]["bus_min_mv"] <= e["branch_floor_mv"] <= n["path"]["bus_max_mv"] or any(e[k] <= 0 for k in (
            "bms_ma", "characterized_ma", "wiring_ma", "thermal_ma", "converter_ma",
            "branch_hot_ma", "reachable_command_ma", "auxiliary_high_ma", "tracking_ma", "floor_mv")):
        return reject("missing_bound")
    floor = max(p["floor_mv"], p["min_mv"])+p["margin_mv"]
    battery = min(p["max_ma"], p["characterized_ma"], p["bms_ma"], sag(p, floor))
    branch = min(allowed(x["branch"]), e["branch_hot_ma"])
    top_uw = branch*e["branch_floor_mv"]
    if h["power_mw"]:
        top_uw = min(top_uw, h["power_mw"]*1000)
    gain = p["loaded_high_mv"]*h["efficiency_high_permille"]
    conv = min(e["converter_ma"], result["boost_wave_ma"], top_uw*1000 // gain)
    aux, err = e["auxiliary_high_ma"], e["tracking_ma"]
    system = min(result["post_wave_ma"], e["wiring_ma"], e["thermal_ma"], conv+aux)
    program = min(battery, x["programmed_ma"]) if n["policy"] == 2 else battery
    post = min(system, program)
    result.update(battery_ma=battery, system_ma=system, post_ma=post,
                  branch_mean_ma=branch, branch_mw=top_uw // 1000)
    if p["current_high_ma"] > post or post <= aux:
        return reject("post")
    command = min(e["reachable_command_ma"], max(0, post-aux-err))
    result.update(command_ma=command, boost_ma=post-aux)
    if not e["pickup_proven"] or not 0 < e["nontrip_ma"] <= e["arrest_ma"] <= program:
        return reject("arrest_or_readback")
    cap = min(command, e["nontrip_ma"]-aux-err)
    if cap <= 0 or p["current_high_ma"] > e["nontrip_ma"]:
        return reject("no_tracking_or_pickup_room")
    low = max(0, cap-err)*p["delivery_mv"]*h["efficiency_low_permille"] // 10**6
    high = ((cap+err)*gain+10**6-1) // 10**6
    # An honestly reported mean interval can extend a full width above truth.
    # Preserve that room at BOTH C readback boundaries, independently of the
    # analog crest allowance already embedded in nontrip_ma. The host alone
    # does not reserve this margin. Reach limits continue to apply to commands.
    span = x["window"]["current_span_ma"]
    repeat = max(0, min(cap, min(post, e["nontrip_ma"])-aux-err-span))
    delivery = max(0, repeat-err)*p["delivery_mv"]*h["efficiency_low_permille"] // 10**6
    result.update(accepted_ma=cap, low_mw=low, upper_mw=high,
                  sustained_ma=repeat, sustained_mw=delivery, result="synthetic_only")
    return result
