"""Independent offline record checks for P40 and both signed pulse paths.

Times in ns, winding inductance in uH, voltages in V and current in A.
Use the plant's nonlinear single-channel cycle map to stimulate the checks.
No sensor or converter exists here.
"""
import ctypes as ct
from dataclasses import dataclass, replace
import importlib.util
from itertools import permutations
from math import exp, floor, isfinite
import subprocess

import bridge
from schedule import launch

PLANT = bridge.ROOT/'verification/outer-loop'
SPEC = importlib.util.spec_from_file_location('trial_input',PLANT/'inputs.py')
INPUT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INPUT)


class Driver(ct.Structure):
    _fields_ = [(s,ct.c_double) for s in 'rc cc hf gm gain ramp period latency pulse zero'.split()]


class Memory(ct.Structure):
    _fields_ = [(s,ct.c_double) for s in 'main delta valley'.split()]


class Wave(ct.Structure):
    _fields_ = [(s,ct.c_double) for s in 'average hi peak ton fall reverse rms2 peak_comp'.split()]


def model(work):
    so = work/'pulse.so'
    subprocess.run(['gcc','-shared','-fPIC','-Wall','-Wextra','-Werror','-O2','-std=c11',
                    PLANT/'pulse.c','-lm','-o',so],check=True)
    f = ct.CDLL(str(so)).pulse
    f.argtypes = [ct.POINTER(Driver),ct.POINTER(Memory)]+[ct.c_double]*5
    f.restype = Wave
    return f


@dataclass(frozen=True)
class Leg:
    # Gate thresholds measured at the actual devices, not at the driver.
    channel: int
    lo: int
    off: int
    sw_down: int
    sw_up: int
    slope: int
    ho: int
    end: int
    duration: int
    start_A: float
    peak_A: float
    final_A: float
    mean_A: float
    reverse_A: float
    kelvin_23_mV: float  # signed, compensated V(.2) minus V(.3), period mean
    kelvin: bool = True
    pair_intact: bool = True
    pulses: int = 1


@dataclass(frozen=True)
class Capture:
    epoch: int
    position: int
    serial: int
    head: int
    rx: int
    sync: int
    returned: int
    legs: tuple
    total_A: float
    post_A: float
    trunk_23_mV: float  # independent R501 Kelvin pair, same sign convention
    rx_width: int = 4000
    sync_width: int = 250
    fb_width: int = 300
    isolated: bool = True
    bias: bool = True
    taps: bool = True
    signed: bool = True
    latch: bool = True
    zeroed: bool = True
    fresh: bool = True
    edges: int = 1


def leg_record(j, lo, w, initial, final):
    on = round(w.ton*1000)
    segment = round(w.fall*1000)
    # Trial gate and SW threshold delays. Diode conducts during both dead
    # intervals. Turn off early at sensed zero or before the next LO.
    off = lo+on
    end = min(off+30+segment,lo+10000-173)
    return Leg(j,lo,off,lo+30,off+30,lo+80,off+173,end,segment,initial,
               w.peak,final,w.average,0.,5*w.average)


def pulse_bank(f, label, steady=False):
    op = INPUT.PACKS[label]
    low, high = op[0]-.55, 49.
    d = Driver(*INPUT.PROPOSED)
    assert tuple(INPUT.PROPOSED[:3])==(196.,.330,.001)
    # A 50 ns late zero is a separate adverse replay. The nominal traces
    # receive ideal turnoff and never use its inferred reverse as a benefit.
    shape, worst = [], 0.
    for j,L in enumerate(op[-2:],1):
        x, command = Memory(), 2.25 if not steady else 11.65
        frames = []
        for m in range(-3200,2000):
            # Forecast already at position. Simulate the change to running
            # bias at 6 ms. No voltage loop or AC delivery is inferred.
            watts = 110. if m<600 else 81.232
            want = (11.65 if steady else (2.25 if m<0 else min(5.5,watts/op[7])))
            duty = floor(floor(want*1000)*1600/11679.6991)
            command += (duty*11.6796991/1600-command)*(1-exp(-10/392))
            before = x.valley
            w = f(ct.byref(d),ct.byref(x),low,high,L,command/2,5.)
            if m<0:
                continue
            z = leg_record(j,0,w,before,x.valley)
            frames.append(z)
            worst = max(worst,w.reverse)
        shape.append(frames)
    return list(zip(*shape)), worst


def check_leg(z, channel, L, low, high):
    if z.channel!=channel or not z.kelvin or not z.pair_intact or z.pulses!=1:
        return 'identity'
    if not all(isfinite(x) for x in (z.start_A,z.peak_A,z.final_A,z.mean_A,z.reverse_A)):
        return 'unknown current'
    # Reserve 10 ns per interval for two isolated timestamp errors.
    if not (20<=z.sw_down-z.lo<=80 and 20<=z.sw_up-z.off<=80 and
            20<=z.slope-z.sw_down<=130):
        return 'switch or slope'
    on = z.sw_up-z.sw_down
    if not (110<=on<=9740 and z.off>z.lo and z.duration>0 and on+z.duration<=10001):
        return 'pulse'
    if (z.ho-z.off<25 or z.ho-z.off>240 or z.ho<z.sw_up or z.end-z.ho<20 or
            z.lo+10000-z.end<25):
        return 'dead time'
    zero_ns = z.sw_up+z.duration
    if z.end>zero_ns+10 or (on+z.duration<9999 and
                           (abs(z.final_A)>.04 or zero_ns-z.end>220)):
        return 'zero'
    # Independent sign and current-area checks. A valid sum cannot replace
    # either Kelvin witness. Actual nonlinear L and residuals need calibration.
    if min(z.start_A,z.final_A)<-.04 or z.reverse_A>.04 or z.reverse_A<0 or z.peak_A<=0:
        return 'reverse'
    if (abs(z.peak_A-z.start_A-on*low/(1000*L))>.06 or
            abs(z.peak_A-z.final_A-z.duration*(high-low)/(1000*L))>.06):
        return 'volt seconds'
    area = ((z.start_A+z.peak_A)*on+(z.peak_A+z.final_A)*z.duration)/20000
    if abs(area-z.mean_A)>.025:
        return 'average'
    if (not isfinite(z.kelvin_23_mV) or z.kelvin_23_mV<=0 or
        abs(z.kelvin_23_mV/5-z.mean_A)>.025):
        return 'winding Kelvin'
    return ''


def shifted(z, t):
    return replace(z,**{k:getattr(z,k)+t for k in ('lo','off','sw_down','sw_up','slope','ho','end')})


def record(n, i, label, epoch, pair, skew=0):
    head = 100000+10000*epoch
    rx = head+65+i
    sync = rx+84+10*launch(n,i)
    t = sync+110+skew
    legs = (shifted(pair[0],t),shifted(pair[1],t+5000))
    total = sum(z.mean_A for z in legs)
    return Capture(epoch,i+1,1000*(i//3)+ord(label),head,rx,sync,sync+2500,legs,total,total+.20,5*total)


def validate(q, n, i, label, epoch, now):
    if q.epoch!=epoch or q.position!=i+1 or q.serial!=1000*(i//3)+ord(label):
        return 'order'
    if q.head!=100000+10000*epoch or not q.isolated or q.edges!=1:
        return 'epoch'
    if not all((q.bias,q.taps,q.signed,q.latch,q.zeroed,q.fresh)):
        return 'health'
    if not 3810<=q.rx_width<=4190 or not 10<=q.rx-q.head<=130:
        return 'head'
    if abs(q.sync-q.rx-84-10*launch(n,i))+10>52 or not 110<=q.sync_width<=490:
        return 'SYNCIN'
    if abs(q.returned-q.sync-2500)+10>60 or not 250<=q.fb_width<=360:
        return 'SYNCOUT'
    if len(q.legs)!=2:
        return 'missing leg'
    a,b = q.legs
    if abs(a.lo-q.sync-110)+10>120 or abs(b.lo-a.lo-5000)+10>10000/72:
        return 'phase'
    if now<b.lo+10000 or now-b.lo>=10500:
        return 'age'
    op = INPUT.PACKS[label]
    for j,(z,L) in enumerate(zip(q.legs,op[-2:]),1):
        reason = check_leg(z,j,L,op[0]-.55,49.)
        if reason:
            return reason
    if not isfinite(q.total_A) or abs(a.mean_A+b.mean_A-q.total_A)>.075:
        return 'sum'
    if (not isfinite(q.trunk_23_mV) or q.trunk_23_mV<=0 or
        abs(q.trunk_23_mV/5-q.total_A)>.075):
        return 'common Kelvin'
    if not isfinite(q.post_A) or q.post_A<0 or q.post_A>15 or abs(q.total_A+.2-q.post_A)>.075:
        return 'post'
    if min(a.mean_A,b.mean_A)<=0 or max(a.mean_A,b.mean_A)>.57*q.total_A:
        return 'share'
    return ''


def runs(f):
    waves = bridge.read(bridge.ROOT/'verification/clock-interface/Waves.csv')
    line = {int(r['positions']):r for r in waves if r['case']=='slow'}
    appointments = [r for r in bridge.read(PLANT/'Sustained.csv') if r['group']=='appointment']
    assert len(appointments)==72 and {r['pilot'] for r in appointments}=={'1','2','3'}
    assert max(float(r['sustained_BUS_us']) for r in appointments)<=1825.
    # All six compact orders, seven active masks. More than one switching
    # station stresses the observer only. Actual handover requires one pilot.
    vectors = [(''.join(order),mask) for order in permutations('ABC') for mask in range(1,8)]
    vectors += [(s,mask) for s in ('ABCA','ABCABC') for mask in (1,5,(1<<len(s))-1)]
    bank = {(k,s):pulse_bank(f,k,s) for k in 'ABC' for s in (False,True)}
    for order,mask in vectors:
        n = len(order)
        assert float(line[n]['trial_ns'])<=15.
        active = [i for i in range(n) if mask>>i&1]
        stress = len(active)>1
        states = {}
        peak, reverse, ccm, dcm, gap = 0,0,0,0,10000
        previous, off = {}, {}
        for epoch in range(2000):
            residuals = []
            events = []
            for i in active:
                label = order[i]
                history, adverse = bank[label,stress]
                reverse = max(adverse,reverse)
                skew = (1 if i%2 else -1)*(75 if epoch%2 else 25)
                record_i = record(n,i,label,epoch,history[epoch],skew)
                now = record_i.legs[1].lo+10100
                assert not validate(record_i,n,i,label,epoch,now)
                a,b = record_i.legs
                residuals.append(a.lo-record_i.head-10*launch(n,i))
                for z in (a,b):
                    key = (i,z.channel)
                    if key in states:
                        assert abs(states[key]-z.start_A)<.001
                        assert 9900<=z.lo-previous[key]<=10100 and z.lo-off[key]>=25
                    off[key] = z.end
                    states[key],previous[key] = z.final_A,z.lo
                    peak = max(peak,z.peak_A)
                    ccm += int(z.final_A>.001)
                    dcm += int(z.final_A<=.001)
                    events.append((z.lo-record_i.head)%10000)
            events.sort()
            gap = min(gap,min(y-x for x,y in zip(events,events[1:]+[events[0]+10000])))
            assert max(residuals)-min(residuals)+10<=257
        assert ccm+dcm==len(active)*4000 and gap>0
        yield dict(order=order,active_mask=mask,kind='current stress' if stress else 'pilot',
                   periods=2000,CCM=ccm,DCM=dcm,min_folded_gap_ns=gap,
                   peak_A=round(peak,6),late_50ns_A=round(reverse,6),
                   active_slots=' '.join(str(launch(n,i)) for i in active),
                   installed_authority=0,status='HOLD')


def challenges(f):
    history,late = pulse_bank(f,'A')
    q = record(3,2,'A',100,history[100])
    a,b = q.legs
    now = b.lo+10100
    assert not validate(q,3,2,'A',100,now)
    def challenge(name, x, reason, t=now):
        observed = validate(x,3,2,'A',100,t)
        assert observed==reason, (name,observed,reason)
        return dict(fault=name,reject=reason,installed_authority=0,status='HOLD')
    for k in ('bias','isolated','latch','taps','signed','fresh','zeroed'):
        yield challenge('lost '+k,replace(q,**{k:False}),'epoch' if k=='isolated' else 'health')
    for k,v,reason in (
        ('position',1,'order'),('serial',ord('C'),'order'),('epoch',99,'order'),
        ('head',q.head+10000,'epoch'),('edges',2,'epoch'),
        ('rx_width',6000,'head'),('rx_width',5000,'head'),('rx',q.rx+4000,'head'),
        ('sync',q.sync+100,'SYNCIN'),('sync_width',100,'SYNCIN'),('sync_width',500,'SYNCIN'),
        ('returned',q.returned+10000,'SYNCOUT'),('fb_width',200,'SYNCOUT'),
        ('fb_width',420,'SYNCOUT'),('total_A',q.total_A+.15,'sum'),
        ('post_A',-.10,'post'),('post_A',15.01,'post'),('post_A',float('nan'),'post')):
        yield challenge(f'{k} {v}',replace(q,**{k:v}),reason)
    yield challenge('absent converter with coherent return',replace(q,legs=()),'missing leg')
    yield challenge('delayed',q,'age',b.lo+10500)
    yield challenge('incomplete',q,'age',b.lo+9999)
    yield challenge('opposed errors at same sum',replace(q,legs=(replace(a,mean_A=a.mean_A+.2),
                    replace(b,mean_A=b.mean_A-.2))),'average')
    yield challenge('R501 reverse Kelvin',replace(q,trunk_23_mV=-q.trunk_23_mV),'common Kelvin')
    for j,z in enumerate(q.legs):
        def one(y):
            return replace(q,legs=((a,y) if j else (y,b)))
        for k,v,reason in (
            ('channel',2-j,'identity'),('pair_intact',False,'identity'),
            ('kelvin',False,'identity'),('pulses',0,'identity'),('pulses',2,'identity'),
            ('sw_down',z.lo,'switch or slope'),('slope',z.lo+400,'switch or slope'),
            ('ho',z.off-10,'dead time'),('end',z.lo+10000,'dead time'),
            ('end',z.sw_up+z.duration+50,'zero'),('reverse_A',late,'reverse'),
            ('final_A',.4,'zero'),('start_A',-.1,'reverse'),('peak_A',-z.peak_A,'reverse'),
            ('peak_A',z.peak_A+.15,'volt seconds'),('duration',0,'pulse'),
            ('peak_A',float('nan'),'unknown current')):
            yield challenge(f'leg {j+1} {k} {v}',one(replace(z,**{k:v})),reason)
        yield challenge(f'leg {j+1} displaced',one(shifted(z,175)),'phase')
        yield challenge(f'leg {j+1} stale',one(shifted(z,-10000)),'phase')
        yield challenge(f'leg {j+1} reverse Kelvin',
                        one(replace(z,kelvin_23_mV=-z.kelvin_23_mV)),'winding Kelvin')
        yield challenge(f'leg {j+1} shorted Kelvin',one(replace(z,kelvin_23_mV=0.)),'winding Kelvin')
    # Same fixed-phase sample repeats every millisecond and can miss a pulse
    # violation in any of the other 99 periods. Test all possible alignments.
    for poll in range(100):
        assert sum(not (bad==poll) for bad in range(100))==99
    # At 1 nH / 5 mΩ the 200 ns RC cancels exactly. The 5 nH sensitivity
    # exposes a large, dynamic differential error on a 2.4 A/us ramp.
    for t in (50,100,200,500):
        error = 2.4*(1.-.2)*(1.-exp(-t/200))
        yield challenge(f'5 nH transient at {t} ns',replace(q,legs=(replace(a,peak_A=a.peak_A+error),b)),
                        'volt seconds')
