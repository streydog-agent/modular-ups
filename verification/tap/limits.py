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
    return {r['Ref']: r for r in read(DESIGN / 'Parts.csv')}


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
    for ref, code in [('U97201', 7), ('U97205', 4)]:
        start = 97711 if code == 7 else 97715
        ohms, top, bot = (value('R'+str(n)) for n in range(start, start+3))
        frac = [b/(t+b) for t,b in product(range_of(top),range_of(bot))]
        assert max(abs(f - (code+.5)/16) for f in frac) < .015
        duration = ohms / 50000 * 8**code / 1e6
        # ±3% IC + SET and explicit remaining layout, ageing and jitter allowance.
        yield ref, code, min(frac), max(frac), duration, duration*.96, duration*1.04


def paths():
    # Common includes the external fuse, cable and jaw allocation. Test a higher
    # hot multiple explicitly, without normalizing it back into the trial.
    for mult in (1.8, 2.0):
        for current in (5.2452, 8.0792, 11.093074, 12.231, 15):
            fet = 3.5 * mult
            pair = fet + max(fet, 13.4/current)
            common = 14.5 + 5.8 + 2*1.035 + pair
            # 4 PP15/45 mating interfaces in the dock + mechanical two-pole break.
            # 6 mΩ hot acceptance target, 3 mΩ cold copper, hot head carrier.
            cold = (common + 5.05*2 + pair + 5*1.0135 + 6 + 3 + 6*fet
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
        'Solder SPDT': (13,6), 'Finger proof': (24.6,15.8), 'Carriage': (51.2,15.8),
    }
    return sizes


def area():
    sizes = boxes()
    body = {'Solder SPDT', 'Finger proof', 'Carriage'}
    for k,n in sorted(Counter(p['Package'] for p in parts().values()).items()):
        x,y = sizes[k]
        yield ('Body' if k in body else 'PCB'), k, n, x, y, n*x*y


def placement():
    """What can physically move, contingent on a new handoff proof."""
    groups = {}
    for ref, p in parts().items():
        if ref in ('F9671', 'F9673'):
            group = 'two inline fuses'
        elif ref == 'J9680':
            group = 'captive plug header'
        elif ref[0] in 'KJS':
            group = 'mechanical'
        elif 97300 <= int(ref[1:]) <= 97322 and int(ref[1:]) not in (97320,97321):
            group = 'dock monitor'
        elif p['Sheet'] == 'StartTap' and (ref in {
                'U9670','U9671','Q9671','Q9672','Q9673','Q9674','R9670','R9672','D9671',
                'C9670','C9671','C9680','C9681','C9690','C9691','R9678','R9679','R9680','R9681',
                'R9682'} or int(ref[1:]) > 10000):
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


def attach():
    # Positive-plate step into C9670 through the first body diode.
    # First half-cycle only, ideal diode and linear series R,L,C with no TVS.
    for v, c_nf, l_uh, r_mohm in product((14.6,29.2,31.5), (220,286), (.01,.1,1), (0,35,150)):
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
    for v in (14.6,29.2,31.5):
        # 1.3 µF upper trial at full bias, 10 ohm nominal minus 3%.
        cin = 1.3e-6
        r = 9.7
        yield v,'bias input','C9683 initial current','A',v/r
        yield v,'bias input','C9683 exponential i²t','A²s',cin*v*v/(2*r)
        yield v,'bias input','R9683 charge energy','mJ',cin*v*v*500
        yield v,'bias input','R9683 peak power','W',v*v/r
        # TI LM7480-Q1 §9.3.2. The four charge estimates are assumptions
        # for layout qualification, not guaranteed time bounds.
        gate_slew = 75e-6/.95e-9
        max_i = gate_slew*1e-6 + .100
        t = (120e-9 + 1.05e-9*(v+14.5))/(39e-6-14.5e-6)
        fall = (120e-9 + 1.05e-9*(v+14.5))/(.168-(v+14.5)/970)
        yield v,'controlled enable','fast slope','V/ms',gate_slew/1000
        yield v,'controlled enable','1 µF with 100 mA input','A',max_i
        yield v,'controlled enable','hot switch rectangular energy','mJ',t*v*max_i*1000
        yield v,'controlled enable','full charge trial','ms',t*1000
        yield v,'controlled enable','gate fall charge trial','µs',fall*1e6
        # Open shunt differential fault assumed intercepted by MURS pair.
        per_leg = value('R97000')*.995
        peak = v/(2*per_leg)
        yield v,'shunt opens','worst branch current before cut','A',peak
        yield v,'shunt opens','each input resistor during 12 µs','mJ',peak**2*per_leg*.012
        yield v,'shunt opens','each input resistor sustained','W',peak**2*per_leg
        yield v,'arm','stuck test load each 220 Ω','W',(v/(660*.97))**2*220*1.03
        yield v,'arm','upper test current','mA',v/(660*.97)*1000
        yield v,'off','dock differential upper RC to 80 mV','ms',1e-3*1.03*log(v/.080)/(1/22000 + 1/40000)


def proof():
    # Differential thresholds vs true residual at the isolated dock.
    # Include opposed 3% resistor signs on both coarse networks, AMC output
    # common mode, allowed ADC offset, and an additional monitor error.
    electrical = []
    for s, cm, r, pull, top, low, gain, direction in product(
            (4.75,5.25), (1.39,1.49), range_of(10000,.03), range_of(2740000,.03),
            range_of(39000,.03), range_of(1000,.03), range_of(2,.0075), (-1,1)):
        # Comparator offset 2 mV + 1.6 mV CMR + 0.9 mV for bias, supply, output
        # impedance and layout. Solve D < (s - cm + D/2) * k + error.
        k = r/(r+pull)
        window = ((s-cm)*k + direction*.0045)/(1-.5*k)
        electrical.append((window/gain + direction*.0009) * (1+top/low))
    return min(electrical), max(electrical)


def bias():
    # Explicit allocations include assumed ceilings where a maximum is absent.
    for name, ma, basis in [
        ('U97000 U97001',6.4,'2 × 3.2 mA zero-differential maximum'),
        ('U97320 input',6.4,'5 V 10 Mbps or DC high envelope'),
        ('U97200',10.,'allocation incl ADC and I/O vs 4.9 mA active typical'),
        ('U9673 U9676 loads',2.,'allocation incl datum dividers'),
        ('U97002 U9675 U9674 U97210 U97211 U97201 U97205',1.,'allocation for quiescent and timing load'),
        ('H identity loop',5.3,'680 Ω split. 5.1 V with 3% negative tolerance'),
        ('ARM and two homes or PRESS',3.7,'up to three 4.32k pulls'),
        ('other logic and pull loads',4.5,'including ENs and HEALTH low'),
    ]:
        yield 'BREF',name,ma,basis
    for name, ma, basis in [
        ('U97300',41.,'integrated isolated bias no external load'),
        ('U97320 output',6.4,'5 V 10 Mbps or DC high envelope'),
        ('U97310 U97311 U97322',.6,'allocation for quiescent and logic'),
        ('R97303 R97304 R97305',1.7,'three 10k low at 5.25 V'),
        ('comparator and line loads',1.3,'including 22k line defaults'),
    ]:
        yield 'V5',name,ma,basis
