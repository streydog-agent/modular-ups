"""Negative authority and state-transition review. Does not issue hardware commands."""
from dataclasses import dataclass, replace
from enum import Enum, auto


class State(Enum):
    DARK=auto()
    OFF=auto()
    READY=auto()
    DRAIN_TEST=auto()
    CHARGE=auto()
    MAIN=auto()
    ACQUIRE=auto()
    PROVE=auto()
    RUN=auto()
    TRIPPED=auto()


@dataclass(frozen=True)
class Snapshot:
    ms: int
    power: bool = True
    seated: bool = True
    key: bool = True
    legacy_pad_blank: bool = True
    field_window: bool = True
    pe: bool = True
    reset: bool = False
    arm: bool = False
    limits: bool = True
    dead: bool = True
    no_backfeed: bool = True
    controls: bool = True
    grant_s4: bool = True
    lock_cold: bool = True
    cold_open: bool = True
    n_proof: bool = True
    grant_t4: bool = True
    budget: bool = True
    hard_path: bool = True
    pwm_owned: bool = True
    monitors: bool = True
    echo: bool = True
    agree: bool = True
    pulse_fresh: bool = True
    clean: bool = True
    contact: str = 'released'
    pre_fb: bool = False
    k1_fb: bool = False
    main_fb: bool = False
    stage_ok: bool = True
    pre_done: bool = False
    residual_a_mV: int = 0
    residual_b_mV: int = 0
    timer_a: bool = True
    timer_b: bool = True
    drain_ok: bool = True
    v_before: bool = False
    field: bool = False
    actual_line: bool = False
    mux_good: bool = True
    a_fault: bool = False
    b_fault: bool = False


CHECKS=('seated key legacy_pad_blank field_window pe no_backfeed limits controls grant_s4 '
        'lock_cold cold_open n_proof grant_t4 budget hard_path pwm_owned monitors echo agree '
        'pulse_fresh clean stage_ok drain_ok mux_good').split()


class Review:
    """Simultaneous samples at 1 ms. Fast hardware loss actions are additional.

    oracle=True simulates proof availability for transition testing only.
    AC1 cannot emit either LIMIT_OK or DEAD_OUTPUT. No oracle in field firmware.
    """
    def __init__(self,oracle=False):
        self.oracle=oracle
        self.state=State.DARK
        self.enter=0
        self.last=None
        self.attempt=None
        self.voltage_seen=False

    def move(self,dest,t):
        self.state=dest
        self.enter=t
        return dest

    def step(self,s):
        last=self.last
        self.last=s
        t=s.ms
        st=self.state
        trip=lambda:self.move(State.TRIPPED,t)
        if not s.power:
            return self.move(State.DARK,t)
        if st==State.DARK:
            # Recovered power clears no authorization, no pending edge or timer.
            self.attempt=None
            self.voltage_seen=False
            return self.move(State.OFF,t)
        if last is None or t!=last.ms+1 or s.a_fault or s.b_fault:
            return trip()
        if not self.oracle or not all(getattr(s,k) for k in CHECKS):
            return trip()
        fresh_reset=not last.reset and s.reset
        fresh_arm=not last.arm and s.arm
        if st in (State.OFF,State.TRIPPED,State.READY):
            if (not s.dead or s.contact!='released' or s.pre_fb or s.k1_fb or
                    s.main_fb or s.field or s.actual_line or s.v_before):
                return trip()
            if st!=State.READY and fresh_reset and not s.arm:
                self.voltage_seen=False
                return self.move(State.READY,t)
            if st==State.READY and fresh_arm and not s.reset and not last.reset:
                return self.move(State.DRAIN_TEST,t)
            return st
        if fresh_reset or fresh_arm: return trip()
        if st in (State.DRAIN_TEST,State.CHARGE,State.MAIN):
            if s.field or s.actual_line or not s.dead or s.contact!='released':
                return trip()
            if st==State.DRAIN_TEST:
                if s.pre_fb or s.main_fb or s.k1_fb or s.v_before: return trip()
                return self.move(State.CHARGE,t)
            if st==State.CHARGE:
                if s.main_fb or not s.timer_a or not s.timer_b or t-self.enter>3500:
                    return trip()
                if s.pre_done and (abs(s.residual_a_mV)>74 or abs(s.residual_b_mV)>74):
                    return trip()
                if s.pre_done and s.pre_fb and s.k1_fb:
                    # pre_done includes independent current history, 100 ms
                    # final residual interval and both drain-open predictions.
                    return self.move(State.MAIN,t)
                return st
            if not s.k1_fb or t-self.enter>100: return trip()
            if not s.timer_a or not s.timer_b or max(abs(s.residual_a_mV),abs(s.residual_b_mV))>74:
                return trip()
            if s.main_fb and not s.pre_fb:
                self.attempt=t
                return self.move(State.ACQUIRE,t)
            return st
        if not s.k1_fb or not s.main_fb or s.pre_fb: return trip()
        if st==State.ACQUIRE:
            if self.attempt is None or t-self.attempt>10000: return trip()
            if s.contact!='pulled' and (s.contact!='moving' or t-self.enter>50):
                return trip()
            # A load may become live here, without a second switching step.
            if s.v_before or s.field!=s.actual_line: return trip()
            if s.actual_line:
                self.voltage_seen=True
                if s.contact!='pulled' or s.dead: return trip()
                return self.move(State.PROVE,t)
            return st
        if st in (State.PROVE,State.RUN):
            if not (s.actual_line and s.field and self.voltage_seen) or s.dead or s.contact!='pulled':
                return trip()
            if st==State.PROVE:
                if t-self.attempt>10000: return trip()
                if t-self.enter>=1000: return self.move(State.RUN,t)
            return st
        return trip()


def attempt():
    yield Snapshot(0,power=False)
    yield Snapshot(1)
    yield Snapshot(2,reset=True)
    yield Snapshot(3)
    yield Snapshot(4,arm=True)
    yield Snapshot(5)
    for t in range(6,207):
        yield Snapshot(t,k1_fb=True,pre_fb=True,pre_done=t==206)
    yield Snapshot(207,k1_fb=True,main_fb=True)
    for t in range(208,225):
        yield Snapshot(t,k1_fb=True,main_fb=True,contact='moving')
    for t in range(225,1228):
        yield Snapshot(t,k1_fb=True,main_fb=True,contact='pulled',field=True,actual_line=True,dead=False)


def challenges():
    scenario=list(attempt())
    m=Review()
    for s in scenario:
        assert m.step(s) in (State.DARK,State.OFF,State.TRIPPED)
    yield 'AC1 installed',len(scenario),'blocked_without_both_proofs'
    m=Review(True)
    states=[m.step(s) for s in scenario]
    assert states[-1]==State.RUN and states[207]==State.ACQUIRE and states[225]==State.PROVE
    assert states[1224]==State.PROVE and states[1225]==State.RUN
    yield 'Synthetic complete oracle',len(scenario),'state_test_only'
    for field in CHECKS+['power','a_fault','b_fault','stale']:
        n=0
        m=Review(True)
        for s in scenario:
            if s.ms>=2:
                clone=Review(True)
                clone.__dict__.update(m.__dict__)
                bad=replace(s,ms=s.ms+1) if field=='stale' else replace(s,**{field:field.endswith('_fault')})
                assert clone.step(bad) in (State.TRIPPED,State.DARK)
                recovered=replace(s,ms=bad.ms+1,arm=False,reset=False)
                assert clone.step(recovered) in (State.OFF,State.TRIPPED)
                n+=1
            m.step(s)
        yield field,n,'lost_and_no_automatic_restart'
    for name,t,over in [('RC open before precharge',6,dict(field=True)),
                        ('premature waveform',206,dict(actual_line=True)),
                        ('premature K3',60,dict(main_fb=True)),
                        ('K1 proof lost',207,dict(k1_fb=False)),
                        ('late A despite current',206,dict(timer_a=False)),
                        ('late B during main pickup',207,dict(timer_b=False)),
                        ('positive residual A',206,dict(residual_a_mV=75)),
                        ('reverse residual B',206,dict(residual_b_mV=-75)),
                        ('line hidden by cancellation',225,dict(field=False)),
                        ('welded mirror',1227,dict(contact='released')),
                        ('spurious dead',800,dict(dead=True)),
                        ('missing verified reset',2,dict(dead=False))]:
        m=Review(True)
        for s in scenario[:t]: m.step(s)
        assert m.step(replace(scenario[t],**over))==State.TRIPPED
        yield name,1,'forced_trip'
    for at,limit,label in [(100,3505,'precharge'),(207,306,'main'),(208,257,'movement'),(225,10207,'acquisition')]:
        m=Review(True)
        for s in scenario[:at]: m.step(s)
        s=scenario[at]
        if at==207: s=replace(s,pre_fb=True,main_fb=False)
        if at==225: s=replace(s,field=False,actual_line=False,dead=True)
        for t in range(at,limit+1):
            assert m.step(replace(s,ms=t))!=State.TRIPPED
        assert m.step(replace(s,ms=limit+1))==State.TRIPPED
        yield 'expired '+label,limit+1,'deadline_not_retriggerable'
    m=Review(True)
    for s in scenario: m.step(s)
    assert m.step(replace(scenario[-1],ms=1228,a_fault=True))==State.TRIPPED
    for t in range(1229,1234):
        assert m.step(Snapshot(t,arm=True))==State.TRIPPED
    assert m.step(Snapshot(1234))==State.TRIPPED
    assert m.step(Snapshot(1235,reset=True))==State.READY
    assert m.step(Snapshot(1236))==State.READY
    assert m.step(Snapshot(1237,arm=True))==State.DRAIN_TEST
    yield 'complete fresh reset then separate arm',1,'synthetic_only'
