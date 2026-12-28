"""Offline station session replay for the direct adapter. No power, target I/O or live CAN."""
from dataclasses import dataclass, replace
from math import isfinite
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[3]
C2 = ROOT / "electronics" / "Control"
ROSTER = ("S01", "S02", "S03")
MASTER = ROSTER[-1]
LEASE = 160_000  # local 100 MHz counter in the inhibited C2 witness
SPAN = 8         # trial only, from the earlier N3 timing study


@dataclass(frozen=True)
class Reply:
    station: str
    session: int
    ordinal: int
    voltage: float     # U701 PA2 at this tap
    current: float     # U701 PC4 export
    permitted: bool = True  # pre-grant eligibility, never the downstream PERMIT signal
    exporting: bool = True
    valid: bool = True  # stimulus for CAN integrity, timestamp and source checks


def grant(ordinal, load):
    payload = bytes([0xd3 if load else 0xd2]) + ordinal.to_bytes(4, "big")
    return payload + bytes(b ^ 255 for b in payload)


class Session:
    """Exercise permission ordering. Analog bounds are arguments, never installed settings."""
    def __init__(self, session):
        self.session, self.ordinal = session, 0
        self.window, self.target, self.last = [], None, None
        self.active = self.halted = False

    def step(self, replies, tick, target, *, error, spread, idle, keys=(MASTER,),
             interlock=True, clock=True, watchdog=True, capacity=True, load_ok=True):
        n = self.ordinal + 1
        rows = {r.station: r for r in replies}
        valid = (not self.halted and keys == (MASTER,) and interlock and clock and watchdog
                 and capacity and load_ok and 0 < self.session and n < 2**32 and tick >= 0
                 and (self.last is None or 0 < tick-self.last < LEASE)
                 and all(isfinite(x) and x >= 0 for x in (target, error, spread, idle)) and target > 0
                 and len(replies) == len(ROSTER) and set(rows) == set(ROSTER)
                 and all(r.session == self.session and r.ordinal == n and r.valid and r.permitted
                         and isfinite(r.voltage) and isfinite(r.current) for r in replies))
        exported = all(r.exporting for r in replies)
        if not valid or (self.active and (not exported or self.target != target)):
            self.halted = True
            self.active = False
            return {}
        self.ordinal, self.last = n, tick
        if not self.active:
            if self.target != target:
                self.window.clear()
            self.target = target
            near = rows["S01"].voltage
            # A low plateau is insufficient. Use the sum of magnitudes so
            # two opposite branch currents cannot impersonate an idle bus.
            if exported and abs(near-target) <= error and sum(abs(r.current) for r in replies) <= idle:
                self.window = (self.window + [near])[-SPAN:]
            else:
                self.window.clear()
            self.active = len(self.window) == SPAN and max(self.window)-min(self.window) <= spread
        return {s: grant(n, self.active and s == MASTER) for s in ROSTER}


def replay():
    with (C2 / "MCU.csv").open() as f:
        ports = list(csv.reader(f))
    for pin, port, net in [(14,"PA2","VBUS_A"),(22,"PC4","BR_ADC"),(44,"PA10","CMD_FRESH")]:
        assert ["U701",str(pin),port,net] in [row[:4] for row in ports]
    rtl = (C2 / "history.v").read_text()
    assert "18'd160000" in rtl and "7'h69" in rtl and "TRIAL=0" in rtl
    def send(state, change=None, *, omit=(), duplicate=False, delay=150000, target=48., **kwargs):
        n = state.ordinal + 1
        rows = [Reply(s,42,n,48.,.01) for s in ROSTER if s not in omit]
        if change:
            rows = [replace(r,**change.get(r.station,{})) for r in rows]
        if duplicate:
            rows.append(rows[0])
        return state.step(rows,(state.last or 0)+delay,target,error=.1,spread=.03,idle=.05,**kwargs)

    def ready():
        state = Session(42)
        for n in range(1,SPAN+1):
            frames = send(state)
            assert frames == {s:grant(n,n == SPAN and s == MASTER) for s in ROSTER}
        assert frames[MASTER].hex() == "d3000000082cfffffff7"
        assert send(state,{s:{"current":3.5} for s in ROSTER})[MASTER][0] == 0xd3
        return state

    cold = Session(42)
    assert send(cold,{s:{"exporting":False} for s in ROSTER}) == {s:grant(1,False) for s in ROSTER}
    challenges = [dict(target=48.1),dict(keys=()),dict(keys=("S01",MASTER)),dict(interlock=False),dict(clock=False),
                  dict(watchdog=False),dict(capacity=False),dict(load_ok=False),dict(delay=LEASE),
                  dict(delay=LEASE+1),dict(delay=0),dict(duplicate=True),dict(target=float("nan"))]
    for s in ROSTER:
        challenges.append(dict(omit=(s,)))
        for failure in (dict(session=41),dict(ordinal=SPAN+1),dict(ordinal=SPAN+3),dict(valid=False),
                        dict(permitted=False),dict(exporting=False),dict(current=float("nan"))):
            challenges.append(dict(change={s:failure}))
    for args in challenges:
        state = ready()
        assert not send(state,**args) and state.halted and not state.active
        assert not send(state)  # no automatic restart
    for event in [dict(change={"S01":dict(voltage=46.)}),dict(change={"S03":dict(exporting=False)}),
                  dict(change={"S01":dict(current=1.),"S02":dict(current=-1.)}),dict(target=48.01),
                  dict(change={"S01":dict(voltage=48.06)})]:
        state = Session(42)
        for _ in range(SPAN-1):
            assert send(state)[MASTER][0] == 0xd2
        assert send(state,**event)[MASTER][0] == 0xd2
    print(f"Master replay: {len(challenges)} withdrawals, five startup denials, only S03 receives D3. Offline HOLD.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    replay()
