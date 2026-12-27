"""Check auxiliary populations, isolation boundaries and cross-sheet ports against KiCad."""

from collections import defaultdict


POWER_SHEETS = {'HeadBias', 'Guardian', 'Loops', 'Tee', 'Disconnect', 'Cooling', 'Front', 'Station'}
# Only these names may be local to a child. Two isolated nets with the
# same basename must never look like a valid cross-sheet join.
CHILDREN = {
    'HeadBias': [('BusBias', set(), {'BUS_5V', 'BR12', 'BUS_RET', 'AUX_R', 'HOLD12'})],
    'Disconnect': [('Auxiliary', {
        'TAPDRV', 'TAPEN', 'TEE_EN12', 'TEE_H', 'TEE_M', 'TEE_PRI', 'TEE_PX',
    }, {'RET10', 'PGND', 'ALLOW_B', 'TAPG', 'TAPSS'})],
    'Cooling': [('FanBias', {
        'BIAS_ON_N', 'COIL_RAW', 'FAN_BASE', 'FAN_BST1', 'FAN_BST2', 'FAN_COMP',
        'FAN_FB', 'FAN_FF', 'FAN_ILIM', 'FAN_IN', 'FAN_MODE', 'FAN_OV', 'FAN_RT',
        'FAN_RUN', 'FAN_SET', 'FAN_SLEW', 'FAN_SW1', 'FAN_SW2', 'FAN_UV', 'FAN_VC',
        'FAN_VCC', 'RTN_LOCAL',
    }, {'SAFE3', 'FAN_SW', 'COIL12', 'COIL_FLT_N', 'BIAS_ALLOW', 'PGND'}),
                ('Cutoff', {'BIAS_CLR_N', 'BIAS_HOLD', 'BIAS_Q'}, {
                    'PORT_REQ', 'PORT2_REQ', 'PORT_HEALTH', 'PORT_LOCKED', 'RET_OK', 'INPUT_LOSS_N',
                    'BIAS_GRACE', 'BIAS_ARM', 'BIAS_KEEP', 'PACK_PROOF', 'BIAS_CLOSE', 'SAFE3', 'PGND',
                })],
}


def checked_name(page, path):
    net = path.lstrip('/')
    if page in CHILDREN:
        name = net.split('/')[-1]
        owners = [child for child, local, _ in CHILDREN[page] if name in local]
        assert len(owners) <= 1
        assert net == (owners[0] + '/' + name if owners else name), (page, path)
        return name
    return net


def check_auxiliary(page, register, xml, bom):
    parts = {p['Ref']: p for p in register('Parts') if p['Assembly'] == page}
    boxes = {p['Ref']: p for p in register('Envelopes') if p['Assembly'] == page}
    symbols = {c.get('ref'): c for c in xml.findall('components/comp')}
    assert len(symbols) == len(xml.findall('components/comp'))
    assert {ref for ref in symbols if not ref.startswith('X98')} == {
        ref for ref in parts if not ref.startswith('INT')}
    population = {p['Reference']: p for p in bom}
    assert len(population) == len(bom)
    expected = {ref for ref, p in parts.items()
                if int(p['Compact_qty']) and not ref.startswith('INT')}
    assert set(population) == expected, (page, set(population) ^ expected)
    for ref, part in parts.items():
        box = boxes[ref]
        for key in ['Assembly', 'Kind', 'MPN', 'Compact_qty', 'Expansion_qty', 'Single_qty', 'Status']:
            assert box[key] == part[key], (ref, key)
        assert box['Role'] == part['Description'] and part['Status'] == 'HOLD', ref
        if ref.startswith('INT'):
            continue
        if ref not in population:
            assert all(int(part[k + '_qty']) == 0 for k in ['Single', 'Compact', 'Expansion']), ref
            if part['Kind'] == 'DNP':
                assert symbols[ref].find("property[@name='dnp']") is not None, ref
            continue
        actual = population[ref]
        assert actual['MPN'] == part['MPN'], (ref, actual['MPN'], part['MPN'])
        assert actual['Status'] == part['Kind'] + ' HOLD', ref
        assert actual['Datasheet'] == part['URL'], ref
        role = symbols[ref].find("property[@name='Role']").get('value')
        assert actual['Value'] + ' / ' + role == part['Description'], ref
        assert symbols[ref].find("property[@name='exclude_from_board']") is not None, ref
        qty = [int(part[k + '_qty']) for k in ('Single', 'Compact', 'Expansion', 'Instrument')]
        assert qty == ([1, 3, 14, 0] if page in {'Tee', 'Cooling', 'Disconnect', 'Station', 'Front'}
                       else [0, 1, 1, 0]), (ref, qty)
    check_totals(page, register, parts, boxes)
    audit = next(r for r in register('Audit') if r['Page'] == page)
    assert len(symbols) == int(audit['Symbols']), page
    pins = {(r['Ref'], r['Pin']): (r['Net'], r['Function'])
            for r in register('Pins') if r['Assembly'] == page}
    observed = {}
    active = 0
    crossing, private = defaultdict(set), defaultdict(set)
    for net in xml.findall('nets/net'):
        path = net.get('name')
        name = '-' if path.startswith('unconnected-') else checked_name(page, path)
        nodes = net.findall('node')
        if name != '-':
            active += len(nodes)
            if page in CHILDREN:
                locations = {symbols[n.get('ref')].find('sheetpath').get('names') for n in nodes}
                for child, _, _ in CHILDREN[page]:
                    if '/' + child + '/' in locations:
                        (private if len(locations) == 1 else crossing)[child].add(name)
        for node in nodes:
            ref = node.get('ref')
            if not ref.startswith('X98'):
                key = ref, node.get('pin')
                assert key not in observed, key
                observed[key] = name, node.get('pinfunction')
    for child, local, ports in CHILDREN.get(page, ()):
        assert private[child] == local, (page, child, private[child] ^ local)
        assert crossing[child] == ports, (page, child, crossing[child] ^ ports)
    assert observed == pins, (page, list(observed.items() ^ pins.items())[:8])
    assert active == int(audit['Connected_pins']), (page, active)
    if page == 'Cooling':
        check_rails(register)


def check_totals(page, register, parts, boxes):
    # The inventory includes integration allowances absent from the KiCad BOM.
    assembly = next(r for r in register('Assemblies') if r['ID'] == page)
    for k in ['Compact', 'Single', 'Expansion', 'Instrument']:
        assert int(assembly[k + '_units']) == sum(int(p[k + '_qty']) for p in parts.values()), page
    rfq = sum(int(p['Compact_qty']) for p in parts.values() if p['Kind'] == 'RFQ')
    unpriced = sum(int(p['Compact_qty']) for p in parts.values() if not p['Estimate_USD'])
    assert rfq == int(assembly['Compact_RFQ_units']) and unpriced == int(assembly['Compact_unpriced'])
    fit = next(r for r in register('PartitionFit') if r['Assembly'] == page)
    sums = defaultdict(float)
    for row in boxes.values():
        if not int(row['Compact_qty']):
            continue
        vol = float(row['L_mm']) * float(row['W_mm']) * float(row['H_mm']) / 1000
        assert abs(float(row['Unit_box_cm3']) - vol) <= 0.000051, row['Ref']
        sums[row['Geometry']] += vol
        if row['Kind'] == 'RFQ':
            sums['RFQ_subset'] += vol
    loose = sums['candidate'] + sums['estimate']
    for k, expected in [('Candidate', sums['candidate']), ('Estimate', sums['estimate']),
                        ('RFQ_subset', sums['RFQ_subset']), ('Reserved', sums['reserved']),
                        ('Uplift', loose * .35), ('Unplaced', loose * 1.35)]:
        assert abs(float(fit[k + '_cm3']) - expected) <= .000501, (page, k, expected)


def check_rails(register):
    # Preserve electrical constraints even when both the drawing and CSVs
    # are changed. Check output pairs and line-side isolation independently.
    nets = defaultdict(list)
    pins = defaultdict(dict)
    parts = {r['Ref']: r for r in register('Parts')}
    for row in register('Pins'):
        ref, pin, net = row['Ref'], row['Pin'], row['Net']
        assert pin not in pins[ref], (ref, pin)
        pins[ref][pin] = net
        if net != '-':
            nets[net].append(ref + '.' + pin)
    signals = {s['Signal']: s for s in register('Signals')}
    assert set(signals) == set(nets)
    for name, items in nets.items():
        assert len(items) == int(signals[name]['Pin_count']), name
        assert sorted(items) == sorted(signals[name]['Endpoints'].split()), name

    for row in register('Handoff'):
        if row['Partition'] not in POWER_SHEETS:
            continue
        ref, pin = row['Endpoint'].split('.')
        assert pins[ref][pin] == row['Net'], row
        assert parts[ref]['Assembly'] == row['Partition'] and row['Status'] == 'HOLD', row

    def require(ref, mpn, order):
        assert parts[ref]['MPN'] == mpn, ref
        assert pins[ref] == {str(i): n for i, n in enumerate(order.split(), 1)}, ref

    isolated = [
        ('U90004', 'R90024', '05', 'HOLD12', 'HEAD_5V', 'HEAD_RET'),
        ('U90005', 'R90025', '05', 'HOLD12', 'RUN5_A', 'RUN_R_A'),
        ('U90006', 'R90026', '05', 'HOLD12', 'RUN5_B', 'RUN_R_B'),
        ('U90007', 'R90027', '05', 'HOLD12', 'BUS_5V', 'BUS_RET'),
        ('U3802', 'R90030', '05', 'CLK_DC', 'CLK_RAW', 'CLK_R_ISO'),
        ('U90010', 'R90034', '12', 'HOLD12', 'BR12', 'BUS_RET'),
        ('U90012', 'R90037', '12', 'HOLD12', 'MON_RAW', 'MON_RET'),
        ('U90015', 'R90038', '12', 'HOLD12', 'DOCK12', 'DOCK_R'),
        ('U90021', 'R90060', '12', 'HOLD12', 'HEALTH12', 'HEALTH_R'),
        ('U90042', 'R90090', '12', 'HOLD12', 'CUT12_A', 'BUS_RET'),
        ('U90060', 'R90104', '12', 'HOLD12', 'CUT12_B', 'BUS_RET'),
        ('U90088', 'R90155', '05', 'OVA12', 'OVP5_A', 'PGND'),
        ('U90091', 'R90162', '05', 'OVB12', 'OVP5_B', 'PGND'),
        ('U90130', 'R90183', '12', 'TAP12', 'ISO12', 'ISO_SRC'),
    ]
    for ref, bleed, volts, feed, output, common in isolated:
        assert parts[ref]['MPN'] == 'SCWN03A-' + volts, ref
        assert pins[ref] == dict(zip('2 3 9 11 14 16 22 23'.split(),
                                    ['AUX_R', 'AUX_R', '-', '-', output, common, feed, feed])), ref
        mpn = 'RC0603FR-074K7L'
        if output.startswith('OVP5'):
            mpn = 'RC2512FR-0775RL'
        if output in {'BR12', 'CUT12_A', 'CUT12_B', 'ISO12'}:
            mpn = 'RC2512FR-07412RL'
        require(bleed, mpn, output + ' ' + common)
    assert {k for k, p in parts.items() if p['MPN'].startswith(('SCW', 'UWS-'))} == (
        {i[0] for i in isolated} | {'U8107'})
    require('U8107', 'UWS-12/4.5-Q12N-C', 'TAP12 AUX_R AUX_R PGND PGND - RET10 RET10')
    require('U90131', 'UCC5350SBDR', 'SAFE3 ISO_EN VETO_ISO PGND ISO12 ISO_H ISO_L ISO_SRC')
    require('U90132', 'SN74LVC1G126DBVR', 'OVPG_A OVP_A_BUF PGND VETO_ISO SAFE3')
    for i, signal in enumerate(['RET_PG', 'OVPG_A', 'OVPG_B'], 1):
        require(f'U9017{i}', 'SN74LVC1G17DBVR', f'- {signal}_RAW PGND {signal} SAFE3')
        require(f'R9035{i}', 'RC0603FR-07100KL', f'{signal}_RAW PGND')
    require('U90174', 'SN74LVC1G17DBVR', '- OVP_A PGND OVP_A_BUF SAFE3')
    require('R90354', 'RC0603FR-07470RL', 'OVP_A_BUF SAFE3')
    require('U90090', 'SN74LVC1G14DBVR', '- OVP_A PGND OVN_A SAFE3')
    require('U90093', 'SN74LVC1G14DBVR', '- OVP_B PGND OVN_B SAFE3')
    require('U90105', 'SN74LVC1G14DBVR', '- INPUT_LOSS_LOCAL PGND INPUT_LOSS_N SAFE3')
    require('Q90013', 'BSS138W-7-F', 'INPUT_LOSS_N PGND INPUT_LOSS')
    require('R90355', 'RC0603FR-0710KL', 'INPUT_LOSS_N PGND')
    assert set(nets['INPUT_LOSS']) == {'J7616.1', 'Q90013.3'}
    assert set(nets['INPUT_LOSS_LOCAL']) == {'U90098.18', 'U90147.19', 'R90174.2', 'U90105.2'}
    require('R90184', 'RC0603FR-0710KL', 'OVP_A OVP5_A')
    require('R90185', 'RC0603FR-0710KL', 'VETO_ISO SAFE3')
    require('R90319', 'RC0603FR-07470RL', 'OVPG_A PGND')
    require('R90188', 'DNP', 'ISO_REQ ISO_EN')
    require('R90198', 'DNP', 'ALLOW_B TAPEN')
    require('U90137', 'UCC27511DBVR', 'RET10 TEE_EN12 TEE_EN12 PGND PGND TAPEN')
    require('U90138', 'TPSI3052QDWZRQ1', 'TEE_EN12 TEE_PX TEE_PRI PGND TAPSS TEE_M TEE_H TAPDRV')
    require('R90201', 'RC0603FR-0710KL', 'TAPEN PGND')
    require('R90202', 'RC0603FR-07100KL', 'TAPG TAPSS')
    require('R90200', 'RC2010FR-071KL', 'TEE_EN12 PGND')
    require('R90196', 'RC0603FR-0720KL', 'TEE_PX PGND')
    require('C90193', 'CKG57KX7R2A225M335JH', 'TEE_H TEE_M')
    require('C90194', 'CKG57KX7R1C156M335JH', 'TEE_M TAPSS')
    require('C90195', 'CKG57NC0G2E304J500JH', 'TEE_PRI PGND')
    assert not {'TEE12', 'TEE5', 'TAPBST', 'TEE_REQ'}.intersection(nets)
    assert set(nets['TAPSS']) == {'Q90009.3', 'Q90010.3', 'U90138.5', 'R90202.2', 'C90194.2'}
    assert set(nets['TAPG']) == {'Q90009.1', 'Q90010.1', 'R90199.2', 'R90202.1'}
    assert set(nets['FAN_SW']) == {'K90015.2', 'D90011.2'}
    assert set(nets['FAN_F']) == {'F1401.2', 'K90015.1'}
    require('K90015', 'RFQ-K', 'FAN_F FAN_SW BIAS_CLOSE BIAS_OPEN')
    require('U90180', 'SN74HCS21PWR',
            'PORT_REQ PORT_HEALTH - PORT_LOCKED PORT2_REQ PACK_PROOF PGND '
            'BIAS_CLR_N PACK_PROOF BIAS_KEEP - BIAS_HOLD RET_OK SAFE3')
    require('U90181', 'SN74HCS74PWR',
            'BIAS_CLR_N SAFE3 BIAS_ARM SAFE3 BIAS_Q - PGND - - SAFE3 PGND PGND PGND SAFE3')
    require('U90182', 'SN74HCS32PWR',
            'INPUT_LOSS_N BIAS_GRACE BIAS_HOLD PGND PGND - PGND - PGND PGND - PGND PGND SAFE3')
    for i, net in enumerate(['PORT_REQ', 'PORT_HEALTH', 'PORT_LOCKED', 'RET_OK',
                             'INPUT_LOSS_N', 'BIAS_GRACE', None, None, 'BIAS_ARM',
                             'BIAS_KEEP', 'PORT2_REQ'], 40):
        if net:
            require(f'R903{i}', 'RC0603FR-07100KL', net + ' PGND')
    require('R90346', 'DNP', 'BIAS_Q BIAS_CLOSE')
    require('R90347', 'RC0603FR-0710KL', 'BIAS_CLOSE PGND')
    assert parts['R90346']['Kind'] == 'DNP'
    assert set(nets['BIAS_CLOSE']) == {'K90015.3', 'R90346.2', 'R90347.1'}
    assert set(nets['BIAS_Q']) == {'U90181.5', 'R90346.1'}
    require('D90011', 'STTH2R02A', 'FAN_IN FAN_SW')
    require('D90012', 'SS36-E3/57T', 'COIL12 PGND')
    require('U90145', 'LTC3115IDHD-1#PBF',
            'FAN_RUN FAN_SW2 COIL_RAW PGND PGND FAN_VC FAN_FB FAN_RT FAN_VCC FAN_IN '
            'FAN_VCC FAN_BST2 FAN_BST1 FAN_IN FAN_SW1 FAN_VCC PGND')
    require('U90170', 'TPS26600RHFR',
            '- - - - - - - COIL_RAW COIL_RAW FAN_UV - FAN_OV FAN_MODE - RTN_LOCAL - PGND - '
            'FAN_ILIM FAN_SLEW - COIL_FLT_N COIL12 COIL12 RTN_LOCAL')
    assert set(nets['RTN_LOCAL']) == {'U90170.15', 'U90170.25', 'R90332.2', 'R90334.2',
                                      'R90335.2', 'R90336.2', 'C90229.2'}
    assert set(nets['COIL_FLT_N']) == {'U90170.22', 'R90337.1', 'U90147.24'}
    assert set(nets['COIL12']) == {'U404.1', 'U90170.23', 'U90170.24', 'R90338.1',
                                  'C90197.1', 'D90012.1', 'B1401.1', 'U90147.11'}
    print('Verified isolated supplies, gate inhibits, tee driver and protected local buck-boost. HOLD.')
