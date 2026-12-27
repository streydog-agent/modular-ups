"""Read-only envelope replay. Explicit --write regenerates only local trial CSVs."""
import argparse
import csv
import io
import math

from limits import HERE, ROOT, dynamic, limits, read_csv, trial
from replay import compare, rolling
from system import budgets, runtime, voltage_bins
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
    assert math.isqrt(500000000//21) == 4879  # 0.5 W in a trial 21 mΩ hot link, mA


def tracking():
    # Exercise all paired synthetic values across a monotonically changing current.
    # No history or voltage recovery credit outside this explicitly modeled line.
    minimum = 10**6
    for current in range(11532):
        x = rolling(current)
        d = dynamic(x)
        minimum = min(minimum, d["low_mv"]-24000, 24800-d["high_mv"])
        assert 24000 <= d["low_mv"] <= d["high_mv"] <= 24800
        assert d["horizon_us"] == 3150 and d["drift_mv"] == 8
        assert limits(x)["accepted_ma"] >= 11456
    assert minimum == 1
    for name, parameters in (
            ("reference", {}), ("high_fast_R", dict(fast_mohm=51)),
            ("extra_input_error", dict(post_span_mv=25)),
            ("stale_measurement", dict(sample_skew_us=3250)),
            ("excess_drift", dict(unmodeled_slew_mv_s=3000))):
        for sample in (0, 10300, 11531):
            x = rolling(sample)
            x["window"].update(parameters)
            d = dynamic(x)
            yield dict(case=name, current_mA=sample, **x["window"], **d,
                       low_margin_mV=d["low_mv"]-24000,
                       high_margin_mV=24800-d["high_mv"], result=limits(x)["result"])


def results():
    req = compare()
    idx = {r["case"]: r for r in req if r["position"] == 1}
    for case in ("phase2_unknown", "revoked", "expired_sample", "expired_profile",
                 "missing_bms", "missing_profile", "late_cut", "no_readback", "aged",
                 "too_hot", "overprogram", "zero_live", "reduce7_no_word", "fast_R_drift"):
        assert not idx[case]["accepted_ma"] and not idx[case]["roster_ok"], case
    assert idx["hot_branch"]["accepted_ma"] < idx["reference24"]["accepted_ma"]
    assert idx["zero_proved"]["isolated"] and idx["last_us"]["roster_ok"]
    assert idx["reduce10"]["accepted_ma"] == 7775 and idx["weak10"]["accepted_ma"] == 7775
    assert idx["recovery29V2"]["accepted_ma"] == 9824
    assert idx["revoked_middle"]["roster_ok"] == 0
    assert idx["mixed_low"]["roster_ok"] == idx["mixed_high"]["roster_ok"] == 1
    yield "Host", req
    yield "Recovery", list(tracking())
    bins = list(voltage_bins())
    assert sum(r["bin_high_mV"]-r["bin_low_mV"]+1 for r in bins) == 4401
    yield "Bins", bins
    output = list(budgets())
    watts = {r["case"]: r for r in output}
    assert 7 < watts["24_design"]["spare_W"] < 7.1
    assert watts["24_eff88"]["spare_W"] < 0 < watts["24_eff89"]["spare_W"]
    for case in ("24_fixed40_incremental", "24_hot_wiring", "24_full_recovery",
                 "24_prior_floor_proxy35", "24_unfiltered_post", "24_hot_fuse_bay",
                 "24_weak_middle", "12_all", "24_18_12"):
        assert watts[case]["arithmetic"].startswith("outside"), case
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
          "11,532 paired samples, 4,401 voltage bins and "
          f"{sum(w['cases'] for w in tables['Waveforms'])} switching cases. HOLD, 0 W.")
