"""B4 dry sequencer. No hardware, timer or product firmware writes."""
from dataclasses import dataclass, field
from math import exp, sqrt
from struct import pack, unpack
import sys

import plant as p

sys.path.insert(0, str(p.B/"network"))
import protocol as wire

PILOT, LEADER = 2, 3
TRANSFER = 1500  # cold prescription, relative to first PWM appointment
GUARD = 8
SHADOW = 0x030
CODES = {(r[0],r[1]):r[6:8] for r in p.codes()}
R_SENSE = .0044 + p.LINK + p.SENSE_EX + .002
CONTROL = {r[0]:r[-3] for r in p.supplies()}


def check_shadow(frame, epoch, pilot, finish):
    """Same sample appointments, distinct SOF and no additional command authority."""
    if len(frame)!=24 or not 105 < finish <= 196:
        return False
    session,seq,age,bank,total,load,proof = unpack("<QIBHhhB", frame[:-4])
    if frame != wire.encode(SHADOW,frame[:-4]) or (session,seq,age,proof)!=(wire.SESSION,epoch,228,0x5f):
        return False
    return (46500<=bank<=48000 and 46500<=pilot<=48000 and 0<=total<=1000
            and abs(load)<=100 and abs(pilot-bank-R_SENSE*total)<=160)


def observation(epoch, bank, total, load=0, age=228):
    return wire.encode(SHADOW,pack("<QIBHhhB",wire.SESSION,epoch,age,bank,total,load,0x5f))


def move(q, desired, live):
    # Real B5 ordering. Decreases get their own appointment. Only one
    # increment can be outstanding, never paired with a release.
    goal = [0,0,0]
    for i,j in enumerate(live):
        goal[j-1] = (desired+i)//len(live)
    if any(a>b for a,b in zip(q,goal)):
        return [max(want,have-16) if have>want else have for have,want in zip(q,goal)]
    change = [b-a for a,b in zip(q,goal)]
    s = change.index(max(change))
    result = q.copy()
    result[s] += min(change[s],16)
    return result


class Block(Exception):
    pass


@dataclass
class Start:
    cap: float = p.C_NOM
    post: float = 25.6
    gain: float = p.GAIN_LO
    eta: float = .75   # sensitivity only, includes pilot conduction and branch
    fault: str = ""
    actual: bool = False
    stream: object = None
    seq: int = 0
    t: float = 0
    bus: float = 0
    dock: float = 0
    powered: bool = False
    received: int = 0
    remote: bool = False
    ac: bool = False
    q: list = field(default_factory=lambda:[0,0,0])
    live: list = field(default_factory=lambda:[PILOT])
    rows: list = field(default_factory=list)
    leases: list = field(default_factory=list)
    ramp: list = field(default_factory=list)
    phase: str = "cold"
    charged: float = 0.
    sent: float = 0.
    observed: float = 0.
    integrator: float = 0.
    station: str = "S03"
    bias: str = "off"
    pin: float = 0.
    edge: float = -1.
    warm: float = -1.
    first: float = -1.
    max_bus: float = 0.
    vmin: float = 99.
    latch: bool = False
    load_estimate: float = 0.
    energy_in: float = 0.
    energy_out: float = 0.
    stop: str = ""

    @property
    def active_cap(self):
        # Pilot output tracks a changing bank. The front and two new followers
        # are accounted for separately, no credit for appliance hold-up.
        return self.cap+p.C_DARK+p.C_HV

    def record(self, event):
        self.rows.append((round(self.t*1e6),self.phase,event,self.seq,self.station,
                          *self.q,self.bus,self.pin,self.bias,self.dock,int(self.powered),
                          self.received,int(self.remote),int(self.ac),int(self.latch),p.HOLD))

    def need(self, test, issue):
        if not test:
            raise Block(issue)

    def state(self, name, deadline):
        self.need(not self.latch, "rearm denied")
        self.phase = name
        self.expires = self.t+deadline
        self.leases.append((name,self.t,deadline))
        self.record("enter")
        self.need(self.fault!="loss@"+name,"injected permission loss")
        if self.fault=="timeout@"+name:
            self.t = self.expires
            raise Block("deadline")

    def wait(self, seconds):
        self.t += seconds
        self.need(self.t<=self.expires+1e-9, "deadline")

    def abort(self, why):
        self.latch = True
        self.stop = why
        self.q = [0]*3
        self.ac = False
        self.bias = "veto"
        self.record("latched veto: "+why)

    def cold(self):
        # Three sequential human actions. No cross-rail draw or received frame.
        for slot in (3,2,1):
            self.station = f"S{slot:02d}"
            self.state("charge"+str(slot),6.)
            self.need(not self.actual,"source, selector and independent cut unqualified")
            self.need(self.fault!="bad pack","unknown or reversed source")
            self.wait(4.5)
            self.need(self.fault!="held charge","selector gap")
            self.state("fire"+str(slot),.9)
            self.wait(.08)
            self.need(self.fault!="held fire","selector return")
            self.state("wake"+str(slot),.9)
            self.wait(.200+.041+.050+.120)
            self.need(self.fault!="blank logic","no independent progress")
            self.need(self.t<24,"first-wake cold roster limit")
        self.station = "S03"
        self.state("return and passive codes",.25)
        self.wait(.1)
        self.need(self.fault not in ("P2 open","duplicate key","vacant middle","live bus","welded S7"),"invalid topology")
        self.state("probe and cold roster",.040)
        self.wait(.024+9*.000120)
        self.state("CLK_RX",.002)
        self.wait(.000581)
        self.need(self.fault!="RX absent","no pre-arm reference")
        self.need(self.seq==0 and not self.powered and not self.remote,"cold dependency")

    def front(self, slot):
        self.station = f"S{slot:02d}"
        pilot = slot==PILOT
        def elapsed(t):
            if pilot:
                self.wait(t)
            else:
                self.track(t)
        self.state(f"front{slot}",.40)
        self.need(self.fault!="welded K402","front gap")
        elapsed(.040)
        self.need(self.fault!="R414 short","front slope invalid")
        elapsed(.205)
        r = 22*1.01+.25
        rc = r*(p.C_FRONT+p.C_HV)
        gap = r*.001+(self.post-r*.001)*exp(-.205/rc)
        self.need(gap<=.175 and gap/.05<7.33,"front residual")
        elapsed(.020)
        self.state(f"clear and MR{slot}",.06)
        elapsed(.030)
        self.state(f"zero permits{slot}",.005)
        elapsed(.003)
        self.state(f"UVLO and CLK_OK{slot}",.010)
        elapsed(.003)
        self.need(self.fault!="first lock","SYNCOUT absent")
        if not pilot:
            self.state(f"reverse held diode{slot}",.05)
            self.need(self.bus>self.post and self.fault!="D504 failed","no follower reverse block")
            elapsed(.036)
            self.live.append(slot)

    def join(self):
        self.state("K502 proof",.070)
        self.need(self.fault!="welded K501","output gap")
        self.wait(.035)
        self.state("K502 slope",.120)
        self.wait(.090)
        r = p.PRE_R*1.05+.30
        charge = self.post-2.0
        dark = .050 if self.fault=="leak" else p.DARK_I
        rise = lambda t:(charge-r*dark)*(1-exp(-t/(r*(self.cap+p.C_DARK))))
        self.bus = 0 if self.fault=="shorted bank" else rise(.09)
        self.need(2<self.bus<14 and self.fault!="lost resistor","wrong P1 slope")
        self.state("K502 charge",3.70)
        self.wait(3.51)
        self.bus = rise(3.60)
        self.need(charge-self.bus<=.280,"K501 differential")
        self.need(self.fault!="five at high tolerance","missing per-can continuity")
        self.need(self.fault!="low path R" and .320/.050<7.33,"K501 closure crest")
        self.state("K501 bypass",.090)
        self.wait(.070)
        self.need(self.fault!="K502 stuck","K501/502 proof")
        self.observed = self.bus
        self.station = "S03"
        self.charged = self.bus**2*self.active_cap/2

    def active_codes(self,n):
        # S9 remains the cold mechanical dock code. Only S7 changes.
        pickup = TRANSFER-GUARD-4
        expected = n>=pickup
        actual = expected and self.powered and self.bias not in ("off","meter","spin")
        if self.fault=="welded S7":
            actual=True
        if self.fault=="lost S7" and n>TRANSFER:
            actual=False
        value = (.48 if actual else 2.20)
        lo,hi = CODES[("S7",int(expected))]
        self.need(lo<value<hi,"wrong endpoint return")
        if n==pickup:
            self.record("active S7")

    def bias_step(self, dt):
        # Cold guard has only P1 energy. eFuse charges before any remote data.
        supply = (self.bus*.005)
        if self.bus>=p.UV_MAX and self.edge<0:
            self.edge = self.t
            self.record("UV rising")
        if self.edge>=0 and self.fault!="dark inverter":
            self.need(self.bus>p.UVF_MAX and self.bus<p.OV_MIN,"bias input window")
            slew = p.SLEW_LO if self.post<26 else p.SLEW_HI
            delta = min(self.bus,self.pin+slew*dt)-self.pin
            self.pin += delta
            supply += self.bus*max(0,delta)*p.C_AUX/dt
            if self.warm<0 and self.pin>=self.bus-.001 and self.pin>=p.PG_MAX:
                self.warm = self.t
                self.record("eFuse enhanced")
            if self.warm>=0:
                self.need(self.pin>9,"brick UV")
                # Bias acquisition, logic only, then fan, then guard. No load poles.
                age = self.t-self.warm
                if age>=.100 and self.fault!="late endpoint" and not self.powered:
                    self.powered = True
                    self.record("CAN ready, listener only")
                if self.bias=="off":
                    self.bias = "meter"
                if self.bias=="meter" and age>=.110:
                    self.bias = "spin"
                if self.bias=="spin" and age>=.180:
                    self.need(self.fault!="stalled fan","airflow")
                    self.bias = "ready"
                # The supply table includes eFuse IQ and its external divider.
                supply += CONTROL[self.bias]-self.bus*.005
                if age<.030:
                    supply += 4.   # extra output-capacitor and logic startup allocation
        return supply

    def step(self,pre=False,live_inverter=False):
        # Zero-order held digital current. One full previous observation.
        dt = p.EPOCH
        self.wait(dt)
        self.seq += 1
        n = self.seq
        self.active_codes(n)
        if self.fault=="lost pilot" and n==29:
            raise Block("no local observation")
        if self.fault=="stale remote" and n==TRANSFER+1:
            raise Block("no fresh remote")
        prev = self.q.copy()
        lock = TRANSFER-GUARD-4<=n<=TRANSFER
        if TRANSFER-GUARD<=n<TRANSFER:
            self.need(self.powered and self.bias=="ready" and self.fault!="missing shadow","missing shadow")
            bank = round(1000*self.bus)
            pilot = round(1000*self.observed)
            if self.fault=="sense mismatch":
                bank -= 300
            shadow = observation(n,bank,round(1000*self.sent/self.bus))
            self.need(check_shadow(shadow,n,pilot,196),"handoff mismatch")
            self.received += 1
        if n==TRANSFER:
            self.need(self.received==GUARD,"no paired observations")
            self.need(46.5<=self.bus<=48 and abs(self.observed-self.bus)<=.160,"first remote delta")
            self.observed = self.bus
            self.remote = True
            self.record("switch sense, retained integrator")
        e = .5*p.C_NOM*(p.SETPOINT**2-self.observed**2)
        cap = 600*len(self.live) if self.remote else 160
        # PI energy coordinates. Hold command and state throughout paired observations.
        raw = self.integrator+20*e+self.load_estimate
        if not lock:
            if 0<raw<cap*.34 or raw<=0<e or e<0 and raw>=cap*.34:
                self.integrator = max(0,self.integrator+dt*90*e)
            self.q = move(prev,round(min(cap,max(0,raw/.34))),self.live)
        change = [a-b for a,b in zip(self.q,prev)]
        assert max(change)<=16 and sum(v>0 for v in change)<=1
        assert not(max(change)>0>min(change)) and max(self.q)<=600
        if not self.remote:
            assert not self.q[0] and not self.q[2] and self.q[1]<=160
        if lock:
            assert self.q==prev
        if self.stream is not None:
            self.stream.write(packet(n,0 if self.remote else PILOT,self.observed,self.sent/self.bus,
                                     self.load_estimate/self.bus,self.q))
        power = 0.
        for slot in self.live:
            delivered = self.post*self.gain*self.eta*p.I_PER_TICK*prev[slot-1]
            # Lower-start follower local store must rise to the level of the diode.
            if slot!=PILOT:
                key = "joules"+str(slot)
                remaining = getattr(self,key,.5*p.C_HV*((p.SETPOINT+1.)**2-(self.post-2.)**2))
                diverted = min(remaining,delivered*dt)
                setattr(self,key,remaining-diverted)
                delivered -= diverted/dt
            power += delivered
        self.sent = power
        draw = self.bias_step(dt) + (self.bus*.025 if self.bias=="off" else 1.35)
        if pre:
            r = 42.
            leak = .012 if self.fault=="open RC pre" else .0015
            delta = (self.bus-self.dock-r*leak)*(1-exp(-dt/(p.APPLIANCE*r)))
            current = leak+p.APPLIANCE*delta/dt
            self.need(current>=0 and current<1.50,"precharge current")
            self.dock += delta
            draw += self.bus*current
        if live_inverter:
            draw += 12.  # comparison only, actual setup draw unknown
        if self.fault!="blind LOAD" and self.remote:
            # Round the previous LOAD aperture to signed MCP3204 units. Only
            # measured LOAD is fed forward. Do not predict a contact closure.
            step_a = 3./4096/.040
            measured = current if pre else (12./self.bus if live_inverter else 0.)
            self.load_estimate = self.bus*step_a*round(measured/step_a)
        self.energy_in += power*dt
        self.energy_out += draw*dt
        self.bus = sqrt(self.bus**2+2*dt*(power-draw)/self.active_cap)
        now = self.bus if self.remote else self.bus+power/self.bus*R_SENSE
        self.observed = .9*now+.1*self.observed
        if self.dock and not pre:
            # Once bypassed approximate terminal tracking. No stored-input or
            # dynamic-load credit. Report the full loaded path separately.
            self.dock = self.bus-.060*(12./self.bus if live_inverter else .0015)
        self.max_bus = max(self.bus,self.max_bus)
        self.need(self.bus<48.0,"bus above comparison")
        if self.remote:
            self.vmin = min(self.vmin,self.bus)
            self.need(self.bus>46.5,"source deficit")
        if n<=12 or n in (TRANSFER-GUARD,TRANSFER-1,TRANSFER,TRANSFER+1) or n%100==0:
            self.record("epoch")
        if len(self.live)>1 and prev!=self.q and len(self.ramp)<12:
            self.ramp.append((n, *self.q))
            self.record("follower appointment")

    def track(self, seconds, **kwargs):
        for _ in range(round(seconds/p.EPOCH)):
            self.step(**kwargs)

    def endpoint(self):
        self.state("pilot voltage loop",2.5)
        self.track((TRANSFER-GUARD-5)*p.EPOCH)
        self.state("active return",.008)
        self.track(4*p.EPOCH)
        self.state("observe both ends",.015)
        self.track(GUARD*p.EPOCH)
        self.state("handoff",.003)
        self.step()
        for slot in (1,3):
            self.front(slot)
            self.state(f"share{slot}",1.)
            self.track(.75)
            self.need(getattr(self,"joules"+str(slot))<.001 and min(self.q[i-1] for i in self.live)>0,
                      "follower did not engage")
        self.state("reset released",2.)
        self.track(.10)
        self.need(self.fault!="held reset","no reset release")
        self.state("new start edge",2.)
        self.track(.10)
        self.need(self.fault!="stuck start","no start release")
        self.need(self.fault not in ("wrong inverter","dock empty","PE open","AC backfeed","AC welded"),
                  "guarded AC path invalid")
        self.need(self.fault!="welded main","dock gap")
        self.need(self.fault!="missing final proof","missing field, slew, cut and admission proof")
        self.state("K2101 both",.060)
        self.bias = "poles"
        self.track(.040)
        self.state("K2401 and hard banks",.070)
        self.bias = "feed"
        self.track(.050)
        self.state("K2402 limited",3.80)
        self.bias = "pre"
        self.track(.040)
        stable = 0
        while stable<.100:
            self.step(pre=True)
            gap = self.bus-self.dock
            if self.fault=="open RC pre" and self.dock>39:
                raise Block("early appliance draw")
            stable = stable+p.EPOCH if 0<=gap<.100 else 0
        self.state("K2403 overlap",.050)
        self.bias = "overlap"
        for _ in range(24):
            self.step(pre=True)
            self.need(abs(self.bus-self.dock)<.120,"gap lost during closure")
        self.state("K2402 release",.050)
        self.bias = "main"
        self.track(.036)
        self.need(self.fault!="PRE stuck","PRE still carrying")
        self.state("manual OEM switch",2.)
        self.track(.25)
        self.need(self.fault!="open RC","uncommanded OEM start")
        self.state("remote and validate AC",10.)
        self.bias = "invert"
        self.track(8.,live_inverter=True)
        self.need(self.fault!="AC absent","no valid source field")
        self.state("separate AC consent",2.)
        self.track(.25,live_inverter=True)
        self.need(self.fault!="early outlet","dead proof lost")
        self.state("AC cut A",.040)
        self.bias = "ac"
        self.track(.030,live_inverter=True)
        self.state("AC cut B",.040)
        self.track(.030,live_inverter=True)
        self.need(self.fault!="line missing","outlet readback")
        self.ac = True
        self.record("unloaded and isolated from external demand")
        self.state("run",.003)
        self.track(p.EPOCH,live_inverter=True)
        assert abs(self.charged+self.energy_in-self.energy_out-.5*self.active_cap*self.bus**2)<1e-7
        raise Block("deliberate stop")

    def run(self):
        try:
            self.cold()
            self.front(PILOT)
            self.join()
            self.endpoint()
        except Block as exc:
            self.abort(str(exc))
        assert self.latch and self.q==[0,0,0] and not self.ac
        return self


def packet(n, origin, bank, total, load, duty):
    """Encode just the frames consumed by round.c. No boot, bus or timer code."""
    age = 68 if origin else 123
    sample = wire.encode(wire.OBS+origin, pack("<QIBHhhB",wire.SESSION,n,age,round(bank*1000),
                        -32768 if origin else round(total*1000), -32768 if origin else round(load*1000),
                        0x1f if origin else 0x5f))
    tag = ROSTER^int.from_bytes(sample[-4:],"little")
    offer = wire.encode(wire.OFFER,pack("<QII4HBBH",wire.SESSION,n,tag,*duty,0,3,origin,age))
    token = pack("<QI",wire.SESSION,n)+offer[-4:]
    ready = token + pack("<HH",600,0x005f)
    return b"".join([bytes([n==TRANSFER-1]),sample,offer,wire.encode(wire.COMMIT,token),
                     *(wire.encode(wire.READY+s,ready) for s in (1,2)),
                     *(wire.encode(wire.STORED+s, token) for s in (1,2)),
                     *(wire.encode(wire.SEEN+s, token) for s in (1,2,3))])


ROSTER = wire.example(3)[0]
