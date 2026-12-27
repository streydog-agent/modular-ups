"""Checks on the KiCad force paths, before any software timing assumptions.

Switch fixtures connect ideal drain/source channels and directed body diodes.
They do not model sensor leakage, breakdown, inductance, the boost path or
conduction through an unimplemented function. No hardware permission.
"""
from collections import defaultdict
from itertools import product
from typing import NamedTuple


class State(NamedTuple):
    cold_positive: int
    cold_negative: int
    bus_positive: int
    bus_negative: int
    cold_path: str
    bus_path: str
    short_hazard: str
    disposition: str


def map_paths(pins):
    nets = {k: p.net.lstrip('/') for k, p in pins.items()}

    def connected(source, target, enabled, short=None):
        arcs = defaultdict(set)

        def add(a, b, reverse=True):
            arcs[nets[a]].add(nets[b])
            if reverse:
                arcs[nets[b]].add(nets[a])

        # J91005 seated on J9671, both tap enables admitted and both limit FETs on. All raw connections
        # remain within one station and its own two isolated head leads.
        for ref, a, b in [('R9670', 1, 3), ('R9672', 1, 3), ('F9671', 1, 2),
                          ('R91101', 1, 2), ('R91106', 1, 2),
                          ('F2101', 1, 2), ('R2101', 1, 3), ('F2501', 1, 2),
                          ('K2501', 11, 14), ('R2501', 1, 3), ('R91206', 1, 2),
                          ('Q91109', 2, 3), ('Q91209', 2, 3)]:
            add(f'{ref}.{a}', f'{ref}.{b}')
        for n in '12':
            add('J9671.' + n, 'J91005.' + n)
        for n in (9671, 9672, 9673, 9674):
            add(f'Q{n}.1', f'Q{n}.5')
        for closed, pair in zip(enabled, [91101, 91103, 91201, 91203]):
            for n in (pair, pair + 1):
                add(f'Q{n}.1', f'Q{n}.5', bool(closed or n == short))
        seen = set()
        work = [nets[source]]
        while work:
            e = work.pop()
            if e not in seen:
                seen.add(e)
                work.extend(arcs[e])
        return nets[target] in seen

    force = ['J101.1', 'J101.2', 'J9106.P1', 'NT91001.1']
    primary = ['U91001.1', 'U91001.3'] * 2
    gap = (0, 0, 0, 0)
    # A single short may defeat one direction of blocking. Challenge all
    # eight positions. Isolated off proof must detect this before any make.
    for i, n in enumerate((91101, 91103, 91201, 91203)):
        a, b = force[i], primary[i]
        for short, expected in [(n, True), (n + 1, False)]:
            assert connected(a, b, gap, short) == expected
            assert connected(b, a, gap, short) != expected

    def status(pair):
        return {(0, 0): 'open', (1, 0): 'positive only', (0, 1): 'negative only',
                (1, 1): 'connected'}[pair]

    for state in product((0, 1), repeat=4):
        for i, (a, b) in enumerate(zip(force, primary)):
            assert connected(a, b, state) == connected(b, a, state) == bool(state[i])
        between = [connected(force[i], force[i+2], state) for i in (0, 1)]
        assert between == [bool(state[i] and state[i+2]) for i in (0, 1)]
        label = ' and '.join(n for n, on in zip(['joined positives', 'joined returns'], between) if on)
        mode = {(1, 1, 0, 0): 'cold', gap: 'break', (0, 0, 1, 1): 'bus'}.get(state, 'reject')
        yield State(*state, status(state[:2]), status(state[2:]), label or '-', mode)


class Window(NamedTuple):
    screen: str
    minimum: str
    maximum: str
    unit: str
    qualification: str


def cold_limits(pins):
    """TI SNVS452G §7.5 and §9.2, values matched to the exported divider."""
    def component(ref):
        return pins[ref + '.1'].value
    for ref, value in [('R91103', '27k4'), ('R91104', '10k0'), ('R91107', '124k'),
                       ('R91108', '10k0'), ('R91002', '7k5'), ('R91003', '3k3')]:
        assert component(ref) == value

    def report(name, values, unit, note):
        return Window(name, f'{min(values):.6f}', f'{max(values):.6f}', unit, note)

    # Bound comparator input bias in both directions. Relative tolerance is
    # the effective envelope and must include temperature and aging.
    for label, top, hys in [('UV rising', 27400, (12, 30)), ('UV falling', 27400, (0,)),
                            ('OV rising', 124000, (0,)), ('OV falling', 124000, (-30, -12))]:
        threshold = (2.45, 2.55) if label.startswith('UV') else (2.4, 2.6)
        corners = [v * (1 + top * rt / (10000 * rb)) + top * rt * (i + bias) * 1e-6
                   for v, rt, rb, i, bias in product(threshold, (.997, 1.003),
                                                     (.997, 1.003), hys, (-1, 1))]
        if label == 'UV rising':
            assert max(corners) < 11
        if label == 'OV rising':
            assert min(corners) > 31.5
        yield report(label, corners, 'V', 'LM5069 at J91005 only. S4 key and independent guard impose the battery profile.')
    assert component('C91101') == '22n / C0G 50V'
    t = [22e-9 * m * v / (i * 1e-6) * 1e3
         for m, v, i in product((.9, 1.1), (3.76, 4.16), (3, 8))]
    yield report('Insertion', t, 'ms', 'Add gate ramp before the separate precharge dwell.')
    f = [22e-9 * m * v / (i * 1e-6) * 1e3
         for m, v, i in product((.9, 1.1), (3.76, 4.16), (51, 120))]
    yield report('Fault timer', f, 'ms', 'Time to comparator only. Add gate removal and current decay.')
    limits = [v / (5.6 * m) for v, m in product((48.5, 61.5), (.99, 1.01))]
    yield report('DC current limit', limits, 'A', 'Check response and current overshoot separately.')
    yield report('Circuit breaker', [v / (5.6 * m) for v, m in product((80, 130), (.99, 1.01))],
                 'A', 'Challenge the fuse and MOSFET. No assumed interruption time.')
