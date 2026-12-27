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
import acquisition

HERE, DESIGN = model.HERE, model.DESIGN
BASIC = ['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-O2']


def verify_circuit():
    bom = model.parts()
    reviewed = {r['Source'] for r in model.read(HERE / 'Data.csv')}
    assert {r['Source'] for r in bom.values()} == reviewed
    assert {k for k, v in bom.items() if v['Status'] != 'HOLD'} == {'R97700', 'R97701'}
    assert {k for k,v in bom.items() if v.get('Units_per_station') == '0'} == {'R97700','R97701'}
    assert 'K9671' not in bom and bom['J9671']['Units_per_station']=='2'
    assert bom['J97350']['Units_per_head']=='4' and bom['J9672']['Units_per_station']=='1'
    assert model.value('R97020') == 590
    assert all(model.value('R'+str(i)) == 10000 for i in [97021,97022,97023])
    assert all(model.value('R'+str(i)) == 22 for i in [9686,9688])
    assert all(model.value('R'+str(i)) == 470000 for i in [97033,97034,97035,97037])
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
    # DS40002234B §4.1.1 mandates GND at the exposed pad. Those four
    # local returns occupy separate electrical domains.
    captured = {(r['ref'],r['pin']):r for r in model.read(DESIGN.parent/'Pins.csv')}
    for ref,node in (('U97200','/PORT_N'),('U91370','/START_N'),('U91480','/HEAD_RET_SHARED')):
        for pin,kind in [('3','power_in'),('25','passive')]:
            r = captured[ref,pin]
            assert (r['function'],r['kind'],r['net']) == (('GND' if pin=='3' else 'EP'),kind,node)
    ac = {r['Pin']:(r['Function'],r['Net']) for r in model.read(DESIGN.parents[1]/'interfaces/Pins.csv')
          if r['Ref']=='U90069'}
    assert ac['3']==('GND','MON_RET') and ac['25']==('EP','MON_RET')
    contract = {}
    for row in (model.read(DESIGN / 'TapPins.csv') +
                model.read(DESIGN.parent / 'SharedHead/WitnessPins.csv')):
        ref = row['Ref']
        for n, expected in enumerate(row['Pin_order'].split(), 1):
            k = ref+'.'+str(n)
            p = pins[k]
            actual = 'NC' if p['kind'].endswith('+no_connect') else p['net'].removeprefix('/')
            assert expected == actual and k not in contract, (k,expected,actual)
            assert p['sheet'] == row['Sheet']+'.kicad_sch'
            assert p['project'] == ('SharedHead' if row['Sheet']=='TapWitness' else 'SharedStation')
            contract[k] = expected
    assert contract.keys() == pins.keys()
    # The combined design needs a driven T4 source on both global nets.
    assert (DESIGN.parent / 'SharedHead/TransferPins.csv').is_file()
    shared = model.read(DESIGN.parent / 'Pins.csv')
    for net,src,dst in [
            ('H_HEAD_TRAIN','U91469.11','U97322.10'),
            ('R_VALID_INT','U91468.5','U97322.5'),
            ('/H_POST_RX','U97325.7','U93002.9'),
            ('/H_CLEAR_RX','U97325.3','U93002.10')]:
        endpoints = {p['ref']+'.'+p['pin']:p['kind'] for p in shared
                     if p['project']=='SharedHead' and p['net']==net}
        assert endpoints[dst]=='input' and endpoints[src]=='output', (net,endpoints)
        assert [k for k,v in endpoints.items() if v=='output']==[src], (net,endpoints)
    # Check the safety-critical paths directly, independent of pin tables.
    for key,text in {
        'U97201':'STARTED PORT_N SET97201 DIV97201 BREF WINDOW',
        'U97203':'STARTED PORT_N SET97203 DIV97203 BREF WIN_2',
        'U97205':'PILOT PORT_N SET97205 DIV97205 BREF RECENT',
        'U97202':'PORT_N BREF PILOT PORT_N PORT_N BREF REF_OK BREF',
        'U97210':'HEALTH BGOOD NC REF_OK RECENT READY PORT_N COLD_PRE WIN_2 POST_REQ NC WINDOW STARTED BREF',
        'U97204':'COLD_PRE PRESS POST_GATED PORT_N POST_REQ READY COLD_REQ BREF',
        'R97700':'POST_GATED POST_EN', 'R97701':'COLD_REQ COLD_EN',
        'U9673':'PORT_N PORT_N BGOOD BREF NC REF3',
        'U9676':'PORT_N PORT_N BGOOD BREF NC W_REF',
        'C97050':'M_V_CELL PORT_N','C97054':'V_POST PORT_N',
        'C97307':'VS_IN START_N','D9683':'BIAS_R BIAS_IN','C9684':'REF3 PORT_N','C9692':'W_REF PORT_N',
        'C9678':'PORT_P PORT_N','C9679':'POST_P PORT_N',
        'C9686':'TAP_F PORT_N','C9687':'TAP_OUT PORT_N',
        'C9670':'DIR_P PORT_N','C9671':'CATH PORT_N',
        'C9680':'CAP9670 DIR_P','C9681':'CAP9671 CATH',
        'J9671':'TAP_OUT PRESS_N', 'R9682':'START_P START_N',
        'U97322':'DIAG SYS_GOOD PROOF_OK PROOF_OK R_VALID_INT LOCK_OK HEAD_RET_SHARED TRAIN LIVE H_HEAD_TRAIN ZERO_SRC LOCK_OK PHASE SYS5',
        'U97323':'TRAIN QUIET NC HEAD_RET_SHARED HEAD_RET_SHARED HEAD_RET_SHARED PHASE SYS5',
        'U97324':'LIVE PROOF_OK ZERO_OUT HEAD_RET_SHARED ZERO_SRC PROOF_OK LIVE_OUT SYS5',
        'U97325':'PX_POST CTRL_3V3 H_CLEAR_RX HEAD_RET_SHARED PX_DATA CTRL_3V3 H_POST_RX CTRL_3V3',
        'U97326':'PX_LIVE STN_OK QUIET_OK STN_RET_HIGH_CURRENT PX_ZERO STN_OK LIVE_OK V5'
    }.items():
        for i,expected in enumerate(text.split(),1):
            assert contract[f'{key}.{i}'].split('/')[-1] == expected,(key,i)
    assert all(model.value(f'R{i}')==2000 for i in (9687,9689))
    assert all(model.value(f'R{i}')==10000 for i in (97306,97308,97310))
    assert model.value('R97307')==model.value('R97309')==226000
    assert model.value('R97311')==200000
    assert all(abs(model.cap('C'+str(i))-150e-9)<1e-15 for i in (9678,9679,9686,9687))
    assert all(abs(model.cap('C'+str(i))-220e-9)<1e-15 for i in (9680,9681,9684,9692))
    assert all(abs(model.cap(f'C{i}')-10e-6)<1e-15 for i in [9672,9693,9694,9695])
    assert model.value('R9691')==4700 and model.value('R9682')==8200
    assert all(bom[f'U{i}']['Candidate_MPN']=='LTC6993HS6-1#TRPBF' for i in [97201,97203])
    assert bom['U97202']['Candidate_MPN']=='TPS3435CAEBJDDFR'
    assert bom['U97205']['Candidate_MPN']=='LTC6993HS6-2#TRPBF'
    # Conservative reachability. Collapse every internal network to a short
    # except the barriers and physical contacts. Keep both board namespaces.
    nets = {k: (p['project'],p['net']) for k,p in pins.items()}
    def terminal(ref,n):
        return nets[f'{ref}.{n}']
    def reach(source,positive,negative,bridge=None):
        groups = [{n for key,n in nets.items() if key.split('.')[0]==ref}
                  for ref in bom if ref not in {'U97300','U97320'}]
        for ref in ('U97300','U97320'):
            groups.extend({terminal(ref,i) for i in half} for half in (range(1,9),range(9,17)))
            if bridge==ref:
                groups.append({terminal(ref,8),terminal(ref,9)})
        # Pressure contacts are in the P2 domain only. Neither dock pole
        # shares their conductor, even if all four signal terminals short.
        for i in range(1,5):
            groups.append({terminal('J9672',i),terminal('J97350',i)})
        for i,closed in enumerate((positive,negative),1):
            if closed:
                n = ('SharedHead','/START_P' if i==1 else '/START_N')
                groups.append({terminal('J9671',i),n})
        if bridge=='follower':
            groups.append({terminal('S9675',1),terminal('J9672',1)})
        seen = {source}
        while True:
            old=len(seen)
            for group in groups:
                if group & seen:
                    seen.update(group)
            if len(seen)==old:
                return seen
    origin = ('SharedStation','/PORT_N')
    p2 = terminal('U97320',9)
    head = ('SharedHead','/HEAD_RET_SHARED')
    for a,b in itertools.product((False,True),repeat=2):
        raw = reach(origin,a,b)
        assert ('SharedStation','/PORT_P') in raw
        assert all((('SharedHead','/START_'+x) in raw)==(a or b) for x in 'PN')
        assert p2 not in raw and head not in raw
        # Removing either isolation barrier or introducing a galvanic
        # follower linkage is detectable. Real insulation must be proved.
        assert p2 in reach(origin,a,b,'U97320')
        assert p2 in reach(origin,a,b,'follower')
        assert (p2 in reach(origin,a,b,'U97300'))==(a or b)
    return len(pins)


def logic():
    # Precedence of asynchronous clear, both request latches and the two
    # DNP links. Excludes metastability, faults, stored gate charge and motion.
    cases = 0
    for bits in itertools.product((False,True), repeat=16):
        (power, health, ref, pulse, arm, prior, start, held, key, head,
         attempt, timer, fit_p, fit_c, wd, limit) = bits
        ready = all((power,health,ref,pulse,wd))
        press = power and key and head and held
        post = ready and (prior or arm)
        started = press and (prior if start else attempt)
        post_en = fit_p and post
        cold_en = fit_c and press and timer and limit and started and post
        path = post_en and cold_en
        if path:
            assert all((power,health,ref,pulse,held,key,head,timer,fit_p,fit_c,wd,limit))
        if not (power and health and ref and pulse and wd):
            assert not (post_en or cold_en)
        if not arm and not prior:
            assert not post_en
        if not start and not attempt:
            assert not cold_en
        cases += 1
    # Independent hardware failures directly challenge the dynamic paths.
    # Peer channel stuck high or low cannot mask the one remaining timer.
    times = {r[0]:r[-1] for r in model.gates()}
    for stuck,phase in itertools.product((False,True),(0,.001)):
        for a,b in [('U97201','U97203'), ('U97203','U97201'),
                    ('U97205','U97202'), ('U97202','U97205')]:
            # Challenge the final outputs with one primary output frozen
            # and all other latches continuously requesting power.
            pilot_fault = a in ('U97205','U97202')
            deadline = .0231 if pilot_fault else 30
            for t in [0.,times[b]/2,times[b]+phase+1e-6,deadline]:
                levels = dict.fromkeys(times,True)
                levels[a] = stuck
                levels[b] = t < times[b]+phase
                ready = levels['U97205'] and levels['U97202']
                cold = ready and levels['U97201'] and levels['U97203']
                if t >= deadline:
                    assert not cold and (not ready if pilot_fault else ready)
                if stuck and t==0:
                    assert cold and ready
    # A claimed receiver state without healthy rails cannot create real zero.
    for stn,sys,diag,valid,live,quiet,burst in itertools.product((0,1),repeat=7):
        ok = stn and sys and diag
        rx_live = ok and live
        rx_zero = ok and valid and (quiet or (live and burst))
        assert not (rx_zero and not rx_live) or (ok and valid and quiet)
        assert not (rx_zero and rx_live and not quiet) or (ok and valid and burst)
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
        assert r[6] <= (30 if r[1]==7 else .022 if r[1]=='fixed' else .0052)
    for channel,lo,hi in model.proof():
        assert (.04 < lo < hi < .48) if channel=='quiet' else (10 < lo < hi < 14)
    for source, budget in [('BREF',45),('V5',55),('CTRL_3V3',.2)]:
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
    assert all(model.cap(n)==1e-9 for n in ('C97050','C97054','C97307'))
    for channel,case,line,pin,ma,outcome in model.pins():
        if line<=31.5 or case=='normal':
            assert pin<.5 and ma<1., (channel,case,line)
        if line>=53.3 and case in ('top short','bottom open'):
            assert outcome=='pin limit'
    for case,voltage,bias,ma,pin,instant,rail,decision in model.injection():
        assert ma < 1 and instant < pin < .5
        assert (rail<.5) == (case!='excess feed')
    for v,name,metric,unit,x in model.pulses():
        if name=='T4' and metric=='insertion margin':
            assert 2.4 < x < 4.
        if name=='T4' and metric=='C plus bleed':
            assert 64 < x < 65
        if name=='old 10 nF' and metric=='insertion margin':
            assert x < 0
        if unit=='ms' and metric.startswith('1 µF'):
            assert x=='never' if name=='hot leakage adverse' else x<95
    for r in model.release_timing():
        assert (r[-1]=='conditional')==(r[0]=='screen')
    for row in model.shutdown():
        assert (row[-2]<.3)==(row[1]=='screen')
    for row in model.timer_faults():
        if row[2]!='unbounded':
            assert row[2]<=22 and row[3]<30
    for link,shift,ua,hi,lo,result in model.px_levels():
        assert (result=='bounds exceeded')==(shift==.6)
    return rows


def results():
    yield from acquisition.reports()
    yield 'Limits', 'key case class_A earliest_A latest_post_A rise_room_A max_A_per_us_12us UV_low_V UV_high_V OV_low_V OV_high_V', check_limits()
    yield 'Times', 'timer code div_min div_max nominal_s min_s max_s', model.gates()
    yield 'Paths', 'hot_factor current_A path resistance_mohm drop_V loss_W', model.paths()
    yield 'Attachment', 'post_V C_nF L_uH R_mohm E_mJ first_peak_A peak_us half_cycle_us first_A2s unclamped_V', model.attach()
    yield 'Pulse', 'V case screen unit value', model.pulses()
    yield 'Fault', 'V loop_mohm L_uH prospective_A to_15A_us at_12us_after_15A_A magnetic_mJ rectangle_A2s disposition', model.faults()
    yield 'Bias', 'domain ref allocation_mA basis', model.bias()
    yield 'Area', 'scope type package count x_mm y_mm sum_mm2', model.area()
    yield 'Placement', 'group positions rectangles_mm2 trial_at_60pct_mm2 refs', model.placement()
    yield 'Monitor', 'mode lower_crossing_V upper_crossing_V', model.proof()
    yield 'Injection', 'case input_V other_uA both_pins_mA max_drive_V initial_step_V off_rail_V status', model.injection()
    yield 'Coupling', 'state barriers_pF stray_pF slew_V_per_us current_mA qualification', model.coupling()
    yield 'Kit', 'scope ref MPN copies each total status', model.kit()
    yield 'Unpowered', 'channel fault input_V abs_pin_V ideal_short_mA outcome', model.pins()
    yield 'Collapse', 'datum case bulk_uF load_mA disable_us feed_uA dV_per_ms time_ms tau_us worst_excess_V result', model.shutdown()
    yield 'Release', 'case home_ticks timeout_ticks edge_ms first_ms last_ms early_bound_ms late_bound_ms result', model.release_timing()
    yield 'Timers', 'device fault pilot_expiry_ms hold_expiry_s qualification', model.timer_faults()
    yield 'Levels', 'link P2_offset_V load_uA high_margin_V low_margin_V result', model.px_levels()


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
    subprocess.run([avr, '-mmcu=attiny1627', *BASIC[1:], 'controller.c', 'sequence.c',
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
    print(f'Tap S4 verified {pins} pins, {vectors} logic combinations, {count} latched faults. HOLD.')


if __name__ == '__main__':
    main()
