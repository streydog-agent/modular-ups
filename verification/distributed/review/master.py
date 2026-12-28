"""S03 bank-ready proposal for N3. Host-only, no target I/O, firmware or granted power."""
from collections import deque
from copy import deepcopy
import csv
from dataclasses import dataclass, replace
from math import isfinite, pi
from pathlib import Path
from struct import pack
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
C4 = HERE.parents[2] / "electronics" / "Inverter"
sys.path[:0] = [str(C4), str(HERE.parent / "network")]
import behavior
import native
import protocol as wire
from transient import adapt, load

WAIT, PERMIT = 3, 0x83            # byte 24, N3 only
SPAN = 8                          # B8 shadow history reused as a study assumption


def table(name):
    with (C4 / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


SUPPLY = {r["State"]: float(r["Total_W"]) for r in table("Supply")}
LSB = {r["Channel"]: float(r["A_per_count"]) for r in table("Current")}
ROOM = float(table("BankError")[-1]["Room_to_75_mV"]) / 1000
assert 0 < ROOM < .075


@dataclass(frozen=True)
class Reading:
    epoch: int
    bank: float
    target: float
    total: float
    load: float
    live: bool
    trusted: bool = True          # valid session, telemetry, calibration and all source permits


class Master:
    """S03 startup qualifier. It can only withhold, never raise a pack limit."""
    def __init__(self):
        self.window = deque(maxlen=SPAN)
        self.active = self.lost = False
        self.last = None

    def advance(self, r):
        valid = (r.trusted and 0 < r.epoch < 2**32-1 and r.target > 0
                 and all(map(isfinite, (r.bank, r.target, r.total, r.load))))
        if self.lost or not valid or (self.last is not None and r.epoch != self.last+1):
            self.lost, self.active = True, False
            return WAIT
        self.last = r.epoch
        if not r.live:
            self.lost = self.active
            self.active = False
            self.window.clear()
            return WAIT
        if self.active:
            return PERMIT  # do not apply an unloaded current test while supplying the load
        # Test the commanded plateau, not a fixed voltage threshold. The current
        # comparison uses a ready-state budget including the six B6 drain paths.
        idle = SUPPLY["ready"]/r.target + 6*(.002683282+r.target/(22000*.99))
        eligible = (abs(r.bank-r.target) <= ROOM and abs(r.load) <= LSB["LOAD"]
                    and abs(r.total-idle) <= LSB["SUM"])
        if not eligible or (self.window and self.window[-1].target != r.target):
            self.window.clear()
        if eligible:
            self.window.append(r)
        volts = [x.bank for x in self.window]
        # Two ADC counts peak-to-peak in the filtered, digitized bank samples.
        if len(volts) == SPAN and max(volts)-min(volts) <= 2*.0146923828125:
            self.active = True
        return PERMIT if self.active else WAIT


def step_test():
    target = 48.85
    good = Reading(1, 48.852, target, .220, 0., True)
    for changes in (dict(bank=47.6), dict(bank=49.5), dict(total=1.2), dict(load=.21),
                    dict(live=False), dict(trusted=False), dict(bank=float("nan"))):
        m = Master()
        for i in range(1, 2*SPAN+1):
            assert m.advance(replace(good, epoch=i, **changes)) == WAIT
    m = Master()
    for i in range(SPAN):
        assert m.advance(replace(good, epoch=i+1, bank=target-.025+i*.007)) == WAIT
    m = Master()
    for i in range(SPAN):
        r = replace(good, epoch=100+i)
        assert m.advance(r) == (PERMIT if i == SPAN-1 else WAIT)
    assert m.advance(replace(good, epoch=108, load=10., total=11.)) == PERMIT
    assert deepcopy(m).advance(replace(good, epoch=109, trusted=False)) == WAIT
    assert deepcopy(m).advance(replace(good, epoch=109, live=False)) == WAIT
    assert m.advance(replace(good, epoch=108)) == WAIT  # duplicate
    assert m.advance(replace(good, epoch=109)) == WAIT  # consumed, no auto-restart
    print("Denied wrong plateau, ramp, residual charging, live load, missing readiness, bad evidence and stale renewal")


def delayed_pickup():
    # Preserve B6's source schedule and the original C4 early pickup test.
    # 11499 is the FIRST live-step epoch in this replay only. Probe the actual
    # sampled trace up to the proposed DC start, then verify the assumed timing.
    model = load("delayed_b6", "stability/model.py")
    live_epoch = 11499
    delay = live_epoch + SPAN - 3534
    pickup = 6100 + delay
    with TemporaryDirectory() as folder:
        engine = adapt(model, Path(folder), SUPPLY, dock_delay=delay)
        base = replace(model.BUILT, vstart=25.98, pilot=1, event=1999*1500,
                       bias=SUPPLY["main"], bad=12, duration=(pickup+180)*1500)
        for phase in (pi/2, -pi/2):
            angle = phase - 2*pi*((pickup*base.epoch*base.freq % 1000000)/1000000)
            data = engine.run(replace(base, angle=angle), 5)  # every 50 us
            assert len(data["us"]) == base.duration//50
            m = Master()
            # Final sample of each epoch, with OBS units rounded to mV and mA.
            for i in range(2951, live_epoch+SPAN):
                k = i*30-1
                v, current, load_a = (round(float(data[x][k]),3) for x in ("vb","isum","io"))
                r = Reading(i, v, float(data["ref"][k]), current, load_a, i >= live_epoch)
                allow = m.advance(r)
                assert allow == (PERMIT if i == live_epoch+SPAN-1 else WAIT), (r, allow)
            assert r.epoch+1 == 3534+delay
            # Case remains conditional on K2403 closure. Check the actual final
            # uninterrupted match, including the original ±10 mV challenge.
            end = (5742+delay-27)*30
            gap = (data["v"][:end]-data["pre"][:end])*1000
            dwell = []
            for err in (0.,10.):
                n = 0
                for x in gap[::-1]:
                    if not 11.113+err <= x <= 105.209-err:
                        break
                    n += 1
                dwell.append(n*.05)
            lowest = float(data["pin"][pickup*30:].min())
            print(f"First offer {r.epoch}, DC {r.epoch+1}, pickup {pickup+1}, "
                  f"phase {phase:+.4f}, bank {r.bank:.3f} V, minimum input {lowest:.4f} V, "
                  f"sampled dwell {dwell[0]:.2f}/{dwell[1]:.2f} ms")
            assert lowest > 45 and dwell[1] < 420  # retain the failed match corner
            del data
    return r, allow


def exchange(r, permit):
    """B5 layout with a revised N field. No traffic is transmitted."""
    # Test-only identities and a constant legal duty vector. Station approvals,
    # individual ceilings and continuing permissions are external to this check.
    roster = wire.crc(bytes((3,3,2))+b"".join(pack("<I",0x410000+i) for i in range(1,4)))
    header = pack("<QI", wire.SESSION, r.epoch)
    obs = wire.encode(wire.OBS, header + pack("<BHhhB", 123, round(1000*r.bank),
                                              round(1000*r.total), round(1000*r.load), 0x5f))
    binding = roster ^ int.from_bytes(obs[-4:], "little")
    proposal = wire.encode(wire.OFFER, header + pack("<I4HBBH", binding, 48,48,48,0,permit,0,123))
    commit = wire.encode(wire.COMMIT, header + proposal[-4:])
    assert wire.count(wire.OFFER, proposal).us() <= wire.upper(32) <= 107
    return proposal, commit


def evaluate(r, frame, token):
    # Exercise the precise grant binding, separate from any target firmware.
    if len(frame) != 32 or frame[24] not in (WAIT, PERMIT):
        return WAIT
    wanted, commit = exchange(r, frame[24])
    return frame[24] if frame == wanted and token == commit else WAIT


def check_endpoint(r, permit):
    with TemporaryDirectory() as tmp:
        b = native.parse(native.export(Path(tmp), erc=False))
    assert b["U2202.30"] == b["U2670.6"] == b["R22030.1"] == "LOAD_REQ"
    assert b["R22030.2"] == "P2" and b["U2670.4"] == "DC_DEMAND"
    assert b["U2202.42"] == "NC" and "D2202" not in b.wires
    t = behavior.Trial(b)
    t.cold()
    t.end()
    t.attend()
    off, off_token = exchange(r, WAIT)
    frame, token = exchange(r, permit)
    assert not deepcopy(t).offer(evaluate(r, off, off_token))
    assert not deepcopy(t).offer(evaluate(r, frame, off_token))
    assert not deepcopy(t).offer(evaluate(r, frame, b""))
    assert not deepcopy(t).offer(evaluate(replace(r, epoch=r.epoch+1), frame, token))
    assert not deepcopy(t).offer(evaluate(replace(r, bank=r.bank-.010), frame, token))
    assert not deepcopy(t).offer(evaluate(r, off[:24] + bytes([PERMIT]) + off[25:], token))
    assert not deepcopy(t).offer(evaluate(r, frame, token), exchanged=False)
    assert not deepcopy(t).offer(evaluate(r, frame, token), timing=False)
    assert t.offer(evaluate(r, frame, token))
    t.check("LOAD_REQ DC_DEMAND NEG_GO", "PRE_GO MAIN_GO")
    for stage in ("poles", "charge", "transfer", "manual"):
        getattr(t, stage)()
        r = replace(r, epoch=r.epoch+1)
        assert t.offer(evaluate(r, *exchange(r, PERMIT)))
        for failure in (dict(current=False), dict(exchanged=False),
                        dict(telemetry=False), dict(timing=False), {}):
            victim = deepcopy(t)
            assert not victim.offer(PERMIT if failure else WAIT, **failure)
            victim.check(low="LOAD_REQ "+behavior.DANGER)
            assert not victim.offer(PERMIT)
    print("Host C4 trial checked wait, commit, observation binding, stale and changed offers, "
          "manual arm, DC sequence, 20 withdrawals and lockout")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    step_test()
    check_endpoint(*delayed_pickup())
