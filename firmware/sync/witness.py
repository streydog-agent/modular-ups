"""Independent unwrapped edge records for an offline dual-leg fixture.

All timestamps are ns. No record can grant drive permission. Missing switching
in DCM/skip mode is ambiguous and therefore remains a veto in these trials.
"""
from dataclasses import dataclass, replace
from schedule import launch


@dataclass(frozen=True)
class Leg:
    gate: int | None
    sw: int | None
    slope: int | None
    high_off: bool = True
    edges: int = 1


@dataclass(frozen=True)
class Trace:
    rx: int
    sync: int
    width: int
    fb: int
    ch1: Leg | None
    ch2: Leg | None
    isolated_timebase: bool = True
    pulses: int = 1


def fixture(n,i,ref=100000,shift=0):
    rx=ref+65+i+shift
    sync=rx+84+10*launch(n,i)
    def leg(t):
        return Leg(t+110,t+140,t+185)
    return Trace(rx,sync,250,sync+2500,leg(sync),leg(sync+5000))


class Observer:
    def __init__(self,occupied):
        self.occupied=tuple(occupied)
        self.reason=''
        self.previous=None

    def fail(self,why):
        self.reason=why
        return why

    def observe(self,ref,seq,cycle,standby=False):
        if self.reason:
            return self.reason
        n=len(self.occupied)
        if n not in (1,3) or not any(self.occupied) or len(cycle)!=n:
            return self.fail('roster')
        if type(ref) is not int or ref<=0 or type(seq) is not int:
            return self.fail('reference')
        if self.previous is None:
            if seq!=0:
                return self.fail('sequence')
        elif seq!=self.previous[1]+1 or not 9960<=ref-self.previous[0]<=10040:
            return self.fail('sequence')
        errors=[]
        for i,x in enumerate(cycle):
            if not self.occupied[i]:
                if x is not None:
                    return self.fail('vacancy')
                continue
            if not x or x.isolated_timebase is not True or x.pulses!=1:
                return self.fail('timebase or missing station')
            if not all(type(t) is int for t in (x.rx,x.sync,x.width,x.fb)):
                return self.fail('missing timestamp')
            if abs(x.rx-ref-65)+10>75:
                return self.fail('polarity or delay')
            if abs((x.sync-x.rx)-84-10*launch(n,i))+10>52:
                return self.fail('wrong slot')
            if not 110<=x.width<=490:
                return self.fail('SYNCIN width')
            if abs(x.fb-x.sync-2500)+10>60:
                return self.fail('SYNCOUT delay')
            if standby:
                if x.ch1 or x.ch2:
                    return self.fail('standby activity')
                continue
            for k,leg in enumerate((x.ch1,x.ch2),1):
                if (not leg or leg.edges!=1 or leg.high_off is not True or
                    type(leg.gate) is not int):
                    return self.fail(f'CH{k} gate')
                if type(leg.sw) is not int or not 10<=leg.sw-leg.gate<=90:
                    return self.fail(f'CH{k} node')
                if type(leg.slope) is not int or not 10<=leg.slope-leg.sw<=140:
                    return self.fail(f'CH{k} slope')
            if abs(x.ch1.gate-x.sync-110)+10>120:
                return self.fail('CH1 timing')
            # At fixed 10 us. Keep partner unwrapped, even across a cycle.
            if (abs(x.ch2.gate-x.ch1.gate-5000)+10)*72>10000:
                return self.fail('CH2 timing')
            errors.append(x.ch1.gate-ref-10000*i/n)
        if errors and max(errors)-min(errors)+10>257:
            return self.fail('pairwise timing')
        self.previous=ref,seq
        return 'standby only' if standby else 'synthetic agreement'


def cases():
    live=[fixture(3,i) for i in range(3)]
    quiet=[replace(x,ch1=None,ch2=None) for x in live]
    expected='synthetic agreement'
    mask=(True,True,True)
    def probe(name,cycle,verdict,standby=False,occupied=mask):
        w=Observer(occupied)
        result=w.observe(100000,0,cycle,standby)
        assert result==verdict,(name,result,verdict)
        if w.reason:
            assert w.observe(100000,0,live)==result
        return dict(injection=name,observer=result,latched=bool(w.reason),authorized_W=0)
    yield probe('nominal standby',quiet,'standby only',True)
    yield probe('forged feedback during standby',quiet,'standby only',True)
    yield probe('nominal conversion',live,expected)
    yield probe('all observations forged coherently',live,expected)
    yield probe('feedback only during conversion',quiet,'CH1 gate')
    yield probe('unexpected conduction',live,'standby activity',True)
    yield probe('excluded expansion',[fixture(14,i) for i in range(14)],'roster',occupied=[True]*14)
    a,b,c=live
    yield probe('missing middle',[a,None,c],'timebase or missing station')
    yield probe('cold middle vacancy',[a,None,c],expected,occupied=(True,False,True))
    yield probe('activity in vacancy',live,'vacancy',occupied=(True,False,True))
    yield probe('compacted vacancy',[a,None,b],'wrong slot',occupied=(True,False,True))
    for name,x,why in [
        ('polarity reversed',fixture(3,1,shift=5000),'polarity or delay'),
        ('slot changed',replace(b,sync=b.sync+3330),'wrong slot'),
        ('open SYNCIN',replace(b,sync=None),'missing timestamp'),
        ('stalled SYNCIN',replace(b,width=27095),'SYNCIN width'),
        ('legacy SYNCOUT',replace(b,fb=b.sync+3330),'SYNCOUT delay'),
        ('lost reference',replace(b,isolated_timebase=False),'timebase or missing station'),
        ('multiple pulses',replace(b,pulses=2),'timebase or missing station'),
        ('phase 2 on phase 1',replace(b,ch2=b.ch1),'CH2 timing')]:
        yield probe(name,[a,x,c],why)
    for k,leg in enumerate((b.ch1,b.ch2),1):
        def changed(value):
            return [a,replace(b,**{'ch'+str(k):value}),c]
        for name,x,why in [
            ('missing',None,'gate'),('double edge',replace(leg,edges=2),'gate'),
            ('both gates',replace(leg,high_off=False),'gate'),
            ('driver open',replace(leg,gate=None),'gate'),
            ('node stuck',replace(leg,sw=None),'node'),
            ('open winding',replace(leg,slope=None),'slope')]:
            yield probe(f'CH{k} {name}',changed(x),f'CH{k} {why}')
        for sign in (-1,1):
            for drift in (128,129) if k==2 else (110,111):
                t=leg.gate+drift*sign
                why=expected if drift in (110,128) else f'CH{k} timing'
                yield probe(f'CH{k} skew {sign*drift} ns',changed(Leg(t,t+30,t+75)),why)
    def shifted(i,sign):
        t=fixture(3,i,shift=200*sign)
        return replace(t,rx=t.rx-145*sign,sync=t.sync-105*sign,fb=t.fb-105*sign)
    yield probe('errors accumulate',[shifted(0,-1),b,shifted(2,1)],'pairwise timing')
    for ts,seq in [(110000,1),(110041,1),(110000,0),(110000,2)]:
        w=Observer(mask)
        assert w.observe(100000,0,live)==expected
        result=w.observe(ts,seq,[fixture(3,i,ts) for i in range(3)])
        assert result==(expected if (ts,seq)==(110000,1) else 'sequence')
        yield dict(injection=f'next head edge {ts} sequence {seq}',observer=result,
                   latched=bool(w.reason),authorized_W=0)
