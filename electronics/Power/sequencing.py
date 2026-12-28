"""Boolean cross-probe of the *exported* devices. Excludes analog behavior and timing hazards.

Asynchronous clears dominate. Both sections of each DFF sample the settled
pre-edge D simultaneously. Timer expirations are explicit events at nominal
delay. A continuing train only abstracts rising edges within the specified
interval, never a sustained high, timer renewal by levels or periodic DMA.
"""
from collections import defaultdict
from copy import deepcopy
import re


class DeviceGraph:
    def __init__(self, pins, mpn, omitted, hypothetical=False):
        self.pins = pins
        self.omitted = set() if hypothetical else omitted
        self.gates, self.flip, self.timers = [], [], {}
        self.deadline = {}
        self.state = defaultdict(bool)
        self.state.update(BREF=True, V3V3=True, SYS5=True, LEVER_OFF=True, POST_DARK=True,
                          KEYED=True, LEG_OK=True, PRE_COOL=True)
        self.last = defaultdict(bool)
        self.q = defaultdict(bool)
        self.now = 0.
        for ref, sku in mpn.items():
            if not ref.startswith("U"):
                continue
            p = pins[ref]
            assert isinstance(p, dict)
            if sku.startswith("LTC6993"):
                uid = int(ref[1:])
                settings = {
                    97210: (6, 200), 97220: (6, 200), 97240: (2, 200),
                    8154: (5, 402), 8157: (7, 150), 8180: (5, 143), 8184: (5, 174),
                }
                code, k = settings[uid]
                assert ("-2#" in sku) == (uid == 97240)
                div = {2: ("976K", "182K"), 5: ("1M", "523K"),
                       6: ("1M", "681K"), 7: ("1M", "887K")}[code]
                for i, target in enumerate([f"{k}K", *div]):
                    assert mpn[f"R{uid+i}"] == "RC0603FR-07" + target + "L"
                assert [pins[f"R{uid}"][k] for k in ("1", "2")] == [p["3"], p["2"]]
                assert [pins[f"R{uid+1}"][k] for k in ("1", "2")] == [p["5"], p["4"]]
                assert [pins[f"R{uid+2}"][k] for k in ("1", "2")] == [p["4"], p["2"]]
                self.timers[p["6"]] = p["1"], 8**code*k/50, uid == 97240
            match = re.fullmatch(r"SN74(?:HC|LVC)(08|32|11|14|74)A?PWR", sku)
            if not match:
                continue
            gate = match[1]
            if gate == "74":
                for vector in [(1, 2, 3, 4, 5, 6), (13, 12, 11, 10, 9, 8)]:
                    clr, d, clk, pre, y, inv = (p[str(k)] for k in vector)
                    assert pre == p["14"] and pre in ("BREF", "V3V3")
                    self.flip.append((clr, d, clk, y, inv))
            else:
                if gate == "14":
                    slots = [(1, 2), (3, 4), (5, 6), (9, 8), (11, 10), (13, 12)]
                elif gate == "11":
                    slots = [(1, 2, 13, 12), (3, 4, 5, 6), (9, 10, 11, 8)]
                else:
                    slots = [(1, 2, 3), (4, 5, 6), (9, 10, 8), (12, 13, 11)]
                for slot in slots:
                    *ins, out = (p[str(k)] for k in slot)
                    if out != "NC":
                        self.gates.append((gate, ins, out))
        assert len(self.timers) == 7 and len(self.flip) == 22, (len(self.timers), len(self.flip))
        self.mirrors = []
        for ref in ("R97701", "R97700", "R90188", "R90190", "R90198", "R8190", "R8191"):
            a, b = (pins[ref][str(i)] for i in (1, 2))
            self.mirrors.append((ref, a, b))
        iso = pins["U97320"]
        for a, b in [(3, 14), (4, 13), (12, 5), (11, 6)]:
            self.mirrors.append(("U97320", iso[str(a)], iso[str(b)]))
        self.settle()

    def settle(self, **inputs):
        s = self.state
        s.update(inputs)
        for _ in range(60):
            before = dict(s)
            for k, (clr, d, clk, y, inv) in enumerate(self.flip):
                val = self.q[k]
                if y != "NC":
                    s[y] = val
                if inv != "NC":
                    s[inv] = not val
            for y, stop in self.deadline.items():
                s[y] = stop > self.now
            for _ in range(40):
                old = dict(s)
                for ref, a, b in self.mirrors:
                    s[b] = False if ref in self.omitted else s[a]
                s["FRONT_OK"] = s["FRONT_ANALOG_OK"] and s["TIMERS_OK"]
                for gate, ins, out in self.gates:
                    values = [s[key] for key in ins]
                    s[out] = (not values[0]) if gate == "14" else (any(values) if gate == "32" else all(values))
                if old == s:
                    break
            else:
                raise AssertionError("Unstable combinational graph")
            changed = False
            for k, (clr, d, clk, y, inv) in enumerate(self.flip):
                val = (s[d] if s[clk] and not self.last[k] else self.q[k]) if s[clr] else False
                changed |= self.q[k] != val
                self.q[k], self.last[k] = val, s[clk]
            for out, (trigger, us, wd) in self.timers.items():
                if s[trigger] and not self.last[out] and (wd or self.deadline.get(out, 0) <= self.now):
                    self.deadline[out] = self.now + us
                    changed = True
                self.last[out] = s[trigger]
            if not changed and before == s:
                return self
        raise AssertionError("Sequential oscillation")

    def after(self, us, train=False):
        end = self.now + us
        while self.now < end:
            if train and self.deadline.get("EDGE_OK", 0) > self.now:
                # Omit intervening identical pulse events, keep the explicit no-edge case below.
                self.deadline["EDGE_OK"] = end + self.timers["EDGE_OK"][1]
            self.now = min([end] + [x for x in self.deadline.values() if x > self.now])
            self.settle()
        return self

    def need(self, high="", low=""):
        bad = dict((k, self.state[k]) for k in high.split() if not self.state[k])
        bad.update((k, self.state[k]) for k in low.split() if self.state[k])
        assert not bad, (self.now, bad)
        return self

    def fire(self):
        self.settle(PG_RAW=True)
        return self.settle(STROKE=True)

    def transfer(self):
        self.settle(LEVER_OFF=False, LEVER_ON=True, POST_LIVE=True, POST_DARK=False)
        self.settle(CENTER=True, STROKE=False)
        self.settle(BGOOD=True, REF_OK=True, HEALTH=True)
        self.settle(POST_HIGH=True)
        return self.settle(PRIMARY_HIGH=True, EF_PG=True, EF_FLT_N=True)

    def acquire(self):
        self.settle(LOCAL_PERMIT=True)
        return self.settle(EDGE_KEEP=True)

    def front(self):
        self.settle(CONTACT_ARM=True, FRONT_REQ=True)
        return self.settle(FRONT_ANALOG_OK=True)

    def bypass(self):
        self.settle(PRE_REQ=True)
        self.after(210000, train=True)
        self.settle(LV_UP=True, LOCAL_PRE_OK=True)
        self.settle(MAIN_REQ=True)
        self.after(20000, train=True)
        return self.settle(PRE_REQ=False)

    def bank(self):
        self.settle(ALLOW_A=True, ALLOW_B=True)
        return self.settle(BANK_PRE_REQ=True)


def scenarios(actual, mpn, omitted):
    results = []
    drive = "P_DRIVE N_DRIVE PRE_DRIVE MAIN_DRIVE K_OUT_DRV BANK_DRV A_EN B_EN EN_FRONT"
    raw = "REL_EN REL_HARD POST_EN BRICK_GO ISO_POST_OK WAKE_PROVED"
    def result(name, g, high="", low="", note="", kind="hypothetical logic"):
        g.need(high, low)
        results.append((name, kind, int(g.now), high, low, note, "HOLD"))

    real = DeviceGraph(actual, mpn, omitted)
    result("unpowered requests", real, low=raw+" "+drive, kind="released inputs")
    real.fire().transfer()
    result("installed inhibits", real, "LAUNCH", "REL_EN REL_HARD POST_EN EF_DRIVE BRICK_GO A_EN B_EN",
           "DNP links remain open even with imposed analog proofs", "as drawn")
    fresh = DeviceGraph(actual, mpn, omitted, True)
    held = deepcopy(fresh).settle(STROKE=True).settle(PG_RAW=True)
    result("PG with held FIRE", held, low="LAUNCH REL_EN POST_EN")
    for missing in ("KEYED", "LEVER_OFF", "POST_DARK"):
        g = deepcopy(fresh).settle(**{missing: False}).fire()
        result("start missing " + missing, g, low="LAUNCH REL_EN POST_EN")
    g = deepcopy(fresh).fire()
    result("stroke", g, "LAUNCH REL_HARD FIRE_WIN", "POST_EN BRICK_GO " + drive)
    g.after(1100000).transfer()
    result("late S0", g, low="REL_EN POST_EN ACQ_WIN " + drive)
    g = deepcopy(fresh).fire().transfer()
    result("boot exception", g, "S0_SEEN BRICK_GO ISO_POST_OK", "WAKE_PROVED " + drive)
    late = deepcopy(g).after(1100000).acquire()
    result("acquisition timeout", late, low=raw + " " + drive)
    g.acquire()
    result("first rising edge", g, "ACQUIRED WAKE_PROVED EDGE_OK REL_HARD", drive)
    stale = deepcopy(g).after(257)
    result("held high expires", stale, low=raw+" "+drive)
    stale.settle(EDGE_KEEP=False).settle(EDGE_KEEP=True)
    result("new edge without cold cycle", stale, low=raw + " " + drive)
    for missing in ("EF_PG", "EF_FLT_N", "POST_LIVE", "BGOOD", "REF_OK", "HEALTH", "PRIMARY_HIGH",
                    "KEYED", "LEVER_ON", "CENTER", "LOCAL_PERMIT"):
        faulty = deepcopy(g).settle(**{missing: False}).settle(**{missing: True})
        result("recover " + missing, faulty, low=raw+" "+drive, note="clear alone must not rearm")
    g.front()
    result("early contacts", g, "FRONT_CMD EN_FRONT P_DRIVE N_DRIVE", "K_OUT_DRV BANK_DRV")
    for line in ("CMD_DIG", "EN_PWM"):
        failed = deepcopy(g).settle(**{line:True}).settle(PRE_REQ=True)
        result("prior high " + line, failed, low="PRE_DRIVE MAIN_DRIVE BANK_DRV K_OUT_DRV",
               note="U8151 and U8150 reject precharge even with hypothetical drive links")
    stuck = deepcopy(g).settle(PRE_REQ=True).after(264000, train=True)
    result("K401 timeout", stuck, low=drive+" TIMERS_OK")
    early = deepcopy(g).settle(PRE_REQ=True).settle(MAIN_REQ=True)
    result("open local residual", early, "PRE_DRIVE", "MAIN_DRIVE")
    bounce = deepcopy(g).settle(PRE_REQ=True).settle(PRE_REQ=False).settle(PRE_REQ=True)
    result("K401 request bounce", bounce, low="PRE_DRIVE MAIN_DRIVE")
    g.bypass()
    result("K402 transfer", g, "MAIN_DRIVE", "PRE_DRIVE")
    for missing in ("CONTACT_ARM", "FRONT_REQ", "LEG_OK", "PRE_COOL", "FRONT_ANALOG_OK"):
        faulty = deepcopy(g).settle(**{missing: False})
        result("active loss " + missing, faulty, low=drive if missing!="FRONT_ANALOG_OK" else "MAIN_DRIVE",
               note="Front analog failure requires direct Control withdrawal for upstream poles" if missing=="FRONT_ANALOG_OK" else "")
    g.bank()
    result("K502 alone", g, "A_EN B_EN BANK_DRV MAIN_DRIVE", "K_OUT_DRV PRE_DRIVE")
    for intruder in ("CMD_DIG", "EN_PWM", "PRE_REQ"):
        bad = deepcopy(g).settle(**{intruder: True}).settle(**{intruder: False})
        result("stale " + intruder, bad, low=drive+" TIMERS_OK")
    miss = deepcopy(g).after(95000, train=True)
    result("K502 missing make", miss, low=drive+" TIMERS_OK")
    g.after(20000, train=True).settle(FLOW=True)
    flat = deepcopy(g).after(115000, train=True)
    result("K502 missed slope", flat, low=drive+" TIMERS_OK")
    g.after(85000, train=True).settle(RISING=True).after(40000, train=True)
    result("positive rise", g, "SLOPE_PASS BANK_DRV", "K_OUT_DRV")
    wrong = deepcopy(g).settle(K_OUT_REQ=True)
    result("unmatched bank", wrong, low="K_OUT_DRV")
    long = deepcopy(g).after(6200000, train=True)
    result("K502 total expiry", long, low=drive+" TIMERS_OK")
    g.after(5605000, train=True).settle(BANK_PRE_OK=True, RISING=False, FLOW=False).settle(K_OUT_REQ=True)
    result("K501 transfer", g, "K_OUT_DRV BANK_DRV MAIN_DRIVE", "PRE_DRIVE")
    g.after(100000, train=True).settle(BANK_PRE_REQ=False)
    result("bank branch released", g, "K_OUT_DRV A_EN B_EN", "BANK_DRV")
    g.settle(LOCAL_PERMIT=False)
    result("hot lost permission", g, low=raw+" "+drive)
    return results
