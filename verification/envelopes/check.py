"""Read-only envelope replay. Explicit --write regenerates only local trial CSVs."""
import argparse
import csv
import io
import math

from limits import HERE, ROOT, dynamic, limits, read_csv, trial
from replay import compare, observed, profile, rolling
from system import headroom, budgets, runtime, voltage_bins
from startup import startup, transfer
from dynamics import waveforms, steps, loss, ripple


def requirements():
    """No synthetic timing or supplier number can grant a physical operating point."""
    assert all(row["decision"] in {"HOLD", "PENDING"} and row["ceiling_now"].startswith("0 ")
               for row in read_csv(ROOT/"docs/Signoff.csv"))
    rows = read_csv(HERE/"Paths.csv")
    expected = {"post","main","cold","boost","phase1","phase2","reservoir","branch",
                "source_link","tee_link","run_feed","bias","bank","inverter_dc","outlet",
                *(f"P{i}" for i in range(1, 7))}
    assert len(rows) == len(expected) and {row["path"] for row in rows} == expected
    for row in rows:
        assert row["status"] == "UNAVAILABLE" and row["authorized_mA"] == "0"
        assert all(not row[k] for k in ("mean_mA","rms_mA","positive_peak_mA","reverse_peak_mA"))
        assert set(row["windows"].split("+")) <= {"dc","ac","pack","start","fast"}
    catalog = read_csv(HERE/"Catalog.csv")
    assert {row["model"] for row in catalog} == {"RB24V40","RB100"}
    sources = {s["model"] for s in read_csv(HERE/"Sources.csv") if len(s["sha256"]) == 64}
    for row in catalog:
        assert row["model"] in sources and row["status"] == "UNAVAILABLE"
        assert not row["qualified_post_mA"] and not row["profile_id"] and not row["qualified_Wh"]
        assert float(row["V_nom"])*float(row["Ah"]) == float(row["Wh"])
        assert float(row["recommended_LVD_V"]) > float(row["BMS_UV_V"])
    assert trial()["authorized_W"] == 0
    # The guard is a requirement on early pickup AND the latest actual current.
    assert limits(trial())["accepted_ma"] == 11585
    assert limits(trial())["sustained_ma"] == 11485
    assert limits(rolling(0))["sustained_ma"] == 11385
    assert limits(rolling(11456+100+75+100))["result"] == "reject_post"
    assert limits(rolling(11585+100+75))["result"] == "reject_post"
    assert math.isqrt(500000000//21) == 4879  # 0.5 W in a trial 21 mΩ hot link, mA


def tracking():
    # At every actual post mean test both signs of independent voltage
    # and current measurement errors. Do not stop at a command or its centre.
    for option, base, minimum in (
            ("narrow", profile(), 4),
            ("wide", profile(width=900, current_span=200, post_span=40), 17)):
        p, h = base["pack"], base["path"]
        cap = limits(base)["sustained_ma"]
        stop = cap+h["tracking_ma"]+h["auxiliary_high_ma"]
        for a, v in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            low, high = 10**6, 10**6
            for actual in range(stop+1):
                x = observed(base, actual, a, v)
                d = dynamic(x)
                low = min(low, d["low_mv"]-p["delivery_mv"])
                high = min(high, p["loaded_high_mv"]-d["high_mv"])
                assert d["horizon_us"] == 3150 and d["drift_mv"] == 8
                assert limits(x)["sustained_ma"] >= cap
            assert min(low, high) >= minimum
            yield dict(case=option, current_sign=a, voltage_sign=v,
                       post_mean_max_mA=stop, samples=stop+1, **x["window"],
                       horizon_us=d["horizon_us"], drift_mv=d["drift_mv"],
                       low_margin_mV=low, high_margin_mV=high, result="synthetic_only")
    for name, base, changes in (
            ("old_errors", profile(current_span=200, post_span=20), {}),
            ("old_voltage", profile(post_span=20), {}),
            ("high_fast_R", profile(), dict(fast_mohm=51)),
            ("skew_boundary", profile(), dict(sample_skew_us=4250)),
            ("extra_skew", profile(), dict(sample_skew_us=5250)),
            ("excess_drift", profile(), dict(unmodeled_slew_mv_s=3000))):
        base["window"].update(changes)
        fail = False
        for a in (-1, 1):
            x = observed(base, 11631, a, a)
            d = dynamic(x)
            b = limits(x)
            fail |= b["result"] == "reject_voltage_window"
            yield dict(case=name, current_sign=a, voltage_sign=a,
                       post_mean_max_mA=11631, samples=1, **x["window"],
                       horizon_us=d["horizon_us"], drift_mv=d["drift_mv"],
                       low_margin_mV=d["low_mv"]-24000,
                       high_margin_mV=24800-d["high_mv"], result=b["result"])
        assert fail == (name != "skew_boundary"), name


def results():
    req, repeat = compare()
    idx = {r["case"]: r for r in req if r["position"] == 1}
    for case in ("phase2_unknown", "revoked", "expired_sample", "expired_profile",
                 "missing_bms", "missing_profile", "late_cut", "no_readback", "aged",
                 "wide_reserve_high", "wide_static_centered", "readback_missing", "readback_wider",
                 "too_hot", "overprogram", "zero_live", "reduce7_no_word", "fast_R_drift"):
        assert not idx[case]["accepted_ma"] and not idx[case]["roster_ok"], case
    assert idx["hot_branch"]["accepted_ma"] < idx["reference24"]["accepted_ma"]
    assert idx["zero_proved"]["isolated"] and idx["last_us"]["roster_ok"]
    assert idx["reduce10"]["accepted_ma"] == 7775 and idx["weak10"]["accepted_ma"] == 7775
    assert idx["recovery29V2"]["accepted_ma"] == 9824
    assert idx["revoked_middle"]["roster_ok"] == 0
    assert idx["mixed_low"]["roster_ok"] == idx["mixed_high"]["roster_ok"] == 1
    yield "Host", req
    cyc = {r["case"]: r for r in repeat}
    assert cyc["old_reserve_high"]["readback_high_mA"] == 11831
    assert cyc["old_static_centred"]["readback_high_mA"] == 11860
    for name in ("old_reserve_high", "old_static_centred"):
        assert cyc[name]["C_latched"]
    for option in ("narrow", "wide87", "balanced"):
        for label in ("reserve", "ceiling"):
            assert all(r["C_third"] for r in repeat if r["case"].startswith(option+"_"+label))
        assert cyc[option+"_over_I1_V1"]["C_latched"]
        assert cyc[option+"_last_sample"]["C_third"]
        assert cyc[option+"_expired_command"]["C_latched"] and cyc[option+"_expired_sample"]["C_latched"]
    yield "Cycles", repeat
    yield "Recovery", list(tracking())
    bins = list(voltage_bins())
    for name, count, minimum in (("narrow", 4401, 27), ("wide_bias87", 4301, 9),
                                 ("wide_balanced", 4301, 90)):
        rows = [r for r in bins if r["option"] == name]
        assert sum(r["bin_high_mV"]-r["bin_low_mV"]+1 for r in rows) == count
        assert min(r["spare_mA"] for r in rows) == minimum
        for r in rows:
            assert r["max_span_mA"] == r["spare_mA"]+r["span_mA"]
    yield "Bins", bins
    assert headroom(600, 550) == (50, None)
    assert headroom(600, 550, deficit_j=3, recovery_s=.05) == (50, -10)
    assert headroom(550, 560, deficit_j=0, recovery_s=1) == (-10, -10)
    for energy, time in [(None,1),(1,None),(-1,1),(1,0),(math.nan,1),(1,math.inf)]:
        try:
            headroom(600, 550, deficit_j=energy, recovery_s=time)
        except ValueError:
            continue
        raise AssertionError("Invalid transition data accepted")
    output = list(budgets())
    watts = {r["case"]: r for r in output}
    assert 7 < watts["24_static_only"]["historical_spare_W"] < 7.1
    assert 1.59 < watts["24_design"]["historical_spare_W"] < 1.60
    assert -3.85 < watts["24_legacy_readback"]["historical_spare_W"] < -3.84
    assert watts["24_eff88"]["historical_spare_W"] < watts["24_eff89"]["historical_spare_W"] < 0
    assert watts["26_wide"]["historical_spare_W"] < watts["24_wide"]["historical_spare_W"] < 0
    assert watts["24_wide_balanced"]["historical_spare_W"] > watts["24_wide_bias87"]["historical_spare_W"] > 1
    for case in ("24_fixed40_incremental", "24_hot_wiring", "24_full_recovery",
                 "24_prior_floor_proxy35", "24_unfiltered_post", "24_hot_fuse_bay",
                 "24_weak_middle", "12_all", "24_18_12"):
        assert watts[case]["historical_arithmetic"].startswith("outside"), case
    for item in output:
        assert item["gross_headroom_W"] == item["head_floor_W"]-item["head_demand_W"]
        assert item["recovery_margin_W"] == ""
    assert watts["24_legacy_readback"]["gross_headroom_W"] > 0
    assert watts["12_all"]["gross_headroom_W"] < 0
    yield "Delivery", output
    yield "Runtime", list(runtime())
    starts = list(startup())
    ok = {s["case"]: s["arithmetic"] == "inside_trial" for s in starts}
    assert ok["B24"] and ok["split12_18"] and not ok["split11_18"] and not ok["generic12"]
    yield "Startup", starts
    transitions = list(transfer())
    assert all(t["arithmetic"] == "inside" for t in transitions if t["lag_us"] == 2000)
    assert any(t["arithmetic"] == "bus window" for t in transitions if t["lag_us"] == 10000)
    yield "Transfer", transitions
    waves = list(waveforms())
    assert all((x["trial_excess"] == "none") == (x["lower_uH"] == 8.1) for x in waves)
    yield "Waveforms", waves
    yield "Ripple", list(ripple())
    steps_out = list(steps())
    assert all(x["spare_J"] < 0 for x in steps_out if x["step_W"] >= 175)
    assert all(x["spare_J"] > 0 for x in steps_out if x["step_W"] <= 100 and x["response_ms"] < 5)
    yield "Steps", steps_out
    trips = list(loss())
    assert [t["arithmetic"] == "outside" for t in trips] == [False, True, False, False]
    yield "Loss", trips


def render(rows):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=list({**rows[0], "authorized_W": 0, "status": "HOLD"}),
                            lineterminator="\n")
    writer.writeheader()
    for row in rows:
        assert row.get("authorized_W", 0) == 0 and row.get("status", "HOLD") == "HOLD"
        writer.writerow({**{k: f"{v:.6f}" if isinstance(v, float) else v for k, v in row.items()},
                         "authorized_W": 0, "status": "HOLD"})
    return out.getvalue().encode("utf-8")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    args = parser.parse_args()
    requirements()
    tables = dict(results())
    for name, rows in tables.items():
        path = HERE/(name+".csv")
        data = render(rows)
        if args.write:
            path.write_bytes(data)
        elif path.read_bytes() != data:
            raise SystemExit(f"Reconcile {path.name} against revised inputs")
    print(f"Checked {len(tables)} envelope tables, {len(tables['Host'])} C budget/receiver rows, "
          f"{len(tables['Cycles'])} C sequences, {sum(r['samples'] for r in tables['Recovery'])} "
          "readback corners, 13,003 voltage bins and "
          f"{sum(w['cases'] for w in tables['Waveforms'])} switching cases. HOLD, 0 W.")
