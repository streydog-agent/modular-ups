"""Steady waveform and step demands. All checks are design sensitivities."""
from itertools import product
from math import ceil, hypot, pi, sqrt
import sys

from limits import ROOT, limits, trial
from replay import station
from system import AC, BUS, C_MAX, C_MIN, DC_OHM, ETA, LAG, TAU, V_INV, historical_budget, inverter

# Reuse only the DP2 piecewise-linear switching model, without its old system loads.
sys.path.insert(0, str(ROOT / "verification/analysis"))
from stage import pair, wave
sys.path.pop(0)


def waveforms():
    """Worst sampled values. Nominal matched inductance cannot bound an aged pair."""
    base = trial()
    duty = historical_budget([base]*3)
    for mv, stress, point in product((24000, 26000, 28400), (False, True), ("run", "reserve", "cap")):
        x = station(mv)
        power = ((duty["head_demand_W"]+duty["transport_W"])/3 if point == "run"
                 else duty["historical_required_each_W"])
        cmd = (limits(x)["accepted_ma"] if point == "cap"
               else ceil(power*1e6/(mv*ETA)) + 100)
        spread = (7.2, 11.) if stress else (8.1, 11.)
        maxima = {}
        count = 0
        for l1, l2, split, freq, angle, hv, lv, amps in product(
                spread, spread, (-.05, .05), (99.497, 100.508), (175., 185.),
                (48., 52.5), (mv*.0009, (mv+800)/1000), ((cmd-100)/1000, (cmd+100)/1000)):
            legs = pair(lv, hv, l1, amps, share=split, f=freq, shift=angle, L2=l2)
            low, high = wave(legs), wave(legs, True)
            assert abs(low.avg-amps) < 1e-7 and abs(high.avg*hv - amps*lv) < 1e-7
            metrics = dict(boost_rms=low.rms, boost_crest=low.peak,
                           boost_ac=low.ac, boost_excursion=low.peak-amps,
                           D503_rms=high.rms, D503_crest=high.peak)
            for j, leg in enumerate(legs, 1):
                metrics.update({f"L{j}_mean": leg.mean, f"L{j}_rms": sqrt(leg.ms),
                                f"L{j}_ac": sqrt(leg.ms-leg.mean**2),
                                f"L{j}_crest": leg.hi, f"L{j}_excursion": leg.hi-leg.mean})
            for k, v in metrics.items():
                maxima[k] = max(v, maxima.get(k, 0.))
            count += 1
        failed = []
        for prefix, label in (("boost", "boost"), ("L1", "phase1"), ("L2", "phase2")):
            for m, k in (("rms","rms_ma"), ("crest","peak_ma"), ("ac","ac_rms_ma"),
                         ("excursion","above_mean_ma"), ("mean","mean_ma")):
                if maxima.get(f"{prefix}_{m}", 0)*1000 > x[label][k]:
                    failed.append(prefix+"_"+m)
        yield dict(floor_V=mv/1000, lower_uH=spread[0], upper_uH=spread[1], point=point,
                   request_mA=cmd, cases=count, **maxima, trial_excess=" ".join(failed) or "none")


def steps():
    """Bound 120 Hz energy excursions and the first incomplete response to a load step."""
    eta = .90
    low_mean = 47.90-.12
    vstart = low_mean-.60
    esr = .020
    # Additional voltage uncertainty for transient qualification, separate from ripple.
    verror = .10
    lag = LAG+TAU
    omega = 2*pi*119.8
    for step, t in product((50, 100, 125, 150, 175, 200, 225, 450), (lag, .010+TAU)):
        dc = step/eta
        # Worst aligned linear load in the same phase, increasing up to 450 W.
        full = inverter(eta, 0.)
        prior = inverter(eta, 0., AC-step)
        wire = DC_OHM*(full["inv_crest_A"]**2-prior["inv_crest_A"]**2)
        # Worst excursion for a sinusoidal step from any phase: 2*A/omega.
        # Include the full wire peak increment over t. Add two periods of peak
        # wire increment as a conservative periodic residual after the response.
        drop = esr*(2*dc+wire)/V_INV
        # Use the same resistance on the DC lead and head bank in this case.
        # Add a separate bound for bank ESR heat during the response.
        heating = esr*((full["inv_crest_A"]+full["wire_W"]*3/V_INV)**2 -
                       prior["inv_crest_A"]**2)
        available = C_MIN*(vstart**2-(BUS+drop+verror)**2)/2
        need = (dc+wire+heating)*t + 2*dc/omega + 2*(wire+heating)/119.8
        yield dict(step_W=step, response_ms=t*1000, ESR_drop_V=drop,
                   usable_J=available, need_J=need, spare_J=available-need,
                   arithmetic="inside_trial" if available >= need else "outside")


def ripple():
    """Unbuffered single-phase current trial. No motor or non-linear load credit."""
    for pf, ohm, cap in product((1., .8), (.002, .020), (C_MIN, .0408, C_MAX)):
        a = AC/(.90*pf*BUS)
        wc = 2*pi*119.8*cap
        # Sinusoidal C and ESR in quadrature. Sum of magnitudes is shown separately.
        vpp = 2*hypot(a/wc, a*ohm)
        yield dict(PF=pf, VA=AC/pf, bus_mF=cap*1e3, ESR_mohm=ohm*1e3,
                   ripple_Arms=a/sqrt(2), peak_to_peak_V=vpp,
                   sum_bound_V=2*(a/wc+a*ohm), spare_V=1.2-vpp,
                   arithmetic="inside_sine_only" if vpp <= 1.2 and pf == 1. else "outside")


def loss():
    """Head only. Compare total load rejection with total source dropout."""
    duty = historical_budget([trial()]*3)
    ceiling = 3*(6.3+1.)*50
    inv = inverter(.90, 0.)
    load_peak = duty["bias_bus_W"]+20+2*inv["inverter_W"]+DC_OHM*inv["inv_crest_A"]**2
    for name, watts, v0, vlimit, amps, required in (
            ("all_sources_gone", load_peak, 47.78-.6, BUS, load_peak/BUS, .001),
            ("load_gone", ceiling, 48.02+.6, 49.635-.2, 3*(6.3+1.), .0001)):
        for esr in (.002, .020):
            up = name == "load_gone"
            drop = amps*esr
            guard = drop+.1
            target = vlimit-guard if up else vlimit+guard
            available = C_MIN/2 * ((target**2-v0**2) if up else (v0**2-target**2))
            duty_w = watts if up else watts+amps**2*esr
            yield dict(case=name, ESR_mohm=esr*1e3, exposure_W=duty_w,
                       available_J=available, deadline_us=required*1e6,
                       model_ceiling_us=1e6*available/duty_w,
                       arithmetic="inside_head_only" if duty_w*required <= available else "outside")
