"""Generate and verify a compact HOLD variant of the frozen I1 and board inputs."""
import argparse
from collections import defaultdict
import csv
import io
from pathlib import Path
import re
import math
from hashlib import sha256
import tempfile

import native

HERE = Path(__file__).resolve().parent
BASE = native.BASE
# This assembly replays the retired central architecture. The distributed
# stations have their own live Control, Power and Interconnect checks.
CENTRAL = native.CENTRAL


def read(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def inventory():
    for r in read(BASE / 'interfaces/Parts.csv'):
        yield r['Assembly'], r['Ref'], r['MPN'], int(r['Compact_qty']), r['Kind']
    # Preserve the physical comparison population, independent of current CAD.
    for r in read(BASE / 'Parts.csv'):
        feature = bool(re.match(r'(TP|J|H)\d', r['reference']))
        qty = 0 if r['dnp'] == '1' or feature else 3
        yield r['board'], r['reference'], r['value'], qty, 'PCB' if feature else 'DNP' if not qty else 'FIT'
    for r in read(BASE / 'Supervisor/Parts.csv'):
        yield 'Supervisor', r['Reference'], r['MPN'], int(r['Qty']), r['Compact']


def changes(parts):
    retired = defaultdict(dict)
    for r in read(HERE / 'changes.csv'):
        name = r['Project']
        refs = set()
        for token in r['Retire'].split():
            if token == '*':
                refs.update(ref for (p, ref), (_, qty, _) in parts.items()
                            if p == name and qty and not ref.startswith('INT'))
            elif token.startswith('!'):
                refs.remove(token[1:])
            elif '-' in token:
                prefix, lo, hi = re.fullmatch(r'([A-Z]+)(\d+)-(\d+)', token).groups()
                refs.update(prefix + str(i) for i in range(int(lo), int(hi)+1))
            else:
                refs.add(token)
        for ref in sorted(refs):
            assert parts[name, ref][1] and ref not in retired[name], (name, ref)
            retired[name][ref] = r['Reason']
    return retired


def board_population(parts):
    """Diff the inhibited native BOMs against the two archived layout seats."""
    for board in native.BOARDS:
        drawing = {r['Ref']:r for r in read(CENTRAL/board/'Netlist.csv') if r['Pin_nets']}
        bom = {r['Ref']:r for r in read(CENTRAL/board/'BOM.csv')}
        old = {ref:item for (p,ref),item in parts.items() if p==board and item[2]!='PCB'}
        assert all(r['Kit']=='3' and r['Per_station']=='1' and r['State']=='HOLD' and
                   r['Value']==drawing[k]['Value'] for k,r in bom.items())
        if board=='Control':
            assert {k for k,r in drawing.items() if r['Population']=='FIT'}==set(bom)
            assert {k for k,r in drawing.items() if r['Population']=='DNP'}=={'JP602','R535','R546'}
        for k in sorted(old.keys() | bom.keys()):
            prior,old_qty,kind=old.get(k,('-',0,'ADD'))
            if k not in bom:
                reason='Existing open link' if k in drawing else 'Removed from native schematic'
                yield board,k,kind,prior,old_qty,0,'DNP',reason,'HOLD'
            elif not old_qty or prior!=bom[k]['Value']:
                item=bom[k]
                reason='Native addition' if not old_qty else 'Native value change'
                choice=' '.join(dict.fromkeys((item['Value'],item['Candidate_MPN'])))
                yield board,k,kind,prior,old_qty,item['Kit'],choice,reason,'HOLD'
        print(board, len(bom), 'fitted per station, native schematic only')


def population(parts, retired):
    migration = read(BASE.parent / 'verification/shared/Migration.csv')
    for row in migration:
        p, ref = row['location'], row['ref']
        if p in native.BOARDS:
            assert ref not in {x['Ref'] for x in read(BASE/p/'BOM.csv')}, (p,ref)
        else:
            assert (ref in retired.get(p, {})) == (ref != 'U2501')
        assert parts[p, ref][:2] == (row['old_MPN'], int(row['compact'])), (p, ref)
    assert sum(int(row['known_devices']) for row in migration if row['ref'] != 'U2501') == 63
    yield from board_population(parts)
    for (p, ref), (value, qty, kind) in sorted(parts.items()):
        if p in native.BOARDS:
            continue
        reason = retired.get(p, {}).get(ref)
        if p == 'Supervisor' and ref in native.LIMITS:
            _, revised, candidate = native.LIMITS[ref]
            yield p, ref, kind, value, qty, qty, revised+' '+candidate, 'U2104 direct-feed limits', 'HOLD'
        elif reason or kind == 'DNP' or (kind in ('RFQ','BUY') and qty == 0 and p != 'Pod'):
            yield p, ref, kind, value, qty, 0, 'DNP', reason or ('Existing open link' if kind == 'DNP' else 'Expansion only'), 'HOLD'
    for ref, voltage in [('U91002','SYS5'), ('U91003','SYS3V3'), ('U91004','SYS10V5')]:
        yield 'SharedHead', ref, 'STAGE', '-', 0, 1, voltage, 'Single head stage. See SharedHead BOM', 'HOLD'


def record(name, header, data, write):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(header.split())
    writer.writerows(data)
    file = HERE / name
    if write:
        file.write_text(stream.getvalue())
    elif file.read_text() != stream.getvalue():
        raise SystemExit(f'Check {file} against inputs and regenerate with --write')



def trunk():
    rails = ['BUS48','SYS_RET','SYS12','SYS5','SYS3V3','SYS10V5']
    for i, rail in enumerate(rails, 1):
        pin = 'P' + str(i)
        source = f'Head.J9106.{pin}'
        for j in (1, 2, 3):
            a = f'S0{j}.J9105A.{pin}'
            b = f'S0{j}.J9105B.{pin}'
            yield rail, source, a, 'keyed mate', 'HOLD'
            yield rail, a, b, 'through', 'HOLD'
            yield rail, a, f'S0{j}.J9601.{pin}', 'branch', 'HOLD'
            source = b
        yield rail, source, f'Tail.J9107.{pin}', 'individual insulated well. NO CONTACT', 'HOLD'


def cold_mates():
    for n in (1, 2, 3):
        for i, net in enumerate(('TAP_OUT', 'PRESS_N'), 1):
            mate = 'Head.J91005.' + str(i) if n == 1 else 'NC'
            role = 'head key and two-pole start' if n == 1 else 'dead front / no key / plunger released'
            yield net, f'S0{n}.J9671.{i}', mate, role, 'HOLD'


def screen():
    # Retain only as a legacy placement sensitivity for prior copper studies.
    taps = read(BASE.parent / 'verification/shared/Feeders.csv')
    rho = 17.2e-9 * (1 + 0.00393 * (85 - 20))
    for rail, points in native.ROUTES.items():
        xy = [tuple(map(float, p.split())) for p in points]
        length = sum(math.dist(a,b) for a,b in zip(xy, xy[1:]))
        front = math.dist(xy[0], xy[1])
        resistance = rho * 1000 * (front/native.WIDTH[0] + (length-front)/native.WIDTH[1]) / 0.07
        # Sensitivity: two complete Ø0.30 barrels at 20 µm plating over 1.6 mm.
        barrels = rho * 1000 * 3.2 / (math.pi * 0.30 * 0.020)
        total = resistance + barrels
        for row in taps:
            if row['rail'] == 'SYS'+rail[1:] and row['case'] in ('run', row['rail']):
                amps = float(row['trunk_A'])/3
                data = length, amps, 1000*resistance, 1000*barrels, 1000*total*amps, 1000*total*amps**2
                yield rail, row['case'], *native.WIDTH, '70', *(f'{x:.5f}' for x in data), 'HOLD'


def terminals():
    idx = {}
    for r in read(BASE / 'interfaces/Pins.csv'):
        idx['.'.join([r['Assembly'], r['Ref'], r['Pin']])] = r['Net']
    for name in ('', 'Supervisor'):
        for r in read(BASE / name / 'Pins.csv'):
            if r.get('board') in native.BOARDS:
                continue
            idx['.'.join([r.get('board',name), r['reference'], r['pin']])] = r['net'].lstrip('/')
    for board in native.BOARDS:
        for r in read(CENTRAL/board/'Netlist.csv'):
            for token in r['Pin_nets'].split():
                pin,net=token.split('=',1)
                idx[f"{board}.{r['Ref']}.{pin}"]=net
    for r in read(BASE / 'ClockHead/Leads.csv'):
        idx['ClockHead.'+r['lead']] = r['net']
    shared = {r['ref']+'.'+r['pin']: r['net'].split('/')[-1] for r in read(HERE.parent / 'Pins.csv')}
    for r in read(CENTRAL/'Power/Endpoints.csv'):
        assert idx['Power.'+r['Power']]==r['Net'],r
        other=r['Mate']
        if other=='Disconnect.J104.2':
            assert idx[other]=='TEE_N' and r['Remote_net']=='PGND'
        elif other.startswith('SharedStation.'):
            assert shared[other.split('.',1)[1]]==r['Remote_net'],r
        else:
            assert idx[other]==r['Remote_net'],r
    for rail, a, b, _, _ in trunk():
        for pin in (a,b):
            if '.J9106.' in pin or '.J9601.' in pin:
                assert shared[pin.split('.',1)[1]] == rail
    # Only the head has a mating actuator. Two raw battery conductors stop
    # at the first docking face. Retain the inactive sockets on S02 and S03.
    for rail, origin, end, _, _ in cold_mates():
        pole = origin.rsplit('.', 1)[1]
        assert shared['J9671.' + pole] == rail
        if end != 'NC':
            assert shared[end.split('.', 1)[1]] == {'TAP_OUT':'START_P', 'PRESS_N':'START_N'}[rail]
            idx[origin] = rail
    # These four pressure contacts exist only at the S01 moving head.
    # Both ends are buffered and share the existing P2 reference.
    px = ('PX_POST','PX_DATA','PX_LIVE','PX_ZERO')
    for i, rail in enumerate(px,1):
        assert shared[f'J97350.{i}'] == shared[f'J9672.{i}'] == rail
        idx[f'S01.J9672.{i}'] = rail
    rows = read(HERE / 'Handoff.csv')
    for r in rows:
        assert r['Scope'] in ('H','S') and r['Requirement'] and None not in r
        for k in ('From','To'):
            pin = r[k]
            if pin.count('.') == 1:
                target = {'SRC_SUM':'BUS48', 'PGND':'STN_RET_HIGH_CURRENT'}.get(r['Net'], r['Net'])
                assert shared[pin] == target, (pin,shared[pin],target)
            if pin.count('.') == 2:
                assert pin in idx, pin
                if r['Net'] in ('SYS_RET','PGND','HEAD_RET_SHARED'):
                    if pin=='HeadBias.J405.2':
                        assert r['Net']=='HEAD_RET_SHARED' and idx[pin]=='MON_RET' and r['To']=='U94005.3'
                        continue
                    assert idx[pin] in ('PGND','TEE_N','HEAD_RET','CLK_R_ISO','AUX_R','BUS_RET'), pin
    changed = {(row['From'],row['To']):row['Net'] for row in rows}
    expected = {
        'J9001':'VIN_PRI', 'J9002':'PRI_RET', 'J9003':'HEAD_RET_SHARED',
        'J9004':'RUN12', 'J9005':'EN_DRIVE_N'
    }
    for ref, net in expected.items():
        pin = 'Carrier.'+ref+'.1'
        assert [v for (a,b),v in changed.items() if pin in (a,b)] == [net], ref
        assert idx[pin] == ('AUX_R' if ref == 'J9003' else net)
    for i, rail in enumerate(px,1):
        assert changed[f'J97350.{i}',f'S01.J9672.{i}'] == rail
    assert changed['J91005.1','S01.J9671.1'] == 'START_P'
    assert changed['J91005.2','S01.J9671.2'] == 'START_N'
    assert changed['Power.J554.1','Disconnect.J104.2'] == 'PGND'
    assert changed['J9601.P4','F9601.1'] == 'SYS5'
    assert changed['J9601.P3','Cooling.F1401.1'] == 'SYS12'
    assert changed['U93003.5','ClockHead.J3804.1'] == 'CLOCK_3V3'
    assert changed['X9604.3','Control.J7451.1'] == 'V5'
    assert changed['X9605.3','Control.J7453.1'] == 'V3V3'
    assert changed['X9606.3','Control.J670.1'] == 'V10_AUX'
    for a,b,rail in (
        ('X9604.3','Power.J7801.1','V5'),('X9604.2','Power.J7802.1','PGND'),
        ('U97320.14','Control.J7620.1','POST_OK'),('U97320.13','Control.J7621.1','COLD_CLEAR'),
        ('Front.R401.2','Control.TP8401.1','SNS_HI'),('Front.R401.3','Control.TP8402.1','SNS_LO'),
        ('Front.J560.1','Control.J560.1','L_IN'),('Control.J676.1','Power.J576.1','CMD_DIG'),
        ('Control.TP1220.1','Station.TP1220.1','TAP_OK'),
        ('Control.TP1805.1','Station.TP1805.1','CLK_RX'),
        ('Control.TP1305.1','Station.TP1305.1','CLK_OK'),
        ('Station.TP1305.1','Cooling.U90147.18','CLK_OK'),
        ('Control.TP1207.1','Station.TP1207.1','POWER_OK'),
        ('Tee.U90094.4','Station.J7614.1','RET_OK'),
        ('Station.J7614.1','Control.J7614.1','RET_OK'),
        ('Control.TP1309.1','Station.TP1309.1','FAST_TRIP'),
        ('Control.TP8403.1','Station.TP8403.1','PACK_DAC')):
        assert changed[a,b]==rail, (a,b)
        if a in idx:
            assert idx[a]==rail, a
        assert idx[b]=={'Power.J7801.1':'SYS5'}.get(b,rail),b
    assert idx['Front.R401.4']=='PROT' and idx['Front.K90008.2']=='BAT_RAW'
    assert idx['Station.U90109.6']==idx['Station.U90110.3']=='TAP_OK'
    assert idx['Station.U90102.4']==idx['Station.U90110.1']==idx['Station.U90111.1']=='FAST_TRIP_N'
    assert idx['Station.U90113.6']==idx['Station.U90119.6']=='POWER_OK'
    assert idx['Station.U90117.3']==idx['Station.U90123.3']=='CLK_RX'
    # Inherited Tee AND requires two unavailable signals. No forced clear.
    assert [idx['Tee.U90094.'+p] for p in ('1','3','6')]==['RET_PG','OVPG_A','OVPG_B']
    assert idx['Station.U90102.2']=='FAST_TRIP'
    assert not any(k.startswith(('Control.J7401.', 'Control.J7404.', 'Front.R8400.',
                                 'Station.U90108.', 'Station.U90103.', 'Station.U90106.',
                                 'Station.TP1312.', 'Station.TP1216.', 'Control.R501.')) for k in idx)
    assert not any(k.startswith(('X9650.', 'U97200.', 'U98300.')) for k in shared)
    assert all('K90011' not in (a+b) for (a,b), net in changed.items() if net != 'NC')
    assert idx['Collector.J106.P4'] == 'AUX_R'
    for key in ('U90139.12','U90139.13','U90140.24','U90141.24'):
        assert changed['Disconnect.'+key,'NC'] == 'NC'




def limits():
    old = read(BASE / 'Supervisor/Parts.csv')
    supervisor = {r['Reference']: r['Value'] for r in old}
    assert all(supervisor[ref] == row[0] for ref, row in native.LIMITS.items())
    assert all(supervisor[ref] == '100k 0.1%' for ref in ('R2161','R2163'))
    assert (native.LIMITS['R2160'][1], native.LIMITS['R2162'][1]) == ('33k2 0.1%', '50k5 0.1%')
    rails = {r['case']:r for r in read(HERE.parent / 'SharedHead/Windows.csv') if r['rail']=='SYS3V3'}
    old_v, old_i = 3.3*20.06/1.294, 3.3*(1/1.487 - 0.5)/0.01
    for grade, rail, drift in [('nominal','selected',0), ('initial','selected',0),
                               ('100K','selected',100), ('100K_aged_source','aged',100)]:
        for s in ([0] if grade=='nominal' else [-1, 1]):
            corner = {-1:'min', 0:'nom', 1:'max'}[s]
            v = float(rails[rail]['source_'+corner+'_V' if s else 'target_V'])
            sense = s * (0.0001 + 5e-6*drift)
            ref = s * (0.001 + 25e-6*drift)
            ratio = (1-ref)/(1+ref)
            trip_v = v*(1 + 19.06*(1+sense)/(1-sense))/(1 + .332*ratio)
            trip_i = v*(1/(1 + .505*ratio) - .5)/.01
            assert trip_v < old_v and trip_i < old_i
            yield grade, corner, *(f'{x:.6f}' for x in (v, trip_v, trip_i, old_v, old_i)), 'HOLD'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--check', action='store_true')
    modes.add_argument('--write', action='store_true')
    parser.add_argument('--cad', type=Path, help='create and verify native projects in a new directory')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Enable Python assertions.')
    parts = {(p, ref): (v, q, kind) for p, ref, v, q, kind in inventory()}
    retired = changes(parts)
    record('Population.csv', 'Project Ref Type Previous Compact_old Compact_new Variant Reason Status',
           population(parts, retired), args.write)
    # Obsolete station overlays must never alter either native board.
    assert not retired.keys() & set(native.BOARDS)
    print('HOLD. Legacy interface and supervisor retirements', sum(map(len,retired.values())))
    terminals()
    record('Limits.csv', 'Case Corner Vref_V Trip_V Trip_A Old_nom_V Old_nom_A Status', limits(), args.write)
    record('StartPair.csv', 'Local_net From To Connection Status', cold_mates(), args.write)
    record('Trunk.csv', 'Net From To Connection Status', trunk(), args.write)
    record('Copper.csv', 'Rail Case Width_F_mm Width_B_mm Cu_um Length_mm Tap_A Trace_mohm Vias_mohm Drop_mV Loss_mW Status',
           screen(), args.write)
    with tempfile.TemporaryDirectory() as home:
        path = args.cad.resolve() if args.cad else Path(home) / 'scratch'
        path.mkdir(parents=True)
        def projects():
            for name in sorted(set(retired) | set(native.BOARDS) | {'Panel','Raw','Collector','Station','Front'}):
                group = set(retired.get(name, {}))
                group.update(ref for (p,ref), (_,qty,kind) in parts.items()
                             if p == name and not qty and kind in ('RFQ','BUY'))
                project = native.generate(name, group, path)
                if args.cad:
                    native.verify(project, group, home)
                if name=='Power':
                    fp = project/'WireHands.pretty'/native.shunts.LAND
                    assert fp.read_bytes() == native.shunts.AUTHORITY.read_bytes()
                    yield fp.relative_to(path), sha256(fp.read_bytes()).hexdigest()
                for file in sorted(project.glob('*.kicad_*')):
                    if file.suffix in ('.kicad_sch','.kicad_sym','.kicad_pcb'):
                        yield file.relative_to(path), sha256(file.read_bytes()).hexdigest()
        record('Sources.csv', 'File SHA256', projects(), args.write)


if __name__ == '__main__':
    main()
