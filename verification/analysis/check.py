"""Generate DP1 study tables (default) or recompute and compare them (--check)."""
import argparse
import csv
import io
import math
import os
from pathlib import Path
import re

os.environ['OPENBLAS_NUM_THREADS'] = '1'
import numpy as np
import stage
import bus
import formed
import control
import power
import sampled

HERE = Path(__file__).resolve().parent


def read_board(board):
    text = (HERE.parents[1]/'electronics'/board/(board+'.kicad_pcb')).read_text()
    units = {}
    for raw in text.split('\n\t(footprint ')[1:]:
        r = re.search(r'\(property "Reference" "([^"]*)"', raw)[1]
        value = re.search(r'\(property "Value" "([^"]*)"', raw)[1]
        pins = {}
        for pad in raw.split('\n\t\t(pad ')[1:]:
            net = re.search(r'\(net \d+ "([^"]*)"', pad.split('\n\t\t)')[0])
            if net and pad.split('"')[1].isdigit():
                key = int(pad.split('"')[1])
                label = net[1].removeprefix('/')
                assert pins.setdefault(key, label) == label
        units[r] = (value, pins)
    return units


def check_circuit(p, c):
    def match(board, ref, value, nets=None):
        actual, assignment = board[ref]
        assert actual.startswith(value), (ref, value, actual)
        if nets:
            assert assignment == dict(enumerate(nets.split(), 1)), (ref, nets, assignment)
    match(p,'U501','LM5170QPHPRQ1')
    source = p['U501'][1]
    for pin, net in {1:'CSA2_PROT', 2:'CSB2_PROT', 4:'VINX', 6:'HV_LOCAL',
            8:'RAMP2', 10:'UVLO_D', 11:'COMP2', 13:'SW2', 14:'HB2', 15:'HO2',
            17:'LO2', 20:'LO1', 22:'HO1', 23:'HB1', 24:'SW1', 26:'COMP1',
            27:'NFAULT_D', 28:'RAMP1', 29:'VCCA_D', 30:'IPK',
            35:'CSB_PROT', 36:'CSA_PROT', 37:'IOUT1', 38:'IOUT2', 39:'EN_PWM',
            40:'SYNCIN', 41:'SYNCOUT', 42:'AGND', 43:'EN_PWM', 44:'AGND', 45:'ISETA',
            46:'AGND', 47:'OSC_D', 48:'DT_D', 49:'PGND'}.items():
        assert source[pin] == net, (pin, net, source[pin])
    for k, v in dict(R516='40k2', R517='39k2', R518='76k8', R521='10k', R525='95k3',
                     R570='95k3', C513='1n', C519='1n', C514='22n', R510='24R9',
                     R527='9k09', R627='9k09', C515='10n', C615='10n', R580='WSK2512R0100DEA',
                     C502='APL90A821LH080', R511='3R3', R621='3R3', C512='470n',
                     C612='470n', D511='DFLS1100Q-7', D611='DFLS1100Q-7').items():
        match(p, k, v)
    for j, base, tail in [(1, '5', ''), (2, '6', '2')]:
        match(p, 'R59'+str(j), 'CSS4J-4026K-5L00F', f'L_IN B{j}_K A{j}_K L{j}_IN')
        match(p, f'Q{base}02', 'BSC035N10NS5ATMA1', f'PGND PGND PGND GL{tail} SW{j}')
        match(p, f'Q{base}03', 'BSC035N10NS5ATMA1', f'SW{j} SW{j} SW{j} GH{tail} LEG_H')
        match(p, f'D{base}02', '100 V clamp', f'SW{j} PGND')
        match(p, f'R{base}12', '2R2', f'LO{j} GL{tail}')
        match(p, f'R{base}13', '2R2', f'HO{j} GH{tail}')
        match(p, f'R{base}71', '1R ', f'A{j}_K CSA{tail}_PROT')
        match(p, f'R{base}72', '1R ', f'B{j}_K CSB{tail}_PROT')
        match(p, f'C{base}21', '100n', f'CSA{tail}_PROT CSB{tail}_PROT')
        match(p, f'R{base}28', '61R9', f'COMP{j} COMP_X{tail}')
        match(p, f'C{base}16', '10u', f'COMP_X{tail} AGND')
        match(p, 'C517' if j == 1 else 'C520', '22n', f'COMP{j} AGND')
    match(p, 'D503', 'STPS30100ST', 'LEG_H HV_LOCAL LEG_H')
    match(p, 'D504', 'STPS30100ST', 'HV_LOCAL OUT_AN HV_LOCAL')
    assert {r for r, (_, pads) in p.items() if 'LEG_H' in pads.values()} == {'D503', 'Q503', 'Q603'}
    for r in range(504, 510):
        match(p, 'C'+str(r), '2u2', 'HV_LOCAL PGND')
    match(p, 'R610', '10k 0.1%', 'ISETA AGND')
    match(p, 'R611', '9k53', 'CMD_A ISETA')
    match(p, 'C601', '220p', 'ISETA AGND')
    match(c, 'R609', '100R', 'CMD_BUF CMD_A')
    match(c, 'R501', 'CSS4J-4026K-5L00F', 'LV_FAST CSB1 CSA1 L_IN')
    match(c, 'R8210', '1R ', 'LV_FAST TRIP_P')
    match(c, 'R8211', '1R ', 'L_IN TRIP_N')
    match(c, 'C8211', '1n ', 'TRIP_P TRIP_N')
    match(c, 'R8212', '11k', 'V3V3 TRIP_REF')
    match(c, 'R8213', '10k', 'TRIP_REF PGND')
    match(c, 'C551', '2u2', 'BOOST_IN PGND')
    assert c['Q561'][1][5] == 'BOOST_IN' and c['Q562'][1][5] == 'LV_FAST'
    assert 'C501' not in c and 'C501' not in p
    for board in (c, p):
        for r, (_, pins) in board.items():
            if r.startswith('C'):
                assert not {'LV_FAST','L_IN','L1_IN','L2_IN'}.intersection(pins.values()), r


def test():
    """Independent algebra and midpoint quadrature controls."""
    # Reproduce TI application study 14 -> 50 and UPS ideal DC counterexample.
    app = stage.pair(14, 50, 4.7, 60)
    assert abs(app[0].hi-40.7234043) < 1e-6
    out = stage.wave(app, True, 200, 2)
    assert abs(out.qpp-36.96) < 1e-6 and abs(out.vpp-223.5) < .1
    dcm = stage.pair(24, 48, 4.7, 10)
    assert abs(dcm[0].hi-15.97872) < 1e-4 and dcm[0].lo == 0
    flat = stage.pair(24, 48, 15, 10)
    assert stage.wave(flat).peak-stage.wave(flat).low < 1e-8
    assert stage.Leg(24, 48, 12, 5).mode == 'BCM'
    for legs in [app, dcm, flat, stage.pair(28, 49.75, 8.1, 10, offset=.333, shift=175,
                                          share=.05, L2=11),
                 sum(bus.sources('mixed', 0, 10, 'slots')[1], ())]:
        n = 160000
        u = (np.arange(n)+.5)/n
        i = np.zeros_like(u)
        h = np.zeros_like(u)
        for x in legs:
            local = (u-x.phase)%1*x.T
            z = np.maximum(0, np.minimum(x.lo+x.v*local/x.L,
                       x.lo+(x.bus-x.v)*(x.span*x.T-local)/x.L))
            i += z
            h += z*(local >= x.on*x.T)
            assert abs(stage.filtered([x], 5, 1, .2)[0]/5-x.hi) < 1e-7
        for high, y in [(False, i), (True, h)]:
            w = stage.wave(legs, high)
            assert abs(w.avg-y.mean()) < .001
            assert abs(w.rms-np.sqrt(np.mean(y*y))) < .002
            assert abs(w.qpp-np.ptp(np.cumsum(y-y.mean())*legs[0].T/n)) < .004
        for k in (1, 2, 6, 9):
            omega = 2j*np.pi*k
            assert abs(np.mean(h*np.exp(-omega*u))-bus.harmonics(legs, np.array([omega]))[0]) < .001
    assert abs(stage.CMD-11.679699) < 1e-6
    assert abs(control.pickup(-1)-49.860588) < 1e-6
    assert power.demand_ma(24000, 450, True) == 12021
    assert power.demand_ma(28000, 450, True) == 10318
    assert abs(power.loaded(24,240,10,False,True)['avg_D503_A']-5) < 1e-6


def write(name, records, check):
    rows = list(records)
    fields = list(dict.fromkeys(key for row in rows for key in row))+['release']
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
    w.writeheader()
    for row in rows:
        values = {}
        for key, x in row.items():
            if isinstance(x, (float, np.floating)):
                assert math.isfinite(x)
                x = f'{float(x):.7f}'.rstrip('0').rstrip('.')
                if x == '-0':
                    x = '0'
            values[key] = x
        w.writerow(values | dict(release='HOLD'))
    file = HERE/(name+'.csv')
    if check:
        expected = list(csv.reader(io.StringIO(file.read_text())))
        actual = list(csv.reader(io.StringIO(f.getvalue())))
        assert len(expected) == len(actual), name
        for n, (old, new) in enumerate(zip(expected, actual), 1):
            assert len(old) == len(new)
            for j, (a, b) in enumerate(zip(old,new)):
                if a != b:
                    try:
                        assert math.isclose(float(a), float(b), rel_tol=5e-7, abs_tol=2e-7)
                    except (ValueError, AssertionError):
                        raise AssertionError((name, n, fields[j], a, b)) from None
    else:
        file.write_text(f.getvalue())
    print(f'{name:16} {len(rows):5} HOLD', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--standalone', action='store_true',
                        help='omit physical PCB pad and formed geometry checks for detached table archives')
    args = parser.parse_args()
    if not args.standalone:
        p, c = read_board('Power'), read_board('Control')
        check_circuit(p, c)
        formed.validate(HERE.parents[1]/'mechanical/reports')
        for ref, pin, wrong in [('U501', 29, 'AGND'), ('U501', 43, 'AGND'),
                                ('R592', 2, 'A2_K'), ('C504', 1, 'LEG_H')]:
            before = p[ref][1][pin]
            p[ref][1][pin] = wrong
            try:
                check_circuit(p, c)
            except AssertionError:
                p[ref][1][pin] = before
            else:
                raise ValueError('missed injected fault', ref, pin)
        print('PCB pins and four negative controls pass')
    test()
    print('Known cases, exact charge, 160k-point integration and harmonics pass')
    tables = dict(Waveforms=stage.operating, Corners=stage.mismatch, Thermal=power.thermal, FormedLoss=power.formed,
                  Command=control.command, Transfer=control.transfer, Loop=control.loops,
                  Sampled=sampled.cases, Timing=control.timing, Strap=formed.straps,
                  Failure=control.failure, Arrest=control.trip_budget, Loss=control.removal,
                  Removal=control.rejection, Equal=power.equal, Shared=bus.shared,
                  Reservoir=bus.remedies, Mixed=power.mixed)
    for name, generator in tables.items():
        write(name, generator(), args.check)


if __name__ == '__main__':
    main()
