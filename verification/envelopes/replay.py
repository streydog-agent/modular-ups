"""Independent replay of firmware/controls/current.c and receive.c."""
import re
import subprocess
import tempfile
from pathlib import Path

from limits import HERE, ROOT, limits, project, trial

HOST = ROOT / "firmware/controls"


def changed(**kwargs):
    x = trial()
    for key, val in kwargs.items():
        if isinstance(val, dict):
            x[key].update(val)
        else:
            x[key] = val
    return x


def station(mv, recovered=None):
    """Illustrative voltage bins. 18 V and 31.5 V are deliberately generic."""
    high = mv+800 if recovered is None else recovered
    p = {"post_low_mv": min(mv+767, high), "delivery_mv": mv, "loaded_high_mv": high}
    if mv == 12000:
        p.update(profile=12001, min_mv=11000, max_mv=14600, bms_ma=15000,
                 floor_mv=11200, margin_mv=300, resistance_mohm_100ms_1s_10s_long=[30, 35, 40, 45])
    elif mv == 18000:
        p.update(profile=18001, min_mv=16000, max_mv=21000, floor_mv=16500, bms_ma=15000)
    elif mv > 28400:
        p.update(profile=31001, min_mv=28500, max_mv=31500, floor_mv=29000, bms_ma=15000)
    return changed(pack=p)


def vectors():
    # Native budget fields, two additional synthetic pickup bounds, and upstream vetoes.
    single = {
        "reference24": trial(),
        "measured_steady": rolling(10300),
        "measured_reserve": rolling(11531),
        "wide_reserve_high": rolling(11731),
        "wide_static_centered": rolling(11760),
        "readback_missing": changed(window=dict(current_span_ma=0)),
        "readback_wider": changed(pack=dict(current_high_ma=101)),
        "nominal12": station(12000), "nominal18": station(18000),
        "recovery29V2": station(24000, 29200),
        "overvoltage": changed(pack=dict(loaded_high_mv=29201)),
        "missing_profile": changed(pack=dict(profile=0)),
        "missing_bms": changed(pack=dict(bms_ma=0)),
        "stale": changed(flags=dict(fresh=False)),
        "revoked": changed(flags=dict(revoked=True)),
        "expired_sample": changed(environment=dict(age_us=2990)),
        "last_us": changed(environment=dict(age_us=2989)),
        "expired_profile": changed(environment=dict(profile_age_days=30)),
        "expired_cal": changed(environment=dict(cal_age_days=30)),
        "too_hot": changed(environment=dict(temp_C=25)),
        "too_cold": changed(environment=dict(temp_C=20)),
        "aged": changed(environment=dict(capacity_lower_pct=79)),
        "low_soc": changed(environment=dict(soc_lower_pct=19)),
        "no_clock": changed(flags=dict(clock=False)),
        "no_phase_feedback": changed(flags=dict(phase_witness=False)),
        "phase2_RMS": changed(phase2=dict(rms_ma=6600)),
        "phase1_crest": changed(phase1=dict(peak_ma=12600)),
        "phase1_share": changed(phase1=dict(share_hi_permille=610)),
        "phase2_unknown": changed(phase2=dict(rms_ma=0)),
        "uncalibrated": changed(flags=dict(calibration=False)),
        "reverse": changed(flags=dict(reverse=True)),
        "hot_branch": changed(branch=dict(rms_ma=4879)),
        "no_post_filter": changed(post=dict(ac_rms_ma=3000, above_mean_ma=5100)),
        "low_branch_crest": changed(branch=dict(peak_ma=5000)),
        "weak_sag": changed(pack=dict(resistance_mohm_100ms_1s_10s_long=[40, 60, 75, 100])),
        "sag_trip": changed(pack=dict(resistance_mohm_100ms_1s_10s_long=[40, 60, 90, 160])),
        "fast_R_drift": changed(window=dict(fast_mohm=51)),
        "sample_skew": changed(window=dict(sample_skew_us=3250)),
        "unmodeled_slew": changed(window=dict(unmodeled_slew_mv_s=3000)),
        "voltage_error": changed(window=dict(post_span_mv=25)),
        "insufficient_window": changed(pack=dict(loaded_high_mv=24795)),
        "missing_sag": changed(pack=dict(resistance_mohm_100ms_1s_10s_long=[40, 50, 55, 0])),
        "unknown_drop": changed(path=dict(efficiency_low_permille=0)),
        "hot_path": changed(path=dict(thermal_ma=6800)),
        "physical_W": changed(path=dict(power_mw=216000)),
        "no_readback": changed(flags=dict(pickup_proven=False)),
        "late_cut": changed(guard=dict(to_arrest_ma=901)),
        "overprogram": changed(programmed_ma=16000),
        "reduce10": changed(programmed_ma=10000, guard=dict(early_ma=8550, late_ma=9750, to_arrest_ma=200)),
        "weak10": changed(pack=dict(characterized_ma=10000), guard=dict(early_ma=8550, late_ma=9750, to_arrest_ma=200)),
        "weak6_no_word": changed(pack=dict(characterized_ma=6000)),
        "reduce7_no_word": changed(programmed_ma=7000),
        "zero_live": changed(programmed_ma=0),
        "zero_proved": changed(programmed_ma=0, flags=dict(isolated=True), pack=dict(current_high_ma=0)),
        "post_exceeded": changed(pack=dict(current_high_ma=12800)),
    }
    for name, x in single.items():
        yield name, [x]
    yield "three24", [trial() for _ in range(3)]
    yield "mixed_low", [station(v) for v in (24000, 18000, 12000)]
    # 31.5 is an upper terminal limit. There is no margin at an exact 31.5 V reading.
    yield "mixed_high", [station(24000), station(28000), station(30700, 31500)]
    yield "weak_middle", [trial(), single["weak10"], trial()]
    yield "revoked_middle", [trial(), single["revoked"], trial()]
    yield "cold_disabled_middle", [trial(), single["zero_proved"], trial()]


def initializer(value):
    # Only fixed field names and bounded integer literals enter the disposable source.
    if isinstance(value, dict):
        assert all(re.fullmatch("[a-z][a-z0-9_]*", k) for k in value)
        return "{" + ",".join("." + k + "=" + initializer(v) for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "{" + ",".join(map(initializer, value)) + "}"
    assert isinstance(value, int) and 0 <= value <= 2**32-1
    return str(int(value))+"u"


def compare():
    fields = ("battery_ma", "system_ma", "post_ma", "boost_ma", "command_ma",
              "branch_mean_ma", "branch_mw", "isolated")
    tests, lines = [], []
    for name, roster in vectors():
        rows = [limits(x, i) for i, x in enumerate(roster)]
        inputs = [project(x, i) for i, x in enumerate(roster)]
        data = dict(count=len(roster), nodes=[n for n, _, _ in inputs],
                    samples=[e for _, e, _ in inputs], requests=[r["accepted_ma"] for r in rows])
        lines.append(initializer(data))
        ok = all(r["accepted_ma"] or r["isolated"] for r in rows)
        for i, (x, r) in enumerate(zip(roster, rows)):
            tests.append(dict(case=name, position=i+1, **r, roster_ok=int(ok),
                              delivery_mV=x["pack"]["delivery_mv"], high_mV=x["pack"]["loaded_high_mv"],
                              authorized_W=0, status="HOLD"))
    transitions, repeated = zip(*cycles(), strict=True)
    with tempfile.TemporaryDirectory(prefix="ups-envelope-") as work:
        scratch = Path(work)
        (scratch/"vectors.h").write_text("static const Vector vectors[]={\n" + ",\n".join(lines) + "\n};\n")
        with (scratch/"vectors.h").open("a") as header:
            header.write("static const Cycle cycles[]={\n" + ",\n".join(repeated) + "\n};\n")
        binary = scratch / "replay"
        subprocess.run(["gcc", "-std=c11", "-O1", "-Wall", "-Wextra", "-Werror",
                        "-fsanitize=undefined", "-fno-sanitize-recover=undefined",
                        "-I", HOST, "-I", scratch, HERE/"host.c", HOST/"current.c",
                        HOST/"receive.c", HOST/"monitor.c", "-o", binary], check=True)
        observed = subprocess.check_output([binary], text=True).splitlines()
    for row, response in zip(transitions, observed[len(tests):], strict=True):
        got = [int(v) for v in response.split(",")]
        ok = row["expected_accept"]
        assert got == [1, ok, ok, 1-ok], (row, got)
        row["C_first"], row["C_second"], row["C_third"], row["C_latched"] = got
    for row, response in zip(tests, observed[:len(tests)], strict=True):
        got = [int(v) for v in response.split(",")]
        want = [int(row[k]) for k in fields] + [row["roster_ok"], 0]
        assert got == want, (row["case"], row["position"], got, want)
        row["isolated"] = int(row["isolated"])
        row["C_budget_mA"], row["C_accept"], row["C_plus_1mA"] = got[4], got[-2], got[-1]
    return tests, list(transitions)


def rolling(i_ma):
    """Paired observation on a synthetic 50 mΩ Thévenin line at the low bin."""
    # Retain the original paired-centre probe for comparison and regression.
    x = changed(window=dict(post_span_mv=20, current_span_ma=200))
    x["pack"].update(current_low_ma=max(0, i_ma-100), current_high_ma=i_ma+100,
                     post_low_mv=24765 - (i_ma*50+999)//1000)
    return x


def profile(mv=24000, width=800, current_span=100, post_span=8, eta=840):
    """An illustrative line centred to leave equal guard at both ends."""
    x = station(mv, mv+width)
    x["window"].update(current_span_ma=current_span, post_span_mv=post_span)
    x["path"]["efficiency_low_permille"] = eta
    p = x["pack"]
    p.update(current_low_ma=0, current_high_ma=current_span,
             post_low_mv=mv+(width+750)//2-post_span)
    return x


def observed(base, actual_ma, current_sign, post_sign):
    """Cover independent measurement errors at both ends of the true interval.

    The voltage follows actual current. It does not follow reported current.
    The reported low endpoint is an integer in mV. Use the lowest and
    highest such values whose full-width interval still contains truth.
    """
    assert current_sign in (-1, 1) and post_sign in (-1, 1)
    x = dict(base, pack=base["pack"].copy())
    p, w = x["pack"], x["window"]
    width = p["loaded_high_mv"]-p["delivery_mv"]
    true_uv = (p["delivery_mv"]+(width+750)//2)*1000 - actual_ma*50
    ilow = max(0, actual_ma - (w["current_span_ma"] if current_sign < 0 else 0))
    ihigh = actual_ma + (w["current_span_ma"] if current_sign > 0 else 0)
    vlo = (true_uv+999)//1000-w["post_span_mv"] if post_sign < 0 else true_uv//1000
    assert vlo*1000 <= true_uv <= (vlo+w["post_span_mv"])*1000
    p.update(post_low_mv=vlo, current_low_ma=ilow, current_high_ma=ihigh)
    return x


def cycles():
    """Start with valid data, apply a second frame, try to repeat after it."""
    def sequence(name, first, command, sample, command_age=2999):
        n, before, _ = project(first)
        n_after, after, _ = project(sample)
        assert n == n_after
        b, check = limits(first), limits(sample)
        assert b["accepted_ma"] >= command
        assert first["pack"]["loaded_high_mv"] == sample["pack"]["loaded_high_mv"]
        ok = check["accepted_ma"] >= command and command_age < 3000
        w, p, h = sample["window"], sample["pack"], sample["path"]
        actual = command+h["tracking_ma"]+h["auxiliary_high_ma"]
        assert p["current_low_ma"] <= actual <= p["current_high_ma"]
        row = dict(case=name, request_mA=command, static_mA=b["accepted_ma"],
                   sustained_mA=b["sustained_ma"], current_span_mA=w["current_span_ma"],
                   voltage_span_mV=w["post_span_mv"], post_mean_mA=actual,
                   post_crest_mA=actual+sample["post"]["above_mean_ma"],
                   readback_low_mA=p["current_low_ma"], readback_high_mA=p["current_high_ma"],
                   host_ceiling_mA=min(b["post_ma"], b["nontrip_ma"]),
                   sample_age_us=after["age_us"], command_age_us=command_age,
                   budget=check["result"], expected_accept=int(ok))
        return row, initializer(dict(node=n, first=before, next=after, request=command, age=command_age))

    for name, cmd, centre in (("old_reserve_high", 11456, 11731),
                              ("old_static_centred", 11585, 11760)):
        yield sequence(name, rolling(0), cmd, rolling(centre))
    for option, base, cmd in (("narrow", profile(), 11456),
                              ("wide87", profile(width=900, current_span=200, post_span=40), 11319),
                              ("balanced", profile(width=900, current_span=200, post_span=40, eta=850), 11223)):
        cap = limits(base)["sustained_ma"]
        for label, request in (("reserve", cmd), ("ceiling", cap), ("over", cap+1)):
            for a, v in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                y = observed(base, request+175, a, v)
                yield sequence(f"{option}_{label}_I{a}_V{v}", base, request, y)
        y = observed(base, cap+175, 1, 1)
        y["environment"] = dict(y["environment"], age_us=2989)
        yield sequence(option+"_last_sample", base, cap, y)
        yield sequence(option+"_expired_command", base, cap, y, 3000)
        y["environment"]["age_us"] = 2990
        yield sequence(option+"_expired_sample", base, cap, y)
