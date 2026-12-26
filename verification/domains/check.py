"""Rebuild the auxiliary rail budget and fault sensitivities from the interface registers."""
import argparse
from collections import Counter, defaultdict
import csv
import io
from itertools import product
from math import log, pi, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = HERE.parents[1] / 'electronics'
I = E / 'interfaces'


def read(path):
    with path.open(encoding='utf-8', newline='') as source:
        return list(csv.DictReader(source))


parts = {p['Ref']: p for p in read(I / 'Parts.csv')}
nets = defaultdict(dict)
for p in read(I / 'Pins.csv'):
    assert p['Pin'] not in nets[p['Ref']]
    nets[p['Ref']][p['Pin']] = p['Net']
old = {r['Allocation']: r for r in read(HERE.parent / 'thermal/Loads.csv')}


def pins(ref, ordered):
    expected = dict(enumerate(ordered.split(), 1))
    assert nets[ref] == {str(k): v for k, v in expected.items()}, (ref, nets[ref], expected)


def pin(name, expected):
    ref, no = name.split('.')
    assert nets[ref][no] == expected, (name, nets[ref], expected)


def fitted(ref, mpn, count):
    p = parts[ref]
    assert p['MPN'] == mpn and p['Status'] == 'HOLD', p
    assert int(p['Compact_qty']) == count and int(p['Single_qty']) == int(count == 3), p


# Distinct input domains, secondary returns and a downstream endpoint per SCWN03.
# A common return does not imply a shared converter or shared arming authority.
ISLANDS = {
    'HEAD_5V': ('U90004', 'HOLD12', 'HEAD_RET', 'R90024', 'J2204.1'),
    'BUS_5V': ('U90007', 'HOLD12', 'BUS_RET', 'R90027', 'J2101.1'),
    'RUN5_A': ('U90005', 'HOLD12', 'RUN_R_A', 'R90025', 'J2607.1'),
    'RUN5_B': ('U90006', 'HOLD12', 'RUN_R_B', 'R90026', 'J2608.1'),
    'CLK_RAW': ('U3802', 'CLK_DC', 'CLK_R_ISO', 'R90030', 'U3803.1'),
    'BR12': ('U90010', 'HOLD12', 'BUS_RET', 'R90034', 'U5012.1'),
    'MON_RAW': ('U90012', 'HOLD12', 'MON_RET', 'R90037', 'F90007.1'),
    'DOCK12': ('U90015', 'HOLD12', 'DOCK_R', 'R90038', 'U5100.3'),
    'HEALTH12': ('U90021', 'HOLD12', 'HEALTH_R', 'R90060', 'U5120.3'),
    'CUT12_A': ('U90042', 'HOLD12', 'BUS_RET', 'R90090', 'U90001.1'),
    'CUT12_B': ('U90060', 'HOLD12', 'BUS_RET', 'R90104', 'U90002.1'),
    'ISO12': ('U90130', 'TAP12', 'ISO_SRC', 'R90183', 'U90131.5'),
    'OVP5_A': ('U90088', 'OVA12', 'PGND', 'R90155', 'J7801.1'),
    'OVP5_B': ('U90091', 'OVB12', 'PGND', 'R90162', 'J7811.1'),
}
# Reservoir, eFuse, upstream, bulk capacitors, 10k bleeders, min current limit, max limit
STORES = {
    'HOLD12': ('U90003', 'HEAD_F', 90009, 6, 90018, 3.96, 4.84),
    'TAP12': ('U90081', 'TAP12_F', 90114, 3, 90127, 1.80, 2.20),
    'OVA12': ('U90082', 'OVA12_F', 90119, 1, 90137, .85, 1.15),
    'OVB12': ('U90083', 'OVB12_F', 90122, 1, 90145, .85, 1.15),
}


def burden(rail):
    if rail in ('OVP5_A', 'OVP5_B'):
        return 75, 'RC2512FR-0775RL'
    if rail in ('BR12', 'CUT12_A', 'CUT12_B', 'ISO12'):
        return 412, 'RC2512FR-07412RL'
    return 4700, 'RC0603FR-074K7L'


def registers():
    """Require actual pin pairs, polarity, omissions, and PCB-side consumers."""
    qty = Counter()
    for p in parts.values():
        qty[p['MPN']] += int(p['Compact_qty'])
    assert (qty['SCWN03A-05'], qty['SCWN03A-12'], qty['UWS-12/4.5-Q12N-C']) == (11, 9, 3)
    assert not any(qty[k] for k in qty if k.startswith('SCW03'))
    assert 'U90135' not in parts and 'U90136' not in parts
    assert not {'TEE12', 'TEE5', 'TEE_REQ'} & {net for obj in nets.values() for net in obj.values()}
    for rail, (ref, feed, rtn, bleed, dest) in ISLANDS.items():
        n = 1 if old[rail]['Domain'] == 'Head' else 3
        fitted(ref, 'SCWN03A-%02d' % int(old[rail]['V']), n)
        fitted(bleed, burden(rail)[1], n)
        assert nets[ref] == {'2': 'AUX_R', '3': 'AUX_R', '9': '-', '11': '-',
                            '14': rail, '16': rtn, '22': feed, '23': feed}, (ref, nets[ref])
        pins(bleed, rail + ' ' + rtn)
        pin(dest, rail)
    protection = {
        'HOLD12': ('F2502', 90011, 'OPEN', 90007),
        'TAP12': ('F90009', 90120, 'RT0603BRD071K65L', 90112),
        'OVA12': ('F90010', 90130, 'RT0603BRD073K32L', 90117),
        'OVB12': ('F90011', 90138, 'RT0603BRD073K32L', 90120),
    }
    for name, (ref, feed, first, n, start, _, _) in STORES.items():
        fuse, r, limit, slew = protection[name]
        pins(fuse, 'AUX12 ' + feed)
        assert parts['R90015']['Description'].startswith('750R 0.1%')
        for offset, mpn in enumerate(('RT0603BRD07750KL', 'RT0603BRD07100KL',
                                      'RT0603BRD07105KL', 'RT0603BRD0710KL', limit,
                                      'RC0603FR-07100RL', 'RC0603FR-0747KL')):
            assert parts[f'R{r+offset}']['MPN'] == mpn
        assert parts[f'C{slew}']['MPN'] == 'GRM188R71H104KA93D'
        pins(f'C{slew}', f'{name}_DV AUX_R')
        pins(f'R{r+4}', f'{name}_ILM AUX_R')
        pins(f'R{r+5}', f'{name}_DVDT {name}_DV')
        pins(f'R{r+6}', f'AUX_R {name}_FL_N')
        fitted(ref, 'TPS259470LRPWR', 1 if name == 'HOLD12' else 3)
        pins(ref, f'{name}_EN {name}_OV - {name}_FL_N {feed} {name} {name}_DVDT AUX_R {name}_ILM -')
        for j in range(n):
            cap = 'C' + str(first+j)
            assert parts[cap]['MPN'] == ('ECA1EHG472' if n > 1 else 'ECA1EHG222')
            pins(cap, name + ' AUX_R')
            bleed = 'R' + str(start+j)
            assert parts[bleed]['MPN'] == 'RC0603FR-0710KL'
            pins(bleed, name + ' AUX_R')
    fitted('U2501', 'iQE48017A120V-001-R', 1)
    fitted('U8107', 'UWS-12/4.5-Q12N-C', 3)
    pins('U8107', 'TAP12 AUX_R AUX_R PGND PGND - RET10 RET10')
    pins('K90011', 'PGND TEE_N RETURN_DRV RETURN_FB')
    pins('D3801', 'CLK_DC CLK_F')
    pins('U90094', 'RET_PG PGND OVPG_A RET_OK SAFE3 OVPG_B')
    pins('U90131', 'SAFE3 ISO_EN VETO_ISO PGND ISO12 ISO_H ISO_L ISO_SRC')
    pins('U90132', 'OVPG_A OVP_A_BUF PGND VETO_ISO SAFE3')
    for i, signal in enumerate(['RET_PG', 'OVPG_A', 'OVPG_B'], 1):
        fitted(f'U9017{i}', 'SN74LVC1G17DBVR', 3)
        pins(f'U9017{i}', f'- {signal}_RAW PGND {signal} SAFE3')
        fitted(f'R9035{i}', 'RC0603FR-07100KL', 3)
        pins(f'R9035{i}', f'{signal}_RAW PGND')
    fitted('U90174', 'SN74LVC1G17DBVR', 3)
    pins('U90174', '- OVP_A PGND OVP_A_BUF SAFE3')
    pins('R90354', 'OVP_A_BUF SAFE3')
    for ref, source, dest in [('U90090', 'OVP_A', 'OVN_A'), ('U90093', 'OVP_B', 'OVN_B'),
                              ('U90105', 'INPUT_LOSS_LOCAL', 'INPUT_LOSS_N')]:
        fitted(ref, 'SN74LVC1G14DBVR', 3)
        pins(ref, f'- {source} PGND {dest} SAFE3')
    pins('R90184', 'OVP_A OVP5_A')
    pins('R90319', 'OVPG_A PGND')
    fitted('R90319', 'RC0603FR-07470RL', 3)
    fitted('R90354', 'RC0603FR-07470RL', 3)
    pins('R90185', 'VETO_ISO SAFE3')
    pins('R90188', 'ISO_REQ ISO_EN')
    pins('R90190', 'ALLOW_A LOCEN')
    for ref in ('R90179', 'R90181', 'R90182', 'R90188', 'R90190', 'R90198'):
        fitted(ref, 'DNP', 0)
    for ref, rail in [('U90008', 'CAN_HEAD'), ('U90011', 'BR5'), ('U90016', 'DOCK5'),
                      ('U90022', 'HEALTH5'), ('U90043', 'CUT5_A'), ('U90061', 'CUT5_B'),
                      ('U90073', 'AUX5_AC'), ('U90084', 'CAN_5V'), ('U90085', 'SAFE5')]:
        fitted(ref, 'TPS54302DDCR', 3 if rail in ('CAN_5V', 'SAFE5') else 1)
        assert nets[ref]['2'] == rail + '_SW'
        assert any(sorted(v.values()) == sorted([rail + '_SW', rail])
                   for r, v in nets.items() if r.startswith('L')), rail
    for key, targets in {
        'BR5': 'U5011.5 U90014.2', 'BR12': 'U90011.3 U90014.1 U90065.3 U90066.5',
        'CUT5_A': 'U90044.8 U90149.8', 'CUT5_B': 'U90062.8 U90156.8',
        'RET10': 'J7821.1 J7451.1 J7453.1 U90134.1 U90140.13 U90141.13',
        'RET_OK': 'U90114.1 U90120.1 U90133.8 J7614.1',
        'SAFE3': 'U90086.5 U90087.5 U90089.5 U90092.5 U90116.8 U90122.8 U90142.1 U90147.1',
        'PGND': 'K90008.4 J7802.1 J7812.1 J7822.1', 'TEE_N': 'J104.2 U90139.2',
        'OVP5_A': 'U90163.8', 'OVP5_B': 'U90167.8',
        'ZERO_A': 'U90140.16 U90142.3', 'ZERO_B': 'U90141.16 U90142.4',
        'BRAKE_OK': 'U90014.9 U90029.8', 'BRAKE_B_OK': 'U90014.10 U90047.8',
    }.items():
        for target in targets.split():
            pin(target, key)

    # Reconcile interface terminals against the board registers, including alias '/'.
    terminal = {(p['Board'], p['Ref'], p['Pin']): p for p in read(I / 'Terminals.csv')}
    board = {(p['board'], p['reference'], p['pin']): p['net'].lstrip('/')
             for p in read(E / 'Pins.csv')}
    board.update({('Supervisor', p['reference'], p['pin']): p['net'].lstrip('/')
                  for p in read(E / 'Supervisor/Pins.csv')})
    board.update({('ClockHead', p['ref'], p['pin']): p['net'].lstrip('/')
                  for p in read(E / 'ClockHead/FrontPads.csv')})
    board.update({('Carrier', p['Ref'], p['Pin']): p['Net'].lstrip('/')
                  for p in read(E / 'Carrier/Pads.csv')})
    check = {'BUS_5V', 'BUS_RET', 'HEAD_5V', 'RUN5_A', 'RUN5_B', 'CAN_HEAD', 'CLK5_ISO',
             'CLK_R_ISO', 'CAN_5V', 'OVP5_A', 'OVP5_B', 'RET10', 'RET_OK', 'ISO_SRC', 'ISO_GATE'}
    found = set()
    for key, p in terminal.items():
        if p['Net'] in check:
            found.add(p['Net'])
            assert board[key] == p['Net'] == nets[key[1]][key[2]], (key, p)
    assert found == check, check - found
    assert {(ref, no) for (b, ref, no), net in board.items()
            if b == 'Supervisor' and net == 'BUS_5V'} == {
                ('J2101', '1'), ('U2110', '1'), ('U2110', '3'), ('C2110', '1')}
    meter_wiring()
    switch_wiring()
    cooling_wiring()


def meter_wiring():
    fitted('U90007', 'SCWN03A-05', 1)
    assert 'D90010' not in parts
    assert all(not ({'BUS_5V', 'BR5'} <= set(obj.values())) for obj in nets.values())
    pins('R90027', 'BUS_5V BUS_RET')
    pins('J2101', 'BUS_5V BUS_RET')
    pins('R90035', 'BR5 BR5_FB')
    pins('R90036', 'BR5_FB BUS_RET')
    assert parts['R90035']['Description'].startswith('74k0 0.1%')
    assert parts['R90036']['Description'].startswith('10k0 0.1%')


def switch_wiring():
    for ref, mpn in [('U90138', 'TPSI3052QDWZRQ1'), ('U90137', 'UCC27511DBVR'),
                     ('C90193', 'CKG57KX7R2A225M335JH'), ('C90194', 'CKG57KX7R1C156M335JH'),
                     ('C90195', 'CKG57NC0G2E304J500JH'), ('R90196', 'RC0603FR-0720KL'),
                     ('R90200', 'RC2010FR-071KL'), ('R90202', 'RC0603FR-07100KL')]:
        fitted(ref, mpn, 3)
    fitted('R90201', 'RC0603FR-0710KL', 3)
    fitted('R90199', 'RC0603FR-072R2L', 3)
    fitted('U90132', 'SN74LVC1G126DBVR', 3)
    pins('U90133', 'SAFE3 PGND OVPG_A OVPG_B VETO_ISO ISO_REQ PERMIT RET_OK')
    pins('U90134', 'RET10 - PGND LOCEN PGND LOCDN LOCUP LOCSS LOCBST - PGND')
    pins('U90125', 'HELD_B PGND VETO_B ALLOW_B SAFE3 POWER_OK')
    pins('U90126', 'ALLOW_A PGND ALLOW_B EXT_OK SAFE3 PATH_PROOF')
    pins('U90139', 'TEE_P TEE_N BUS_TAP OUT_F LOCAL_SW OUT_K HV_LOCAL PGND SAFE3 K_OUT_DRV '
                   'K_OUT_FB RETURN_DRV RETURN_FB PATH_PROOF ALLOW_B VETO_ISO')
    for source, ref, low, good in [('RET10','U90087',90150,'RET_PG'),
                                   ('OVP5_A','U90089',90156,'OVPG_A'),
                                   ('OVP5_B','U90092',90163,'OVPG_B')]:
        fitted(ref, 'TPS3700DDCR', 3)
        pins(ref, f'{good}_RAW PGND {good}L {good}H SAFE3 {good}_RAW')
        pins(f'R{low+4}', f'SAFE3 {good}_RAW')
        fitted(f'R{low+4}', 'RC0603FR-0710KL', 3)
        pins(f'R{low}', f'{source} {good}L')
        pins(f'R{low+1}', f'{good}L PGND')
        pins(f'R{low+2}', f'{source} {good}H')
        pins(f'R{low+3}', f'{good}H PGND')
    pins('R90198', 'ALLOW_B TAPEN')
    pins('R90201', 'TAPEN PGND')
    pins('U90137', 'RET10 TEE_EN12 TEE_EN12 PGND PGND TAPEN')
    pins('U90138', 'TEE_EN12 TEE_PX TEE_PRI PGND TAPSS TEE_M TEE_H TAPDRV')
    pins('R90200', 'TEE_EN12 PGND')
    pins('C90195', 'TEE_PRI PGND')
    pins('R90196', 'TEE_PX PGND')
    pins('C90193', 'TEE_H TEE_M')
    pins('C90194', 'TEE_M TAPSS')
    pins('R90199', 'TAPDRV TAPG')
    pins('R90202', 'TAPG TAPSS')
    pins('Q90009', 'TAPG TEE_F TAPSS')
    pins('Q90010', 'TAPG TEE_P TAPSS')
    # No alternative DC connection through local returns, clamps or capacitors.
    for ref, obj in nets.items():
        if {'TEE_M', 'TEE_H', 'TAPSS', 'TAPDRV', 'TAPG'} & set(obj.values()):
            assert ref in {'U90138','R90199','R90202','C90193','C90194','Q90009','Q90010'}, ref


def divide(vref, top, bottom, tolerance, polarity, leakage=0):
    """Threshold at the tapped rail. Positive polarity maximizes the threshold."""
    a = top * (1 + polarity*tolerance)
    b = bottom * (1 - polarity*tolerance)
    return vref*(1+a/b) + polarity*a*leakage


def isolation():
    """Apply the old functional loads to the new topology once at each reservoir."""
    for rail, (ref, feed, rtn, bleed, sink) in ISLANDS.items():
        r = old[rail]
        v = int(r['V'])
        active = v*float(r['Load_A'])
        ohm = burden(rail)[0]
        p = active + v*v/ohm
        # D3801 is upstream of the clock converter. Use a 0.5 V drop allowance at 12 V.
        upstream = p/.70 * (12/11.5 if feed == 'CLK_DC' else 1.)
        yield dict(rail=rail, ref=ref, units=int(parts[ref]['Compact_qty']), feed=feed, ret=rtn,
                   example_sink=sink, nominal_V=v, allocation_W=active, bleed_ohm=ohm,
                   bleed_W=v*v/ohm, output_W=p, load_pct=100*p/3, margin_85C_W=3-p,
                   margin_90C_W=1.8-p, loss_at_70pct_W=p/.70-p,
                   min_eff_pct_for_500mW=100*p/(p+.5), reservoir_W=upstream,
                   load_reg_test='below 10%' if p < .30 else 'within load span')


# Additional retained 12 V cost for U90137, U90138 and 1k local shunt.
# 6.8 mA typ plus 2 mA trial allowance for driver and uncertainty.
TEE = 12*(12/1000 + .0068 + .002)/.8


def budget():
    base = {name: sum(float(r['Input_W']) for r in old.values() if r['Domain'] == name)
            for name in ('Station', 'Head', 'Battery')}
    for name, value in [('Station', 13.63775), ('Head', 17.40319), ('Battery', 6.45)]:
        assert abs(base[name]-value) < 1e-6, base
    islands = list(isolation())
    # Same functional control, safety/jaw and CAN draws as the thermal comparison.
    new = dict(HOLD12=.9375, TAP12=6.25+2.70+.75+TEE, OVA12=0., OVB12=0.)
    for r in islands:
        new[old[r['rail']]['Reservoir']] += r['reservoir_W']
    return base, new


def stores():
    base, new = budget()
    for rail, (_, _, _, count, _, minimum, maximum) in STORES.items():
        c = count*(.0022 if count == 1 else .0047)
        # Design screens at the eFuse OUT reservoir. Leave 0.2 V for transient drop
        # in ESR and connections in the low-line cases. Charge slew is nominal.
        for initial, factor, step, floor in [(12.,1.,0.,10.8), (10.8,.8,.2,10.),
                                              (10.8,.8,.2,9.5)]:
            nominal_loss = count*12**2/10000
            p = new[rail] + nominal_loss
            prior = nominal_loss + sum(float(r["Input_W"]) for r in old.values()
                                        if r["Reservoir"] == rail)
            energy = .5*c*factor*((initial-step)**2-floor**2)
            # Trial load includes bleed and assumes full allocation until the floor.
            steady = p/floor
            charge = c*20
            yield dict(rail=rail, bulk_mF=c*1000, initial_V=initial, C_ratio=factor,
                       ESR_step_V=step, floor_V=floor, allocation_W=new[rail],
                       bank_bleeds_W=nominal_loss, total_W=p, use_mJ=energy*1000,
                       previous_W=prior, previous_ms=energy/prior*1000,
                       hold_ms=energy/p*1000, delta_vs_20ms=energy/p*1000-20,
                       min_limit_A=minimum, max_limit_A=maximum,
                       load_at_floor_A=steady, charge_20V_s_A=charge,
                       ramp_margin_A=minimum-steady-charge, E_at_13V2_J=.5*c*13.2**2,
                       decay_12_to_0V5_s=c*10000/count*log(24))


def chain():
    """Compare one head and three docked modules. A cold vacancy retains every tap."""
    base, new = budget()
    banks = {r['rail']:r for r in stores() if r['initial_V'] == 12.}
    for available, v in product((3, 2), (10.8,12.,13.2)):
        p = sum((1 if rail == 'HOLD12' else 3) * r['total_W'] for rail, r in banks.items())
        ibank = sum((1 if rail == 'HOLD12' else 3) * r['charge_20V_s_A']
                    for rail, r in banks.items())
        # Include 45 mΩ series drop per branch, 610 µA quiescent and two divider chains.
        supply = 0.
        for rail, r in banks.items():
            load = r['total_W']
            branch = (v - sqrt(v*v - 4*.045*load))/(2*.045)
            supply += (1 if rail == 'HOLD12' else 3)*(branch + .000610 + v/850000 + v/115000)
        yield dict(packs=available, stations=3, AUX12_V=v, held_load_W=p, input_A=supply,
                   aux_W=v*supply, simultaneous_ramp_A=supply+ibank,
                   carrier_17A_margin_A=17-supply-ibank, stage_count=2*available,
                   baseline_head_W=base['Head'], head_W=new['HOLD12'],
                   baseline_station_W=base['Station'], station_W=sum(new.values())-new['HOLD12'],
                   baseline_local_W=base['Battery'], legacy_retained_W=base['Head']+3*base['Station'],
                   trial_retained_W=sum(new.values())*3-2*new['HOLD12'])


def windows():
    # Min/max reference, top/bottom in ohms, divider tolerance, comparator leakage.
    for name, lo, hi, top, bottom, tol, leak in [
            ('AUX input UV rising',1.183,1.223,750000,100000,.001,100e-9),
            ('AUX input UV falling',1.076,1.116,750000,100000,.001,100e-9),
            ('AUX input OV rising',1.183,1.223,105000,10000,.001,100e-9),
            ('AUX input OV falling',1.076,1.116,105000,10000,.001,100e-9),
            ('RET10 low rising',.396,.404,253000,10000,.001,25e-9),
            ('RET10 low falling',.387,.400,253000,10000,.001,25e-9),
            ('RET10 high rising',.396,.404,316000,10000,.001,15e-9),
            ('OVP5 both low rising',.396,.404,107000,10000,.001,25e-9),
            ('OVP5 both low falling',.387,.400,107000,10000,.001,25e-9),
            ('OVP5 both high rising',.396,.404,121000,10000,.001,15e-9),
            ('BR5 DC',.581,.611,74000,10000,.001,0),
            ('COIL_RAW DC',.977,1.017,1e6,90900,.001,50e-9),
            ('COIL_RAW UV rising',1.175,1.225,78700,10000,.001,100e-9),
            ('COIL_RAW UV falling',1.080,1.125,78700,10000,.001,100e-9),
            ('COIL_RAW OV rising',1.170,1.225,97600,10000,.001,100e-9),
            ('COIL_RAW OV falling',1.085,1.125,97600,10000,.001,100e-9),
            ('U90145 RUN rising at PNP collector',1.16,1.26,56000,10000,.01,0)]:
        yield dict(name=name, lo_V=divide(lo,top,bottom,tol,-1,leak),
                   hi_V=divide(hi,top,bottom,tol,1,leak), top_ohm=top, bottom_ohm=bottom,
                   tolerance_pct=100*tol, abs_input_nA=leak*1e9)


def meter():
    """Head bus metering fault probes. Protect brake operation at every corner."""
    w = {r['name']:r for r in windows()}
    upper, lower = w['BR5 DC']['hi_V'], w['BR5 DC']['lo_V']
    for event, i in [('normal', .08 + upper/4700), ('limit', .155)]:
        # 155 mA allowance includes ILIM tolerance. Include switch and flag draw.
        buck = upper*(i+.00013+upper/10000)
        p = .96 + 144/4700 + buck/.8
        drop = .135*i + .5 + .1  # switch, diode, harness (trial)
        yield dict(event=event, BR5_max_V=upper, switch_load_A=i, extra_BR5_W=buck,
                   BR12_required_W=p, margin_85C_W=3-p, margin_90C_W=1.8-p,
                   BUS_5V_min_loaded_V=lower-drop if event == 'normal' else 0.,
                   min_U2110_V=3.6, fault_11ms_mJ=buck*11 if event == 'limit' else 0.,
                   extra_hold_draw_11ms_mJ=buck*11/.8/.7 if event == 'limit' else 0.)


def transient():
    """Current-step sensitivities on BR5 before the TPS2553 settles."""
    vmin = next(r['lo_V'] for r in windows() if r['name'] == 'BR5 DC')
    for i, delay, cap in product((.155,1.,3.), (2.,10.), (22.,44.)):
        # Ignore regulator response. 2 µs is typical only. 50 mΩ is an assumption.
        dv = i*(delay/cap+.05)
        yield dict(peak_A=i, time_us=delay, BR5_effective_uF=cap, sag_V=dv, BR5_V=vmin-dv,
                   margin_to_4V75_V=vmin-dv-4.75, clamp_energy_uJ=i*vmin*delay)


def gate():
    """Sensitivity only. Published Qg ends at 10 V, the new drive can reach 16.2 V."""
    for q, c1, c2 in product((420.,700.,900.), (1.4,2.2,2.64), (7.,12.,15.)):
        series = c1*c2/(c1+c2)
        dv = q/1000/series
        # Radio link delay cannot be used as a guarantee on the actual pair.
        # Compare a 1 A average discharge target to the 100 pF timing point.
        yield dict(pair_nC=q, CDIV1_uF=c1, CDIV2_uF=c2, ratio=c2/c1,
                   series_uF=series, drop_V=dv, ratio_margin=c2/c1-3,
                   series_margin_uF=series-30*q/15000,
                   V_after_step_from_13V9=13.9-dv, discharge_at_1A_us=q/1000,
                   passive_100k_16V2_to_2V2_ms=100000*(q*1e-9/15)*log(16.2/2.2)*1000)


def cooling():
    w = {r['name']:r for r in windows()}
    low = w['COIL_RAW DC']['lo_V']
    for raw, motor, coil in product((10.4,11.,12.,24.,28.,31.5), (1,2,3), (1,2)):
        # FE contacts + silicon blocker, illustrative 0.1 V + 1 V drops.
        local = raw - 1.1
        # 5 mA covers 4k7 bleed, IC and sensing dividers (trial).
        i = .23*motor + .20*coil + .005
        out = 12*i
        # Include RUN divider, Q90011 feed and PVIN discharge path.
        ip = out/.80/local + local*(1/10000 + 1/66000 + 1/100000)
        # CCM ripple bound for ideal pure buck or boost, excludes transition dynamics.
        ripple = (12*(1-12/local) if local >= 12 else local*(1-local/12))/(7*.9)
        peak = max(ip,i)+ripple/2
        yield dict(BAT_RAW_V=raw, PVIN_V=local, motor_x=motor, coil_x=coil,
                   RUN_margin_V=local-.25-w['U90145 RUN rising at PNP collector']['hi_V'],
                   TA04a_10V_margin=local-10, branch_A=i, COIL12_low_V=low-i*.25,
                   current_limit_margin_A=.95-i, PVOUT_W=out, input_W=raw*ip,
                   excess_vs_6W45=raw*ip-6.45, blocker_W=ip, eFuse_W=i*i*.25,
                   post_A_incl_other=ip+.075, legacy_800mA_margin=.8-ip-.075,
                   peak_trial_A=peak, IC_limit_margin_A=2.4-peak,
                   DFN_estimate_60C=60+43*out*(1/.80-1))


def overshoot():
    peak = next(r['hi_V'] for r in windows() if r['name'] == 'COIL_RAW OV rising')
    for cap, delay, current in product((10.,16.,22.), (6.,12.), (1.05,2.,5.)):
        v = peak + current*delay/cap
        yield dict(effective_uF=cap, latency_us=delay, net_charge_A=current, trip_V=peak,
                   trial_peak_V=v, fan_window_margin_V=13.8-v)


def cooling_wiring():
    for ref, mpn in [
        ('U90145', 'LTC3115IDHD-1#PBF'), ('U90170', 'TPS26600RHFR'), ('Q90011','BSS138W-7-F'),
        ('Q90012', 'MMBTA56-7-F'), ('D90011', 'STTH2R02A'), ('D90012', 'SS36-E3/57T'),
        ('L90011', '744065100'), ('C90196','C5750X7R1H106K230KB'),
        ('C90197','GRM32ER71E226KE15L'), ('C90221','CKG57NX5R1H226M500JH'),
        ('C90222','GRM31CR71E106KA12L'), ('C90227','GRM1885C1H330JA01D'),
        ('C90228','GRM1885C1H821JA01D'), ('C90229','GRM188R71H103KA01D'),
        ('R90324','RC0603FR-0756KL'), ('R90326','RC0603FR-0735K7L'), ('R90327','RT0603BRD071ML'),
        ('R90328','RT0603BRD0790K9L'), ('R90330','RC0603FR-0740K2L'),
        ('R90331','RT0603BRD0778K7L'), ('R90333','RT0603BRD0797K6L'),
        ('R90335','RC0603FR-07402KL'), ('R90336','RC0603FR-0712KL'),
        ('R90338','RC0603FR-074K7L'), ('R90339','RC1210FR-0710KL')]:
        fitted(ref, mpn, 3)
    for r in (90204,90325,90329,90337):
        fitted(f'R{r}', 'RC0603FR-0710KL', 3)
    for r in (90332,90334):
        fitted(f'R{r}', 'RT0603BRD0710KL', 3)
    pins('F1401', 'BAT_RAW FAN_F')
    pins('K90015', 'FAN_F FAN_SW BIAS_CLOSE BIAS_OPEN')
    pins('U90145', 'FAN_RUN FAN_SW2 COIL_RAW PGND PGND FAN_VC FAN_FB FAN_RT FAN_VCC '
                  'FAN_IN FAN_VCC FAN_BST2 FAN_BST1 FAN_IN FAN_SW1 FAN_VCC PGND')
    pins('U90170', '- - - - - - - COIL_RAW COIL_RAW FAN_UV - FAN_OV FAN_MODE - RTN_LOCAL '
                  '- PGND - FAN_ILIM FAN_SLEW - COIL_FLT_N COIL12 COIL12 RTN_LOCAL')
    pins('Q90011', 'BIAS_ALLOW PGND BIAS_ON_N')
    pins('Q90012', 'FAN_BASE FAN_IN FAN_SET')
    pins('R90204', 'BIAS_ALLOW PGND')
    pins('L90011', 'FAN_SW1 FAN_SW2')
    pins('D90011', 'FAN_IN FAN_SW')
    pins('D90012', 'COIL12 PGND')
    pins('C90196', 'FAN_IN PGND')
    pins('C90197', 'COIL12 PGND')
    fitted('B1401', '9GA0412P6G001', 0)
    pins('B1401', 'COIL12 PGND FAN_RPM FAN_PWM')
    for prefix, first, pairs in [
        ('R', 90322, ['FAN_IN FAN_BASE','BIAS_ON_N FAN_BASE','FAN_SET FAN_RUN','FAN_RUN PGND',
                      'FAN_RT PGND','COIL_RAW FAN_FB','FAN_FB PGND','FAN_FF FAN_FB',
                      'FAN_VC FAN_COMP','COIL_RAW FAN_UV','FAN_UV RTN_LOCAL','COIL_RAW FAN_OV',
                      'FAN_OV RTN_LOCAL','FAN_MODE RTN_LOCAL','FAN_ILIM RTN_LOCAL',
                      'COIL_FLT_N SAFE3','COIL12 PGND','FAN_IN PGND']),
        ('C', 90221, ['COIL_RAW PGND','FAN_VCC PGND','FAN_IN PGND','FAN_BST1 FAN_SW1',
                      'FAN_BST2 FAN_SW2','FAN_VCC PGND','COIL_RAW FAN_FF','FAN_COMP FAN_FB',
                      'FAN_SLEW RTN_LOCAL'])]:
        for i, pair in enumerate(pairs):
            pins(prefix + str(first+i), pair)
    for rail, nodes in {
        'FAN_SW': 'K90015 D90011',
        'COIL_RAW': 'U90145 U90170 C90221 C90227 R90327 R90331 R90333',
        'COIL12': 'U404 C90197 B1401 U90147 U90170 D90012 R90338',
        'RTN_LOCAL': 'U90170 C90229 R90332 R90334 R90335 R90336',
        'BIAS_ALLOW': 'U90147 Q90011 R90204'}.items():
        assert {ref for ref, n in nets.items() if rail in n.values()} == set(nodes.split()), rail
    pins('U404', 'COIL12 PGND PRE_REQ MAIN_REQ PRE_DRIVE MAIN_DRIVE RELAY_CUT')
    pins('U90147', 'SAFE3 PGND LOCAL_PROFILE TAP_WINDOW RT_ROOF RT_COIL RT_K RT_CAN RT_AMB '
                   'T_AMB COIL12 FAN_RPM FAN_PWM AIRFLOW FLOW_TEST BIAS_OPEN BIAS_ALLOW CLK_OK '
                   'INPUT_LOSS_LOCAL START_OK RUN_WIN I_TRIP FAST_BUS_TRIP COIL_FLT_N '
                   'BIAS_KEEP BIAS_ARM BIAS_GRACE RESET_LOCAL PACK_PROOF')
    pin('U90098.18', 'INPUT_LOSS_LOCAL')
    pins('R90174', 'SAFE3 INPUT_LOSS_LOCAL')
    pins('Q90013', 'INPUT_LOSS_N PGND INPUT_LOSS')
    pins('R90355', 'INPUT_LOSS_N PGND')
    pin('J7616.1', 'INPUT_LOSS')
    pin('U309.5', 'START_OK')
    pin('U309.6', 'RUN_WIN')
    for ref, family in [('U90180', '21'), ('U90181', '74'), ('U90182', '32')]:
        fitted(ref, 'SN74HCS' + family + 'PWR', 3)
    pins('U90180', 'PORT_REQ PORT_HEALTH - PORT_LOCKED PORT2_REQ PACK_PROOF PGND '
                   'BIAS_CLR_N PACK_PROOF BIAS_KEEP - BIAS_HOLD RET_OK SAFE3')
    pins('U90181', 'BIAS_CLR_N SAFE3 BIAS_ARM SAFE3 BIAS_Q - PGND - - SAFE3 PGND PGND PGND SAFE3')
    pins('U90182', 'INPUT_LOSS_N BIAS_GRACE BIAS_HOLD PGND PGND - PGND - PGND PGND - PGND PGND SAFE3')
    for n, signal in enumerate(['PORT_REQ', 'PORT_HEALTH', 'PORT_LOCKED', 'RET_OK', 'INPUT_LOSS_N',
                                'BIAS_GRACE', None, None, 'BIAS_ARM', 'BIAS_KEEP', 'PORT2_REQ'], 40):
        if signal:
            fitted(f'R903{n}', 'RC0603FR-07100KL', 3)
            pins(f'R903{n}', signal + ' PGND')
    fitted('R90346', 'DNP', 0)
    pins('R90346', 'BIAS_Q BIAS_CLOSE')
    fitted('R90347', 'RC0603FR-0710KL', 3)
    pins('R90347', 'BIAS_CLOSE PGND')


def bleeds():
    for r in isolation():
        v, ohm = r['nominal_V'], r['bleed_ohm']
        # 1% initial tolerance + 0.6% trial drift. Only the two burdened families
        # claim the load floor, and only inside these assumed voltage bounds.
        lo, hi = (4.622, 5.305) if v == 5 else (10.8, 13.2)
        minimum = lo / (ohm*1.016)
        required = .30/v
        if ohm != 4700:
            assert minimum >= required
        yield dict(rail=r['rail'], units=r['units'], nominal_V=v, ohm=ohm, test_low_V=lo,
                   test_high_V=hi, minimum_mA=1000*minimum, ten_pct_mA=1000*required,
                   margin_mA=1000*(minimum-required), extra_min_load_required=ohm == 4700,
                   high_W=hi**2/(ohm*.984), nominal_W=v*v/ohm,
                   prior_W=v*v/float(old[r['rail']]['Preload_ohm']))


def startup():
    # Launch with no energization of coils. Include simultaneous request as a fault.
    for local, extra, output, slew_cap in product((10.4,24.), (0,.20), (16,22,26.4), (9,10,11)):
        slew = 5.5*25.5/slew_cap
        draw = .23+extra+.005+output*slew/1000
        i = draw*12/.80/(local-1.1)+.075+(local-1.1)*(1/10000 + 1/66000 + 1/100000)
        yield dict(raw_V=local, coils_A=extra, load_uF=output, slew_cap_nF=slew_cap,
                   slew_V_ms=slew, charging_A=output*slew/1000, total_A=draw,
                   margin_to_950mA_A=.95-draw, post_A=i, margin_to_800mA_A=.8-i)


def compensation():
    for ind, cap in product((7,10,13), (10,22,26.4)):
        yield dict(L_uH=ind, COIL_RAW_uF=cap,
                   buck_LC_kHz=1e3/(2*pi*sqrt(ind*cap)),
                   comp_zero_kHz=.001/(2*pi*40200*820e-12),
                   feed_zero_kHz=.001/(2*pi*1010000*33e-12),
                   feed_pole_kHz=.001/(2*pi*10000*33e-12))


def ramp():
    # Eq 4 typical scaling versus an illustrative half/double slew rate.
    for rate, factor in product((10,20,40), (.8,1.,1.2)):
        total = 0.
        for r in stores():
            if r['floor_V'] != 10.:
                continue
            charge = rate*factor*r['bulk_mF']/1000
            branch = charge + r['total_W']/10
            total += branch*(1 if r['rail'] == 'HOLD12' else 3)
            yield dict(rate_V_s=rate, C_ratio=factor, charge_to_12V_s=12/rate,
                       branch=r['rail'], start_A=branch, limit_A=r['min_limit_A'],
                       margin_A=r['min_limit_A']-branch)
        yield dict(rate_V_s=rate, C_ratio=factor, charge_to_12V_s=12/rate,
                   branch='all vs 8 A trunk screen', start_A=total, limit_A=8., margin_A=8-total)


def fault_checks():
    # Fail the comparison if adverse outcomes vanish without deliberate review.
    clocks = {r['rail']:r for r in stores() if r['floor_V'] == 10}
    for key, r in clocks.items():
        assert r['hold_ms'] < 20 and r['hold_ms'] >= r['previous_ms']-.001, (key, r)
    assert any(r['margin_A'] < 0 for r in ramp())
    assert any(r['margin_to_4V75_V'] < 0 for r in transient())
    assert any(r['margin_90C_W'] < 0 for r in meter())
    assert any(r['series_margin_uF'] < 0 for r in gate())
    assert any(r['fan_window_margin_V'] < 0 for r in overshoot())
    assert any(r['margin_to_800mA_A'] < 0 for r in startup())
    for r in cooling():
        if r['motor_x'] == r['coil_x'] == 1:
            assert r['RUN_margin_V'] > 0 and r['COIL12_low_V'] >= 10.2, r
            assert r['IC_limit_margin_A'] > 0 and r['current_limit_margin_A'] > 0, r
    assert all(r['margin_90C_W'] > 0 for r in isolation())


def main():
    if not __debug__:
        raise SystemExit('Python assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--write', action='store_true')
    action.add_argument('--check', action='store_true')
    args = parser.parse_args()
    registers()
    fault_checks()
    for name, source in [('Islands', isolation), ('Bleeds', bleeds), ('Stores', stores),
                         ('Chain', chain), ('Ramp', ramp), ('Windows', windows),
                         ('Gate', gate), ('Cooling', cooling), ('Startup', startup),
                         ('Compensation', compensation), ('Overshoot', overshoot),
                         ('RejectedMeter', meter), ('RejectedPulse', transient)]:
        rows = list(source())
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f'{v:.6f}' if isinstance(v,float) else v for k,v in row.items()})
        path = HERE / (name + '.csv')
        if args.write:
            path.write_text(output.getvalue(), encoding='utf-8')
        else:
            assert path.read_text(encoding='utf-8') == output.getvalue(), path
    print('Auxiliary rails: 23 discrete modules, 3 powered tee drivers, 3 local buck-boost ICs.'
          ' Register and sensitivity checks only. HOLD.')


if __name__ == '__main__':
    main()
