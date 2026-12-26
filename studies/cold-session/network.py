"""Memory-only CAN FD v4 fixtures. All timestamps from the simulated observer."""
from dataclasses import dataclass
from struct import pack,unpack
from math import ceil
from host import ROOT, U8
import csv

def crc(data):
    r=0xffffffff
    for byte in data:
        r^=byte
        for _ in range(8):
            r=(r>>1)^(0x82f63b78 if r&1 else 0)
    return r^0xffffffff

def seal(data):
    return data+pack('<I',crc(data))

def command(session,seq,ma,en=None,off=0,version=4,flags=0):
    if en is None:
        en=sum(1<<i for i,x in enumerate(ma) if x)
    return seal(pack('<IHHH16HBB',session,seq,en,off,*ma,*([0]*(16-len(ma))),version,flags))

def status(session,echo,up=10,post=24000,tap=48000,draw=800,out=0,watts=0,proof=0xff,fault=0):
    return seal(pack('<IHHHhhHhhBBHI',session,echo,post,tap,draw,out,watts,220,230,1,proof,fault,up))

def diagnostic(session,seq,latch=0,valid=0x0f):
    return seal(pack('<IHHH4hBB',session,seq,48000,12000,220,230,240,250,latch,valid))

def event(session,seq,reason):
    # Stop-only event extension for scheduling. A valid event can never clear a fault.
    return seal(pack('<IHHI',session,seq,reason,0))

def decode(can_id,data):
    offset,fmt=next(((b,f) for b,f,n in ((64,'<IHHH16HBB',1),(128,'<IHHI',16),
              (384,'<IHHHhhHhhBBHI',16),(640,'<IHHH4hBB',16)) if b<=can_id<b+n),(0,None))
    if not fmt or len(data)!={64:48,128:16,384:32,640:24}[offset] or seal(data[:-4])!=data:
        raise ValueError('wire')
    return offset,can_id-offset,unpack(fmt,data[:-4])

def discover(serials):
    # Directed prefix polls, including empty branches. Occupied leaves require
    # independent inventory counts, identical electrical responses can alias.
    if not serials or any(type(x)!=int or not 0<x<2**32 for x in serials):
        raise ValueError('unknown identifier')
    def poll(ids,bit):
        if not ids:
            return [],1
        if bit<0:
            if len(ids)!=1:
                raise ValueError('duplicate identifier')
            return ids,1
        a,i=poll([v for v in ids if not (v>>bit)&1],bit-1)
        b,j=poll([v for v in ids if (v>>bit)&1],bit-1)
        return a+b,i+j+1
    return poll(serials,31)

def fresh(now,stamp,life):
    return type(now)==type(stamp)==int and 0<=stamp<=now<stamp+life

@dataclass
class Channel:
    status_at:int=-1
    diag_at:int=-1
    echo:int=-1
    diag_seq:int=-1
    uptime:int=-1
    acknowledged_at:int=-1

class Roster:
    """No transport. Cold index acknowledgement plus latest-command echo."""
    def __init__(self,session,count):
        self.session=session
        self.nodes=[Channel() for _ in range(count)]
        self.seq=0
        self.sent_at=-1
        self.pending=None
        self.latched=''

    def stop(self,reason):
        self.latched=self.latched or reason
        return False

    def feed(self,can_id,data,now,stamp):
        if self.latched:
            return False
        try:
            kind,i,d=decode(can_id,data)
        except ValueError:
            return self.stop('frame')
        if d[0]!=self.session or i>=len(self.nodes) or kind not in (384,640):
            return self.stop('event, identity or ID')
        x=self.nodes[i]
        if kind==384:
            # Proposed status sequence semantics: echo the latest processed command.
            # Reject a duplicate echo, a regression in uptime or an old sample.
            if (not fresh(now,stamp,3000) or stamp<=x.status_at or d[1]!=self.seq or
                stamp<self.sent_at or d[1]==x.echo or d[12]<=x.uptime or not 10400<=d[2]<=31500 or
                not 46000<=d[3]<=50000 or min(d[4],d[5])<0 or
                not all(0<=temp<600 for temp in d[7:9]) or d[9:12]!=(1,255,0)):
                return self.stop('status')
            x.status_at,x.echo,x.uptime=stamp,d[1],d[12]
            x.acknowledged_at=self.sent_at
            if self.pending is not None and all(n.acknowledged_at>=self.pending for n in self.nodes):
                self.pending=None
        else:
            if (not fresh(now,stamp,300000) or stamp<=x.diag_at or d[1]!=(x.diag_seq+1)%65536 or
                not 46000<=d[2]<=50000 or not 11000<=d[3]<=13000 or
                not all(0<=temp<600 for temp in d[4:8]) or d[8:]!=(0,15)):
                return self.stop('diagnostic')
            x.diag_at,x.diag_seq=stamp,d[1]
        return True

    def valid(self,now):
        if self.latched:
            return False
        if self.sent_at>=0 and not fresh(now,self.sent_at,3000):
            return self.stop('command timeout')
        if self.pending is not None and not fresh(now,self.pending,60000):
            return self.stop('unacknowledged')
        for x in self.nodes:
            if not fresh(now,x.status_at,60000):
                return self.stop('status timeout')
            if not fresh(now,x.diag_at,300000):
                return self.stop('diagnostic timeout')
        return True

    def note(self,when):
        # Keep the oldest outstanding receipt until the whole chain confirms.
        if self.pending is None:
            self.pending=when
        self.seq=(self.seq+1)&65535
        self.sent_at=when

    def decay(self,now,changed_at,measured,interval_us):
        if not self.valid(now):
            return False
        return (measured is True and type(interval_us)==int and interval_us>0 and
            0<=changed_at<=now-interval_us and all(x.status_at>=changed_at+interval_us and
              x.acknowledged_at>=changed_at for x in self.nodes))

def frame_us(size):
    # Loose upper bound. Round up nominal/dynamic portions separately.
    return 40+ceil((5+8*size+ceil((5+8*size)/4)+36)/5)

def schedule(n,retries):
    # Synchronous release is an adverse burst, not uniform shaping. Bound
    # one non-preemptible lower-priority blocker and reserve full failed
    # attempts plus error recovery before each command in response analysis.
    C,S,D,E=map(frame_us,(48,32,24,16))
    penalty=retries*(C+23)
    load=(100*(C+penalty)+n*(5*S+D+E))/1000
    blocker=max(S,D,E)
    result=dict(n=n,retries_per_ms=retries,cmd_us=C,status_us=S,diag_us=D,event_us=E,
                util_percent=round(load,3),priority_us=blocker+penalty+C)
    # Nonpreemptive queue, prior-frame blocker at t=0. Atomic retry budget
    # charged as a highest-priority task every millisecond.
    queue=[]
    for k in range(200):
        queue.append((1000*k,0,'command',C+penalty))
        for j in range(n):
            if k%20==0:
                queue.append((1000*k,384+j,'status',S))
            if k%100==0:
                queue.extend([(1000*k,640+j,'diag',D),(1000*k,128+j,'event',E)])
    queue.sort(reverse=True)
    ready=[]
    end=blocker
    ages={k:0 for k in ('command','status','diag','event')}
    while queue or ready:
        if not ready:
            end=max(end,queue[-1][0])
        while queue and queue[-1][0]<=end:
            t,priority,kind,time=queue.pop()
            ready.append((priority,t,kind,time))
        ready.sort(reverse=True)
        priority,t,kind,time=ready.pop()
        end+=time
        ages[kind]=max(ages[kind],end-t)
    assert ages['command']<=result['priority_us']
    ok=load<60 and all(ages[k]<b for k,b in zip(ages,(1000,60000,300000,100000)))
    # An on-time periodic status can still arrive after its 3 ms sample
    # lifetime, or after a newer command has invalidated its echo.
    return result|{k+'_burst_us':v for k,v in ages.items()}|dict(
        airtime='conditional' if ok else 'reject',
        synchronous_echo='reject' if not ok or ages['status']>=1000 else 'conditional',
        synchronous_sample='reject' if ages['status']>=3000 else 'conditional',authorized_W=0)

def phased(n,retries):
    # Delay diagnostics to distinct event slots, one status per occupied
    # millisecond. Events in this shaped load are test traffic. An actual
    # event trips immediately regardless of arbitration.
    r=Roster(9,n)
    for i in range(n):
        assert r.feed(384+i,status(9,0,up=0),0,0)
        assert r.feed(640+i,diagnostic(9,0),0,0)
    usage=[]
    peak_status=peak_diag=peak_ack=0
    C,S,D,E=map(frame_us,(48,32,24,16))
    for k in range(1,401):
        t=k*1000
        assert r.valid(t)
        r.note(t)
        used=C+retries*(C+23)
        j=(k-1)%20
        if j<n:
            assert r.feed(384+j,status(9,r.seq,up=k),t+used+S,t+used)
            used+=S
        j=(k-1)%100
        if j<n:
            assert r.feed(640+j,diagnostic(9,1+(k-1)//100),t+used+D,t+used)
            used+=D
        elif n<=j<2*n:
            used+=E
        usage.append(used)
        assert r.valid(t+999)
        peak_status=max(peak_status,max(t+999-x.status_at for x in r.nodes))
        peak_diag=max(peak_diag,max(t+999-x.diag_at for x in r.nodes))
        peak_ack=max(peak_ack,t+999-r.pending if r.pending is not None else 0)
    assert min(usage)>0 and max(usage)<600
    return dict(n=n,cycles=len(usage),retry_each_ms=retries,peak_slot_us=max(usage),
                mean_percent=sum(usage)/(10*len(usage)),end_slot_status_age_us=peak_status,
                end_slot_diag_age_us=peak_diag,end_slot_ack_age_us=peak_ack,authorized_W=0)

def test(lib,save):
    with (ROOT/'l32/electrical/can_v4.csv').open() as f:
        fields=list(csv.DictReader(f))
    assert {(r['11-bit ID'],int(r['bytes']),int(r['Hz']),int(r['expiry ms'])) for r in fields}=={
        ('0x040',48,1000,3),('0x180+index',32,50,60),('0x280+index',24,10,300)}
    assert crc(b'123456789')==0xe3069283
    fixtures=[]
    for cid,p in [(64,command(9,1,[4762,0,0])),(64,command(9,1,[4763])),
                  (64,command(9,1,[4762],off=1)),(384,status(9,1)),(640,diagnostic(9,0)),
                  (128,event(9,7,4))]:
        base,pos,decoded=decode(cid,p)
        assert lib.crc32c((U8*len(p)).from_buffer_copy(p),len(p)-4)==crc(p[:-4])
        fixtures.append(dict(id=hex(cid),length=len(p),data=p.hex(),decoded=' '.join(map(str,decoded))))
        for bit in range(len(p)*8):
            damaged=bytearray(p)
            damaged[bit//8]^=1<<(bit%8)
            try:
                decode(cid,damaged)
                raise AssertionError('corruption')
            except ValueError:
                pass
    save('cold-session/Wire.csv',fixtures)
    schedules=[schedule(n,r) for n in (1,3,14,16) for r in range(4)]
    assert all(x['airtime']=='conditional' for x in schedules if x['retries_per_ms']<=1)
    assert schedules[-1]['airtime']=='reject'
    assert all(x['synchronous_sample']=='reject' for x in schedules if x['n']>=14)
    save('cold-session/Timing.csv',schedules)
    save('cold-session/Shaped.csv',[phased(n,r) for n in (1,3,14,16) for r in (0,1)])
    outcomes=[]
    for n in (1,3,14,16):
        ids=list(range(1,n+1))
        known,polls=discover(ids[::-1])
        assert known==ids
        for kind,limit in [('cmd',3000),('status',60000),('diag',300000),('ack',60000)]:
            for offset in (-1,0,1):
                now=limit+offset
                x=Roster(9,n)
                for i in range(n):
                    assert x.feed(384+i,status(9,0),now if kind!='status' else 0,now if kind!='status' else 0)
                    assert x.feed(640+i,diagnostic(9,0),now if kind!='diag' else 0,now if kind!='diag' else 0)
                x.sent_at=0 if kind=='cmd' else now
                x.pending=0 if kind=='ack' else None
                good=x.valid(now)
                assert good==(offset<0)
                outcomes.append(dict(n=n,prefix_polls=polls,source=kind,age_us=now,valid=good,
                                     reason=x.latched or 'fixture',authorized_W=lib.authorized_w()))
    save('cold-session/Expiry.csv',outcomes)
    for ids in ([1,2,1],[0],[1<<32],[]):
        try:
            discover(ids)
            raise AssertionError('collision')
        except ValueError:
            pass
    x=Roster(9,1)
    x.seq=65535
    assert x.feed(384,status(9,65535),10,9)
    x.note(1000)
    assert x.seq==0 and x.feed(384,status(9,0,11),1005,1004)
    assert not x.feed(384,status(9,0,12),1006,1005)
    for cid,pkt,age in [(384,status(9,1),0),(384,status(9,0),3000),(384,status(9,0),-1),
             (384,status(8,0),0),(385,status(9,0),0),(384,status(9,0,draw=-1),0),
             (384,status(9,0,fault=1),0),(384,status(9,0,proof=0),0),
             (640,diagnostic(9,0,latch=1),0),(640,diagnostic(9,0,valid=7),0),
             (640,diagnostic(9,0),300000),(128,event(9,1,4),0)]:
        r=Roster(9,1)
        assert not r.feed(cid,pkt,300000,300000-age) and r.latched
        assert not r.feed(384,status(9,0),300001,300001)
