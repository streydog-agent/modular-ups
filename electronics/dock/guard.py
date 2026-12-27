"""Negative authority and state-transition review. Does not issue hardware commands."""
from dataclasses import dataclass, fields, replace
from enum import Enum, auto
from copy import copy
from math import exp, isfinite


# Integer milliseconds. The final qualified sample must *precede* OV1's
# earliest timer fall. check.py compares these to the hardware model.
MIN_WINDOW_MS=3185
MAX_WINDOW_MS=3417
PICK_MS=25
CLOSE_MS=25
DWELL_MS=420
PG_MS=28
RESIDUAL_MV=73.609
ERROR_MV=4.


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
    # None of these independent witnessed paths exists on installed AC1.
    limit_path: bool = False
    dead_path: bool = False
    field_path: bool = False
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
    load_p_fb: bool = False
    load_n_fb: bool = False
    pre_fb: bool = False
    k1_fb: bool = False
    main_fb: bool = False
    stage_ok: bool = True
    pre_done: bool = False
    current_history: bool = False
    residual_a_mV: float = 0.
    residual_b_mV: float = 0.
    timer_a: bool = False
    timer_b: bool = False
    drain_ok: bool = True
    v_before: bool = False
    field: bool = False
    actual_line: bool = False
    mux_good: bool = True
    a_fault: bool = False
    b_fault: bool = False


BOOL_KEYS=tuple(f.name for f in fields(Snapshot) if f.type is bool)
CHECKS=('limit_path dead_path field_path seated key legacy_pad_blank field_window pe no_backfeed limits controls grant_s4 '
        'lock_cold cold_open n_proof grant_t4 budget hard_path pwm_owned monitors echo agree '
        'pulse_fresh clean stage_ok drain_ok mux_good').split()


class Review:
    """One sample per ms, after independent pulse validation and hard veto.

    This host-only oracle cannot issue commands. No AC1 device can provide
    the three independent path witnesses, even with a connected observer.
    """
    def __init__(self,oracle=False):
        self.oracle=oracle
        self.state=State.DARK
        self.enter=0
        self.last=None
        self.voltage_seen=False
        self.reset_since=None
        self.began=None
        self.band=None
        self.initial=False
        self.attempt=None

    def move(self,dest,t):
        self.state=dest
        self.enter=t
        return dest

    def trip(self,t):
        self.reset_since=None
        return self.move(State.TRIPPED,t)

    def step(self,s):
        last=self.last
        self.last=s
        t=s.ms
        st=self.state
        if (type(t) is not int or t<0 or
                any(type(getattr(s,k)) is not bool for k in BOOL_KEYS)):
            self.last=None
            return self.trip(0)
        if not s.power:
            # A restart still requires known timer release and a fresh
            # de-energized interval. Never resume an interrupted sequence.
            self.reset_since=None
            return self.move(State.DARK,t)
        if (last is not None and t!=last.ms+1 or s.a_fault or s.b_fault or s.v_before or
                not self.oracle or not all(getattr(s,k) for k in CHECKS)):
            return self.trip(t)
        if st==State.DARK:st=self.move(State.OFF,t)
        fresh_reset=last is not None and not last.reset and s.reset
        fresh_arm=last is not None and not last.arm and s.arm
        if st in (State.OFF,State.TRIPPED,State.READY):
            held=self.began is not None and t-self.began<MAX_WINDOW_MS
            if (not s.dead or s.contact!='released' or s.pre_fb or s.k1_fb or
                    s.main_fb or s.load_p_fb or s.load_n_fb or s.field or s.actual_line or held or
                    s.pre_done or s.timer_a or s.timer_b):
                return self.trip(t)
            if st!=State.READY:
                if s.arm:return self.trip(t)
                if self.reset_since is None:self.reset_since=t
                if fresh_reset:
                    if t-self.reset_since<PG_MS:return self.trip(t)
                    self.voltage_seen=False
                    self.initial=False
                    self.began=self.band=self.attempt=None
                    return self.move(State.READY,t)
                if s.reset:return self.trip(t)
                return st
            if fresh_arm and not s.reset and not last.reset:
                return self.move(State.DRAIN_TEST,t)
            if s.arm or s.reset:return self.trip(t)
            return st
        if fresh_reset or fresh_arm:return self.trip(t)
        if (last.load_p_fb and not s.load_p_fb or last.load_n_fb and not s.load_n_fb or
                s.k1_fb and not (s.load_p_fb and s.load_n_fb and last.load_p_fb and last.load_n_fb)):
            return self.trip(t)
        if st in (State.DRAIN_TEST,State.CHARGE,State.MAIN):
            if s.field or s.actual_line or not s.dead or s.contact!='released':
                return self.trip(t)
            if st==State.DRAIN_TEST:
                if (s.pre_fb or s.main_fb or s.k1_fb or s.load_p_fb or s.load_n_fb or
                        s.pre_done or s.timer_a or s.timer_b):
                    return self.trip(t)
                self.began=t
                return self.move(State.CHARGE,t)
            # A single appointment includes pickup, dwell, bypass and PRE
            # release. A new stage never restarts either timer.
            elapsed=t-self.began
            if not s.timer_a or not s.timer_b or elapsed>MIN_WINDOW_MS:
                return self.trip(t)
            a,b=s.residual_a_mV,s.residual_b_mV
            if (any(type(v) not in (float,int) or not -1.e6<v<1.e6 for v in (a,b)) or
                    not isfinite(a) or not isfinite(b) or abs(a-b)>2*ERROR_MV or
                    min(a,b)<-RESIDUAL_MV or max(a,b)>52500+ERROR_MV):
                return self.trip(t)
            valid=s.current_history and max(abs(a),abs(b))<=RESIDUAL_MV
            if st==State.CHARGE:
                if (s.main_fb or s.pre_fb and not (s.k1_fb and last.k1_fb) or
                        last.k1_fb and not s.k1_fb or last.pre_fb and not s.pre_fb or
                        elapsed>MIN_WINDOW_MS-CLOSE_MS):
                    return self.trip(t)
                if not (s.k1_fb and s.pre_fb):
                    if s.pre_done or elapsed>=PICK_MS:return self.trip(t)
                    return st
                if not s.current_history:return self.trip(t)
                if not self.initial:
                    # Require an observed positive drop distinct from the
                    # acceptance band. A stale zero pair cannot qualify.
                    if min(a,b)<=RESIDUAL_MV+2*ERROR_MV or s.pre_done:
                        return self.trip(t)
                    self.initial=True
                if not s.pre_done:
                    if self.band is not None:return self.trip(t)
                    return st
                if not valid:return self.trip(t)
                if self.band is None:self.band=t
                if t-self.band>=DWELL_MS:
                    return self.move(State.MAIN,t)
                return st
            if (not s.k1_fb or not valid or not s.pre_done or t-self.enter>CLOSE_MS or
                    last.main_fb and not s.main_fb):
                return self.trip(t)
            if not s.pre_fb:
                # Sample positive overlap first. A simultaneous PRE release
                # and MAIN edge cannot establish make-before-break order.
                if not (s.main_fb and last.main_fb and last.pre_fb):
                    return self.trip(t)
                self.attempt=t
                return self.move(State.ACQUIRE,t)
            return st
        if not s.k1_fb or not s.main_fb or s.pre_fb:
            return self.trip(t)
        if st==State.ACQUIRE:
            if self.attempt is None or t-self.attempt>10000:return self.trip(t)
            if s.contact!='pulled' and (s.contact!='moving' or t-self.enter>50 or
                                        last.contact=='pulled'):
                return self.trip(t)
            if s.field!=s.actual_line or s.dead==s.actual_line:return self.trip(t)
            if s.actual_line:
                if s.contact!='pulled':return self.trip(t)
                self.voltage_seen=True
                return self.move(State.PROVE,t)
            return st
        if st in (State.PROVE,State.RUN):
            if not (s.actual_line and s.field and self.voltage_seen) or s.dead or s.contact!='pulled':
                return self.trip(t)
            if st==State.PROVE:
                if t-self.attempt>10000:return self.trip(t)
                if t-self.enter>=1000:return self.move(State.RUN,t)
            return st
        return self.trip(t)


def example(t,**kwargs):
    """Synthetic stand-ins for three missing independent proofs."""
    return Snapshot(t,limit_path=True,dead_path=True,field_path=True,**kwargs)


START=33
BAND=70
MAIN=BAND+DWELL_MS
ACQUIRE=MAIN+2
LIVE=530
RUN=LIVE+1000


def attempt():
    yield example(0,power=False)
    for t in range(1,START+1):
        yield example(t,reset=t==30,arm=t==32)
    yield example(START+1,load_p_fb=True,load_n_fb=True,timer_a=True,timer_b=True)
    yield example(START+2,k1_fb=True,load_p_fb=True,load_n_fb=True,timer_a=True,timer_b=True)
    for t in range(START+3,ACQUIRE+1):
        # An illustrative initial differential, never a claimed NTS waveform.
        delta=45_000*exp(-(t-START-3)/5.)+20
        yield example(t,k1_fb=True,load_p_fb=True,load_n_fb=True,pre_fb=t<ACQUIRE,pre_done=t>=BAND,
                      main_fb=t>MAIN,timer_a=True,timer_b=True,current_history=True,
                      residual_a_mV=delta,residual_b_mV=delta)
    for t in range(ACQUIRE+1,RUN+3):
        yield example(t,k1_fb=True,load_p_fb=True,load_n_fb=True,main_fb=True,
                      contact='moving' if t<LIVE-5 else 'pulled',
                      timer_a=True,timer_b=True,field=t>=LIVE,actual_line=t>=LIVE,dead=t<LIVE)


def challenges():
    scenario=list(attempt())
    for oracle in (False,True):
        m=Review(oracle)
        for s in scenario:
            # Installed hardware has no independent channels. Also attack
            # the disabled interface with an otherwise complete test stream.
            if oracle:s=replace(s,limit_path=False,dead_path=False,field_path=False)
            assert m.step(s) in (State.DARK,State.OFF,State.TRIPPED)
        yield ('Missing physical channels' if oracle else 'AC1 installed',
               len(scenario),'blocked_without_independent_proof')
    m=Review(True)
    states=[m.step(s) for s in scenario]
    assert states[MAIN-1]==State.CHARGE and states[MAIN]==State.MAIN
    assert states[ACQUIRE]==State.ACQUIRE and states[LIVE]==State.PROVE
    assert states[RUN-1]==State.PROVE and states[RUN]==states[-1]==State.RUN
    yield 'Synthetic complete oracle',len(scenario),'state_test_only'
    for field in CHECKS+['power','a_fault','b_fault','v_before','stale']:
        n=0
        m=Review(True)
        for s in scenario:
            if s.ms>=2:
                clone=copy(m)
                bad=replace(s,ms=s.ms+1) if field=='stale' else replace(s,**{field:field.endswith('_fault') or field=='v_before'})
                assert clone.step(bad) in (State.TRIPPED,State.DARK)
                recovered=replace(s,ms=bad.ms+1,arm=False,reset=False)
                assert clone.step(recovered) in (State.OFF,State.TRIPPED)
                n+=1
            m.step(s)
        yield field,n,'lost_and_no_automatic_restart'

    def before(at):
        m=Review(True)
        for s in scenario[:at]:assert m.step(s)!=State.TRIPPED
        return m

    for name,t,over in [('RC open before precharge',START,dict(field=True)),
                        ('premature waveform',MAIN,dict(actual_line=True)),
                        ('premature K3',60,dict(main_fb=True)),
                        ('PRE closes before K1',START+1,dict(k1_fb=False,pre_fb=True)),
                        ('K1 with first load mirror',START+1,dict(k1_fb=True)),
                        ('K1 and PRE simultaneous',START+2,dict(pre_fb=True,current_history=True,
                               residual_a_mV=40000,residual_b_mV=40000)),
                        ('initial stale zero',START+3,dict(residual_a_mV=0,residual_b_mV=0)),
                        ('stale done',START+1,dict(pre_done=True)),
                        ('late A despite current',MAIN,dict(timer_a=False)),
                        ('late B during main pickup',MAIN+1,dict(timer_b=False)),
                        ('positive residual A',MAIN,dict(residual_a_mV=74,residual_b_mV=73)),
                        ('reverse residual B',MAIN,dict(residual_b_mV=-74,residual_a_mV=-73)),
                        ('opposite boundaries',MAIN,dict(residual_a_mV=60,residual_b_mV=-60)),
                        ('missing analog',BAND,dict(residual_a_mV=None)),
                        ('invalid analog',BAND,dict(residual_a_mV=float('nan'))),
                        ('unknown dead during acquisition',ACQUIRE+2,dict(dead=None)),
                        ('nonfinite analog',BAND,dict(residual_b_mV=float('inf'))),
                        ('simultaneous feedback edge',MAIN+1,dict(pre_fb=False)),
                        ('main bounce',ACQUIRE,dict(main_fb=False)),
                        ('RC drops after pull',LIVE-1,dict(contact='moving')),
                        ('dead missing before waveform',ACQUIRE+1,dict(dead=False)),
                        ('live indication while RC moving',ACQUIRE+1,dict(field=True,actual_line=True,dead=False)),
                        ('line hidden by cancellation',LIVE,dict(field=False)),
                        ('welded mirror',RUN+2,dict(contact='released')),
                        ('spurious dead',800,dict(dead=True)),
                        ('missing verified reset',30,dict(dead=False)),
                        ('start too close to reset',31,dict(arm=True)),
                        ('early reset',28,dict(reset=True))]:
        assert before(t).step(replace(scenario[t],**over))==State.TRIPPED,name
        yield name,1,'forced_trip'
    for field,lo,hi in [('k1_fb',START+3,RUN),('pre_fb',START+4,MAIN+1),
                        ('load_p_fb',START+2,RUN),('load_n_fb',START+2,RUN),
                        ('main_fb',ACQUIRE,RUN),('timer_a',START+1,ACQUIRE),
                        ('timer_b',START+1,ACQUIRE),('current_history',START+3,ACQUIRE),
                        ('pre_done',BAND+1,ACQUIRE),('dead',START,LIVE-1)]:
        m=before(lo)
        for s in scenario[lo:hi+1]:
            probe=copy(m)
            assert probe.step(replace(s,**{field:False}))==State.TRIPPED,(field,s.ms)
            assert probe.step(scenario[s.ms+1])==State.TRIPPED
            assert m.step(s)!=State.TRIPPED
        yield 'continuous '+field,hi-lo+1,'single_missing_sample_locks'
    for field in ('residual_a_mV','residual_b_mV'):
        m=before(BAND)
        for s in scenario[BAND:ACQUIRE+1]:
            for q in (-74.,74.):
                assert copy(m).step(replace(s,**{field:q}))==State.TRIPPED
            assert m.step(s)!=State.TRIPPED
        yield 'continuous '+field,2*(ACQUIRE-BAND+1),'signed_late_lock'
    # All contradictory combinations before first valid line.
    for t in (ACQUIRE+2,LIVE):
        for bit in range(8):
            d,f,line=bool(bit&1),bool(bit&2),bool(bit&4)
            test=replace(scenario[t],dead=d,field=f,actual_line=line)
            next_state=before(t).step(test)
            want=(State.ACQUIRE if bit==1 else State.PROVE if bit==6 and t==LIVE
                  else State.TRIPPED)
            assert next_state==want,(bit,t,next_state)
    yield 'dead and live exclusivity',16,'consistent_only'
    m=before(BAND)
    assert m.step(scenario[BAND])==State.CHARGE
    assert m.step(replace(scenario[BAND+1],pre_done=False))==State.TRIPPED
    for s in scenario[BAND+2:MAIN+2]:assert m.step(s)==State.TRIPPED
    yield 'one PRE done and later recovery',1,'no_latch_bypass'

    for at,limit,label in [(START+1,START+PICK_MS-1,'first pickup'),
            (BAND-1,START+MIN_WINDOW_MS-CLOSE_MS,'precharge'),
            (MAIN+1,MAIN+CLOSE_MS,'main'),
            (ACQUIRE+1,ACQUIRE+50,'movement'),(LIVE-1,ACQUIRE+10000,'acquisition')]:
        m=before(at)
        s=scenario[at]
        if at==MAIN+1:s=replace(s,main_fb=False)
        for t in range(at,limit+1):
            assert m.step(replace(s,ms=t))!=State.TRIPPED,(label,t)
        assert m.step(replace(s,ms=limit+1))==State.TRIPPED
        yield 'expired '+label,limit+1,'deadline_not_retriggerable'
    # Move the bypass command to the very last permitted instant. Require
    # independent timeout even though both timer inputs are stuck high.
    end=START+MIN_WINDOW_MS
    begin=end-CLOSE_MS-DWELL_MS
    m=before(BAND)
    for t in range(BAND,end):
        test=replace(scenario[BAND],ms=t,pre_done=t>=begin,main_fb=t==end-1)
        assert m.step(test)==(State.CHARGE if t<begin+DWELL_MS else State.MAIN)
    assert copy(m).step(replace(scenario[ACQUIRE],ms=end))==State.ACQUIRE
    assert m.step(replace(scenario[MAIN+1],ms=end))==State.MAIN
    assert m.step(replace(scenario[ACQUIRE],ms=end+1))==State.TRIPPED
    yield 'shared deadline includes MAIN',end-START,'no_retrigger_on_main'
    m=before(len(scenario))
    t=len(scenario)
    assert m.step(replace(scenario[-1],ms=t,a_fault=True))==State.TRIPPED
    for t in range(t+1,START+MAX_WINDOW_MS):
        assert m.step(example(t,reset=t==RUN+5))==State.TRIPPED
    t+=1
    for u in range(t,t+PG_MS):assert m.step(example(u))==State.TRIPPED
    assert m.step(example(t+PG_MS,reset=True))==State.READY
    assert m.step(example(t+PG_MS+1))==State.READY
    assert m.step(example(t+PG_MS+2,arm=True))==State.DRAIN_TEST
    yield 'complete fresh reset then separate arm',1,'synthetic_only'
