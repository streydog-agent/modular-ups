"""Join clamp, pickup, receiver, dispatch and wire models while physically off."""
from dataclasses import dataclass,replace
from copy import deepcopy
from host import Receiver,Node,inspect
from clamps import simulated
from supervisor import Identity,replay
from network import Roster,discover,command,status,diagnostic,decode,fresh
from allocate import fixture,project,trial,meter,UW_PER_W

START=90000
DECAY=2000  # hypothetical observation window only

@dataclass(frozen=True)
class Witness:
    station:int
    position:int
    count:int
    pack:int
    board:int
    profile:int
    cal:int
    clamp_ids:tuple
    fw:int
    phase_slot:int
    phase_fb:int
    phase_image:int
    inverter:int
    limits:int

@dataclass
class Ledger:
    previous:int
    trip:bool=True

class Chain:
    def __init__(self,lib,order='HML',user=None,session=9,ledger=None):
        self.lib=lib
        self.ledger=ledger or Ledger(8)
        self.nodes,self.e,self.receipts=fixture(lib,order,user=user,session=session)
        self.n=len(order)
        self.mcu=Receiver()
        self.bus=Roster(session,self.n)
        self.state='COLD'
        self.stop_reason=''
        self.request=0
        self.guard=[]
        self.clamp=[]
        self.now=START
        self.attempt=START
        self.last_change=START
        self.previous=(0,)*self.n
        self.identity=tuple(Witness(x.serial,i+1,self.n,x.pack_id,x.board.id,x.profile_id,x.calibration,
                 (10000+2*x.serial,10001+2*x.serial),x.firmware,x.slot,333,700+x.slot,
                 450 if self.n<=3 else 1500,x.policy_revision) for i,x in enumerate(self.nodes))
        self.scan=self.identity
        self.spec=bytes(self.nodes)
        self.slot_at_start=tuple(x.slot for x in self.nodes)
        self.poles=[(True,)*4 for x in self.nodes]
        self.faults={x:True for x in ('retained power','independent stop','readback','external watchdog',
            'clock','seating','thermal','CAN available','independent slew','phase polarity','end codes',
            'gate proof','independent shunt test','clamp power','protection','anti restart')}
        self.required=frozenset(self.faults)
        self.session=session
        self.setting=None

    def stop(self,reason):
        self.state='LATCHED'
        self.stop_reason=self.stop_reason or reason
        self.ledger.trip=True
        self.request=0
        self.mcu.latched=True
        self.bus.stop(reason)
        return False

    def veto(self):
        if self.scan!=self.identity or bytes(self.nodes)!=self.spec:
            return self.stop('roster change')
        if len(self.poles)!=self.n or any(len(p)!=4 or any(b is not True for b in p) for p in self.poles):
            return self.stop('physical break')
        if self.required!=self.faults.keys():
            return self.stop('missing proof')
        for k,v in self.faults.items():
            if v is not True:
                return self.stop(k)
        return True

    def cold(self,manual_edge=True,opened=True,dead=True,clear=True,ack=None):
        if self.state!='COLD' or not self.veto():
            return self.stop('cold required')
        if (any(x is not True for x in (manual_edge,opened,dead,clear)) or
            not 0<=self.ledger.previous<self.session<=0xffffffff):
            return self.stop('manual / dead / replay')
        known,_=discover([x.station for x in self.scan])
        if sorted(x.serial for x in self.nodes)!=known:
            return self.stop('inventory')
        if ack is None:
            ack=[(self.session,i,x.serial) for i,x in enumerate(self.nodes)]
        if ack!=[(self.session,i,x.serial) for i,x in enumerate(self.nodes)]:
            return self.stop('missing index acknowledgement')
        if not self.lib.cold(self.mcu,self.nodes,(Node*self.n).from_buffer_copy(self.spec),
                    self.n,self.session,self.ledger.previous,manual_edge,dead):
            return self.stop('C cold')
        for i,(x,e,r,w) in enumerate(zip(self.nodes,self.e,self.receipts,self.scan)):
            m,_=simulated(self.lib,station=x.serial)
            if tuple(k.serial for k in m.cal)!=w.clamp_ids or not self.lib.check_age(m,self.now):
                return self.stop('clamp')
            self.clamp.append(m)
            ident=Identity(x.serial,x.pack_id,x.profile_id,x.board.id,x.calibration,x.policy_revision,
                           self.session,x.programmed_ma if x.policy==2 else None,r.cap_mA)
            g,p=replay(ident,r,prior=self.ledger.previous)
            self.guard.append((g,p))
            e.pickup_proven=False
            if not g.evidence(g.t_ns,p,e):
                return self.stop('supervisor')
            if not (self.bus.feed(384+i,status(self.session,0,90,e.post_low_mv),self.now,self.now) and
                    self.bus.feed(640+i,diagnostic(self.session,0),self.now,self.now)):
                return self.stop('cold telemetry')
        self.ledger.previous=self.session
        self.ledger.trip=False
        self.state='OBSERVING'
        return True

    def heartbeat(self,now,loss=None):
        for i,e in enumerate(self.e):
            if i!=loss and not self.bus.feed(384+i,status(self.session,self.bus.seq,now//1000,e.post_low_mv),now,now):
                return self.stop(self.bus.latched)
        return True

    def tick(self,now):
        self.attempt=now
        if self.state!='OBSERVING' or self.ledger.trip or now<self.now or not self.veto():
            return self.stop('latched / time')
        if self.bus.sent_at<0 and now-START>=3000:
            return self.stop('no first command')
        if not self.bus.valid(now):
            return self.stop(self.bus.latched)
        if len(self.guard)!=self.n or len(self.clamp)!=self.n:
            return self.stop('absent supervisor')
        for i,(g,p) in enumerate(self.guard):
            if not self.lib.check_age(self.clamp[i],now):
                return self.stop('expired clamp')
            if not g or not p or not g.check(p):
                return self.stop('supervisor')
            # Synthetic validation interval only, before hypothetical connection.
            while g.t_ns+10000<=12000000+(now-START)*1000:
                g.pulse(g.t_ns+10000,10000,g.r.study_word*10,g.r.study_word*2500,2500,p)
            e=self.e[i]
            e.pickup_proven=False
            if not g.evidence(12000000+(now-START)*1000,p,e):
                return self.stop('supervisor')
        self.now=now
        return True

    def sample(self,now,vector,packet=None,age=0,measured_decay=False,reading=None,ack=True):
        if not self.tick(now):
            return False
        if (type(age)!=int or not fresh(now,now-age,3000) or now-age<START or
                now-age<=self.bus.sent_at or ack is not True):
            return self.stop('age / ack')
        seq=(self.mcu.seq+1)&65535
        if packet is None:
            packet=command(self.session,seq,vector)
        try:
            kind,_,values=decode(64,packet)
        except ValueError:
            return self.stop('wire')
        if tuple(vector)!=values[4:4+self.n] or len(vector)!=self.n:
            return self.stop('vector')
        for e in self.e:
            e.seq=seq
        draining=tuple(vector)==self.previous and self.bus.decay(now,self.last_change,measured_decay,DECAY)
        comparison=project(self.lib,self.nodes,self.e,vector,old=self.mcu)
        trial_receiver=deepcopy(self.mcu)
        accepted=inspect(self.lib,trial_receiver,self.e,packet,age,
            max((now-x.status_at)//1000 for x in self.bus.nodes),
            max((now-x.diag_at)//1000 for x in self.bus.nodes),ack,draining)
        if not accepted or not comparison.ok:
            return self.stop('C receiver' if not accepted else comparison.reason)
        if reading is not None:
            if (reading.installed!=self.identity[0].inverter or
                (self.setting and self.setting!=(reading.installed,reading.requested))):
                return self.stop('identity or step change')
            verdict=trial(comparison,reading)
            if verdict!='fixture':
                return self.stop(verdict)
            self.setting=(reading.installed,reading.requested)
            self.request=reading.requested
        elif self.setting:
            return self.stop('lost inverter')
        if self.previous!=tuple(vector):
            self.last_change=now
        self.previous=tuple(vector)
        self.bus.note(now-age)
        self.mcu=trial_receiver
        return True

def test(lib,save):
    rows=[]
    def log(name,x,expect):
        assert x.state==expect and not lib.authorized_w(),(name,x.stop_reason)
        assert not x.request or x.state=='OBSERVING'
        assert x.slot_at_start==tuple(q.phase_slot for q in x.identity)
        rows.append(dict(test=name,attempt_us=x.attempt,last_tick_us=x.now,session=x.session,seq=x.mcu.seq,state=x.state,
            observed_request_W=x.request,slots=' '.join(map(str,x.slot_at_start)),
            reserved_mA=' '.join(map(str,x.mcu.old_upper[:x.n])),
            reason=x.stop_reason or 'synthetic only',HARD_OK=0,authorized_W=lib.authorized_w()))
    x=Chain(lib,'H',7000)
    assert x.cold()
    for t in range(22):
        if t==20:
            assert x.heartbeat(START+t*1000)
        v=4762 if t==0 else 1000
        assert x.sample(START+t*1000,[v],measured_decay=t in (2,3,19,21))
        assert x.mcu.old_upper[0]==(1100 if t==21 else 4862)
        log('reduce and observe',x,'OBSERVING')
    assert not x.sample(START+22000,[4763])
    log('7 A next mA',x,'LATCHED')
    assert not x.cold()
    for session,kwargs in [(9,{}),(10,dict(manual_edge=False)),(10,dict(opened=False)),
                           (10,dict(dead=False)),(10,dict(clear=False)),(10,dict(ack=[])),(10,{})]:
        y=Chain(lib,'H',7000,session,x.ledger)
        ok=y.cold(**kwargs)
        assert ok==(session==10 and not kwargs)
        log('restart '+','.join(kwargs),y,'OBSERVING' if ok else 'LATCHED')
    x=Chain(lib,'H')
    assert x.cold() and not x.tick(START+3000)
    log('missing first command',x,'LATCHED')
    x=Chain(lib,'H')
    assert x.cold() and x.sample(START+2999,[1000],age=2999) and not x.tick(START+3000)
    log('old command never renews issue timestamp',x,'LATCHED')
    good=Chain(lib)
    assert good.cold()
    v=[9000,9000,9000]
    p=project(lib,good.nodes,good.e,v)
    m=meter(3,100,p.low//UW_PER_W,450)
    assert good.sample(START,v,reading=m)
    log('mixed',good,'OBSERVING')
    for k in good.faults:
        y=deepcopy_except_lib(good)
        y.faults[k]=False
        assert not y.tick(START+100)
        y.faults[k]=True
        assert not y.sample(START+1000,v,reading=m) and not y.request
        log(k,y,'LATCHED')
    for k in good.required:
        y=deepcopy_except_lib(good)
        del y.faults[k]
        assert not y.tick(START+100) and not y.request
    for k in vars(good.identity[0]):
        y=Chain(lib)
        z=y.scan[0]
        y.scan=(replace(z,**{k:() if k=='clamp_ids' else getattr(z,k)+1}),*y.scan[1:])
        assert not y.cold()
        log('wrong '+k,y,'LATCHED')
    for k,changes in [
            ('VA',dict(measured_va=451)),('W over',dict(measured_w=101)),('step',dict(requested=200)),
            ('power short',dict(lower_measured_w=150)),('stale echo',dict(readback_us=3000)),
            ('wrong inverter',dict(installed=1500)),('readback',dict(echo=200)),
            ('line',dict(measured_ma=4500)),('heat',dict(thermal=99)),('transient',dict(transient=99)),
            ('tap',dict(taps=(45999,48000,48000))),('mean',dict(mean_mv=48021))]:
        y=deepcopy_except_lib(good)
        assert not y.sample(START+1000,v,reading=replace(m,**changes))
        log(k,y,'LATCHED')
    for k in ('stale command','missing ACK','clock rollback','unload conflict','CRC','replay','vector',
              'reserved flags','stale telemetry','wrong order','physical break','station loss','absent',
              'shorted supervisor','stale pack ID','brownout','invalid clamp','aux growth','post recovery',
              'old current','inverter missing','bus off','user decrease','loss of phase'):
        y=deepcopy_except_lib(good)
        kwargs=dict(reading=m)
        now=START+1000
        u=v
        if k=='stale command': kwargs.update(age=3000)
        elif k=='missing ACK': kwargs.update(ack=False)
        elif k=='clock rollback': now=START-1
        elif k=='unload conflict': kwargs.update(packet=command(9,2,v,off=1))
        elif k=='CRC': kwargs.update(packet=command(9,2,v)[:-1]+bytes([0]))
        elif k=='replay': kwargs.update(packet=command(9,1,v))
        elif k=='vector': kwargs.update(packet=command(9,2,[0]*3))
        elif k=='reserved flags': kwargs.update(packet=command(9,2,v,flags=1))
        elif k=='stale telemetry': y.bus.nodes[0].status_at=now-60000
        elif k=='wrong order': y.scan=y.scan[::-1]
        elif k=='physical break': y.poles[1]=(True,False,True,True)
        elif k=='station loss': y.e[1].revoked=True
        elif k=='absent': y.guard.pop()
        elif k in ('shorted supervisor','stale pack ID','brownout'):
            g,q=y.guard[0]
            y.guard[0]=g,replace(q,**{'shorted supervisor':dict(independent=False),
                         'stale pack ID':dict(age_us=3000),'brownout':dict(power=False)}[k])
        elif k=='invalid clamp': y.clamp[0].latched=True
        elif k=='aux growth': y.e[0].auxiliary_high_ma+=1000
        elif k=='post recovery': y.e[0].loaded_high_mv=31501
        elif k=='old current': y.e[0].converter_ma=5000; u=[1000]*3
        elif k=='inverter missing': kwargs.update(reading=None)
        elif k=='bus off': y.faults['CAN available']=False
        elif k=='user decrease': y.nodes[0].programmed_ma=5000
        elif k=='loss of phase': y.faults['clock']=False
        assert not y.sample(now,u,**kwargs),k
        log(k,y,'LATCHED')
    for session in (0,8,0x100000000):
        y=Chain(lib,session=session)
        assert not y.cold()
        log('invalid session',y,'LATCHED')
    for stale in ([(8,0,1)],[(9,1,1)],[(9,0,2)]):
        y=Chain(lib,'H')
        assert not y.cold(ack=stale)
        log('wrong ACK',y,'LATCHED')
    # Keep command and status fresh. Let only a clamp frame expire.
    y=Chain(lib,'H')
    assert y.cold()
    for t in range(40):
        if t==20:
            assert y.heartbeat(START+20000)
        assert y.sample(START+t*1000,[1000])
    assert y.tick(129999) and not y.tick(130000)
    log('clamp expiry during synthetic ticks',y,'LATCHED')
    for t in (2999,3000):
        y=deepcopy_except_lib(good)
        assert y.tick(START+t)==(t<3000)
        log('periodic expiry '+str(t),y,'OBSERVING' if t<3000 else 'LATCHED')
    # Every removal in each roster, including both electrical and battery loss.
    for n in (1,3,14,16):
        x=Chain(lib,'H'*n)
        assert x.cold() and x.sample(START,[1000]*n)
        for i in range(n):
            for why in ('changed admission','power pole'):
                y=deepcopy_except_lib(x)
                if why=='power pole':
                    y.poles[i]=(True,False,True,True)
                else:
                    y.e[i].revoked=True
                assert not y.sample(START+1000,[1000]*n)
                assert tuple(z.slot for z in y.mcu.nodes[:n])==x.slot_at_start
                log(why+' '+str(i+1),y,'LATCHED')
    save('controls-integration/Transitions.csv',rows)

def deepcopy_except_lib(x):
    return deepcopy(x,{id(x.lib):x.lib})
