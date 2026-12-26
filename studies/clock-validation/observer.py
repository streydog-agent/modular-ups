"""Two independent observations for review. Timestamps are unwrapped nanoseconds.
Synthetic gate and current witnesses never generate a permit or program signal.
"""
from dataclasses import dataclass,replace
from pathlib import Path
import csv

D=Path(__file__).resolve().parent
ROOT=D.parents[1]

@dataclass(frozen=True)
class Cycle:
    # Times measured on a different reference from the local XO.
    ref:int                  # head U3801.6 on local timebase
    rx:int                   # U1801.3
    sync:int                 # U501.40, downstream of wire
    width:int
    fb:int                   # U501.41 at the controller
    gate:int|None            # Q502 gate relative to its source
    sw:int|None              # corresponding low-going SW1 transition
    current:int|None         # positive R501 slope witness
    high_side_off:bool
    isolated_reference:bool=True
    edge_count:int=1
    sequence:int=0

def fixture(n,i):
    slot=(i*(5 if n==14 else 1))%n
    ref=100000
    rx=ref+65+i
    sync=rx+84+10*((1000*slot+n//2)//n)
    # Fixed proxy delays. Real gate phase vs. load and duty is unknown.
    return Cycle(ref,rx,sync,250,sync+3300,sync+110,sync+140,sync+185,True)

def shifted(c,d):
    return replace(c,**{k:getattr(c,k)+d for k in ('rx','sync','fb','gate','sw','current')})

class Witness:
    """No restart path. A standby observation alone cannot prove conversion."""
    def __init__(self,n):
        self.n=n
        self.latched=''
        self.previous=None

    def fail(self,reason):
        self.latched=reason
        return reason

    def expired(self,now_ns):
        if self.latched:
            return True
        if self.previous is None or not 0<=now_ns-self.previous[0].ref<10500:
            self.fail('independent reference expiry')
            return True
        return False

    def observe(self,captures,standby=False):
        if self.latched:
            return self.latched
        if len(captures)!=self.n or self.n not in (1,3):
            return self.fail('roster or excluded line')
        errors=[]
        for i,x in enumerate(captures):
            if not x or x.isolated_reference is not True or x.edge_count!=1 or x.sequence!=(
                0 if self.previous is None else self.previous[i].sequence+1):
                return self.fail('timebase, count or sequence')
            fields=(x.ref,x.rx,x.sync,x.width,x.fb)
            if not all(type(v) is int and v>0 for v in fields):
                return self.fail('missing edge')
            if x.ref!=captures[0].ref or (self.previous is not None and
                    not 9960<=x.ref-self.previous[i].ref<=10040):
                return self.fail('reference')
            # ±5 ns per timestamp, 10 ns per interval including channel skew.
            # Quantities below are trial allocations, not datasheet guarantees.
            nominal=fixture(self.n,i)
            if abs(x.rx-x.ref-65)+10>75:
                return self.fail('reference polarity or delay')
            if abs((x.sync-x.rx)-(nominal.sync-nominal.rx))+10>52:
                return self.fail('slot, route or open SYNCIN')
            if not 110<=x.width<=490:
                return self.fail('pulse width')
            if abs(x.fb-x.sync-3300)+10>60:
                return self.fail('return phase')
            if standby:
                if (x.gate,x.sw,x.current)!=(None,None,None) or x.high_side_off is not True:
                    return self.fail('unexpected activity')
                continue
            if x.high_side_off is not True:
                return self.fail('cross conduction witness')
            if type(x.gate)!=int or abs(x.gate-x.sync-110)+10>120:
                return self.fail('gate missing or skew')
            if type(x.sw)!=int or not 10<=x.sw-x.gate<=90:
                return self.fail('switch node')
            if type(x.current)!=int or not 10<=x.current-x.sw<=140:
                return self.fail('inductor slope')
            errors.append(x.gate-x.ref-10000*i/self.n)
        if errors and max(errors)-min(errors)+10>257:
            return self.fail('pairwise budget')
        self.previous=captures
        return 'standby only' if standby else 'synthetic witnesses agree'

def trial():
    with (ROOT/'consolidation/source-integration/Nets.csv').open() as f:
        board={(r['PCB'],p):r['Signal'] for r in csv.DictReader(f) for p in r['Pins'].split()}
    for part,ref,signal in [('Control','TP1805.1','CLK_RX'),('Control','U1803.2','SYNCIN'),
          ('Control','U1802.11','CLK_FB'),('Power','U501.40','SYNCIN'),('Power','U501.41','SYNCOUT'),
          ('Power','U501.20','LO1'),('Power','R512.2','GL'),('Power','Q502.1','GL'),
          ('Power','Q502.3','PGND'),('Power','Q503.1','GH'),('Power','Q503.3','SW1'),
          ('Control','R501.3','CSA1'),('Control','R501.2','CSB1')]:
        assert board[part,ref]==signal
    assert not any(k[1].startswith('TP1801.') for k in board)
    out=[]
    def probe(key,cycles,expected,standby=False,feedback_only='ambiguous'):
        w=Witness(len(cycles))
        verdict=w.observe(cycles,standby)
        assert verdict==expected,(key,verdict)
        if w.latched:
            assert w.observe([fixture(len(cycles),i) for i in range(len(cycles))])==expected
        out.append(dict(injection=key,return_only=feedback_only,independent=verdict,
                        latched=bool(w.latched),hardware='absent',authorized_W=0))
    a=[fixture(3,i) for i in range(3)]
    x=a[1]
    quiet=[replace(v,gate=None,sw=None,current=None) for v in a]
    probe('nominal standby',quiet,'standby only',True)
    probe('forged return at standby',quiet,'standby only',True)
    probe('nominal synthetic switched cycle',a,'synthetic witnesses agree')
    probe('all captures falsely coherent',a,'synthetic witnesses agree')
    probe('coherent false return during requested conversion',quiet,'gate missing or skew')
    probe('open standby path while active',a,'unexpected activity',True)
    probe('excluded expansion',[fixture(14,i) for i in range(14)],'roster or excluded line')
    for key,changed,expect in [
        ('standing reversal',shifted(x,5000),'reference polarity or delay'),
        ('wrong index',replace(x,sync=x.sync+3330),'slot, route or open SYNCIN'),
        ('disconnected SYNCIN',replace(x,sync=None),'missing edge'),
        ('stall high',replace(x,width=27095),'pulse width'),
        ('wrong feedback',replace(x,fb=x.fb+80),'return phase'),
        ('unavailable timebase',replace(x,isolated_reference=False),'timebase, count or sequence'),
        ('repeated pulse',replace(x,edge_count=2),'timebase, count or sequence'),
        ('LO1 only, broken R512',replace(x,gate=None),'gate missing or skew'),
        ('gate skew',replace(x,gate=x.gate+111),'gate missing or skew'),
        ('gate edge without SW1',replace(x,sw=None),'switch node'),
        ('both gates',replace(x,high_side_off=False),'cross conduction witness'),
        ('coupled SW1 edge without current',replace(x,current=None),'inductor slope')]:
        probe(key,[a[0],changed,a[2]],expect)
    # Each component passes singly, but their worst signs increase relative skew.
    def signed(x,sign):
        u=shifted(x,sign*55)
        return replace(u,**{k:getattr(u,k)+sign*(40+(105 if k in ('gate','sw','current') else 0))
                            for k in ('sync','fb','gate','sw','current')})
    probe('stacked errors',[signed(a[0],-1),x,signed(a[2],1)],'pairwise budget')
    w=Witness(3)
    assert w.observe(a)=='synthetic witnesses agree'
    assert w.observe(a)=='timebase, count or sequence'
    w=Witness(3)
    assert w.observe(a)=='synthetic witnesses agree'
    assert not w.expired(110499) and w.expired(110500) and w.expired(100000)
    return out

if __name__=='__main__':
    results=trial()
    with (D/'Witness.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(results)
