"""Conditional U2202 timing. SYSCLK 120 MHz, SPI1 /128, 24 clocks per channel."""
from dataclasses import dataclass, replace
from math import ceil, floor, sin, pi

from hardware import read
from schedule_fd import APPLY, FREEZE, UNCERTAINTY

SYS = 120
SHIFT = 128
SCAN = 125*SYS
VSTEP = 3*20.06/4096
LOW,HIGH = ceil(48.260/VSTEP),floor(48.340/VSTEP)


def frame(channel,pad):
    # MCP3204 DS21298E §5, Fig 6-1. SGL=1, D2=0. Mode 0.
    tx = (0b11000|channel)<<(24-pad-5)
    extra = 5-pad
    assert 0<=extra<=5
    # Rising #1 after the padding is START, #5 is D0. Falling #6
    # ends acquisition. The next rising edge samples null. Discard
    # any bits after the twelve MSB-first results.
    for code in range(4096):
        preamble = 0x555555&~((1<<(13+extra))-1)
        r = preamble|(code<<extra)|((1<<extra)-1)
        assert (r>>extra)&4095==code and (r>>(extra+12))&1==0
    return f'{tx:06x}',extra


def spi():
    # Reference is zero at dispatch. CS leads the first rising SCK by half
    # a period. Allow an extra 0.2 us before CS goes high. DMA and line
    # budgets below are requirements to measure, not observed timing.
    c0 = -68*SYS-11*SHIFT
    c2 = -43*SYS-9*SHIFT
    starts = [c0-55*SYS,c0-55*SYS//2,c0,c2]
    assert 120/128<1 and 160/128>1 and 96*256/160>125
    assert 96*SHIFT/SYS==102.4
    for j,(ch,pad) in enumerate(((1,5),(3,5),(0,5),(2,3))):
        lo = starts[j]
        tx,discard = frame(ch,pad)
        aperture = lo+(pad+6)*SHIFT
        hi = lo+24*SHIFT+24
        next_cs = starts[j+1] if j<3 else starts[0]+SCAN
        # Reserve +/-100 ns on CS, +/-50 ns SCK phase against the timer,
        # 25 ns path mismatch and 500 ns CS high. Stalls are a veto.
        guard = (next_cs-hi)*1000/SYS-200-25-500
        half = SHIFT*500/SYS
        assert guard>0 and half-150-25>=100 and half-5.9>250
        assert 200-150-25>0
        assert half-200-2*18.5-50>0   # DOUT incl. 50 ns board/receiver allowance
        assert half-25>=50            # DIN setup and hold
        if ch in (0,2):
            assert aperture==(-68 if ch==0 else -43)*SYS and hi<0
        yield dict(channel=ch,CS_fall_tick=lo,start_zeroes=pad,tx_hex=tx,RX_shift=discard,
            end_acquisition_tick=aperture,aperture_us=round(aperture/SYS,6),CS_rise_tick=hi,
            CS_high_residual_ns=round(guard,3),DOUT_residual_ns=round(half-200-2*18.5-50,3),
            status='HOLD')


def budget():
    limits = {r['Case']:float(r['Value']) for r in read('electronics/head/Limits.csv')}
    assert abs(1000*VSTEP-limits['CH0 input step'])<1e-6
    assert 44<limits['reference discharge 3 V to 0.4 V']<45
    assert all(106<limits['CH'+str(ch)+' delay']<107 for ch in (0,2))
    for ch,lead in ((0,68),(2,43)):
        lag = limits['CH'+str(ch)+' delay']
        edge_age = lead+1+APPLY+UNCERTAINTY
        next_pwm = edge_age+10.051
        assert next_pwm<600<edge_age+lag
        for label,extra in (('compare',0),('next PWM',10.051),
                            ('analog low frequency plus PWM',10.051+lag),
                            ('same plus one sample interval',10.051+lag+1000)):
            yield dict(channel=ch,quantity=label,age_us=round(edge_age+extra,6),
                within_600=int(edge_age+extra<=600),status='HOLD')
    # The conflicting APB2 and SPI assumptions are explicit refusal cases.
    for clk,div in ((160,128),(160,256),(120,128)):
        sck = clk/div
        used = 96/sck
        assert (sck<=1 and used+2<=125)==(clk==120)
    assert (LOW,HIGH)==(3285,3290)
    assert 6000<6000+1e7/38400<6500


@dataclass(frozen=True)
class Transfer:
    break_us: int = 1350
    gap: int = 50
    release: int = APPLY
    received: int = 491
    lead: int = 2100
    hold: int = 6000
    error_mV: float = 20
    residual_mV: float = 39.061
    hf_mV: float = 20
    legs: bool = True
    transfer: bool = True
    rails: bool = True
    dead: bool = True
    start: bool = True
    first_slot: bool = True
    scans: bool = True
    status: bool = True
    ack: bool = True


def sequence(break_us):
    # 801 readings through t=-68 us span 100 ms before issue. Monitor
    # every subsequent scan until the actual separation instant.
    return [(t,3287) for t in range(-100068,break_us+1,125)]


def guard(q,trace):
    if not all(v is True for v in (q.legs,q.transfer,q.rails,q.dead,q.start,
                                    q.first_slot,q.scans,q.status,q.ack)):
        return 'proof'
    if not (1200<=q.break_us<=1500 and 0<q.gap<=50 and
            abs(q.release-APPLY)<=UNCERTAINTY and 0<q.received<=FREEZE and
            q.lead==2100 and q.hold==6000 and q.lead-1000<q.break_us+q.gap<=q.lead):
        return 'appointment'
    if not (0<=q.error_mV<=20 and 0<=q.residual_mV<=40 and 0<=q.hf_mV<=20):
        return 'calibration'
    expected = range(-100068,q.break_us+1,125)
    if len(trace)!=len(expected):
        return 'scan'
    for (t,code),actual in zip(trace,expected):
        if type(t)!=int or t!=actual or type(code)!=int or not LOW<=code<=HIGH:
            return 'scan'
    return ''


def tests():
    q = Transfer()
    trace = sequence(q.break_us)
    assert not guard(q,trace)
    for t in (1200,1350,1500):
        a = replace(q,break_us=t)
        assert not guard(a,sequence(t))
        assert [k for k in range(-1,10) if t+a.gap<=a.lead+1000*k<t+a.gap+a.hold]==list(range(6))
    changes = [('break_us',1199),('break_us',1501),('gap',51),('received',501),
               ('release',505),('release',515),('lead',0),('hold',4000),
               ('error_mV',20.01),('residual_mV',40.01),('hf_mV',20.01)]
    changes += [(name,False) for name in ('legs','transfer','rails','dead','start',
                 'first_slot','scans','status','ack')]
    for key,val in changes:
        fail = guard(replace(q,**{key:val}),trace)
        assert fail
        yield dict(challenge=f'{key} {val}',samples=1,reject=fail,status='HOLD')
    for name,t in (('missing',trace[:-1]),('repeated buffer',trace[:50]+trace[49:50]+trace[51:]),
                   ('1 kHz only',trace[::8]),('late',[(x+2,z) for x,z in trace])):
        assert guard(q,t)=='scan'
        yield dict(challenge=name,samples=1,reject='scan',status='HOLD')
    for code in (0,LOW-1,HIGH+1,4095):
        for i,(t,_) in enumerate(trace):
            broken = trace.copy()
            broken[i] = (t,code)
            assert guard(q,broken)=='scan'
        yield dict(challenge=f'one code {code}',samples=len(trace),reject='scan',status='HOLD')
    # A coherent 1 kHz component vanishes at the 1 kHz software apertures.
    folded = [(t,round((48.30+.08*sin(2*pi*(t+68)/1000))/VSTEP)) for t,_ in trace]
    assert all(LOW<=z<=HIGH for _,z in folded[::8]) and guard(q,folded)=='scan'
    yield dict(challenge='coherent alias',samples=1,reject='scan',status='HOLD')
