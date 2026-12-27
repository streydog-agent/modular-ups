"""Conditional local protection calculations for the #98 drawing. No release limits."""
import math


def screen():
    # SI units. Three excursions are sensitivities, not part qualifications.
    # TI LM4040A30I §6.11. Input bias includes the divider and R7808.
    top, bottom, series = 319e3, 20e3, 1e3
    nom = 3*(1 + top/bottom)
    assert math.isclose(nom, 50.85)
    def pickup(direction, drift):
        a = top * (1 + direction*drift)
        b = bottom * (1 - direction*drift)
        error = .022 + .0011 + .004 + .0012 + 5e-9 * (series*1.01 + a*b/(a+b))
        return (3 + direction*error) * (1 + a/b)
    for label, ppm in [('initial_ratio', 0), ('opposed_25ppm', 25), ('opposed_50ppm', 50)]:
        drift = .001 + 65*ppm*1e-6
        low, high = [pickup(d, drift) for d in (-1,1)]
        yield label, low, high, 'V', 'Static crossing, full reference and comparator screen'
    # Reject the previous 51.30 V late assumption even before adding offset.
    assert 3.022 * (1 + top*1.001/(bottom*.999)) > 51.30
    assert pickup(-1,.002625) > 50.10 and 51.58 < pickup(1,.002625) < 51.60
    assert pickup(-1,.00425) < 50.10
    # Shunt bias at a provisional 4.50–5.25 V, not an admission window.
    iz_lo = (4.50-3.0231)/10100 - 5e-9
    iz_hi = (5.25-2.9769)/9900 + 5e-9
    assert 82e-6 < iz_lo < iz_hi < 1e-3
    yield 'reference_bias', iz_lo*1e6, iz_hi*1e6, 'uA', 'R7811, 4.50 to 5.25 V'
    # Ignore parasitics. Compensate a 100 pF top arm with 1595 pF low.
    fractions = [100*(1+s*.05)/(100*(1+s*.05)+1591*(1-s*.05)) for s in (-1,1)]
    yield 'fast_divider', *fractions, 'V/V', 'Instantaneous capacitive division before R7808'
    yield 'tap_edge', *(v*95/.99 for v in fractions), 'mA', '95 V step, ideal dead clamp, 990 ohm'
    inj = 95/(top*(1-.002625))
    yield 'floating_5V', 0., inj*1010, 'V', 'Divider only, all DC current into R7810, no other injection'
    # An open local feed with only R7810 drawing current.
    yield '5V_fall', *(1e6*1000*200e-9*math.log(5/v) for v in (4.65*1.02,4.65*.98)), 'us', 'Nominal RC to SENSE, excludes reset delay'
    yield 'enable', *(v/(1+1e3*(1/10e3+2/100e3)) for v in (3.,3.3)), 'V', 'Ideal Control driver, nominal two 100k sinks and R607'
    yield 'block_bias', *(1e3*v*v/2200 for v in (10.62,11.025)), 'mW', 'R7806 enabled, neglect Q7803 voltage'
    yield 'gate_fall', *(1e6*(10e3/1.1)*50e-12*math.log((5/1.1)/v) for v in (1.5,.5)), 'us', 'Q7803 gate RC only, ignore parallel supervisor'
    yield 'bank_energy', *(.5*(820+112+6*2.2+.01)*1e-6*v*v for v in (50.1,52.5)), 'J', 'Nominal nameplates, HV_LOCAL and linked C502'


if __name__ == '__main__':
    for label, lo, hi, units, subject in screen():
        print(f'{label:18s} {lo:10.6f} .. {hi:10.6f} {units:5s} {subject}')
