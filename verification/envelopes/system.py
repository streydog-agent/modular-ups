"""BUS48 demand and loss sensitivities. Historical replay has no admission authority."""
import math
from limits import ROOT, limits, read_csv, trial
from replay import changed, observed, profile, rolling, station

STAGES = {r["stage"]: float(r["total_W"]) for r in read_csv(ROOT/"verification/start/Stages.csv")}
FEEDS = [r for r in read_csv(ROOT/"verification/shared/Feeders.csv") if r["case"] == "run"]
BUS = 46.0                  # historical head-voltage trial
AC = 450.0
PROBE_V5_A = 0.055          # #78 incremental monitor trial per station
GUARD = PROBE_V5_A*5/.8     # at the 12 V stage
RUN_OHM = .060              # selected-input loop after transfer
DC_OHM = .020               # unverified head-to-inverter DC path
CELL_A = .075               # per-pack residual current trial besides boost
ETA = .84                   # hypothetical post-to-branch lower ratio on boost draw
LAG = .002
TAU = .002214
HEAD = .0004                # assumed lumped common head loop
C_MAX = .055
C_MIN = .0408*.80
V_INV = 45.0                # historical pin-voltage trial


def high_root(volts, ohm, watts):
    d = volts**2 - 4*ohm*watts
    if d <= 0:
        raise ValueError("No high-voltage equilibrium")
    return (volts + math.sqrt(d))/2


def bias(n=3, eta=.80, extra=GUARD):
    inc = sum(float(r["each_station_W"])/(1 if r["rail"] == "SYS12" else .8)
              for r in FEEDS)
    output = STAGES["run"] + (n-3)*inc + n*extra
    primary = output/eta
    pin = high_root(BUS, RUN_OHM, primary)
    return output, BUS*primary/pin


def transport(xs, bounds, mohm=1., extra=PROBE_V5_A):
    """Trial upper envelopes. No auxiliary-return cancellation credit for heat."""
    assert len(xs) == len(bounds)
    r = mohm*.001
    vmin = dict(SYS12=10.892929, SYS5=4.859650, SYS3V3=3.231312, SYS10V5=10.451602)
    aux = [float(f["each_station_W"])/vmin[f["rail"]] +
           (extra if f["rail"] == "SYS5" else 0) for f in FEEDS]
    # RMS upper via triangle inequality across station waveforms. Sum each
    # branch mean bound plus crest for the voltage-drop check.
    rms = [math.hypot(b["upper_mw"]/(1000*BUS), x["branch"]["ac_rms_ma"]/1000)
           for x, b in zip(xs, bounds)]
    peak = [b["upper_mw"]/(1000*BUS)+x["branch"]["above_mean_ma"]/1000
            for x, b in zip(xs, bounds)]
    watts, rise, lower_loss = HEAD*sum(rms)**2, HEAD*sum(peak), 0.
    for i in range(len(xs)):
        m = len(xs)-i
        # Use the sum of magnitudes for P2. DC constant auxiliary load trial.
        watts += r*(sum(rms[i:])**2 + (sum(rms[i:])+m*sum(aux))**2)
        rise += r*(2*sum(peak[i:]) + m*sum(aux))
        lower_loss += r*sum((m*a)**2 for a in aux)
    return watts, rise, lower_loss


def inverter(eta, idle, watts=AC, path=DC_OHM, pf=1.):
    mean = watts/eta + idle
    amplitude = watts/(eta*pf)
    current = mean/V_INV
    rms = math.hypot(mean, amplitude/math.sqrt(2))/V_INV
    peak = (mean+amplitude)/V_INV
    return dict(inverter_W=mean, inv_mean_A=current, inv_rms_A=rms, inv_crest_A=peak,
                wire_W=path*rms*rms, inv_floor_V=BUS-path*peak)


def headroom(available_w, demand_w, *, deficit_j=None, recovery_s=None):
    """Return gross W and W after average recovery. Neither qualifies dynamics.
    No implicit reserve or time limit. Missing transition data leave the second value open.
    """
    if any(not math.isfinite(x) or x < 0 for x in (available_w, demand_w)):
        raise ValueError("Need finite nonnegative source and load bounds")
    gross = available_w - demand_w
    if deficit_j is None and recovery_s is None:
        return gross, None
    if (deficit_j is None or recovery_s is None or not math.isfinite(deficit_j)
            or not math.isfinite(recovery_s) or deficit_j < 0 or recovery_s <= 0):
        raise ValueError("Need a nonnegative energy deficit and positive net recovery time")
    return gross, gross - deficit_j / recovery_s


def historical_reserve(watts):
    # Reproduce only the original sweep, including its assumed recovery time.
    recovery = .5*C_MAX*(48**2-BUS**2)/(.100-LAG-TAU)
    return max(45., .10*watts, recovery)


def historical_budget(xs, eta=.90, idle=0., external=20., mohm=1., path=DC_OHM, guard=GUARD,
           bias_eta=.8, thermal_compare=None, output=AC, static=False):
    b = [limits(x) for x in xs]
    assert all(t["accepted_ma"] for t in b)
    output12, bias_bus = bias(len(xs), bias_eta, guard)
    wires, rise, carried = transport(xs, b, mohm, guard*.8/5)
    inv = inverter(eta, idle, output, path)
    # The P3-P6 conductor estimate must fit within the existing 2 W lump sum.
    # Charge the entire P2 upper to transport once.
    key = "low_mw" if static else "sustained_mw"
    cap = sum(t[key]/1000 for t in b)
    if thermal_compare is not None:
        cap = sum(min(t[key]/1000, thermal_compare) for t in b)
    floor = cap-wires
    allowance = historical_reserve(floor)
    demand = bias_bus+external+inv["inverter_W"]+inv["wire_W"]
    gross, _ = headroom(floor, demand)
    spare = floor-allowance-demand
    req = max(demand/.9, demand+historical_reserve(0))
    each = (req+wires)/len(xs)
    veto = []
    if spare < 0:
        veto.append("power")
    if rise+.010 > .20:
        veto.append("drop")
    if carried/.8 > 2.:
        veto.append("aux")
    if inv["inv_floor_V"] < V_INV:
        veto.append("inverter_drop")
    if mohm >= 2:
        veto.append("rail_windows")
    # 450 W comparison alone. No step request or approved output.
    return dict(load_W=output, eta_inv=eta, eta_bias=bias_eta,
                eta_boost=xs[0]["path"]["efficiency_low_permille"]/1000,
                current_span_mA=xs[0]["window"]["current_span_ma"],
                post_span_mV=xs[0]["window"]["post_span_mv"],
                basis="static_only" if static else "repeat_budget",
                idle_added_W=idle, external_W=external,
                SYS12_W=output12, bias_bus_W=bias_bus, **inv,
                head_demand_W=demand, gross_headroom_W=gross, recovery_margin_W="",
                historical_required_head_W=req, historical_required_each_W=each,
                branch_sum_floor_W=cap, transport_W=wires, rise_mV=rise*1000,
                P3_P6_W=carried, head_floor_W=floor, historical_reserve_W=allowance, historical_spare_W=spare,
                historical_arithmetic="outside_"+"_".join(veto) if veto else "inside_trial")


def budgets():
    strong = [trial() for _ in range(3)]
    weak = changed(pack=dict(characterized_ma=10000), guard=dict(early_ma=8550, late_ma=9750, to_arrest_ma=200))
    legacy = [rolling(0)]*3
    wide = [profile(width=900, current_span=200, post_span=40)]*3
    cases = (
        ("24_static_only", legacy, dict(static=True)),
        ("24_legacy_readback", legacy, {}),
        ("24_design", strong, {}),
        ("24_wide", wide, {}),
        ("24_wide_bias87", wide, dict(bias_eta=.87)),
        ("24_wide_balanced", [profile(width=900, current_span=200, post_span=40, eta=850)]*3,
         dict(bias_eta=.85)),
        ("26_wide", [profile(26000, width=900, current_span=200, post_span=40)]*3, {}),
        ("26_wide_bias87", [profile(26000, width=900, current_span=200, post_span=40)]*3,
         dict(bias_eta=.87)),
        ("24_catalog_ratio", strong, dict(eta=.91)),
        ("24_eff89", strong, dict(eta=.89)),
        ("24_eff88", strong, dict(eta=.88)),
        ("24_fixed40_incremental", strong, dict(eta=.80, idle=20)),
        ("24_fixed40_incremental89", strong, dict(eta=.89, idle=20)),
        ("24_cincon75", strong, dict(bias_eta=.75)),
        ("24_hot_wiring", strong, dict(mohm=2, path=.040)),
        ("24_prior_floor_proxy25", strong, dict(thermal_compare=230)),
        ("24_prior_floor_proxy35", strong, dict(thermal_compare=150)),
        ("24_worn_proxy35", strong, dict(thermal_compare=120)),
        ("24_full_recovery", [station(24000, 29200)]*3, {}),
        ("24_hot_fuse_bay", [changed(branch=dict(rms_ma=4879))]*3, {}),
        ("24_unfiltered_post", [changed(post=dict(ac_rms_ma=3000, above_mean_ma=5100))]*3, {}),
        ("24_weak_middle", [trial(), weak, trial()], {}),
        ("12_all", [station(12000)]*3, {}),
        ("18_all", [station(18000)]*3, {}),
        ("24_18_12", [station(v) for v in (24000,18000,12000)], {}),
        ("24_28_31V5_upper", [station(24000), station(28000), station(30700,31500)], {}),
        ("24_no_new_guard", strong, dict(guard=0.)),
    )
    for name, xs, args in cases:
        yield dict(case=name, **historical_budget(xs, **args))


def voltage_bins():
    """Retain the tightest case from every half-volt bin for each option."""
    for name, options, efficiency in (
            ("narrow", {}, .80),
            ("wide_bias87", dict(width=900, current_span=200, post_span=40), .87),
            ("wide_balanced", dict(width=900, current_span=200, post_span=40, eta=850), .85)):
        yield from sweep(name, profile(**options), efficiency)


def sweep(name, base, bias_eta):
    record = historical_budget([base]*3, bias_eta=bias_eta)
    # Bound common loss by the three branch upper limits, also at bin changes.
    worst_wires, _, _ = transport([base]*3, [dict(upper_mw=289800)]*3)
    required = (record["historical_required_head_W"]+worst_wires)/3
    groups = {}
    p, h, w = base["pack"], base["path"], base["window"]
    width = p["loaded_high_mv"]-p["delivery_mv"]
    last = p["max_mv"]-width
    for lo in range(24000,last+1):
        hi = lo+width
        p.update(post_low_mv=lo+(width+750)//2-w["post_span_mv"],
                 delivery_mv=lo, loaded_high_mv=hi)
        b = limits(base)
        err = h["tracking_ma"]
        request = math.ceil(required*1e9 / (lo*h["efficiency_low_permille"])) + err
        actual = request+err
        cmd_headroom = b["sustained_ma"]-request
        upper = actual*hi/1e6
        max_hi = b["branch_mw"]*1000 // (actual+w["current_span_ma"])
        assert max_hi >= hi
        post = actual + h["auxiliary_high_ma"]
        peak_post = post + base["post"]["above_mean_ma"]
        assert b["sustained_mw"]/1000 >= required and cmd_headroom >= 0
        # The worst actual post mean plus the full readback span must fit
        # both C comparisons, even with adverse independent voltage errors.
        assert post+w["current_span_ma"] <= min(b["post_ma"], b["nontrip_ma"])
        for current_sign in (-1, 1):
            for voltage_sign in (-1, 1):
                x = observed(base, post, current_sign, voltage_sign)
                assert limits(x)["sustained_ma"] >= request
        assert upper <= 289.800001 and peak_post <= base["guard"]["early_ma"]
        assert p["post_low_mv"]-(actual+h["auxiliary_high_ma"])*.060 >= lo
        group = lo // 500
        v = dict(option=name, floor_mV=lo, recovery_mV=hi, capacity_needed_W=required,
                 command_mA=request, static_mA=b["accepted_ma"], max_span_mA=b["accepted_ma"]-request,
                 span_mA=w["current_span_ma"], sustained_mA=b["sustained_ma"], spare_mA=cmd_headroom,
                 post_mean_mA=post, readback_high_mA=post+w["current_span_ma"],
                 post_crest_mA=peak_post, phase_mean_hi_mA=math.ceil(actual*.525),
                 branch_upper_W=upper, branch_mean_hi_A=upper/BUS,
                 max_recovery_mV=max_hi, margin_mV=max_hi-hi)
        # Retain the least command headroom in each half-volt band.
        if group not in groups or cmd_headroom < groups[group]["spare_mA"]:
            groups[group] = v
    for group, v in groups.items():
        yield dict(bin_low_mV=group*500, bin_high_mV=min(last,(group+1)*500-1), **v)


def runtime():
    """Equal deliberate shares, first branch to run out stops all discharge."""
    for name, usable, scope in (
            ("RB24V40_energy_ceiling", [1024]*3, "nominal_only"),
            ("RB24V40_80pct", [1024*.80]*3, "unmeasured"),
            ("RB24V40_80pct_aged", [1024*.80*.80]*3, "unmeasured"),
            ("one_lower_energy", [1024*.80, 1024*.60, 1024*.80], "unmeasured"),
            ("larger_50Ah", [25.6*50*.80]*3, "other_pack_review"),
            ("fourth_station", [1024*.80]*4, "excluded_new_chain")):
        n = len(usable)
        base = historical_budget([trial()]*n)
        station_w = (base["head_demand_W"]+base["transport_W"])/n
        # The battery-side contribution must include tracking spread as well as
        # the auxiliary load. This is an illustrative upper-power allowance.
        post = station_w/ETA + 29.2*(CELL_A+.201)
        # Conservative 30 s at the full 15 A class and 29.2 V. Assume 8 s
        # pre-start at modeled full running draw, then a separate 5 Wh buffer.
        transient = 29.2*15*30/3600 + post*8/3600 + 5
        hours = max(0., min(usable)-transient)/post
        yield dict(case=name, stations=n, scope=scope, min_usable_Wh=min(usable),
                   total_usable_Wh=sum(usable), station_run_W=station_w, post_trial_W=post,
                   transient_Wh=transient, required_per_pack_3h_Wh=3*post+transient,
                   first_stop_h=hours, bias_bus_W=base["bias_bus_W"])
