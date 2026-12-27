"""Absolute slots in microseconds. No observed processor or wire times."""
from dataclasses import dataclass
from heapq import heappush, heappop
from itertools import product

from wire import COMMAND, EPOCH, EVENT, STATUS, DIAG, upper, old_upper

LAUNCH = 80
FREEZE = 500
APPLY = 510
RX = 44
ERROR = 23    # conservative all-nominal active error flag, delimiter, intermission
CH0 = 68
UNCERTAINTY = 4


@dataclass(frozen=True)
class Job:
    release: int
    can_id: int
    us: int
    traffic: str


def bus(jobs, blocker):
    """Whole frames. A dominant lower base ID wins at each idle boundary."""
    ready = []
    now = blocker
    pending = sorted(jobs,key=lambda q:q.release,reverse=True)
    while ready or pending:
        if not ready:
            now = max(now,pending[-1].release)
        while pending and pending[-1].release<=now:
            q = pending.pop()
            heappush(ready,(q.can_id,q.release,q))
        _,_,q = heappop(ready)
        now += q.us
        yield q,now


def traffic(n, cycles, retries, shaped, historical=False, speed=5, witness=True):
    # Worst occupied time, including one full failed command per injected error.
    # In the failure trial, lower IDs retry while the lower-priority epoch waits.
    scale = old_upper if historical else lambda n:upper(n,speed)
    c,s,d,e,b = map(scale,(48,32,24,16,12))
    b = b if witness else 0
    blocker = 0 if shaped else max(s,d,e)
    penalty = retries*(c+ERROR)
    def frames():
        for k in range(cycles):
            zero = 1000*k
            launch = zero+(LAUNCH if shaped and not historical else 0)
            yield Job(launch,COMMAND,c+penalty,'command')
            if b:
                yield Job(launch,EPOCH,b,'epoch')
            for i in range(n):
                if k%20==(i if shaped else 0):
                    yield Job(zero+(620 if shaped and not historical else 0),STATUS+i,s,'status')
                if k%100==(i if shaped else 0):
                    yield Job(zero+(760 if shaped and not historical else 0),DIAG+i,d,'diagnostic')
                if k%100==(n+i if shaped else 0):
                    # Reserved traffic only. A real event halts the session.
                    yield Job(zero+(760 if shaped and not historical else 0),EVENT+i,e,'event')
    use = [0]*cycles
    latest = {}
    peak = 0
    deadline = 0
    for q,t in bus(frames(),blocker):
        k = q.release//1000
        use[k] += q.us
        latest[q.traffic] = max(latest.get(q.traffic,0),t-q.release)
        peak = max(peak,t-k*1000)
        if q.traffic in ('command','epoch'):
            deadline = max(deadline,t-k*1000)
    assert sum(use)==cycles*(c+b+penalty)+cycles//100*n*(5*s+d+e)
    util = sum(use)/cycles/10
    return dict(stations=n,model='prior' if historical else 'P40',pattern='shaped' if shaped else 'burst',
                witness=int(witness),rate_Mbps=speed,retries=retries,slots=cycles,use_percent=round(util,3),
                max_work_us=max(use),last_end_us=peak,command_response_us=latest['command'],
                command_and_witness_end_us=deadline,status_response_us=latest['status'],
                diag_response_us=latest['diagnostic'],event_response_us=latest['event'],status='HOLD')


def compare():
    for n in (3,4,6,16):
        for retry in range(4):
            for shaped in (False,True):
                a = traffic(n,400,retry,shaped,historical=True,witness=False)
                if n==3 and retry==1:
                    assert (a['max_work_us'] if shaped else a['status_response_us'])==(523 if shaped else 1008)
                yield a
                if n!=16:
                    fitted = traffic(n,400,retry,shaped)
                    if shaped and retry<=1:
                        assert fitted['max_work_us']<=565 and fitted['use_percent']<60
                    yield fitted
    for n in (3,4,6):
        for speed,retry in product((2,5),(0,1)):
            yield traffic(n,400,retry,True,speed=speed,witness=speed!=5)


def scenarios():
    for n in (3,4,6):
        for label,rate,errors,carry,slip,loss in (
            ('clean',5,0,0,0,False),('one_error',5,1,0,0,False),
            ('two_errors',5,2,0,0,False),('late_handler',5,1,0,10,False),
            ('carry_in',5,1,107,0,False),('missing',5,0,0,0,True),
            ('slow_rate',2,0,0,0,False),('slow_retry',2,1,0,0,False),
            ('undervoltage',5,0,0,300,False),('bus_off',5,0,0,0,True)):
            t = traffic(n,100,errors,True,speed=rate)
            ready = t['command_and_witness_end_us']+RX+carry+slip
            margin = FREEZE-ready
            can = not loss and margin>=0 and t['use_percent']<60 and t['last_end_us']<1000
            # A lower data rate needs a different diagnostic schedule. An
            # untransmitted event is represented as a missing command.
            assert can==(label in ('clean','one_error')),(label,t)
            max_age = APPLY+UNCERTAINTY+CH0+1
            yield dict(stations=n,case=label,rate_Mbps=rate,errors=errors,blocker_us=carry,
                slip_us=slip,bus_end_us=t['command_and_witness_end_us'] if not loss else '',
                accept_by_us=ready if not loss else '',margin_us=margin if not loss else '',
                load_percent=t['use_percent'],max_CH0_age_us=max_age if can else '',
                max_CH2_age_us=max_age-25 if can else '',
                result='reserved' if can else 'latch_stop',status='HOLD')


def timeline():
    # Each slice is a CPU or gating allowance, not an unbounded interrupt.
    t = 0
    c,b = upper(48),upper(12)
    for place,label,dt in (
        ('head','DMA, validity, snapshot, deglitch',10),
        ('head','estimator, constraints and prior reserves',38),
        ('head','encode and CRC',20),
        ('head','IRQ and clock gate',12),
        ('wire','failed full command',c),
        ('wire','aggregate error and intermission',ERROR),
        ('wire','command retry',c),
        ('wire','issue witness',b),
        ('station','IRQ and FIFO',6),
        ('station','verify, cross-check limits and status',24),
        ('station','interlock, jitter, preload',14),
        ('station','remaining before freeze',FREEZE-LAUNCH-2*c-ERROR-b-RX),
        ('station','guard and edge alignment',APPLY-FREEZE)):
        if place=='wire' and label=='failed full command':
            assert t==LAUNCH
        if label=='remaining before freeze':
            assert t==LAUNCH+2*c+ERROR+b+RX
        assert dt>0
        rate = {'station':160,'head':120,'wire':0}[place]
        yield dict(where=place,allocation=label,start_us=t,end_us=t+dt,
                   slot_us=dt,core_MHz=rate or '',cycles=dt*rate or '',status='HOLD')
        t += dt
    assert t==APPLY and 500<=t-UNCERTAINTY and t+UNCERTAINTY+CH0+1+10.051<=600


def retries():
    # A single active error in one frame can slide lower-priority work
    # within a slot. A retry must not cause a second copy to be applied.
    for n in (3,4,6):
        for damaged in ('command','epoch','status','diagnostic','event'):
            kind = 'event' if damaged=='event' else 'diagnostic'
            records = [('command',LAUNCH,COMMAND,48),('epoch',LAUNCH,EPOCH,12),
                       ('status',620,STATUS,32),(kind,760,EVENT if kind=='event' else DIAG,
                                                 16 if kind=='event' else 24)]
            jobs = []
            for name,t,index,size in records:
                occupied = upper(size)
                if damaged==name:
                    occupied += occupied+ERROR
                jobs.append(Job(t,index,occupied,name))
            done = {job.traffic:end for job,end in bus(jobs,0)}
            occupied = sum(q.us for q in jobs)
            assert occupied<=565 and max(done.values())<=965 and done['epoch']+RX<=FREEZE
            yield dict(stations=n,damaged=damaged,occupation_us=occupied,
                       issue_ready_us=done['epoch']+RX,status_end_us=done['status'],
                       last_eof_and_idle_us=max(done.values()),
                       fault_action='latched stop' if kind=='event' else 'check freshness',status='HOLD')
