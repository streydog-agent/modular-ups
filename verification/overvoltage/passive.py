"""#46 isolated local load rejection, zero dump current. Offline HOLD only."""
from argparse import ArgumentParser
from csv import DictReader
from dataclasses import replace
from math import ceil
from pathlib import Path
import sys

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import minimize_scalar

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'outer-loop'))
from records import row, verify
from drive import Fault, branches, replay
from alternatives import alternatives


def read(name):
    with (HERE / name).open() as f:
        return list(DictReader(f))


def imposed(p, tau, duration, threshold, edge=False):
    """Integrate up to the veto while the incoming current is prescribed."""
    # While winding injection is imposed, differentiate KCL to get HV_LOCAL.
    # Evolve the OVPA signal referred back to VINX, assuming VINX = VIN.
    c, esr, l = np.array(branches(p)[:1 + bool(p.links) + p.gyc]).T
    n = len(c)

    def voltage(t, y):
        i, vc = y[:n], y[n:2*n]
        x = min(1., t / p.slope)
        di = (p.phase + p.other) * 6*x*(1-x) / p.slope
        u = (di + np.sum((vc + esr*i) / l)) / np.sum(1/l)
        return u

    def slope(t, y):
        i, vc = y[:n], y[n:2*n]
        u = voltage(t, y)
        return np.r_[(u - vc - esr*i) / l, i / c, (u - y[-1]) / tau]

    def hit(t, y):
        return (voltage(t, y) if edge else y[-1]) - threshold

    def limit(t, y):
        return voltage(t, y) - 52.50

    y0 = np.r_[np.zeros(n), np.full(n + 1, p.top)]
    sol = solve_ivp(slope, (0., duration), y0, method='DOP853',
                    max_step=p.slope / 64 if edge else .05, dense_output=edge,
                    rtol=1e-10, atol=1e-11, events=(hit, limit))
    assert sol.success and abs(sum(sol.y[:n, -1])-p.phase-p.other) < 1e-5
    if edge:
        peak = minimize_scalar(lambda t: -voltage(t, sol.sol(t)), bounds=(0., p.slope),
                               method='bounded', options={'xatol': 1.e-12})
        assert peak.success
        i = sol.sol(peak.x)[:n]
        assert abs(i[-1] - i[-2]) < 1.e-8  # matched direct hybrids
        return (*sol.t_events, -peak.fun, peak.x*1000, i[0], i[1] if p.links else 0., i[-1])
    return sol.t_events


def native(p, pin, tolerance):
    """First sustained OVPA crossing before shutdown. Time in µs, L in µH."""
    pull = 3000.0  # kΩ, typical only
    r = 68.1 * tolerance
    threshold = pin * (1 + pull / r)
    tau = 0.022 * pull * r / (pull + r)  # C525, 22 pF
    hits, _ = imposed(p, tau, 25., threshold)
    # Check that the crossing persists through the typical glitch filter.
    assert len(hits) <= 1
    crossing = float(hits[0]) if len(hits) else ''
    # Gate.csv 120.35 ns example, rounded up to the 2 ns mesh.
    veto = ceil((crossing + 5. + .12035) * 500) / 500 if len(hits) else 25.
    return replace(p, off=min(veto, 25.)), (threshold, tau, crossing)


def cases():
    base = Fault(dumps=0, off=1., top=50.91)
    tests = []
    timing = {}
    for name, amp, v in [('original', 15., 50.91), ('raised', 25.22, 50.91),
                         ('nominal', 25.22, 53.39)]:
        for k in (2, 1, 0):
            tests.append(replace(base, name=name, links=k, phase=amp, other=amp, top=v))
    late = tests[-1]
    tests += [replace(late, name='delay', off=t) for t in (2., 5.)]
    tests += [replace(late, name='fast', slope=.010, neck=.001, links=k) for k in (2, 0)]
    for a in (15., 25.22):
        p = replace(base, phase=a, other=a)
        tests += [replace(p, name='edge_end', off=.050),
                  replace(p, name='one_phase', other=0.),
                  replace(p, name='one_G', gyc=1),
                  replace(p, name='no_G', gyc=0),
                  replace(p, name='weak_X', x7r=3.),
                  replace(p, name='missed', off=25.)]
    tests.append(replace(base, name='sum17', other=2.))
    for k in (2, 0):
        for corner, pin, tol in [('low', 1.15, 1.001), ('typ', 1.185, 1.), ('high', 1.22, .999)]:
            p, trace = native(replace(late, name='OVPA_'+corner, links=k, top=50.10), pin, tol)
            timing[len(tests)] = trace
            tests.append(p)
    # #7 independent IPK delay stress, already included in the imposed crest.
    pickup = float(read('../outer-loop/Peak.csv')[-1]['peak_A'])
    assert abs(pickup - 25.2196417) < 1.e-6
    for L in (11., 8.1):
        a = pickup + .750 * base.post / L
        for k in (2, 0):
            p = replace(base, name='IPK_delay', L=L, phase=a, other=a, links=k)
            tests += [p, replace(p, name='IPK_fast', slope=.010, neck=.001)]
            p, trace = native(replace(p, name='IPK_OVPA_high', top=50.10), 1.22, .999)
            timing[len(tests)] = trace
            tests.append(p)
    # A 100 kHz half-period of preceding diode conduction at fixed Vlocal.
    # Only the launch into the now isolated receiver remains simultaneous.
    for k in (2, 0):
        other = late.phase - (base.top - base.post)*5. / base.L
        tests.append(replace(base, name='stagger_proxy', phase=late.phase, other=other, links=k))
        # #6 Pulse.csv IPK_slow, 9 µH / 0.8 bias scale. Couple the highest
        # crest to a separately imposed high L, not a physical L(i) trace.
        tests.append(replace(base, name='mixed', phase=28.466034, other=28.466034, links=k))
    # Single-guard proposal. Impose pickup at t=0, including a failed sum path.
    for k in (2, 0):
        for trip in (50.85, 51.30):
            for a, b in ((15., 2.), (15., 15.), (25.22, 25.22), (27.367369, 27.367369)):
                for delay in (.2, 1., 5.) if trip == 51.30 else (1.,):
                    timing[len(tests)] = (trip, '', 0.)
                    tests.append(replace(base, name='guard', top=trip, phase=a,
                                         other=b, off=delay, links=k))
        # Rounded-up static late case for the new LM4040 guard. 3 and 5 us
        # are sensitivity cases including EN/nFAULT filtering, not bounds.
        for a, b in ((15., 2.), (15., 15.), (25.22, 25.22), (27.367369, 27.367369)):
            for delay in (3., 5.):
                timing[len(tests)] = (51.60, '', 0.)
                tests.append(replace(base, name='guard_late', top=51.60, phase=a,
                                     other=b, off=delay, links=k))
        # Separate first-edge test. Even an ideal pickup can see only the
        # crossing, never the future peak. No credit for a real latch at 10 ns.
        for a, neck in ((15., .001), (25.22, 0.), (25.22, .001), (27.367369, .001)):
            p = replace(base, name='guard_edge', top=50.10, phase=a, other=a,
                        slope=.010, neck=neck, links=k)
            hits, limits, *crest = imposed(p, 1., p.slope, 51.30, edge=True)
            assert len(hits) == 2 and len(limits) == 2
            timing[len(tests)] = (51.30, '', hits[0], limits[0]*1000, np.diff(limits)[0]*1000, *crest)
            tests.append(replace(p, off=ceil((hits[0]+.2)*500)/500))
    return tests, timing


def solve():
    prior = [r for r in read('Alternatives.csv') if 423 <= int(r['case']) <= 442]
    reference = alternatives()[:20]
    tests, timing = cases()
    fine, _ = replay(fine=True, tests=tests + reference)
    coarse, _ = replay(tests=tests)
    assert len(prior) == len(reference) == 20
    for a, b in zip(fine[len(tests):], prior):
        assert a['name'] == b['name'] and a['dumps'] == 0
        assert abs(a['peak_V'] - float(b['peak_V'])) < .002
    expected = [52.01, 52.02, 53.09, 52.76, 52.78, 56.10, 55.24, 55.26,
                58.19, 58.82, 60.74, 62.71, 62.91]
    for a, v in zip(fine, expected):
        assert abs(a['peak_V'] - v) < .005
    results = []
    for j, (p, a, b) in enumerate(zip(tests, fine, coarse)):
        assert a['dump_mJ'] == 0 and p.dumps == 0
        change = abs(a['peak_V'] - b['peak_V'])
        assert change < .015, (p.name, change)
        trip, tau, hit, *edge = timing.get(j, ('', '', ''))
        first_limit, above, vpk, tpk, ix, ib, ig = edge or ('',)*7
        if edge:
            assert a['peak_V'] + .002 > vpk > 52.50
            assert hit*1000 < first_limit < tpk < first_limit + above < 10.
        effective = sum(c for c, _, _ in branches(p))
        room = .0005*effective*(52.50**2 - p.top**2)
        results.append(row(case=p.name, links=p.links, hybrids=p.gyc, X_uF=p.x7r,
            X_added_nH=p.neck*1000, edge_ns=p.slope*1000, start_V=p.top,
            leg1_A=p.phase, leg2_A=p.other, L_uH=p.L, trip_V=trip, tau_us=tau,
            hit_us=hit, off_us=p.off if p.off < 25 else 'none_in_25us',
            edge_limit_ns=first_limit, edge_above_ns=above,
            edge_peak_V=vpk, edge_peak_ns=tpk, edge_X_A=ix, edge_bulk_A=ib, edge_each_G_A=ig,
            peak_V=a['peak_V'], peak_us=a['peak_us'], margin_to_52p50_V=52.50-a['peak_V'],
            mesh_delta_V=change, last10mA_us=a['last10mA_us'], end_A=a['last_A'],
            fw_entry_mJ=a['fw_entry_mJ'], pack_tail_mJ=a['pack_tail_mJ'],
            ideal_room_mJ=room, local_mJ=a['into_local_mJ'], ESR_mJ=a['esr_mJ'], hybrid_peak_A=a['peak_G_A'],
            KCL_pA=a['KCL_pA'], error_nJ=a['error_nJ'], fw_error_nJ=a['fw_error_nJ'],
            screen=a['screen']))
    assert all(r['peak_V'] > 52.50 for r in results if r['case'] == 'edge_end')
    return results


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    verify(HERE, {'Passive.csv': solve()}, args.write)
