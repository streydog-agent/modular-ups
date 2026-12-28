"""Distributed B1. Arithmetic, retrospective thermal geometry and deliberate failures only."""
import argparse
import csv
import io
import itertools
import math
import os
import sys
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
V = HERE.parents[1]
ROOT = V.parent
os.environ["OPENBLAS_NUM_THREADS"] = "1"
sys.path[:0] = [str(V / name) for name in ("distributed", "thermal", "tap", "magnetics")]
from bias import check as bias
from balance import Stress, copper, links
from stage import Leg, pair, wave
from network import simulate
from power import dead_loss
from limits import offsets as raw_offsets
from winding import Curve

# For bench planning only. See README for separate installed evidence required.
HOT = Stress("hot", L1=9., L2=11., split=.05, phase=175., kHz=100.508, joint=.0003)
BUS = 48.0
BRANCH_AC = .5
POST_AC = .3
LEADER = True
FOLLOWER = False
PHASE_R = .005 * 1.0275
MAIN_R = .001 * 1.0275
RAW_R = .002 * 1.035
ROLE = {True: "leader", False: "follower"}
PRIMARY = {lead: bias.stage("run", lead, witness=True)[-1] for lead in ROLE}
VHI = 52.5
# Two phase shunts plus GISETA and GISETD, each applied once.
GAIN_MIN = 30.63 / 31.25 * 19.7 / 20 / 1.0275
GAIN_MAX = 31.88 / 31.25 * 20.3 / 20 / .9725


def read(path):
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def post(v, main, lead, common=.080):
    return bias.post(v, PRIMARY[lead], main, common, .80)


def charge_legs(lv, hv, main, output, stress):
    s = stress
    legs = pair(lv, hv, s.L1, main, f=s.kHz, shift=s.phase, share=s.split, L2=s.L2)
    line, rect = wave(legs), wave(legs, True)
    low, high, diverted = copper(legs, output, s, .1)
    # Control and both ground returns. Deleted aggregate R501 and Q561/2
    # are present only as ZERO terms for the thermal estimator's schema.
    low.update(Control=.00343*line.ms, R501=0., Qiso=0., GYC_LV=.40)
    moments = {}
    for n, x in enumerate(legs, 1):
        ch, dis = x.ms*x.on/x.span, x.ms*x.off/x.span
        moments[f"leg{n}_charge_ms_A2"] = ch
        moments[f"leg{n}_deliver_ms_A2"] = dis
        low[f"Q{n+4}02"] = s.rmos * ch
        low[f"Q{n+4}03"] = s.rmos * dis + dead_loss(x)
        low[f"Switch{n}"] = VHI*s.kHz*1e-6*(x.hi*s.ns/2 + 2*s.qoss + s.qrr)
        low[f"R59{n}"] = PHASE_R * x.ms
        dcr = .0026 * (1 + .00393 * 75)
        low[f"L50{n}_dc"] = dcr*x.mean**2
        low[f"L50{n}_ac"] = dcr*s.rac*(x.ms-x.mean**2)
        low[f"L50{n}_core"] = s.core
    moments["overlap_A2"] = (rect.ms - sum(x.ms*x.off/x.span for x in legs))/2
    return legs, line, rect, low, high, moments, diverted


@lru_cache(None)
def solve(v, main, lead, common=.080, contact=.005, branch_contact=.010,
          stress=HOT, ripple=BRANCH_AC, reverse=1.4):
    """Solve mean power with simultaneous pulsed winding losses. No passive start model."""
    brick, aux, total, path = post(v, main, lead, common)
    # Split after the aggregate shunt. The branch's I²R and primary conversion
    # are already in total via bias.post(). Only subtract the share borne by main.
    split_v = v - common * total
    front_r = 3*contact + .0128 + MAIN_R + .005
    front = front_r*(main**2 + POST_AC**2) + common * POST_AC**2
    available = main*split_v - front
    # R502, both links and both holders, branch relay and remaining links.
    export_r = RAW_R + 2*(.021 + .010) + branch_contact + .020
    lv, hv, j = split_v - 1., BUS + 2., available / BUS
    for _ in range(60):
        legs, line, rect, low, high, moments, diverted = charge_legs(lv, hv, main, j, stress)
        high.update(D503=.475*j+.006*rect.ms+reverse,
                    D504=.475*j+.006*(j*j+ripple*ripple)+reverse,
                    C502=.214, R580=.364, MLCC=.060, GYC_HV=.50,
                    export=export_r*(j*j+ripple*ripple))
        energy = available - sum(low.values())
        next_j = (energy - sum(high.values())) / BUS
        next_lv, next_hv = energy/main, BUS + sum(high.values())/j
        if next_j <= 0 or next_lv <= 0:
            raise ValueError("no delivery")
        if max(abs(next_j-j), abs(next_lv-lv), abs(next_hv-hv)) < 1e-9:
            break
        lv, hv, j = next_lv, next_hv, next_j
    else:
        raise ValueError("did not converge")
    assert abs(rect.avg-j) < 1e-7 and abs(line.avg-main) < 1e-7
    auxiliary = v*(total-main)
    contacts = v*main-available
    losses = dict(**low, **high, contacts=contacts, aux=auxiliary)
    loss = sum(losses.values())
    # Independent conservation check from primary input, taps and segregated paths.
    assert abs(loss+BUS*j - v*total) < 1e-7
    assert abs(contacts+auxiliary - path - PRIMARY[lead]/.8 - front -
               split_v*(bias.GUARD+bias.AFTER+bias.PRE)) < 1e-7
    base = dict(grid_mm=.1, sheet_factor=stress.sheet, wear="clean", DC_W=BUS*j,
                input_loss_W=loss, **moments)
    base.update({key+"_W": value for key, value in losses.items()})
    return dict(v=v, main=main, total=total, aux=aux, brick=brick, primary=PRIMARY[lead],
                lv=lv, hv=hv, j=j, net=BUS*j, loss=loss, legs=legs, line=line, rect=rect,
                front=front, common_loss=total**2*common, back_A=diverted, base=base)


def temperatures(row, contact="screen", flow="installed", seam=13.):
    b = dict(row["base"])
    # Replace fixed legacy 13.63775 W overhead inside simulate() exactly.
    b["input_loss_W"] -= 13.63775
    out, rise = simulate(b, duct=flow, mode=contact, seam_A=seam)
    assert abs(out["heat_W"] - row["loss"] - out["seam_W"]) < 1e-7
    return out, rise

# Trial key components. The physical current code must change independently
# of the voltage profile. Zero means the key and *all* start/source paths open.
# Every rate and response below must be measured before using the corresponding row.
BINS = {
    "low": (12.8, 14.4, 5230, 12100),
    "edge": (24., 26.8, 21500, 2000),
    "high": (25.6, 26.8, 21500, 2000),
    "upper": (27.2, 27.8, 21500, 1620),
    "full": (28.3, 29.2, 21500, 1100),
}
RIPPLE_PEAK = .60
STEP_US = 9.
VREF_MIN, VREF_MAX = 3.25, 3.41
VBRANCH_MIN = 46.


def sides(x, tol=.005):
    return (x * (1 - tol), x * (1 + tol))


@lru_cache(None)
def key(r):
    spread, intrinsic = raw_offsets()
    # R97020/R97021 with U97000, center exactly half its own REF3.
    out = []
    for ref, top, bot, sign in itertools.product(sides(3, .003), sides(590+r), sides(10000), (-1, 1)):
        setting = ref * bot/(top + bot)
        sense = (setting - .5*ref + sign*.0063) / (50 * (1 - sign*.00021))
        out.append((sense + sign*(spread + intrinsic)) / (.002 * (1 - sign*.035)))
    return min(out), max(out) + bias.PRE


@lru_cache(None)
def crossing(top, bot):
    values = []
    for ref, a, b, c, d, sign in itertools.product(
            sides(3, .003), sides(top), sides(bot), sides(49900), sides(4990), (-1, 1)):
        values.append((ref*b/(a+b)+sign*.006)*(1+c/d)+sign*.005)
    return min(values), max(values)


def dac_trip(code):
    # Trial total unadjusted error after calibration, plus comparator and
    # sensor offsets. Reference is VDDA, not a nominal V3V3 constant.
    return tuple((v*(code+sign*23)/4095 + sign*(.006 + .008)) /
                 (.100*(1-sign*.0275)*(1-sign*.00021))
                 for v, sign in ((VREF_MIN, -1), (VREF_MAX, 1)))


def breaker(r):
    # Equation 3, with 1.2 V and 90 normalization. This is a proxy only.
    return tuple(((12 * 50 * (1+sign*.001) / (r*(1-sign*.001))) *
                  (threshold/1.2) * (90/gain) + sign*.0021) /
                 (.001*(1-sign*.0275))
                 for sign, threshold, gain in ((-1, 1.08, 97.), (1, 1.32, 82.)))


def rms_limit(temp, rated, hot_r):
    return math.sqrt(max(0, rated * min(1., (170.-temp)/100.))/hot_r)


def holder_limit(temp, hot_r=.021):
    return min(10*.75*.90, math.sqrt({60: .90, 65: .50}[temp]/hot_r))


def cmd(d):
    return 25*d/1600


def phase_delta(v, l=9.):
    # Upper triangular flux integral over 0..v at the highest leg voltage.
    a = min(v, VHI/2)
    return a * (1 - a/VHI) * 1000/99.497/l


def phase_limit(v, ipk=14.0145845, l=9.):
    swing = phase_delta(v, l)
    max_phase_mean = ipk - swing/2 if ipk >= swing else ipk**2/(2*swing)
    return max_phase_mean/.525


def decoder_excursion(late, t=STEP_US):
    # Largest *increment*, not the peak of a real source short.
    return (GAIN_MAX*25+4.868-late)*(1-math.exp(-t/171.))


def physical_key(user):
    for r in (0, 100., 200., 301., 402., 511., 619., 732., 845., 1000., 1130.,
              1270., 1430., 1620., 1870., 2000., 2210., 2490., 2740., 3010.,
              3320., 3650., 4020., 4420., 4870., 5360., 5900., 6490.):
        early, late = key(r)
        if late + decoder_excursion(late) <= user:
            return r, early, late
    return None


def program(name, user, lead=LEADER, air=60, l=9., common=.080):
    """Largest provisional integer duty below each *stated* screen."""
    v, rec, uv, ov = BINS[name]
    uvl, uvh = crossing(10000, uv)
    ovl, ovh = crossing(ov, 10000)
    k = physical_key(user)
    if k is None:
        return None
    r, early, late = k
    # The post key, never the DAC, owns total response. The steady DAC
    # ceiling includes auxiliary draw but cannot cap the raw wake branch.
    j_rms = holder_limit(air)
    export_cap = VBRANCH_MIN * math.sqrt(j_rms*j_rms-BRANCH_AC**2) / rec
    candidates = dict(K402=math.sqrt(16.**2 - POST_AC**2),
                      phase=phase_limit(rec, l=l), export=export_cap,
                      OC_proxy=breaker(36500)[0]-RIPPLE_PEAK)
    for ticks in range(1600, 0, -1):
        high = GAIN_MAX * cmd(ticks)
        if high >= min(candidates.values()):
            continue
        pin, aux, total, _ = post(v, high, lead, common)
        if total+RIPPLE_PEAK >= min(early, user) or pin < 9 or aux >= 4.185:
            continue
        if v - common*(total+RIPPLE_PEAK) <= uvh:
            continue
        # Maximal DAC code satisfying late main plus maximum static auxiliary.
        room = min(user-(total-high), 16.)
        dac = min(4095, math.floor((room*.100*.9725*.99979-.014)*4095/VREF_MAX-23))
        amin, amax = dac_trip(dac)
        if VREF_MIN*(dac-23)/4095 < .2 or amin <= high:
            continue
        assert amax <= room+1e-8
        low = GAIN_MIN * cmd(ticks)
        return dict(r=r, early=early, late=late, code=dac, amin=amin, amax=amax,
                    ticks=ticks, low=low, high=high, aux=aux, total=total, pin=pin,
                    uv_low=uvl, uv_high=uvh, ov_low=ovl, ov_high=ovh, **candidates)
    return None


def records():
    yield ("profile", "post_min_V", "post_max_V", "holder_air_C", "optional_limit_A",
           "series_key_ohm", "UV_key_ohm", "OV_key_ohm", "UV_min_V", "UV_max_V",
           "OV_min_V", "OV_max_V", "cold_UV_room_mV", "raw_early_A", "raw_late_A",
           "decoder_room_us", "DAC_code", "main_early_A", "main_late_A", "K402_A",
           "U401_proxy_A", "phase_combined_A", "export_to_main_A", "max_trial_ticks",
           "main_low_A", "main_high_A", "aux_A_at_high", "total_A_at_high",
           "12_module_V", "steady", "clearance")
    for name, (v, rec, uv, ov) in BINS.items():
        for air, user in itertools.product((60, 65), (0, 4, 6, 8, 10, 12, 15)):
            p = program(name, user, air=air)
            if not p:
                yield (name, v, rec, air, user, *([""]*18), 0, *([""]*5), "off", "HOLD")
                continue
            room = -171*math.log1p(-(user-p["late"])/(GAIN_MAX*25+4.868-p["late"]))
            cold = v - 1.1 - .080*.053 - p["uv_high"]
            state = ("cold UV" if cold < 0 else "7205 overvoltage" if rec > 28
                     else "test delivery")
            assert p["early"] > p["total"]+RIPPLE_PEAK
            assert p["late"]+decoder_excursion(p["late"]) <= user
            assert p["amin"] > p["high"] and p["amax"]+p["total"]-p["high"] <= user+1e-9
            yield (name, v, rec, air, user, p["r"], uv, ov, p["uv_low"], p["uv_high"],
                   p["ov_low"], p["ov_high"], cold*1000, p["early"], p["late"], room,
                   p["code"], p["amin"], p["amax"], p["K402"], p["OC_proxy"],
                   p["phase"], p["export"], p["ticks"], p["low"], p["high"], p["aux"],
                   p["total"], p["pin"], state, "HOLD")


def limits():
    yield ("basis_C", "phase_RMS_A", "main_shunt_RMS_A", "post_or_export_shunt_RMS_A",
           "S0_selection_A", "G2R_carry_nameplate_A", "link_holder_RMS_A",
           "link_5A_0.5AC_W", "clearance")
    for t, correction in ((23, 1.), (30, 1.03), (40, 1.08), (50, 1.14),
                          (60, 1.23), (65, None), (70, None), (85, None), (100, None),
                          (125, None), (130, None), (150, None), (170, None)):
        yield (t, rms_limit(t, 4., PHASE_R), rms_limit(t, 8., MAIN_R),
               rms_limit(t, 1., RAW_R), 20/correction if correction else "",
               16 if t <= 70 else "", holder_limit(t) if t in (60, 65) else "",
               .021*(25+BRANCH_AC**2), "HOLD")


TARGET = replace(HOT, rac=2., core=1., rmos=.007, qoss=91., qrr=122., ns=35., joint=.00015)
TRIALS = {
    "hot": {},
    "target": dict(stress=TARGET, reverse=.1),
    "contacts": dict(contact=.030, branch_contact=.100),
    "low_L": dict(stress=replace(HOT, L1=8.1, L2=8.1)),
    "worst_sheet": dict(stress=replace(HOT, L1=7.2, L2=7.2, rac=8., core=4.,
                                        ns=90., sheet=1.5, phase=185.)),
}
# Position order S01 at inverter ... S03 at key.
SETTINGS = {
    "low": ("low", 575, False),
    "edge": ("edge", 640, False),
    "high": ("high", 640, False),
    "upper": ("upper", 640, False),
    "full": ("full", 618, False),
    "low_trim": ("low", 600, True),
    "upper_trim": ("upper", 676, True),
    "full_trim": ("full", 650, True),
}


@lru_cache(None)
def corners(setting, lead, trial):
    name, ticks, trimmed = SETTINGS[setting]
    v, rec = BINS[name][:2]
    low, high = (sides(cmd(ticks), .1/cmd(ticks)) if trimmed
                 else (cmd(ticks)*GAIN_MIN, cmd(ticks)*GAIN_MAX))
    p = program(name, 15., lead=lead)
    assert high <= p["OC_proxy"] and high <= p["export"]
    _, _, tot, _ = post(v, high, lead)
    assert tot + RIPPLE_PEAK <= p["early"]
    assert p["amin"] > high
    cases = [solve(supply, demand, lead, **TRIALS[trial])
             for supply, demand in itertools.product((v, rec), (low, high))]
    floor = min(cases, key=lambda x: x["net"])
    # No efficiency credit when screening the export at the recovered high.
    j = high*rec/VBRANCH_MIN
    rms = math.hypot(j, BRANCH_AC)
    assert rms <= holder_limit(60)
    return floor, cases, j, rms


def operate():
    yield ("setting", "role", "loss_case", "ticks", "command_A", "R401_A_min", "R401_A_max",
           "min_DC_W", "floor_post_A", "floor_post_W", "floor_module_in_V", "floor_main_loss_W",
           "floor_aux_incl_path_W", "max_total_A", "max_loss_W", "max_diversion_A",
           "phase1_peak_A", "phase2_peak_A", "phase1_rms_A", "phase2_rms_A",
           "L_IN_peak_A", "L_IN_rms_A", "D503_peak_A", "D503_rms_A",
           "export_high_A", "export_rms_A", "link_hot_W", "clearance")
    for setting, lead, trial in itertools.product(SETTINGS, ROLE, TRIALS):
        floor, cases, j, rms = corners(setting, lead, trial)
        ticks = SETTINGS[setting][1]
        aux = floor["base"]["aux_W"]
        assert floor["net"] <= BUS*j
        yield (setting, ROLE[lead], trial, ticks, cmd(ticks), floor["main"],
               max(r["main"] for r in cases), floor["net"], floor["total"],
               floor["v"]*floor["total"], floor["brick"], floor["loss"]-aux, aux,
               max(r["total"] for r in cases), max(r["loss"] for r in cases),
               max(r["back_A"] for r in cases),
               *(max(r["legs"][n].hi for r in cases) for n in (0, 1)),
               *(max(math.sqrt(r["legs"][n].ms) for r in cases) for n in (0, 1)),
               *(max(getattr(r[key], attr) for r in cases)
                 for key in ("line", "rect") for attr in ("peak", "rms")),
               j, rms, .021*rms*rms, "HOLD")


def heat():
    yield ("setting", "loss_case", "contact", "flow", "CFM", "seam_A", "post_V", "R401_A",
           "dissipated_W", "case_rise_K", "floor_rise_K", "winding_rise_K",
           "Q_rise_K", "D_rise_K", "phase_shunt_rise_K", "C502_rise_K", "air_out_rise_K",
           "max_inlet_if_S0_at_case_C", "clearance")
    for setting, trial in itertools.product(SETTINGS, TRIALS):
        _, cases, _, rms = corners(setting, True, trial)
        row = max(cases, key=lambda x: x["loss"])
        checks = [("screen", "installed")]
        if setting in ("high", "upper_trim") and trial == "hot":
            checks += [("adverse", "installed"), ("screen", "combined"), ("screen", "stall")]
        for condition, flow in checks:
            out, t = temperatures(row, condition, flow, 3*rms)
            yield (setting, trial, condition, flow, out["CFM"], out["through_A"],
                   row["v"], row["main"], out["heat_W"], t["body"], t["floor"],
                   max(t["L501"], t["L502"]), max(t[q] for q in ("Q502","Q503","Q602","Q603")),
                   max(t["D503"], t["D504"]), max(t["R591"], t["R592"]), t["C502"],
                   t["exhaust"], 60-t["body"], "HOLD")


def kits():
    yield ("S01", "S02", "S03_leader", "loss_case", "DC1_W", "DC2_W", "DC3_W",
           "S03_segment_rms_A", "S02_segment_rms_A", "S01_segment_rms_A", "trunk_loss_W",
           "endpoint_W", "inv_eff", "wire_loss_at_450_W", "pin_floor_at_450_V",
           "AC_available_before_rating_W", "margin_450_DC_W", "recovery_1ms_min_ms",
           "clearance")
    rosters = [(k, k, k) for k in ("low", "edge", "high", "upper", "full")] + [
        ("low", "high", "upper"), ("low_trim", "upper_trim", "upper_trim"),
        ("high", "upper", "upper")]
    for roster, trial in itertools.product(rosters, ("hot", "target", "contacts")):
        src = [corners(p, n==2, trial) for n, p in enumerate(roster)]
        watts = [item[0]["net"] for item in src]
        links = [sum(item[-1] for item in src[n:]) for n in (2, 1, 0)]
        trunk = .002*sum(i*i for i in links)+.0004*links[-1]**2
        endpoint = 22.
        for eta in (.80, .85, .91):
            # Unbuffered unity-PF pulse comparison at 45 V, 20 mOhm inverter feed.
            wire = 1.5*.020/45**2
            required = 450/eta
            pin = VBRANCH_MIN - .020*2*required/45
            dc = sum(watts)-trunk-endpoint
            available = 2*dc/(1+math.sqrt(1+4*wire*dc))
            need = required+wire*required**2
            head = dc-need
            assert math.isclose(dc, available+wire*available**2, abs_tol=1e-8)
            assert pin > 45
            yield (*roster, trial, *watts, *links, trunk, endpoint, eta, wire*required**2,
                   pin, eta*available, head, (need+endpoint+trunk)/head if head>0 else "", "HOLD")


def pulses():
    yield ("post_V", "L0_uH", "bias_current_factor", "IPK_A", "delay_us",
           "peak_A", "stored_at_peak_mJ", "decline_to_zero_us", "extinction_us",
           "leg_A2s", "into_46V_mJ", "into_87V1_mJ", "model", "clearance")
    pickup = float(read(V / "outer-loop/Peak.csv")[-1]["peak_A"])
    for v, (l, shift), delay in itertools.product(
            (14.4, 26.8, 29.2), ((8.1, 0.), (11., 0.), (9., .8)),
            (0., .18, .75, 3., 5.5, 9.)):
        winding = Curve(l, shift)
        phi = winding.moment(pickup)+v*delay
        try:
            peak = float(winding.current(phi))
        except ValueError:
            yield (v, l, shift, pickup, delay, *([""]*7), "past last bias point", "HOLD")
            continue
        energy = winding.moment(peak, 1)/1000
        fall = phi/(VBRANCH_MIN-v)
        i2 = ((winding.moment(peak, 2)-winding.moment(pickup, 2))/v +
              winding.moment(peak, 2)/(VBRANCH_MIN-v))*1e-6
        out = energy*VBRANCH_MIN/(VBRANCH_MIN-v)
        clamp = energy*87.1/(87.1-v)
        assert peak >= pickup-1e-9 and out > clamp > energy
        yield (v, l, shift, pickup, delay, peak, energy, fall, delay+fall, i2, out, clamp,
               "shifted" if shift else "fixed sensitivity", "HOLD")


def phase_cases():
    yield ("case", "v_L_V", "v_H_V", "L_uH", "mean1_A", "mean2_A",
           "pk1_A", "pk2_A", "rms1_A", "rms2_A", "R591_W", "R592_W",
           "total_mean_A", "total_rms_A", "total_pk_A", "high_rms_A",
           "high_pk_A", "vs_K402_16A_mean", "clearance")
    for case, vl, vh, l, mean, share in (
            ("normal_hot", 23., 51., 9., 10.65, .05),
            ("leg_2_off", 23., 51., 9., 10.65*.525, 1.),
            ("leg_1_off", 23., 51., 9., 10.65*.475, -1.),
            ("forced_survivor", 23., 51., 9., 10.65, 1.),
            ("forced_survivor_low_L", 23., 51., 8.1, 10.65, 1.),
            ("two_legal_legs", 12., 48., 11., 18., 0.),
            ("late_IPK_repeat", 29.2, 46., 11., 2*25.2196417-29.2*(1-29.2/46)*10/11., 0.)):
        legs = [Leg(vl, vh, l, mean*frac, n*.5) if frac else None
                for n, frac in enumerate(((1+share)/2, (1-share)/2))]
        active = [leg for leg in legs if leg is not None]
        line, rect = wave(active), wave(active, True)
        if case == "two_legal_legs":
            assert all(x.hi < 14.014 and x.ms*PHASE_R < 2.8 for x in legs)
            assert mean > 16 and line.rms > 16
        if case == "forced_survivor":
            assert legs[0].hi > 14.014
        yield (case, vl, vh, l, *(x.mean if x else 0 for x in legs),
               *(x.hi if x else 0 for x in legs),
               *(math.sqrt(x.ms) if x else 0 for x in legs),
               *(x.ms*PHASE_R if x else 0 for x in legs),
               mean, line.rms, line.peak, rect.rms, rect.peak,
               "above" if mean>16 else "within current only", "HOLD")


def tank():
    yield ("post_V", "cap_uF", "L_each_uH", "shorted_legs", "initial_each_A",
           "total_pk_A", "time_to_zero_V_us", "energy_mJ", "D501_decaying_from_A",
           "tail_us", "tail_A2s", "clearance")
    for v, cap, l, count in itertools.product((14.4, 26.8, 29.2), (63.72, 114.2, 137.04),
                                              (8.1, 11.), (1, 2)):
        leq = l/count
        i0 = 10.*count
        peak = math.sqrt(i0**2 + cap*v*v/leq)
        first = math.sqrt(leq*cap)*math.atan(v*math.sqrt(cap/leq)/i0)
        energy = .5*leq*peak**2
        # Ideal zero source, diode assumed to take all current after terminal
        # reaches -0.6 V, capacitor left at -0.6 V. No SOA or ESR guarantee.
        onset = math.sqrt(peak**2 - cap*.6**2/leq)
        tail = leq*onset/.6
        assert math.isclose(energy, .5*cap*.6**2+.5*onset*tail*.6)
        yield (v, cap, l, count, 10., peak, first, energy/1000, onset, tail,
               onset*onset*tail*1e-6/3, "HOLD")


def pickup():
    yield ("stage", "unloaded_V", "R_pack_ohm", "R_common_ohm", "main_A",
           "12_W", "loaded_post_V", "module_in_V", "module_in_A", "total_A",
           "post_to_module_and_pack_loss_W", "challenge", "clearance")
    for v, rb, rc in ((11., 0., .12), (12.8, .03, .08), (12.8, .30, .08),
                      (12.8, .45, .12), (26.8, .04, .08)):
        for state, main in (("fan_start", 0.), ("pickup", 0.), ("overlap", 0.),
                            ("run", 9.), ("stall", 9.), ("overlap", 9.)):
            power = bias.stage(state, True, witness=True)[-1]
            try:
                pin, ia, total, loss = bias.post(v, power, main, rc+rb)
            except ValueError:
                yield (state,v,rb,rc,main,power, *([""]*5), "collapse", "HOLD")
                continue
            loaded = v - rb*total
            uv = crossing(10000, 5230 if v<15 else 21500)[1]
            reasons = []
            if pin<9:
                reasons.append("line")
            if ia>=4.185:
                reasons.append("eFuse")
            if loaded-rc*total < uv:
                reasons.append("raw UV")
            if total>=key(0)[0]:
                reasons.append("post")
            if v==11 and main and state=="overlap":
                assert pin>9 and ia>4.185 and math.isclose(loss,22.39656716156,abs_tol=1e-8)
            yield (state, v, rb, rc, main, power, loaded, pin, ia, total, loss,
                   "+".join(reasons) or "static only", "HOLD")


def pending():
    """Adverse energy through one stale epoch, separated from any damage limit."""
    yield ("sample_age_ms", "extra_epoch_ms", "boundary_ms", "duration_ms",
           "through_A_each", "input_W", "residual_J", "total_J", "initial_V",
           "after_V_ideal", "path_and_step_V", "local_V_trial", "OVPA_low_V",
           "room_ms", "state", "clearance")
    ov = float(read(ROOT / "electronics/Power/Guard.csv")[0]["Low"])
    tail = max(r[10] for r in pulses() if r[0] == 26.8 and r[4] == .75)
    v = BINS["high"][1]
    c = 6 * .0068 * .8
    amps = cmd(640)*GAIN_MAX + RIPPLE_PEAK
    power = 3*v*amps
    residual = .5*3*137.04e-6*v*v + 6*tail/1000
    for age, epoch, vi, drop in itertools.product((.8, 2.1), (0., 1.5, 2.), (48., 50.),
                                                 (0., 1.15, 1.55)):
        dt = age + epoch + .01
        incoming = power*dt/1000+residual
        vf = math.sqrt(vi**2+2*incoming/c)
        room = (c*((ov-drop)**2-vi**2)/2-residual)*1000/power
        assert math.isclose(.5*c*(vf**2-vi**2), incoming, rel_tol=1e-9)
        if age == 2.1 and epoch == 2 and vi == 48 and drop == 1.55:
            assert vf < ov and vf+drop > ov and dt > room
        yield (age, epoch, .01, dt, amps, power, residual, incoming, vi, vf, drop, vf+drop,
               ov, room, "possible OVPA" if vf+drop >= ov else "below earliest proxy", "HOLD")


def replay():
    control = {r[0]:r for r in csv.reader((ROOT/"electronics/Control/Netlist.csv").read_text().splitlines())}
    power = {r[0]:r for r in csv.reader((ROOT/"electronics/Power/Netlist.csv").read_text().splitlines())}
    assert all(r not in control for r in ("R501","R8400","Q561","Q562"))
    assert all("L_IN" in control[r][4] for r in ("D501","C551","C552","C553"))
    assert "INA241A4" in control["U8401"][2] and "TLV3201" in control["U531"][2]
    for r, text in (("D503","STPS30100ST"), ("D504","STPS30100ST"), ("D507","STTH8R04"),
                    ("R518","76k8"), ("L501","10u"), ("L502","10u"), ("U501","LM5170")):
        assert text in power[r][2], power[r]
    assert all("5L00" in power[r][2] for r in ("R591","R592"))
    assert all("BSC035" in power[r][2] for r in ("Q502","Q503","Q602","Q603"))
    assert 22.72 < PRIMARY[True] < 22.73 and 19.25 < PRIMARY[False] < 19.26
    assert physical_key(0) is None and program("low", 4) is None
    assert program("high", 15, air=65)["ticks"] < program("high",15)["ticks"]
    assert math.isclose(key(0)[1],14.04832462566)
    assert program("edge",15)["uv_high"] > 24-1.1
    assert BINS["full"][1]>28 and BINS["upper"][1]<28
    print(f"Command sensitivity {GAIN_MIN:.5f}…{GAIN_MAX:.5f}, key 0 Ω {key(0)}")
    print(f"U401 proxy 43k {breaker(43000)}, 36k5 {breaker(36500)}")
    for c, r, v, i in ((.9, 1.01, 1.1, 97.), (1.1, .99, 1.4, 65.)):
        r *= 100000
        t = -68e-9*c*r*math.log1p(-v/(i*1e-6*r))
        print(f"U401 timer {t*1e6:.2f} us to comparator")
    print(f"Filter response to 18 A after 10 µs {18*(-math.expm1(-.01)):.4f} A")
    print(f"F2401 unbuffered illustration {450/.85/45*math.sqrt(1.5):.3f} A RMS at 45 V")
    for x in (40., 50., 55., 60.):
        print(f"Sag {x:.0f} mΩ permits at most {(26.4-25.6-.1)*1000/x:.3f} A in that window")
    print("J589 and M06 hot milliohms", links()["J589_mOhm"], links()["M06_with_end_mOhm"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("assertions required")
    replay()
    for name, make in (("Programs", records), ("Ratings", limits), ("Operating", operate),
                       ("Thermal", heat), ("Kits", kits), ("Phase", phase_cases),
                       ("Pulse", pulses), ("Tank", tank), ("Pickup", pickup), ("Pending", pending)):
        data = list(make())
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        for row in data:
            assert len(row)==len(data[0]), row
            writer.writerow([f"{x:.6f}" if isinstance(x, float) else x for x in row])
        path = HERE/(name+".csv")
        if args.write:
            path.write_text(out.getvalue())
        assert path.read_text()==out.getvalue(), f"stale {path}"
    print("Replayed B1 trials and failures. HOLD, zero approval.")


if __name__ == "__main__":
    main()
