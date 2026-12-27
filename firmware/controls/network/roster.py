"""Cold-only enrollment and timestamped CAN FD application review."""
from dataclasses import dataclass, replace
from copy import deepcopy
from itertools import permutations

from schedule_fd import APPLY, FREEZE, UNCERTAINTY
from hardware import read
from wire import COMMAND, DIAG, EVENT, STATUS, command, decode, diagnostic, encode, event, stamp, status


@dataclass(frozen=True)
class Node:
    serial: int
    pack: int
    calibration: int
    firmware: int
    policy: int
    slot: int
    profile: int
    vacant: bool = False
    starter: bool = False
    high_ma: int = 5500  # pilot fixture, not a battery rating


def factory(n, vacant=0):
    return tuple(Node(0x12340020-i,101+i,201+i,4,3,i,53,bool(vacant>>i&1),i==0)
                 for i in range(n))


def poll(serials):
    """Single-bit prefix presence polls, including the empty branches.

    Equal replies on one leaf can alias. Independent physical count and
    serial scan are mandatory even with a perfect electrical census.
    """
    if not serials or any(type(v)!=int or not 0<v<2**32 for v in serials):
        return (),0
    def step(values,k):
        if not values:
            return (),1
        if k<0:
            return (values[0],),1
        a,na = step([v for v in values if not (v>>k)&1],k-1)
        b,nb = step([v for v in values if v>>k&1],k-1)
        return a+b,na+nb+1
    return step(serials,31)


def slots(n):
    return tuple(((1000 if n%2 else 500)*i+n//2)//n for i in range(n))


def witnesses(nodes,epoch):
    return tuple((r.serial,r.slot,t,(t+500)%1000,epoch,not r.vacant,r.vacant)
                 for r,t in zip(nodes,slots(len(nodes))))


@dataclass
class Channel:
    status_at: int = -1
    diag_at: int = -1
    echo: int = -1
    uptime: int = -1
    seq: int = -1


@dataclass(frozen=True)
class Epoch:
    issue: int
    ready: int
    apply: int
    order: tuple
    generation: int
    continuous: bool = True
    aperture0: int = -68
    aperture2: int = -43
    retained: bool = True
    healthy: bool = True


def fresh(now, source, limit):
    return type(now)==type(source)==int and 0<=source<=now<source+limit


class Session:
    """Every failure latches. All clocks and measurements are supplied by a fixture."""
    def __init__(self,approved,scan,ids,ack,session=9,last=8,dead=True,manual=True,
                 contacts=True,guarded=True):
        self.session = session
        self.nodes = tuple(scan)
        self.guarded = guarded
        self.n = n = len(scan)
        self.reason = ''
        self.meters = [Channel() for _ in scan]
        self.current = (0,)*n
        self.tick = 0
        self.sent = -1
        self.now = 0
        self.pending = None
        self.census, self.polls = poll(ids)
        serials = [r.serial for r in scan]
        packs = [r.pack for r in scan]
        # A vacancy keeps a commissioned isolated pack record, never a
        # disembodied blank or the missing START battery.
        if (n not in (3,4,6) or tuple(approved)!=self.nodes or not 0<=last<session<2**32 or
            any(v is not True for v in (dead,manual,contacts)) or type(guarded)!=bool or
            scan[0].vacant or not scan[0].starter or
            len(set(serials))!=n or len(set(packs))!=n or len(ids)!=n or
            self.census!=tuple(sorted(serials)) or
            tuple(ack)!=tuple((session,x.serial,i) for i,x in enumerate(scan)) or
            any(r.slot!=i or r.starter is not (i==0) or type(r.vacant)!=bool or min(r.pack,r.calibration,r.firmware,
                r.policy,r.profile,r.high_ma)<=0 for i,r in enumerate(scan))):
            self.stop('enrollment')

    def stop(self,reason):
        self.reason = self.reason or reason
        self.current = (0,)*self.n
        return False

    def feed(self, can_id, data, source, now, origin, diag_generation=None):
        if self.reason:
            return False
        if not fresh(now,source,1000) or now<self.now:
            return self.stop('timestamp')
        if self.sent>=0 and not self.check(now):
            return False  # never let a late replacement erase the expiry
        self.now = now
        if EVENT<=can_id<EVENT+self.n:
            return self.stop('event')
        kind = STATUS if STATUS<=can_id<STATUS+self.n else DIAG
        i = can_id-kind
        if not 0<=i<self.n:
            return self.stop('identifier')
        if origin!=self.nodes[i].serial:
            return self.stop('sender')
        try:
            d = decode(kind,data)
        except ValueError:
            return self.stop('wire')
        if d[0]!=self.session:
            return self.stop('session')
        ch = self.meters[i]
        if kind==STATUS:
            isolated = self.nodes[i].vacant
            if (source<=ch.status_at or source<self.sent or d[1]!=self.tick&65535 or
                ch.echo>=self.tick or d[12]<=ch.uptime or not 46000<=d[3]<=50000 or
                not all(0<=q<600 for q in d[7:9]) or d[10:12]!=(255,0) or
                (isolated and (d[2]!=0 or any(d[4:7]) or d[9]!=2)) or
                (not isolated and (not 10400<=d[2]<=31500 or min(d[4],d[5])<0 or d[9]!=1
                                   or d[6]*1000000>d[3]*d[5]))):
                return self.stop('status')
            ch.status_at,ch.echo,ch.uptime = source,self.tick,d[12]
            if self.pending is not None and all(m.status_at>=self.pending for m in self.meters):
                self.pending = None
        else:
            if (source<=ch.diag_at or d[1]!=(ch.seq+1)&65535 or
                (ch.seq>=65535 and diag_generation!=ch.seq+1) or
                (diag_generation is not None and diag_generation!=ch.seq+1) or
                not 46000<=d[2]<=50000 or not 11000<=d[3]<=13000 or
                not all(0<=q<600 for q in d[4:8]) or d[8:]!=(0,15)):
                return self.stop('diagnostic')
            ch.diag_at,ch.seq = source,ch.seq+1
        return True

    def check(self,now,hardware=True,incoming=None):
        if self.reason:
            return False
        if type(now)!=int or now<self.now or hardware is not True:
            return self.stop('retained trip')
        self.now = now
        if self.sent>=0 and not fresh(now,self.sent,3000):
            return self.stop('command timeout')
        # Independent timer reaches freeze with no validated next request.
        # Dispatch can consume only a receipt frozen on time.
        if self.sent>=0 and now>=self.sent+1000+FREEZE and (
                incoming is None or incoming.issue!=self.sent+1000 or
                incoming.ready>incoming.issue+FREEZE):
            return self.stop('missed appointment')
        if self.pending is not None and not fresh(now,self.pending,60000):
            return self.stop('ack timeout')
        for m in self.meters:
            if not fresh(now,m.status_at,60000):
                return self.stop('status timeout')
            if not fresh(now,m.diag_at,300000):
                return self.stop('diagnostic timeout')
        return True

    def dispatch(self, slot, data, token):
        if not self.check(slot.apply,slot.retained,slot):
            return False
        k = self.tick+1
        if (not 0<k<0xffffffff or slot.generation!=k or
            slot.continuous is not True or slot.healthy is not True or
            slot.order!=witnesses(self.nodes,k) or
            slot.issue!=100000+(k-1)*1000 or
            not 0<slot.ready-slot.issue<=FREEZE or
            abs(slot.apply-slot.issue-APPLY)>UNCERTAINTY or
            abs(slot.aperture0+68)>1 or abs(slot.aperture2+43)>1):
            return self.stop('appointment')
        try:
            p = decode(COMMAND,data)
        except ValueError:
            return self.stop('command wire')
        if p[:2]!=(self.session,k&65535) or p[-2:]!=(4,0):
            return self.stop('command header')
        if self.guarded:
            if token!=stamp(self.session,k,data):
                return self.stop('issue witness')
        elif token is not None or k>=65536:
            return self.stop('wrap not attested')
        en,off = p[2:4]
        if (en|off)!=(1<<self.n)-1 or en&off or any(p[4+self.n:20]):
            return self.stop('mask')
        requests = p[4:4+self.n]
        for i,(r,v) in enumerate(zip(self.nodes,requests)):
            if bool(en>>i&1)!=bool(v) or (v and (r.vacant or not 8<=v<=r.high_ma)):
                return self.stop('request')
        # Compare the whole vector at one boundary. No PWM or bus access.
        if self.pending is None:
            self.pending = slot.issue
        self.tick,self.sent,self.current = k,slot.issue,requests
        return True


def start(nodes,**kwargs):
    n = len(nodes)
    args = dict(approved=nodes,scan=nodes,ids=[x.serial for x in nodes],
                ack=[(9,r.serial,i) for i,r in enumerate(nodes)])
    r = Session(**(args|kwargs))
    if not r.reason:
        # Commissioning observations during the preceding 100 ms dry window.
        for i in range(n):
            t = 90000+i*1000
            assert r.feed(STATUS+i,report(r,i),t,t+107,nodes[i].serial)
            assert r.feed(DIAG+i,diagnostic(9,0),t+140,t+231,nodes[i].serial)
    return r


def report(r,i):
    if r.nodes[i].vacant:
        return encode(STATUS,9,r.tick&65535,0,48300,0,0,0,260,250,2,255,0,r.tick+1)
    if not r.tick:
        return encode(STATUS,9,0,24500,48300,0,0,0,260,250,1,255,0,1)
    return status(9,r.tick,r.tick+1)


def due(r):
    k = r.tick+1
    issue = 100000+(k-1)*1000
    off = sum(int(node.vacant)<<i for i,node in enumerate(r.nodes))
    packet = command(9,k,[0 if node.vacant else 5050 for node in r.nodes],off)
    receipt = stamp(9,k,packet) if r.guarded else None
    return Epoch(issue,issue+491,issue+APPLY,witnesses(r.nodes,k),k),packet,receipt


def operating():
    phases = read('firmware/sync/Phases.csv')
    for n in (3,4,6):
        pairs = [(int(r['CH1_ticks']),int(r['CH2_ticks'])) for r in phases if int(r['stations'])==n]
        assert pairs==[(t,(t+500)%1000) for t in slots(n)]
        for vacant in (0,2):
            r = start(factory(n,vacant))
            ages = [0]*3
            for k in range(400):
                slot,packet,marker = due(r)
                t = slot.issue
                assert r.dispatch(slot,packet,marker),r.reason
                if (i:=k%20)<n:
                    assert r.feed(STATUS+i,report(r,i),t+620,t+727,r.nodes[i].serial)
                if (i:=k%100)<n:
                    assert r.feed(DIAG+i,diagnostic(9,k//100+1),t+760,t+851,r.nodes[i].serial)
                end = t+999
                assert r.check(end),r.reason
                ages = [max(ages[0],max(end-m.status_at for m in r.meters)),
                        max(ages[1],max(end-m.diag_at for m in r.meters)),
                        max(ages[2],0 if r.pending is None else end-r.pending)]
            yield dict(count=n,cold_vacant_mask=vacant,polls=r.polls,frames=r.tick,
                max_end_status_us=ages[0],max_end_diag_us=ages[1],max_end_unconfirmed_us=ages[2],
                slots=' '.join(map(str,slots(n))),authority=0,status='HOLD')


def trial_cases():
    for n in (3,4,6):
        nodes = factory(n)
        def result(name,x,expected=None):
            assert x.reason and not x.check(x.now+1) and not any(x.current),name
            if expected:
                assert x.reason==expected,(name,x.reason)
            return dict(n=n,case=name,result=x.reason,authority=0,status='HOLD')
        for name,kwargs in (
            ('missing commission',dict(manual=False)),('residual charge',dict(dead=False)),
            ('wrong end code',dict(contacts=False)),('prior session',dict(last=9)),
            ('missing index reply',dict(ack=())),('identity order',dict(scan=nodes[::-1])),
            ('physical census shorter',dict(ids=[x.serial for x in nodes[1:]])),
            ('duplicate response',dict(ids=[nodes[0].serial]*n))):
            yield result(name,start(nodes,**kwargs))
        for name,v in (('serial',nodes[0].serial),('pack',nodes[0].pack),
                       ('calibration',0),('policy',0),('slot',0),('firmware',0),('profile',0)):
            changed = nodes[:1]+(replace(nodes[1],**{name:v}),)+nodes[2:]
            yield result(name,start(changed))
        for name,v in (('pack',333),('calibration',401),('slot',2),('firmware',7)):
            yield result('changed '+name,start(nodes,scan=(replace(nodes[0],**{name:v}),)+nodes[1:]))
        yield result('first missing',start(factory(n,1)))
        baseline = start(nodes)
        slot,data,tok = due(baseline)
        for name, change in (
            ('reordered phase',dict(order=slot.order[::-1])),
            ('lost leg',dict(order=slot.order[:-1])),
            ('reset',dict(generation=0)),('clock loss',dict(continuous=False)),
            ('hardware cut',dict(retained=False)),('health loss',dict(healthy=False)),
            ('late packet',dict(ready=100501)),('wrong issue',dict(issue=99999)),
            ('early apply',dict(apply=100505)),('late apply',dict(apply=100515)),
            ('old CH0',dict(aperture0=-193)),('DMA repeats CH2',dict(aperture2=-168))):
            x = deepcopy(baseline)
            assert not x.dispatch(replace(slot,**change),data,tok)
            yield result(name,x)
        values = [5000]*n
        for name,p,t in (
            ('version or flags',command(9,1,values,flags=1),None),
            ('wrong session',command(8,1,values),None),
            ('wrong sequence',command(9,2,values),None),
            ('unused field',command(9,1,values+[1]),None),
            ('frame corruption',data[:-1]+bytes([data[-1]^1]),None),
            ('short frame',data[:32],None),
            ('over pilot',command(9,1,[5501]+values[1:]),None),
            ('unload conflict',command(9,1,values,1),None),
            ('zero representation',command(9,1,[7]+values[1:]),None),
            ('late time evidence',data,b''),('mixed epoch',data,stamp(9,2,data))):
            x = deepcopy(baseline)
            assert not x.dispatch(slot,p,stamp(9,1,p) if t is None else t)
            yield result(name,x)
        x = start(factory(n,2))
        assert not x.dispatch(due(x)[0],data,tok)
        yield result('cold vacancy commanded',x,'request')
        y = deepcopy(baseline)
        assert y.dispatch(slot,data,tok)
        for name,cid,d,s in (
            ('reset in transfer',STATUS,status(9,1,0),100620),
            ('bad status session',STATUS,status(8,1),100620),
            ('hold prior echo',STATUS,status(9,0),100620),
            ('reverse post',STATUS,status(9,1,draw=-1),100620),
            ('reverse branch',STATUS,status(9,1,output=-1),100620),
            ('stale status sample',STATUS,status(9,1),99400),
            ('bad proof',STATUS,status(9,1,proof=0),100620),
            ('lost aux',DIAG,diagnostic(9,1,aux=10000),100620),
            ('invalid temperature',DIAG,diagnostic(9,1,valid=7),100620),
            ('repeat diagnostic',DIAG,diagnostic(9,0),100620),
            ('wrong address',STATUS+n,status(9,1),100620),
            ('stop event',EVENT,event(9,1),100620)):
            x = deepcopy(y)
            assert not x.feed(cid,d,s,100800,nodes[0].serial)
            yield result(name,x)
        x = deepcopy(y)
        assert not x.feed(STATUS,report(x,0),100620,100727,nodes[1].serial)
        yield result('address alias',x,'sender')
        x = deepcopy(y)
        assert x.feed(STATUS,report(x,0),100620,100727,nodes[0].serial)
        assert not x.feed(STATUS,report(x,0),100728,100835,nodes[0].serial)
        yield result('duplicate status',x,'status')
        x = deepcopy(y)
        x.meters[0].status_at=100727-60000
        assert not x.feed(STATUS,report(x,0),100620,100727,nodes[0].serial)
        yield result('replacement after expiry',x,'status timeout')
        x = deepcopy(y)
        x.pending=100800-60000
        assert x.check(100799) and not x.check(100800)
        yield result('unconfirmed transfer',x,'ack timeout')
        for name,expiry,expected in (('command',3000,'command timeout'),
                                     ('status_at',60000,'status timeout'),('diag_at',300000,'diagnostic timeout')):
            x = deepcopy(y)
            t = 500000
            x.sent,x.pending = t-1,None
            for m in x.meters:
                m.status_at = m.diag_at = t-1
            if name=='command':
                x.sent=t-expiry
            else:
                setattr(x.meters[-1],name,t-expiry)
            if name=='command':
                # Emergency 3 ms timeout is independent. The normal
                # appointment watchdog will have acted much earlier.
                assert fresh(t-1,x.sent,3000) and not fresh(t,x.sent,3000)
            else:
                assert x.check(t-1)
            assert not x.check(t)
            yield result(name+' expiry',x,expected)
        x = deepcopy(y)
        assert x.check(101499) and not x.check(101500)
        yield result('no command by freeze',x,'missed appointment')
        x = deepcopy(y)
        x.meters[0].seq=65535
        old=diagnostic(9,0)
        assert deepcopy(x).feed(DIAG,old,100760,100851,nodes[0].serial,65536)
        assert not x.feed(DIAG,old,100760,100851,nodes[0].serial)
        yield result('unattested diagnostic wrap',x,'diagnostic')
        x = deepcopy(y)
        z = due(x)
        assert not x.dispatch(z[0],data,tok)
        yield result('duplicate command',x,'command header')
        # Narrow boundary fixture with a separately established 32-bit epoch.
        for guarded in (False,True):
            x = start(nodes,guarded=guarded)
            x.tick = 65534
            t = 100000+x.tick*1000
            x.sent = t-1000
            for m in x.meters:
                m.status_at=m.diag_at=t-1000
                m.echo=x.tick
            assert x.dispatch(*due(x))
            if not guarded:
                assert not x.dispatch(*due(x))
                yield result('no independent issue evidence at rollover',x,'wrap not attested')
                continue
            assert x.dispatch(*due(x))
            wrap,p,c = due(x)
            assert p==data and c!=tok
            assert deepcopy(x).dispatch(wrap,p,c)
            assert not x.dispatch(wrap,data,tok)
            yield result('archived command and witness after wrap',x,'issue witness')
    for other in (1,2,5,14,16):
        x=start(factory(other))
        assert x.reason=='enrollment'
        yield dict(n=other,case='out of study',result=x.reason,authority=0,status='HOLD')
    assert sum(not start(p,approved=factory(3)).reason for p in permutations(factory(3)))==1
