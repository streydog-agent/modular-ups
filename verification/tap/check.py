"""Replay #78 with no programmer, board or network. All scenarios remain on hold."""
import argparse
import csv
import io
import itertools
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import limits as model

HERE, DESIGN = model.HERE, model.DESIGN
BASIC = ['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-O2']


def verify_circuit():
    bom = model.parts()
    reviewed = {r['Source'] for r in model.read(HERE / 'Data.csv')}
    assert {r['Source'] for r in bom.values()} == reviewed
    assert {k for k, v in bom.items() if v['Status'] != 'HOLD'} == {'R97700', 'R97701'}
    assert {k for k,v in bom.items() if v['Units_per_station'] == '0'} == {'R97700','R97701'}
    assert [bom[k]['Units_per_station'] for k in ['K9671','J9671']] == ['4','2']
    assert model.value('R97020') == 590
    assert all(model.value('R'+str(i)) == 10000 for i in [97021,97022,97023,9687,9689])
    assert all(model.value('R'+str(i)) == 110 for i in [9686,9688])
    assert all(model.value('R'+str(i)) == 470000 for i in range(97033,97038))
    assert all(model.value('R'+str(i)) == 680 for i in [97026,97027])
    assert all(model.value('R'+str(i)) == 220 for i in range(97040,97043))
    assert [bom[k]['Candidate_MPN'] for k in ('R9670','R9672','U9673','U9676')] == [
        'WSK25122L000DEA','WSK25125L000DEA','REF35300QDBVR','REF35300QDBVR']
    assert [bom[k]['Value'] for k in ['C9670','C9671','C9690','C9691','U9675']] == [
        '220n / 100V','220n / 100V','1n / C0G 100V','1n / C0G 100V','TLV9022DDFR']
    assert dict(model.keys()) == {
        'H': dict(I=0,UV=22600,OV=1000,ID=680,Pilot='Insulated wire',Cold='Insulated wire'),
        'L': dict(I=1870,UV=5620,OV=12100,ID=2000,Pilot='Insulated wire',Cold='No contact')}
    assert {r['Role']: (r['Pin_a'],r['Pin_b']) for r in model.read(DESIGN/'Key.csv')} == {
        'I': ('2','4'), 'UV': ('5','3'), 'OV': ('2','6'), 'ID': ('1','7'),
        'Pilot': ('8','9'), 'Cold': ('1','10')}
    pins = {r['ref']+'.'+r['pin']: r for r in model.read(DESIGN.parent / 'Pins.csv')
            if r['ref'] in bom}
    contract = {}
    for row in model.read(DESIGN / 'TapPins.csv'):
        ref = row['Ref']
        for n, expected in enumerate(row['Pin_order'].split(), 1):
            k = ref+'.'+str(n)
            p = pins[k]
            actual = 'NC' if p['kind'].endswith('+no_connect') else p['net'].removeprefix('/')
            assert expected == actual and k not in contract, (k,expected,actual)
            assert p['sheet'] == row['Sheet']+'.kicad_sch'
            contract[k] = expected
    assert contract.keys() == pins.keys()
    # Stronger than checking net names. Treat every non-barrier component as
    # internally shorted, including capacitors, test paths, regulators and sensors.
    # Separate only the two isolators and the mechanical break under test.
    names = {ref: [p['net'] for p in pins.values() if p['ref'] == ref] for ref in bom}
    for ref in ('U97320','U97300'):
        names[ref] = [pins[f'{ref}.{k}']['net'] for k in range(1,17)]
    def reach(origin, closed):
        groups = [set(n) for r,n in names.items() if r not in {'K9671','U97320','U97300'}]
        for r in ('U97320','U97300'):
            groups.extend([set(names[r][:8]), set(names[r][8:])])
        if closed:
            for i in (1,3):
                groups.append({pins[f'K9671.{i}']['net'],pins[f'K9671.{i+1}']['net']})
        pending = {origin}
        while True:
            old = len(pending)
            for n in groups:
                if n & pending:
                    pending.update(n)
            if len(pending) == old:
                return pending
    for closed in (False,True):
        raw = reach('/PORT_N',closed)
        assert '/PORT_P' in raw
        assert all((n in raw) == closed for n in ('/StartTap/TAP_OUT','/StartTap/PRESS_N'))
        assert not raw & {'/V5','/STN_RET_HIGH_CURRENT','/POST_OK','/COLD_CLEAR'}
    return len(pins)


def logic():
    # Precedence of asynchronous clear, both request latches and the two
    # DNP links. Excludes metastability, faults, stored gate charge and motion.
    cases = 0
    for bits in itertools.product((False,True), repeat=14):
        (power, health, ref, pulse, arm, prior, start, held, key, head,
         attempt, timer, fit_p, fit_c) = bits
        ready = all((power,health,ref,pulse))
        press = power and key and head and held
        post = ready and (prior or arm)
        started = press and (prior if start else attempt)
        post_en = fit_p and post
        cold_en = fit_c and press and timer and started and post
        path = post_en and cold_en
        if path:
            assert all((power,health,ref,pulse,held,key,head,timer,fit_p,fit_c))
        if not (power and health and ref and pulse):
            assert not (post_en or cold_en)
        if not arm and not prior:
            assert not post_en
        if not start and not attempt:
            assert not cold_en
        cases += 1
    return cases


def check_limits():
    rows = list(model.limits())
    for key,case,rating,early,late,margin,slope,umin,umax,omin,omax in rows:
        assert umin > (22 if key == 'H' else 11)
        assert omax < 31.5
        assert margin > 0 and slope > 0
        if case == 'screen':
            if key == 'H':
                assert 12.60 <= early < late <= 14.10
                assert umax < 24 and omin > 29.2
            else:
                assert 8.55 <= early < late <= 9.75
                assert umax < 13 and omin > 14.6
        if case == 'hot_125C':
            assert late > 14.10 if key == 'H' else early < 8.55
    for r in model.gates():
        assert r[6] < (30 if r[1]==7 else .0052)
    vlo, vhi = model.proof()
    assert .08 < vlo < vhi < .5
    for source, budget in [('BREF',40),('V5',55)]:
        assert sum(m for rail,_,m,_ in model.bias() if rail == source) <= budget
    for mult, current, branch, r, _, _ in model.paths():
        if current == 11.093074:
            assert (r < dict(common=35,main=65,cold=120)[branch]) == (mult==1.8)
    # Preserve the negative counterexamples, including the low-voltage split.
    start = {r['case']: r for r in model.read(HERE.parent/'envelopes/Startup.csv')}
    assert float(start['B24']['max_post_A']) < 5.25
    assert float(start['split11_18']['post_excursion_room_A']) < .60
    assert any(float(r['bus_min_V']) < 46 for r in model.read(HERE.parent/'envelopes/Transfer.csv')
               if r['split']=='True' and int(r['lag_us'])==10000 and float(r['first_V'])==11)
    return rows


def results():
    yield 'Limits', 'key case class_A earliest_A latest_post_A rise_room_A max_A_per_us_12us UV_low_V UV_high_V OV_low_V OV_high_V', check_limits()
    yield 'Times', 'timer code div_min div_max nominal_s min_s max_s', model.gates()
    yield 'Paths', 'hot_factor current_A path resistance_mohm drop_V loss_W', model.paths()
    yield 'Attachment', 'post_V C_nF L_uH R_mohm E_mJ first_peak_A peak_us half_cycle_us first_A2s unclamped_V', model.attach()
    yield 'Pulse', 'V case screen unit value', model.pulses()
    yield 'Fault', 'V loop_mohm L_uH prospective_A to_15A_us at_12us_after_15A_A magnetic_mJ rectangle_A2s disposition', model.faults()
    yield 'Bias', 'domain ref allocation_mA basis', model.bias()
    yield 'Area', 'type package count x_mm y_mm sum_mm2', model.area()
    yield 'Placement', 'group positions rectangles_mm2 trial_at_60pct_mm2 refs', model.placement()
    yield 'Monitor', 'min_true_zero_V largest_possible_clear_V', [model.proof()]


def csv_text(fields, rows):
    f = io.StringIO()
    writer = csv.writer(f,lineterminator='\n')
    writer.writerow(fields.split())
    for row in rows:
        writer.writerow([f'{v:.9f}'.rstrip('0').rstrip('.') if isinstance(v,float) else v for v in row])
    return f.getvalue()


def target(tmp):
    avr = shutil.which('avr-gcc')
    if not avr:
        raise SystemExit('Use AVR GCC with ATtiny1627 device support for --avr.')
    out = tmp/'target.elf'
    subprocess.run([avr, '-mmcu=attiny1627', '-Os', *BASIC[1:-1], 'controller.c', 'sequence.c',
                    '-o',out],check=True,cwd=HERE)
    size = subprocess.check_output(['avr-size',out],text=True)
    text,data,bss = map(int,size.splitlines()[-1].split()[:3])
    assert text+data < 16384 and data+bss < 2048
    print(f'ATtiny1627 test link {text+data} bytes, {data+bss} static SRAM. No stack bound.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true',help='read-only comparison (default)')
    mode.add_argument('--write',action='store_true',help='replace desk-study CSVs')
    parser.add_argument('--avr',action='store_true',help='also compile and link for ATtiny1627 in scratch')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Python assertions must be enabled.')
    pins, vectors = verify_circuit(), logic()
    output = {name: csv_text(header, rows) for name,header,rows in results()}
    with tempfile.TemporaryDirectory() as tmp:
        host = Path(tmp)/'tap-test'
        subprocess.run([os.getenv('CC','cc'),*BASIC[1:],'sequence.c','challenge.c','-o',host],
                       check=True,cwd=HERE)
        output['Challenge'] = subprocess.check_output([host],text=True)
        if args.avr:
            target(Path(tmp))
    for report,contents in output.items():
        p = HERE/(report+'.csv')
        if args.write:
            p.write_text(contents,encoding='utf8')
        else:
            assert p.read_text(encoding='utf8') == contents, report
    count = output['Challenge'].count('latched refusal')
    print(f'Tap S3 verified {pins} pins, {vectors} logic combinations, {count} latched faults. HOLD.')


if __name__ == '__main__':
    main()
