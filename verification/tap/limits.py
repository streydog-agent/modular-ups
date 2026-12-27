"""Desk limits for #78. No claim of tested response, populated hardware or qualified packs."""
import csv
from collections import Counter
from pathlib import Path
from itertools import product
from math import atan, exp, log, pi, sqrt
from functools import lru_cache

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parents[1] / 'electronics' / 'distribution' / 'SharedStation'


def read(path):
    with path.open(newline='', encoding='utf8') as f:
        return list(csv.DictReader(f))


@lru_cache(maxsize=1)
def parts():
    station = {r['Ref']: r for r in read(DESIGN / 'Parts.csv')}
    head = DESIGN.parent / 'SharedHead'
    specs = {r['Ref']: r for r in read(head / 'WitnessPins.csv')}
    for r in read(head / 'Parts.csv'):
        if r['Sheet'] == 'TapWitness':
            assert r['Ref'] not in station
            station[r['Ref']] = dict(r, **{k:specs[r['Ref']][k] for k in ('Package','Source')})
    assert all(k in station for k in specs)
    return station


def value(ref):
    v = parts()[ref]['Value']
    return float(v[:-1]) * {'k': 1e3, 'M': 1e6, 'R': 1}[v[-1]]


def keys():
    rows = read(DESIGN / 'Key.csv')
    for key in ('H', 'L'):
        yield key, {r['Role']: int(r['Ohm']) if r['Ohm'] else r['Candidate_MPN']
                    for r in rows if r['Key'] == key}


def range_of(r, tolerance=.005):
    return r * (1 - tolerance), r * (1 + tolerance)


def offsets():
    # Worst unequal sense inputs. Allow 0.5% total error per precision resistor.
    r = value('R97000')
    assert all(value(ref) == r for ref in ['R97001', 'R97010', 'R97011'])
    hi = value('R97002') + value('R97003')
    lo = value('R97004')
    # Valid common rail 31.5 V, 35 mV differential, 25–45 µA bias.
    # Additional 2 µA differential per terminal for clamps and sample loading.
    spread = max(abs(rp * ((31.5 + .035) / rh + ip * 1e-6)
                     - rn * (31.5 / rl + inn * 1e-6))
                 for rp, rn, rh, rl, ip, inn in product(
                     range_of(r), range_of(r), range_of(hi), range_of(lo),
                     (23, 47), (23, 47)))
    # 10 µV offset + 100 nV/K × 100 K, CMRR, PSRR, reference, thermals.
    intrinsic = 20e-6 + 48 / 10**(150 / 20) + .5e-6 * .1 + 1.5e-6 * 5 + 10e-6
    return spread, intrinsic


def limits():
    # Independent signs except the 3 V reference shared with the current center.
    # 'adc_rail' forces one feedback input against the critical node.
    # 'reference_fault' explores the full remaining hardware supervisor window.
    rs = .002
    spread, intrinsic = offsets()
    r1 = value('R97020')
    r2 = value('R97021')
    sense = value('R97033') * .97
    cmp_v = .006
    for key, code in keys():
        rating = 15 if key == 'H' else 10
        for case, refs, fault in [('screen', range_of(3, .003), False),
                                  ('hot_125C', range_of(3, .003), False),
                                  ('adc_rail', range_of(3, .003), True),
                                  ('reference_fault', (2.991/(1+.011*1.005/.995) - cmp_v,
                                                       (3.009+cmp_v)*(1+.011*1.005/.995)), False)]:
            shunt_tol = .035 if case == 'hot_125C' else .030
            current = []
            for ref, upper, lower, sign in product(refs, range_of(r1+code['I']), range_of(r2), (-1, 1)):
                target = ref * lower / (upper + lower)
                z = lower * upper / (lower + upper)
                err = (5.1 - target if sign > 0 else target) * z / (z + sense) if fault else 0
                reading = (target - .5 * ref + sign * (err + cmp_v + .0003)) / (50 * (1 - sign * .00021))
                v = reading + sign * (spread+intrinsic)
                current.append(v / (rs * (1 - sign * shunt_tol)))
            tripl = min(current)
            triph = max(current) + .075
            margin = rating - triph
            # One ADC rail fault may affect a voltage divider or a key channel.
            # The ADC is not required to command the trip.
            voltage = {}
            for label, high, low in [('UV', 10000, code['UV']), ('OV', code['OV'], 10000)]:
                crossing = []
                for ref, top, bot, pos, neg, sign in product(
                        refs, range_of(high), range_of(low), range_of(49900), range_of(4990), (-1, 1)):
                    th = ref * bot / (top+bot)
                    zm = pos * neg / (pos+neg)
                    zt = top * bot / (top+bot)
                    err = max((5.1-th if sign > 0 else th) * zt / (zt+sense),
                              (th if sign > 0 else 5.1-th) * zm / (zm+sense)) if fault else 0
                    # 5 mV total budget at AIP for loading and diagnostic leakage.
                    crossing.append((th + sign * (cmp_v+err)) * (1+pos/neg) + sign * .005)
                voltage[label] = min(crossing), max(crossing)
            yield (key, case, rating, tripl, triph, margin, margin / 12,
                   *voltage['UV'], *voltage['OV'])


def gates():
    for ref, code, start in [('U97201',7,97711), ('U97203',7,97723), ('U97205',4,97715)]:
        ohms, top, bot = (value('R'+str(n)) for n in range(start, start+3))
        frac = [b/(t+b) for t,b in product(range_of(top),range_of(bot))]
        assert max(abs(f - (code+.5)/16) for f in frac) < .015
        duration = ohms / 50000 * 8**code / 1e6
        # ±3% IC + SET and explicit remaining layout, ageing and jitter allowance.
        yield ref, code, min(frac), max(frac), duration, duration*.96, duration*1.04
    # TPS3435CAEBJDDFR, option C with SET[1:0]=00. Falling edge, latched.
    yield 'U97202', 'fixed', '', '', .020, .018, .022


def paths():
    # Common includes the external fuse, cable and jaw allocation. Test a higher
    # hot multiple explicitly, without normalizing it back into the trial.
    for mult in (1.8, 2.0):
        for current in (5.2452, 8.0792, 11.093074, 12.231, 15):
            fet = 3.5 * mult
            pair = fet + max(fet, 13.4/current)
            common = 14.5 + 5.8 + 2*1.035 + pair
            # Two silver PP interfaces at the moving break. 4 mΩ hot
            # acceptance incl crimps, 3 mΩ cold copper. No second K pair.
            cold = (common + 5.05*2 + pair + 5*1.0135 + 4 + 3 + 6*fet
                    + 5.6*1.01 + 4.27)
            for branch, r in [('common', common), ('main', common+30), ('cold', cold)]:
                yield mult, current, branch, r, current*r/1000, current**2*r/1000


def faults():
    # Early prospective current sensitivity, before BMS or fuse action.
    # R includes the pack. L is the complete fault loop.
    for v, r, l in product((14.6, 29.2, 31.5), (2., 5., 20., 35., 120.), (.1, 1., 5.)):
        amps = v * 1e3 / r
        tau = l * 1e3 / r   # microseconds
        rise = tau * log(amps / (amps-15))
        peak = amps - (amps-15)*exp(-12/tau)
        i2t = amps**2 * (rise+12)/1e6   # conservative rectangle through proposed first interruption
        yield v, r, l, amps, rise, peak, l*peak**2/2000, i2t, (
            'interrupt rating exceeded' if amps > 10000 else 'clearing unproved')


def boxes():
    """Engineering bounding rectangles, mm. No placement credit."""
    sizes = {
        '0603': (2.5,1.5), '0805': (3.2,2), '1206': (4.5,2.5),
        '1210': (4.5,3.6), '2512': (8.5,4.5), '2512-4T': (9,5),
        'SMC': (9.5,7), 'SMB': (6.5,4.8), 'TSSOP-14': (7.5,6),
        'SOT-23-6': (4,4), 'SOT-23-3': (4,4), 'SOT-23-8': (4.5,4.5),
        'TSOT-23-6': (4,4), 'SOIC-16-WB': (13,11.5), 'WSON-12+EP': (5,5),
        'VSON-8+EP': (5,5), 'VQFN-24+EP': (6,6), 'TDSON-8': (7,8),
        'SON-8': (4.5,4.5), 'XH-10': (29,8), '3AB axial': (44,8.5),
        'Solder SPDT': (13,6), 'Finger proof': (24.6,15.8),
        'SSOP-8': (4.5,4.5), 'VSSOP-8': (5.5,4.5),
        'Pressure pins': (5.5,20), 'Potted pads': (4,20),
    }
    return sizes


def area():
    sizes = boxes()
    body = {'Solder SPDT', 'Finger proof', 'Pressure pins', 'Potted pads'}
    for (scope,k),n in sorted(Counter(
            ('Head' if p['Sheet']=='TapWitness' else 'Station',p['Package'])
            for p in parts().values()).items()):
        x,y = sizes[k]
        yield scope, ('Body' if k in body else 'PCB'), k, n, x, y, n*x*y


def placement():
    """What can physically move, contingent on a new handoff proof."""
    groups = {}
    for ref, p in parts().items():
        if p['Sheet']=='TapWitness':
            group = 'Head pressure pins' if ref=='J97350' else 'Head dock monitor'
        elif ref in ('F9671', 'F9673'):
            group = 'two inline fuses'
        elif ref == 'J9680':
            group = 'captive plug header'
        elif ref[0] in 'KJS':
            group = 'mechanical'
        elif 97300 <= int(ref[1:]) <= 97349 and p['Sheet']=='TapPermit':
            group = 'Control P2 station interface'
        elif p['Sheet'] == 'StartTap' and (ref in {
                'U9670','U9671','Q9671','Q9672','Q9673','Q9674','R9670','R9672','D9671',
                'C9670','C9671','C9680','C9681','C9690','C9691','R9678','R9679','R9680','R9681',
                'C9678','C9679','C9686','C9687'} or int(ref[1:]) > 10000):
            group = 'Power force and drivers'
        elif ref in {'R97000','R97001','R97010','R97011','D97000','D97001','D97010','D97011',
                     'U97000','U97001','C97000','C97001'}:
            group = 'Power Kelvin front ends'
        else:
            group = 'Control isolated raw protection'
        groups.setdefault(group,[]).append(ref)
    for name,refs in sorted(groups.items()):
        sizes = [boxes()[parts()[ref]['Package']] for ref in refs]
        s = sum(x*y for x,y in sizes)
        yield name, len(refs), s, s/.6, ' '.join(refs)


def cap(ref):
    v = parts()[ref]['Value'].split()[0]
    return float(v[:-1]) * {'n':1e-9,'u':1e-6}[v[-1]]


def attach():
    # Positive-plate step into C9678 and C9670 through the first body diode.
    # First half-cycle only, ideal diode and linear series R,L,C with no TVS.
    nominal = (cap('C9678')+cap('C9670'))*1e9
    for v, c_nf, l_uh, r_mohm in product((14.6,29.2,31.5), (nominal,nominal*1.38),
                                        (.01,.1,1), (0,35,150)):
        c, l, r = c_nf*1e-9, l_uh*1e-6, r_mohm*.001
        a = r/(2*l)
        w = sqrt(1/(l*c)-a*a)
        peak_t = (atan(w/a) if a else pi/2)/w
        peak_a = v*sqrt(c/l)*exp(-a*peak_t)
        t = pi/w
        half_i2t = (.5*c*v*v*(1-exp(-2*a*t))/r if r else .5*t*peak_a**2)
        yield (v,c_nf,l_uh,r_mohm,.5*c*v*v*1e3,peak_a,peak_t*1e6,
               t*1e6,half_i2t,v*(1+exp(-a*t)))


def pulses():
    # Electrical screens, including cases where a fault invalidates the model.
    timing, = [r for r in read(DESIGN.parent/'ColdLimits.csv') if r['screen']=='Insertion']
    head = {r['Ref']:r['Value'] for r in read(DESIGN.parent/'SharedHead/Parts.csv')}
    assert head['C91102']=='220n / 100V' and head['C91101']=='22n / C0G 50V'
    assert head['Q91120']=='DN2540' and head['R91121']=='180R / fusible'
    for v in (14.6,29.2,31.5):
        # Use the #9 ceramic trial upper factor. Resistor lower includes drift.
        cin = cap('C9683')*1.38
        r = 9.7
        yield v,'bias input','C9683 initial current','A',v/r
        yield v,'bias input','C9683 exponential i²t','A²s',cin*v*v/(2*r)
        yield v,'bias input','R9683 charge energy','mJ',cin*v*v*500
        yield v,'bias input','R9683 peak power','W',v*v/r
        # TI LM7480-Q1 §9.3.2. The four charge estimates are assumptions
        # for layout qualification, not guaranteed time bounds.
        gate_slew = 75e-6/.94e-9
        max_i = gate_slew*1e-6 + .100
        t = (120e-9 + 1.06e-9*(v+14.5))/(39e-6-14.5e-6)
        fall = (120e-9 + 1.06e-9*(v+14.5))/(.168-(v+14.5)/970)
        yield v,'controlled enable','fast slope','V/ms',gate_slew/1000
        yield v,'controlled enable','1 µF with 100 mA input','A',max_i
        yield v,'controlled enable','hot switch rectangular energy','mJ',t*v*max_i*1000
        yield v,'controlled enable','full charge trial','ms',t*1000
        # Assume the two timers start together. Actual sequencing needs proof.
        load = (cap('C9687')+220e-9)*1.38
        yield v,'T4','early C','nF',load*1e9
        yield v,'T4','C plus bleed','mA',load*gate_slew*1e3+24
        yield v,'T4','insertion margin','ms',float(timing['minimum'])-t*1000
        yield v,'old 10 nF','insertion margin','ms',4.23-t*1000
        yield v,'controlled enable','gate fall charge trial','µs',fall*1e6
        # Open shunt differential fault assumed intercepted by MURS pair.
        per_leg = value('R97000')*.995
        peak = v/(2*per_leg)
        yield v,'shunt opens','worst branch current before cut','A',peak
        yield v,'shunt opens','each input resistor during 12 µs','mJ',peak**2*per_leg*.012
        yield v,'shunt opens','each input resistor sustained','W',peak**2*per_leg
        yield v,'arm','stuck test load each 220 Ω','W',(v/(660*.97))**2*220*1.03
        yield v,'arm','upper test current','mA',v/(660*.97)*1000
        for path, refs in [('post', ('C9679','C9686','C9671')), ('cold', ('C9687',))]:
            c_nf = sum(cap(n) for n in refs)*1.38e9
            yield v,path,'switched local C upper','nF',c_nf
            yield v,path,'remaining including parasitics','nF',1000-c_nf
            yield v,path,'local capacitive current','mA',c_nf*gate_slew/1e6
        for case,extra,leak in [('passive',0,3), ('head bleed trial',250,150),
                                ('hot leakage adverse',0,100)]:
            r_eq = 1/(1/(value('R9682')*1.03) + 1/(137200*1.005) +
                      (1/extra if extra else 0))
            end = leak*1e-6*r_eq
            yield v,case,'terminal asymptote','mV',end*1000
            # Dynamic bleed is a current-limited element. Never apply a
            # 200-ohm slope across a pack. The 1 mA minimum above 0.25 V
            # and 250 ohms below it are a proposed qualification curve.
            if extra:
                passive = 1/(1/r_eq-1/extra)
                high = (leak*1e-6-.001)*passive
                first = .001*passive*log((v-high)/(.25-high))
            else:
                first = 0
            yield v,case,'1 µF to 40 mV with stated leakage','ms',(
                first+.001*r_eq*log(((.25 if extra else v)-end)/(.040-end))
                if end < .040 else 'never')


def proof():
    # Near zero the two OPA2333 channels raise differential gain without
    # needing an absolute midscale reference. LIVE bypasses that stage.
    # ±1.3 mV input-referred residual is an acceptance limit, not warranted.
    assert value('R97314') == value('R97316')
    for mode in ('quiet','live'):
        results = []
        net = 97306 if mode=='quiet' else 97310
        r1,r2 = (value('R'+str(net+i)) for i in (0,1))
        for s,cm,r,pull,top,low,gain,rf,rg,d in product(
                (4.75,5.25), (1.39,1.49), range_of(r1), range_of(r2),
                range_of(2*value('R97300')), range_of(value('R97302')/2),
                range_of(2,.0075),range_of(value('R97314')),range_of(value('R97315')),
                (-1,1)):
            k = r/(r+pull)
            a = (1+2*rf/rg) if mode=='quiet' else 1
            # Solve Vdiff < k (VCC – Vcm + Vdiff/2) + Vos. 4.6 mV
            # includes comparator CMRR, bias, common mode shift and supply.
            window = ((s-cm)*k + d*.0046)/(1-.5*k)
            results.append((window/a/gain + d*.0013)*(1+top/low))
        yield mode, min(results), max(results)


def pins():
    # Independent 68.1k + 68.1k above 2k || 2k, modeled drive/leakage
    # ±10 µA even when unpowered. Open top / short bottom => false zero.
    # The negative sign is checked against the AVR's tighter lower bound.
    for channel,number in [('PA4',97050),('PA5',97054),('AMC_INP',97300)]:
        r = [value('R'+str(number+k)) for k in range(4)]
        assert r == [68100,68100,2000,2000]
        for name,rt,rb in [('normal',2,.5),('top short',1,.5),('bottom open',2,1),
                           ('top open',None,.5),('bottom short',2,0)]:
            for line in (24,29.2,31.5,53.3,63,65):
                top = r[0]*.995*rt if rt else float('inf')
                bottom = r[2]*1.005*rb
                high = (line/top + 10e-6)/(1/top+1/bottom) if rb else 0.
                # Worst possible post-fed current into an ideal pin at zero.
                injection = line/top
                yield channel,name,line,high,injection*1e3,(
                    'pin limit' if high>.5 else 'stuck zero' if not rb or not rt else 'conditional')


def shutdown():
    # Upper envelope once BGOOD falls. Both REF35 enables go low and the
    # outputs go high impedance. Bound disable latency and BREF dV/dt, rather
    # than assuming instant shutdown of the references. Check analog OR loads.
    for name,ref,r1,r2 in [('REF3','C9684','R9688','R9689'),('W_REF','C9692','R9686','R9687')]:
        load = (value(r1)+value(r2))*1.005
        cr = cap(ref)*1.38
        assert 1e-7 <= cr <= 1e-5
        for case,bulk,ma,delay,inject in [('screen',24,50,200,50),
                                           ('lost bulk',12,50,200,50),
                                           ('excess injection',24,50,200,180),
                                           ('late disable',24,50,600,50),
                                           ('direct fault',24,1000,200,50)]:
            # Start at 10% overdrive on lowest threshold. 50 µs reset
            # maximum under the data sheet step, 150 µs additional trial.
            v0 = 4.63*.98*.90
            dv_ms = ma/bulk
            time_ms = v0/dv_ms
            tail = inject*1e-6*load
            def vref(t):
                return tail + (3.049-tail)*exp(-max(0.,t-delay/1000)/(1000*cr*load))
            # Difference after enable removal is convex until BREF reaches
            # zero. Only the first endpoint or the final residual can peak.
            at_off = min(time_ms, delay/1000)
            worst = max(vref(at_off)-(v0-at_off*dv_ms),vref(time_ms))
            yield name,case,bulk,ma,delay,inject,dv_ms,time_ms,cr*load*1e6,worst,(
                'conditional' if worst<.3 else 'pin limit')


def timer_faults():
    # There are no common SET/DIV pins. A defective channel gets no credit
    # for any controlled level, including inverted DIV polarity and idle high.
    times = {r[0]:r[-1] for r in gates()}
    pilots = {'U97205','U97202'}
    holds = {'U97201','U97203'}
    for ref in sorted(times):
        faults = ['SET open','SET short','DIV open','DIV short low','DIV short high',
                  'OUT held high','OUT held low']
        if ref=='U97202':
            faults = ['SET0 or SET1 open','SET link to supply','WD-EN low','WDO stuck open','WDO low']
        for fault in faults:
            alive = set(times)-{ref}
            yield ref, fault, min(times[n] for n in alive & pilots)*1e3, min(
                times[n] for n in alive & holds), 'other channel bound'
    for fault in ('pilot static low','pilot static high','key return open','controller stopped'):
        yield 'PILOT',fault, times['U97205']*1e3,times['U97201'],'last edge plus expiry'
    for fault in ('pilot bridged to TICK','false external pulse train','both SET paths open'):
        yield 'PILOT',fault,'unbounded','unbounded' if fault.startswith('both') else times[
            'U97201'],'independent veto required'


def px_levels():
    # Common P2 ground offset trial, both directions. Ranges use the
    # receiver supply range, independently of the sender. Unequal shutdown
    # requires IOFF. Powered input limits also constrain ground displacement.
    for link in ('PX1 PX2', 'PX3 PX4'):
        for shift in (0,.1,.25,.6):
            outward = link=='PX1 PX2'
            drop = .4 if outward else .1
            high_min = 2 if outward else .7*5.25
            low_max = .8 if outward else .3*4.75
            # Include 5 µA input and 10 µA leakage allocation on the wire.
            series = value('R97340' if outward else 'R97352')*1.03
            load = value('R97350' if outward else 'R97342')
            current = (5.25+shift)/(load*.97)+15e-6
            high = 4.75-drop-shift-current*series
            low = drop+shift+current*series
            # Sign-changing P2 offset can take an unloaded low below
            # receiver ground, even if the logic margin is positive.
            yield link,shift,current*1e6,high-high_min,low_max-low,(
                'bounds exceeded' if high<high_min or low>low_max or shift>.25 or
                (not outward and current>.0001) else
                'qualify undershoot' if shift else 'conditional')


def bias():
    # Explicit allocations include assumed ceilings where a maximum is absent.
    for name, ma, basis in [
        ('U97000 U97001',6.4,'2 × 3.2 mA zero-differential maximum'),
        ('U97320 input',6.4,'5 V 10 Mbps or DC high envelope'),
        ('U97200',10.,'allocation incl ADC and I/O vs 4.9 mA active typical'),
        ('U9673 U9676 loads',4.7,'fast 22R/2k bleeds and all reference loads'),
        ('U97002 U9675 U9674 U97210 U97211 U97201-05',1.5,'allocation for quiescent and timing load'),
        ('R9691',1.2,'rail discharge at 5.1 V'),
        ('H identity loop',5.3,'680 Ω split. 5.1 V with 3% negative tolerance'),
        ('ARM and two homes or PRESS',3.7,'up to three 4.32k pulls'),
        ('other logic and pull loads',4.5,'including ENs and HEALTH low'),
    ]:
        yield 'BREF',name,ma,basis
    for name, ma, basis in [
        ('U97300',41.,'integrated isolated bias no external load'),
        ('U97320 output',6.4,'5 V 10 Mbps or DC high envelope'),
        ('U97310 U97311 U97312 U97322-24 U97326 U97327',1.8,'logic and overload current trial'),
        ('R97317 R97318 R97319',1.7,'three 10k low at 5.25 V'),
        ('comparator and line loads',1.8,'including 22k line defaults and PX'),
    ]:
        yield 'V5',name,ma,basis
    yield 'CTRL_3V3','U97325',.2,'head pressure receiver and line loading trial'


def injection():
    # PA4/5 short current through upper arms is a ceiling even if the
    # internal clamp conducts into a dead VDD. Under a direct clamp the rail
    # cannot charge above the driving open-circuit level, or the bleeder
    # voltage due to all other sources. Test a broken-low leg and an open top.
    for case,voltage,source,bias in [('normal',31.5,2,100),
                                  ('first crest',65,2,100),
                                  ('one short',31.5,1,100),
                                  ('excess feed',31.5,2,300)]:
        top = 68100*.995
        low = 1000*1.005
        pin = (voltage/(source*top)+10e-6)/(1/(source*top)+1/low)
        current = voltage/(source*top) + voltage/(2*top)
        rail = max(pin,bias*1e-6*value('R9691')*1.03)
        # Capacitive feed-forward through the upper arms, step from zero.
        # A passive first-order node approaches DC from this initial value.
        instant = voltage*2/(700+2)
        yield case,voltage,bias,current*1e3,pin,instant,rail,(
            'conditional' if rail<.5 and instant<.5 else 'excess feed')


def coupling():
    # Driver-to-P2 displacement current sensitivities, not field limits.
    # Amps = pF × (V/µs) × 1e-6. The assumed additional stray capacitance
    # and rates include a deliberately failed high-slew example.
    for state,pf in [('parked',1.),('one or both seated',5.5)]:
        for stray in (0,10,50):
            for slope in (.08,100,1000):
                ma=(pf+stray)*slope/1000
                yield state,pf,stray,slope,ma,(
                    'above 10 mA' if ma>10 else 'measure peak and aliasing')


def kit():
    for ref,p in parts().items():
        head=p['Sheet']=='TapWitness'
        copies = 1 if head else 3
        unit=int(p['Units_per_head' if head else 'Units_per_station'])
        yield ('Head' if head else 'Station'),ref,p['Candidate_MPN'],copies,unit,unit*copies,p['Status']
    for row in read(DESIGN/'Hardware.csv'):
        copies=1 if row['Scope']=='Head' else 3
        unit=int(row['Units_per_scope'])
        yield row['Scope']+' hardware',row['Ref'],row['Additional_MPN'],copies,unit,unit*copies,'HOLD'
    for row in read(DESIGN/'Key.csv'):
        if row['Key']=='H':
            yield 'H key', 'J9680.'+row['Pin_a']+'-'+row['Pin_b'],row['Candidate_MPN'],3,1,3,'HOLD'


def release_timing():
    # Assume independent ±5% clocks, actual raw fall in the interval ±20
    # ms around the first qualified PRESS-open sample, ≤18 ms reception and
    # 10 ms maximum propagation to M1_CLEAR. Earliest assumes zero latency.
    for case,dwell,timeout,edge in [('screen',320,620,20),('short dwell',250,620,20),
                                    ('long timeout',320,760,20),('late edge',320,620,60)]:
        first = dwell/1.05-edge
        last = timeout/.95+edge+18+10
        early = 265/.95
        late = 750/1.05
        yield case,dwell,timeout,edge,first,last,early,late,(
            'conditional' if first>early and last<late else 'timing refusal')
