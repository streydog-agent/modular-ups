"""Rev D screening equations. SI internally. Offline calculations only."""
import math
from itertools import product
from dataclasses import dataclass


def energy(c, high, low=0):
    return c * (high**2 - low**2) / 2


def contact():
    source = 2 * 2 * 4990
    bias = 2 * 1e6
    z = source * bias / (source + bias)
    return dict(attenuation=z/source, pole_Hz=1/(2*math.pi*z*10e-9), step_V=z*10e-6,
                leakage_error_V=1e-9*source/2, lsb_V=2.048/(32*2**23),
                gain32_FS_V=2.048/32, slot_left_s=.005-12562/4096000-50e-6-160/500000)


def proof(c0, b, c1):
    """Increment test in calibrated ADC volts before harness correction, §22."""
    return (.145 <= b - (c0+c1)/2 <= .250 and .100 <= b <= .310 and
            max(abs(c0), abs(c1)) < .055 and abs(c1-c0) <= .005)


def divider(r_bead, extra=0):
    lower = 9980 + extra + r_bead
    return 1.0 if math.isinf(lower) else lower / (20000 + lower)


def bead(q, extra=0):
    if not 0 <= q < 1:
        raise ValueError('invalid or rail code')
    return 20000*q/(1-q)-9980-extra


def thresholds(top, rising):
    """Independent worst corners for each effective leg, threshold and leakage."""
    limits = (.585,.630) if rising else (.533,.573)
    vals = [pin*(1 + top*a/(10000*b)) + leak*top*a for pin,a,b,leak in
            product(limits, (.998,1.002), (.998,1.002), (-250e-9,250e-9))]
    return min(vals), max(vals)


def precharge(v=32, r=22, c=.2, r_min=21.78, error=.010, leak=0):
    """Ideal empty bank with a constant post-resistor drain, §11."""
    max_measured = min(.100,.0045*r_min)-error
    final = r * leak
    if not (v > max_measured > final >= 0):
        t = math.inf
    else:
        t = r*c*math.log((v-final)/(max_measured-final))
    return dict(limit_V=max_measured, tau_s=r*c, i0_A=v/r, p0_W=v*v/r,
                no_leak_energy_J=energy(c,v), five_tau_residual_V=v*math.exp(-5),
                time_to_limit_s=t, earliest_after_hold_s=t+.100)


def peak(u, c, inductance, resistance=.025, knee=math.inf, saturated=None,
         dt=50e-9, i0=0):
    """RLC discharge to first positive current maximum, RK4, §20.

    Differential inductance steps at knee. Stop before any subsequent ringing.
    No PWM, device, inductor hysteresis, clamp, wiring or protection behavior.
    """
    def f(v,i):
        L = inductance if abs(i) < knee else saturated
        return -i/c, (v-resistance*i)/L
    i = i0
    t = 0.
    while t < .005:
        a,b = f(u,i)
        if b <= 0:
            return i,t
        d,e = f(u+dt*a/2,i+dt*b/2)
        g,h = f(u+dt*d/2,i+dt*e/2)
        j,k = f(u+dt*g,i+dt*h)
        u += dt*(a+2*d+2*g+j)/6
        i += dt*(b+2*e+2*h+k)/6
        t += dt
    raise ValueError('no peak found within 5 ms')


def flow(currents, loops, head):
    """Returns signed segment A, cumulative tee voltage relative to head, and W.

    Positive current goes toward the head. Include head resistance once.
    """
    if len(currents)!=len(loops) or not loops or min(loops+[head])<0:
        raise ValueError('one nonnegative loop resistance per segment required')
    segment = [sum(currents[k:]) for k in range(len(currents))]
    delta = []
    v = segment[0]*head
    loss = segment[0]**2*head
    for i,r in zip(segment,loops):
        v += i*r
        loss += i*i*r
        delta.append(v)
    return segment,delta,loss


@dataclass(frozen=True)
class Source:
    lo: float
    hi: float
    ceiling: float = 10
    other: float = .8
    error: float = .10
    eff_low: float = .88
    eff_high: float = 1.
    margin: float = 5

    @property
    def cap(self):
        # Illustrative loaded intervals only. An absent profile earns zero.
        if not (10.4 <= self.lo <= self.hi <= 31.5 and
                0 < self.eff_low <= self.eff_high <= 1 and
                min(self.other,self.error,self.margin)>=0):
            return 0.
        b = min(240,5*46)-self.margin
        return max(0, min(9.,min(min(10,self.ceiling)-self.other,
                                  b/(self.eff_high*self.hi))-self.error))

    def power(self, command):
        if command == 0:   # Only credit zero high-side contribution if isolated.
            return 0.,0.
        if not (0 < command <= self.cap+1e-12):
            raise ValueError('outside example cap')
        return (self.lo*self.eff_low*max(0,command-self.error),
                self.hi*self.eff_high*(command+self.error))


high = Source(24.,24.4)
low = Source(12.,12.2)


def useful(p):
    floor = min(2944.,64*46,p)
    reserve = max(45.,.1*floor)
    before_cap = max(0.,.80*(floor-reserve-100.))
    return reserve,before_cap,min(1500.,before_cap)


def evaluate(order, loop_mohm=.35, head_mohm=.4, enforce_path=False,
             net_efficiency=True):
    """Max uniform scale under §40, optionally also §49. Static screening only.

    'H', 'L' are high and low example packs. '-' is isolated, station present.
    Test integer mA quantization inside the search. A zero command here assumes
    physical isolation. Include measured residual contribution in live analyses.
    """
    if not 1 <= len(order) <= 16:
        raise ValueError('Rev D covers 1–16 stations')
    nodes = [{'H':high,'L':low,'-':Source(0,0)}[key] for key in order]

    def sample(parts):
        cmds = [math.floor(n.cap*1000*parts/9000)/1000 for n in nodes]
        powers = [n.power(i) for n,i in zip(nodes,cmds)]
        lo,hi = map(sum,zip(*powers))
        amps = [p[1]/46 for p in powers]
        seg,dv,loss = flow(amps,[loop_mohm*.001]*len(nodes),head_mohm*.001)
        if not net_efficiency:
            lo = max(0.,lo-loss)
        return cmds, lo, hi, seg, dv, loss
    a,b = 0,9000
    while a < b:
        m = (a+b+1)//2
        _,_,hi,seg,dv,_ = sample(m)
        if hi <= 2944 and seg[0] <= 64 and (not enforce_path or max(dv)<=.20):
            a = m
        else:
            b = m-1
    cmds,lo,hi,seg,dv,loss = sample(a)
    reserve,uncapped,capped = useful(lo)
    return dict(command_A=max(cmds),low_W=lo,high_W=hi,first_A=seg[0],
                sum_segment_A=sum(seg),rise_mV=1000*max(dv),loss_W=loss,
                within_200mV=max(dv)<=.20, reserve_W=reserve,
                uncapped_W=uncapped,useful_W=capped,
                command_A_per_node=' '.join(f'{i:.3f}' for i in cmds),
                segment_A=' '.join(f'{i:.4f}' for i in seg),
                tee_rise_mV=' '.join(f'{1000*v:.3f}' for v in dv))


def aux(n, source, loop_mohm=5):
    """§50 signed auxiliary surrogate with concentrated head at node zero.

    Loads use the 10.8 V minimum to conservatively bound current. The selected
    starter is a 2 W transitioning node. All others wait at 0.5 W each.
    """
    if not 0 <= source <= n <= 16 or n==0:
        raise ValueError('invalid injection point')
    loads = [12] + [2 if source in (0,i) else .5 for i in range(1,n+1)]
    currents = [-w/10.8 for w in loads]
    currents[source] += sum(loads)/10.8
    seg,dv,loss = flow(currents[1:],[.001*loop_mohm]*n,0)
    v = [0]+dv
    minimum = 11.8-.4+min(v)-v[source]
    return dict(W_load=sum(loads),W_line=loss,min_V=minimum,
                first_segment_A=seg[0],last_segment_A=seg[-1],
                within_screen=minimum>=10.8 and sum(loads)+loss <= (75 if source==0 else 30))
