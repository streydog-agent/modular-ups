"""Cross-check the a4c3c45 sequence against proposed #78 burdens."""
import sys
from itertools import product

from limits import ROOT
from system import BUS, CELL_A, GUARD, RUN_OHM, STAGES, high_root

sys.path.insert(0, str(ROOT / "verification/start"))
import model as transfer_model
sys.path.pop(0)

COMMON, MAIN, START = .035, .030, .120
COLD_MIN = .0485/(.0056*1.01)
EARLY = {10: 8.55, 15: 12.60}
EXCURSION = .600
TRACK = .100


def run_amps(post, power):
    lv = high_root(post-COMMON*CELL_A, COMMON+MAIN, power/.75)
    return lv, power/(.75*lv)+CELL_A


def cold_amps(post, stage, other):
    p = (STAGES[stage]+3*GUARD)/.80
    vin = high_root(post-COMMON*(other+CELL_A), START, p)
    cold = p/vin
    total = cold+other+CELL_A
    return vin, cold, total, post-COMMON*total-MAIN*other


def startup():
    for name, first, pilot, grade, split in (
            ("B24", 24., 24., 15, False),
            ("B24_high", 29.2, 29.2, 15, False),
            ("B24_lower", 24., 24., 10, False),
            ("generic18", 18., 18., 10, False),
            ("generic12", 12., 12., 10, False),
            ("generic12_high_current", 12., 12., 15, False),
            ("generic11", 11., 11., 10, False),
            ("split11_18", 11., 18., 10, True),
            ("split12_18", 12., 18., 10, True),
            ("split12_24", 12., 24., 10, True)):
        # A different pilot uses only its own 75 mA allowance and boost branch.
        pre = pilot/21.78
        ramp = 12/(.60*10.4)  # upper while LV_IN ≥10.4 V
        stages = (("logic", 0.), ("fan1", 0.), ("coil1", pre), ("transfer", ramp))
        cold = [cold_amps(first, s, 0. if split else other) for s, other in stages]
        # Independent Cincon input precharge current before logic.
        precharge = transfer_model.precharge(first, 11.4, .000884, .017, loop=START)
        early = max(precharge["peak_A"]+CELL_A, *(x[2] for x in cold))
        hot = max(precharge["peak_A"], *(x[1] for x in cold))
        vmain = pilot-COMMON*(ramp+CELL_A)-MAIN*ramp if split else cold[-1][-1]
        support_v, support = run_amps(pilot, 85.)
        fan_w = (STAGES["fan2"]+3*GUARD)/.8
        fan_w *= BUS/high_root(BUS, RUN_OHM, fan_w)
        fan_v, fan = run_amps(pilot, fan_w)
        booster = max(support, fan, pre+CELL_A, ramp+CELL_A)
        worst_post = max(early, booster)
        # 100 mA tracking applies only while requesting conversion.
        early_allow = EARLY[grade]-early-(0. if split else TRACK)
        pilot_allow = EARLY[grade]-booster-TRACK
        hot_allow = COLD_MIN-hot
        checks = []
        if min(vmain, support_v, fan_v) < 10.4:
            checks.append("LV")
        if min(c[0] for c in cold) < 9:
            checks.append("primary")
        if min(early_allow, pilot_allow) < EXCURSION:
            checks.append("post")
        if hot_allow < EXCURSION:
            checks.append("cold")
        yield dict(case=name, first_V=first, pilot_V=pilot, split=split, class_A=grade,
                   primary_min_V=min(c[0] for c in cold), LV_min_V=min(vmain, support_v, fan_v),
                   cold_input_A=hot, S01_pretransfer_A=early, pilot_support_A=support,
                   pilot_fan2_A=fan, max_post_A=worst_post, early_pickup_A=EARLY[grade],
                   post_excursion_room_A=min(early_allow,pilot_allow),
                   cold_excursion_room_A=hot_allow, arithmetic="outside_"+"_".join(checks) if checks else "inside_trial")


def transfer():
    # Use the existing solver without altering its module constants. Its cold()
    # subtracts 20 mΩ * 75 mA before solving. Subtract the extra common drop
    # from the supplied voltage, including the worst concurrent ramp draw.
    for v, split, delay in ((24.,False,2000),(29.2,False,2000),(12.,False,2000),
                            (11.,True,2000),(11.,True,10000)):
        other = 0. if split else 12/(.60*10.4)
        equivalent = v - (COMMON-transfer_model.SHARED)*CELL_A - COMMON*other
        for cap, current in product((.000576, .000884), (9., 11.)):
            q = transfer_model.Transfer(post=equivalent, loop=START, current=current,
                                        capacity=cap, boost_lag_us=delay, watts=STAGES["transfer"]+3*GUARD)
            row = transfer_model.transfer(q)
            assert abs(transfer_model.cold(equivalent,q.watts,loop=START)[0] -
                       cold_amps(v, "transfer", other)[0]) < 1e-9
            yield dict(first_V=v, split=split, lag_us=delay, capacity_uF=cap*1e6,
                       limiter_A=current, primary_min_V=row["min_input_V"],
                       bus_min_V=row["min_bus_V"], residual_ms=row["within_300mV_ms"],
                       recharge_ms=row["recharge_bound_ms"], arithmetic=row["result"])
