"""Alternative material definitions for #86. No native circuit or interlock changes."""
import csv
from dataclasses import dataclass, replace
from pathlib import Path

HERE = Path(__file__).resolve().parent


def table(stem):
    with (HERE / (stem + '.csv')).open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    assert all(None not in r and None not in r.values() for r in rows), stem
    return rows


@dataclass(frozen=True)
class Site:
    group: str
    n: int
    description: str
    mpn: str
    rate: str
    scope: str


def original():
    rows = table('Base')
    kit = {s['key']: Site(s['group'], int(s['units']), s['description'], s['mpn'],
                          s['rate'], s['scope']) for s in rows}
    assert len(kit) == len(rows)
    return kit


S3 = 'Starter taps'
BAT = 'Battery path'
RAILS = 'Aux rails'
STN = 'Station guards'
HD = 'Head guards'
CTRL = 'Control'
FEED = 'Transfer'
JAW = 'Jaw harness'
DOCK = 'Dock'
COST = 'Bare PCBs'
CAT = 'Catalog'
WIRING = 'Installation'
BODY = 'Mechanics'
FUNC = 'Functions'
OPEN = 'Part gaps'
OFFERS = {(s['tag'], s['mpn']): s for s in table('Quotes')}
assert len(OFFERS) == len(table('Quotes'))


def put(kit, key, group, n, detail, mpn='', fallback='', scope=FUNC):
    """Insert a single site. No implicit replacement or zero-dollar line."""
    assert key not in kit and (fallback or mpn) and detail and n >= 1, key
    if ('New', mpn) in OFFERS or ('Base', mpn) in OFFERS:
        fallback, scope = '', CAT
    elif mpn:
        assert fallback, (key, mpn)
        scope = OPEN
    kit[key] = Site(group, n, detail, mpn, fallback, scope)


def change(kit, key, detail, mpn='', fallback='', n=None):
    rec = kit.pop(key)
    put(kit, key, rec.group, n or rec.n, detail, mpn, fallback,
        rec.scope if rec.scope in (COST, WIRING, BODY) else FUNC)


def s3_rate(m):
    if m.startswith('CRCW2512'):
        return 'POWER_R'
    if m.startswith('TNPW'):
        return 'PRECR'
    if m.startswith('CRCW'):
        return 'RES'
    if m.startswith(('CGA5', 'C1210')):
        return 'BULK'
    if m.startswith('C'):
        return 'CAP'
    if m.startswith('LTC6993'):
        return 'S3_TIMING'
    if m.startswith('1327'):
        return 'S3_FP'
    return {'D2F-01F-D3': 'S3_SWITCH', '0324.375MXP': 'S3_AUX',
            'TLV9022DDFR': 'CMP', 'SMCJ33CA-E3/57T': 'TVS'}.get(m, '')


def starter(kit):
    """Freeze S3 in place of the entire old tap allowance, not as an increment."""
    targets = {k for k, v in kit.items() if v.group == S3}
    assert len(targets) == 11, targets
    for key in targets:
        del kit[key]
    for s in table('S3'):
        k, m = 'SharedStation.' + s['Ref'], s['Candidate_MPN']
        if s['Status'] == 'DNP':
            assert int(s['Units_per_station']) == 0
            continue
        put(kit, k, S3, 3 * int(s['Units_per_station']), s['Role'], m, s3_rate(m))
    for s in table('S3Hardware'):
        ishead = s['Scope'] == 'Head'
        name = ('SharedHead.' if ishead else 'SharedStation.') + s['Ref']
        m = s['Additional_MPN']
        put(kit, name + '.' + m, S3, (1 if ishead else 3) * int(s['Units_per_scope']),
            s['Purpose'], m, s3_rate(m))
    for s in table('S3Key'):
        if s['Key'] == 'H':
            m = s['Candidate_MPN']
            wire = m == 'Insulated wire'
            put(kit, 'HKey.' + s['Role'], S3, 3,
                'H key ' + s['Pin_a'] + ' to ' + s['Pin_b'] + ' ' + (s['Ohm'] or 'link'),
                '' if wire else m, 'WD' if wire else s3_rate(m), WIRING)
    for ref, n, label, detail in [
        ('K9671', 3, 'S3_BODY', 'Local spring carriage and detent'),
        ('J9671', 3, 'S3_NOSE', 'Local shutter and dead-front nose'),
        ('J91005', 1, 'S3_DOG', 'Head dog seal and bushings'),
        ('J9680', 3, 'S3_KEY', 'Key carrier on captive lead'),
        ('F9671_F9673', 6, 'S3_ISO', 'Separate insulated fuse cradles'),
    ]:
        put(kit, ref + '.Body', S3, n, detail, '', label, BODY)


def slide(kit):
    """Same station order everywhere. Only the sole occupied head has monitors."""
    refs = next(r['refs'] for r in table('S3Placement') if r['group'] == 'dock monitor').split()
    assert len(refs) == 27
    for ref in refs + ['R9682']:
        rec = kit.pop('SharedStation.' + ref)
        assert rec.n == 3
        kit['SharedHead.' + ref] = replace(rec, n=1)
    for k in ('SharedStation.K9671', 'SharedStation.K9671.1327FP',
              'SharedStation.K9671.1327G6FP', 'K9671.Body'):
        del kit[k]
    for k, site in list(kit.items()):
        if site.group == S3 and site.mpn in ('1327FP', '1327G6FP'):
            change(kit, k, site.description + ' in bulk bag', site.mpn + '-BK')
    put(kit, 'SharedHead.K9671', S3, 1, 'Spring slide moves J91005 directly', '', 'S3_BODY', BODY)
    put(kit, 'SharedHead.SlideInhibit', S3, 1, 'Positive anti-reclose latch and trip', '', 'S3_KEEP')
    put(kit, 'SharedStation.S9674_5.cams', S3, 3, 'Insulated followers return from each moving pole',
        '', 'S3_REWORK', BODY)
    put(kit, 'SharedStation.U97320.valid', S3, 3, 'Local V5 proof, freshness and returned validity',
        '', 'S3_VALID')
    put(kit, 'SharedHead.U97322.valid', S3, 1, 'Head stale-proof latch and heartbeat qualification',
        '', 'S3_VALID')
    put(kit, 'SharedStation.J9680.tails', S3, 30, 'Offboard XH header to isolated key circuits',
        '', 'WD', WIRING)
    for ref in ('U97320', 'J9671', 'U97200'):
        name = 'SharedStation.' + ref
        kit[name] = replace(kit[name], description={
            'U97320': '2+2 isolation. Local validity + challenge return and POST + framed proof',
            'J9671': 'Shuttered fixed contacts. Mate only to sprung moving head J91005',
            'U97200': 'Independent per-pack release tests. 18 and 19 read fresh challenge and V5 validity',
        }[ref])


def murata(kit):
    change(kit, 'Fab.Carrier', '2L Murata carrier rerouted 70 µm and trim pads', '', 'Carrier')
    change(kit, 'Carrier.U2501', 'U91001 single isolated 18–75 V 12 V/10 A. H key only',
           'UWE-12/10-Q48N-C')
    put(kit, 'Carrier.R86ab', RAILS, 2, '499k + 499k TRIM pin 6 to local -Sense for 11.940 V nominal',
        'RT0603BRD07499KL')
    # 15 A fast-blow input protection, on the converter leg after the primary store.
    put(kit, 'Carrier.FU86', FEED, 1, 'Independent 15 A fast-blow converter input. DC/let-through open',
        '0324015.MXP', 'FMAIN')
    put(kit, 'Carrier.FU86.support', FEED, 1, 'Insulated termination close to converter',
        '', 'S3_ISO', BODY)


def bucks(kit):
    for block, u, top, trim in [('915', '91002', '7K32', '13R0'),
                                 ('916', '91003', '4K53', '47R')]:
        change(kit, 'SharedHead.U' + u, '12 A synchronous buck. 1.2 MHz FCCM ILIM-1', 'TPS56C215RNNR')
        pre = 'SharedHead.R' + block
        change(kit, pre + '03', 'RM_L MODE to AGND 51k 1%', 'CRCW060351K0FKEA')
        change(kit, pre + '04', 'RM_H VREG5 to MODE 200k 1%', 'CRCW0603200KFKEA')
        change(kit, pre + '05', 'VOUT through series upper pair to FB ' + top, 'RT0603BRD07' + top + 'L')
        change(kit, pre + '06', 'FB to AGND 1k', 'RT0603BRD071KL')
        put(kit, pre + '08', RAILS, 1, 'Series trim at hot end ' + trim,
            'CRCW060313R0FKEA' if trim == '13R0' else 'RT0603BRD0747RL', 'PRECR')
        if block == '916':
            put(kit, pre + '09', RAILS, 1, 'Upper pair additional 13 Ω for 3.354 V nominal',
                'CRCW060313R0FKEA')
        change(kit, 'SharedHead.C' + block + '05', 'VREG5 bypass, target 4.7 µF effective at 4.7 V',
               'CGA5L1X7R1C106K160AC')
        put(kit, 'SharedHead.L' + block + '01', RAILS, 1, 'SW to VOUT 1.5 µH 27 A 3 mΩ max',
            'SRP1265A-1R5M')
        put(kit, 'SharedHead.C' + block + '20', RAILS, 1, 'Feedforward across complete top pair 150 pF',
            'C0603C151J5GACTU')
        put(kit, 'SharedHead.C' + block + '21', RAILS, 1, 'Soft-start 22 nF X7R', '', 'CAP')


def window(kit):
    # Dual tap sense in one local package. Existing two independent overvoltage circuits stay.
    change(kit, 'SharedHead.R91705', '10.53 V nominal trim part A 9k09', 'RT0603BRD079K09L')
    put(kit, 'SharedHead.R91708', RAILS, 1, '10.53 V nominal trim part B 240R',
        'TNPW0603240RBEEA', 'PRECR')
    change(kit, 'SharedHead.R91706', 'TPS552892 FB lower 1k20', 'RT0603BRD071K2L', 'PRECR')
    change(kit, 'Control.U8200', 'Local and true load-end V10_AUX window, open drains', 'TLV9024PWR')
    put(kit, 'Control.U8200R', CTRL, 3, 'Private 3 V voltage reference from 5 V', 'REF35300QDBVR')
    put(kit, 'Control.C8200R', CTRL, 6, 'Reference bypass and output 1 µF X7R', '', 'CAP')
    put(kit, 'Control.U8200V', CTRL, 3, 'Fail-low monitored reference and window freshness into BIAS_OK',
        '', 'LOGIC')
    for prefix in ('Control.R820', 'Control.R820Remote'):
        for suffix, detail, mpn in [
            ('3', 'UV top 24.0k', 'TNPW060324K0BEEA'),
            ('4', 'UV low 10k', 'RT0603BRD0710KL'),
            ('5', 'OV upper part A 24k', 'TNPW060324K0BEEA'),
            ('5b', 'OV upper part B 1k2', 'RT0603BRD071K2L'),
            ('5d', 'OV upper part C 1k', 'RT0603BRD071KL'),
            ('5c', 'OV low 10k', 'RT0603BRD0710KL')]:
            name = prefix + suffix
            if name in kit:
                change(kit, name, detail, mpn, 'PRECR')
            else:
                put(kit, name, CTRL, 3, detail, mpn, 'PRECR')
    put(kit, 'B10.Rsense', 'Internal wiring', 6,
        'Dedicated protected remote Kelvin pair cross-board beyond original links', '', 'LEAD', WIRING)
    put(kit, 'Control.U8200D', CTRL, 3, 'Differential fail-low load-end translation and return proof',
        '', 'AMP')


def stores(kit):
    """Sustain the direct C502 bleed. No timeout-based release."""
    for k, n, kind in [('Bank.K211' + str(i), 1, HD) for i in range(1, 7)] + [
            ('Tee.K90007', 3, STN)]:
        change(kit, k, 'NC Form B switched discharge with separate status sensing', 'AQY410EHAX')
        put(kit, k + '.LED', kind, n, 'Private LED drive and current limit', '', 'LED_DRIVE')
        put(kit, k + '.sense', kind, n, 'Actual resistor-side voltage witness with active test',
            '', 'AMP')
    del kit['Disconnect.K90012']
    put(kit, 'Disconnect.R90203.sense', STN, 3,
        'DISCHG_FB actual challenged HV_LOCAL decay', '', 'AMP')
    change(kit, 'Power.R580', '10 mΩ 3 W independent 2-pin damper A', 'WSLP2512R0100FEA')
    put(kit, 'Power.R581', 'Power', 3, '10 mΩ 3 W independent 2-pin damper B', 'WSLP2512R0100FEA')
    change(kit, 'Control.C8223', '180 nF effective ±20% CMD_F to AGND', '', 'CAP')
    for key, text, m, rate in [
        ('Bank.R2103', '150 Ω on retained independent mechanical NC', 'LTO100F150R0FTE3', 'PULSE'),
        ('Disconnect.R90203', 'Direct HV_LOCAL 330k', 'CRCW2512330KFKEG', 'POWER_R'),
        ('Tee.R90169', '8k2 1 W switched at C502', 'CRCW25128K20FKEG', 'POWER_R'),
        ('SharedHead.R91002', '7k50 1 W primary fixed', 'CRCW25127K50FKEG', 'POWER_R'),
        ('Front.R414', '22 Ω precharge pulse', 'LTO100F22R00FTE3', 'PULSE'),
        ('Collector.R2401', '100 Ω precharge pulse', 'LTO100F100R0FTE3', 'PULSE'),
        ('SharedHead.R91206', '3.3 Ω guarded transfer', 'LTO100F3R300FTE3', 'PULSE'),
        ('Brake.U5010', 'Dedicated precision reference', 'REF5025EIDR', 'REF'),
    ]:
        change(kit, key, text, m, rate)
    change(kit, 'SharedHead.R91106', 'Parallel 24 Ω pulse pair for 12 Ω',
           'LTO100F24R00FTE3', 'PULSE', n=2)
    del kit['Brake.R5013']
    for i in (1, 2):
        change(kit, 'SharedHead.C9200' + str(i), 'Individual reverse-isolated reserve',
               'EEU-FS1E122')
        change(kit, 'SharedHead.R9200' + str(i), 'Independent reserve decay 7k5',
               'CRCW25127K50FKEG', 'POWER_R')
    for i in (4, 5):
        put(kit, 'Brake.C501' + str(i), HD, 1, 'REF5025 input or output 2.2 µF', '', 'CAP')
    for i in range(3):
        change(kit, 'Brake.R501' + str(i), ('92k' if i < 2 else '10k') + ' total 300 ppm',
               '', 'R_BRK')
    put(kit, 'Brake.R5018', HD, 1, '732k feedback 1% installed', 'TNPW0603732KBEEA', 'PRECR')
    for i in range(4):
        change(kit, 'Brake.R502' + str(i), '5.6 Ω per parallel leg. 100 J group open',
               'LTO100F5R600FTE3', 'PULSE')


def drivers(kit):
    """Same 100 V electronic branch cuts and separate veto stages."""
    for x in ('X9650', 'X9652'):
        key = 'SharedStation.' + x
        change(kit, key, '3-wire V5 gated isolated floating drive', 'TPSI3050QDWZRQ1')
        gated_pair(kit, key, STN)
    # X9651 already purchased separately. Never charge a third driver.
    for k, s in list(kit.items()):
        if s.mpn == 'IPP023N10N5':
            change(kit, k, '100 V TOLL replaces TO-220. New lands and cooling required',
                   'IPT015N10N5ATMA1')
    for key in ('Disconnect.K90013', 'Disconnect.K90014'):
        change(kit, key, 'Dry contact health loop. Second pole test only', 'TX2-12V')
        put(kit, key + '.driver', STN, 3, 'Coil switch and energized-to-prove suppression',
            '', 'DC_DRV')


def gated_pair(kit, key, grp):
    for k, p, m, rate, why in [
        ('Rmode', 1, 'TNPW060311K0BEEA', 'PRECR', 'PXFR 11k'),
        ('Rdown', 1, 'CRCW060310K0FKEA', 'RES', 'EN pull down'),
        ('Rgate', 2, 'CRCW060310R0FKEA', 'RES', '10 Ω gate stopper per FET'),
        ('Rgs', 2, 'CRCW060347K0FKEA', 'RES', '47k gate to own source'),
        ('Cin', 2, 'CGA3E1X7R1E105K080AC', 'CAP', 'VDDP ≥1 µF effective'),
        ('Cb', 1, 'C0603C104K5RACTU', 'CAP', 'VDDP 100 nF bypass'),
        ('Cdiv', 2, 'CGA5L1X7R1C106K160AC', 'BULK', 'Secondary split store ≥4.7 µF effective each'),
        ('Dgs', 1, '', 'TVS', 'Gate clamp referenced to source'),
        ('Permit', 1, '', 'LOGIC', 'Independent enable veto beyond driver'),
    ]:
        put(kit, key + '.' + k, grp, 3 * p, why, m, rate)


def hybrid(kit):
    """Experimental, outside the main case. Both electronic poles are independent of U401."""
    for i in ('P', 'N'):
        name = 'Front.K8101.' + i
        put(kit, name, BAT, 3, '16 A resistive NO on ' + i + ' requires 2 mΩ hot and no-load break',
            'G2R-1A-E- DC12')
        e = 'Front.K90008.' + i
        put(kit, e, BAT, 6, 'Two 100 V back-to-back FETs on ' + i + ' per pack',
            'IPT015N10N5ATMA1')
        put(kit, e + '.U', BAT, 3, 'Private V5 floating driver', 'TPSI3050QDWZRQ1')
        gated_pair(kit, e, BAT)
        put(kit, e + '.Clamp', BAT, 3, 'Local rated bidirectional interruption clamp', '', 'CLAMP')
    del kit['Front.K8101'], kit['Front.K90008']
    change(kit, 'Front.K401', '22 Ω limited precharge, NO', 'G5LE-1 DC12')
    change(kit, 'Front.K402', 'Zero-differential main bypass NO requires 2 mΩ hot',
           'G2R-1A-E- DC12')
    for k in ('K8101.P', 'K8101.N', 'K90008.P', 'K90008.N', 'K401', 'K402'):
        put(kit, 'Front.' + k + '.Proof', BAT, 3, 'Independent direct state challenge and feedback',
            '', 'DC_PROOF')
        if not k.startswith('K90008'):
            put(kit, 'Front.' + k + '.Coil', BAT, 3, 'Dual fail-off veto and coil flyback limit',
                '', 'DC_DRV')


def assembly(kit):
    # Seven populated power faces. Tail has six empty, separately insulated wells.
    for end, count, female in [('HeadFace', 1, False), ('StationA', 3, True),
                               ('StationB', 3, False), ('Tail', 1, True)]:
        name = 'Harness.' + end
        tail = end == 'Tail'
        grp = 'Tail and guards' if tail else DOCK
        if not tail:
            for marker, n, code, why in [
                ('Ag', 6, '261G3-LPBK', '10 AWG silver crimp'),
                ('R', 5, '1327FP-BK', 'Shuttered locked P1 and P3–P6'),
                ('B', 1, '1327G6FP-BK', 'Sole P2 return'),
            ]:
                put(kit, name + '.' + marker, grp, count * n, why, code)
            put(kit, name + '.Seal', grp, count, 'Key and redundant insulating seals',
                '', 'WELL', BODY)
        put(kit, name + '.Sig', grp, count, 'S1–10 in new 12-way body',
            '43025-1200' if female else '43020-1200')
        put(kit, name + '.SigEnd', grp, count * (6 if tail else 10),
            'Independent pilot terminations', '43030-0002' if female else '43031-0002')
        put(kit, name + '.Clk', grp, count, 'Separate clock insert and contacts', '', 'CLK', WIRING)
    for k in ('Harness.HeadFace', 'Harness.StationFace', 'Harness.Tail'):
        del kit[k]
    change(kit, 'Harness.Trunk', '18 separate 86 mm AWG10 copper segments and tee insulation',
           '', 'TRUNK')
    # The existing signal loom includes through conductors, pairs and split pilots.
    for side, female in [('Lead', True), ('Port', False)]:
        k = 'Harness.BatteryPort.' + side
        for suffix, qty, m, why in [
            ('Ag', 6, '261G3-LPBK', 'J101 force crimp'),
            ('Red', 3, '1327FP-BK', 'J101 positive shield'),
            ('Black', 3, '1327G6FP-BK', 'J101 negative shield'),
            ('Signals', 3, '43025-1000' if female else '43020-1000', 'J102/J103 keyed 5+5 body'),
            ('Ends', 30, '43030-0002' if female else '43031-0002', 'J102/J103 isolated signal crimp'),
        ]:
            put(kit, k + '.' + suffix, JAW, qty, why, m)
        for suffix, m in [('J404', '43025-2400' if female else '43020-2400'),
                          ('J405', '43025-0200' if female else '43020-0200')]:
            put(kit, 'Harness.' + suffix + '.' + side, 'AC wiring', 1,
                'Guarded isolated low-energy coupler', m)
        put(kit, 'Harness.ACsignals.' + side, 'AC wiring', 26, 'J404/405 pilot crimp',
            '43030-0002' if female else '43031-0002')
    change(kit, 'Harness.BatteryPort', 'Captive keyed jaw adapter lock neck', '', 'GLOVE')
    change(kit, 'Harness.ACsignals', '4 insulated J404/405 rear guards', '', 'PLUG', n=4)
    put(kit, 'Harness.ACsignals.cuts', 'AC wiring', 26,
        '26 individual 0.4 m AWG24 signal conductors before offcut', '', 'SIGNAL24', WIRING)
    change(kit, 'Harness.Branch', 'J104 replaced by two permanent guarded splice lands. Four test tabs stay',
           '', 'BOND', n=6)
    for k, m in [('KJ', 'ERJP06F4991V'), ('V', 'ERJP06F1002V'), ('TH', 'RA73F1J4K99BTDF')]:
        name = 'Clip.' + k
        change(kit, name, kit[name].description + ' provisional rating', m)
    # Include 10 mm at each tail and 0.5 mm tolerance on all four fuse leads.
    change(kit, 'Harness.Fuse', 'One isolated 223.852414 mm set of four wires per station',
           '', 'FUSE16')


def simplify(kit):
    """Keep hot copper and the independent six-fold branch protection."""
    change(kit, 'Fab.Control', '70 x 106 mm 6L through-only. 70 µm outer copper. No blind holes',
           '', 'CTL6')
    change(kit, 'Fab.Supervisor', '6L through-only head logic with interface bus kept separate',
           '', 'HEAD6')
    for k in ('CAD.S01', 'CAD.S02', 'CAD.S03', 'CAD.S04', 'CAD.H01', 'CAD.H03',
              'CAD.H04', 'CAD.H06', 'CAD.C02', 'CAD.L03'):
        del kit[k]
    put(kit, 'Fold.5052', 'Shell stock', 1,
        'One 36 x 48 blank for sidewalls and tray folds. Preserve separate floor insulation',
        '7126', 'SHELL', BODY)
    put(kit, 'Fold.insulators', 'Shell stock', 5,
        'Separate four liners plus impact isolation inside case', '', 'ELECT', BODY)
    # Removing assembly of 105 separate roots leaves the same screened fin geometry.
    for k in ('CAD.S10B', 'CAD.S10D'):
        del kit[k]
    change(kit, 'CAD.S05', 'Skived or extruded duct roof, base with fan pocket and integral 35 fins',
           '', 'EXTR')


def suffixes(kit):
    mapping = {
        'LTC1968IMS8': 'LTC1968IMS8#PBF', 'TLV3201DBVR': 'TLV3201AIDBVR',
        'REF5025EID': 'REF5025EIDR', 'SN74HCS74PW': 'SN74HCS74PWR',
        'SN74HCS08PW': 'SN74HCS08PWR', 'SN74HCS32PW': 'SN74HCS32PWR',
        'SN74LVC1G04': 'SN74LVC1G04DBVR', 'INA241A3DGKR': 'INA241A3IDGKR',
    }
    for k, line in list(kit.items()):
        if line.mpn in mapping:
            change(kit, k, line.description + ' ordering suffix trial', mapping[line.mpn])


def supervisor(kit):
    """Separate the analog bus ceiling from the new logic-rail trim."""
    # This exact code was still on the unpriced #84 allowance at all three stations.
    common = 'RT0603BRD0778K7L'
    cooling = kit['Cooling.R90331']
    assert cooling.mpn == common and cooling.rate == 'PRECR' and cooling.n == 3
    change(kit, 'Cooling.R90331', cooling.description, common)
    for n in ('3', '4'):
        change(kit, 'Supervisor.R215' + n, '78k7 upper section of independent bus ceiling',
               common)
    change(kit, 'Supervisor.R2155', '10k lower arm at U2104.2', 'RT0603BRD0710KL')
    put(kit, 'Supervisor.R2154b', 'Supervisor', 1, 'Upper stack series trim 1k2',
        'RT0603BRD071K2L')
    for name in ('Supervisor.R2160', 'Supervisor.R2161'):
        del kit[name]
    put(kit, 'Supervisor.U2156', 'Supervisor', 1, 'Private 3 V ceiling reference', 'REF35300QDBVR')
    put(kit, 'Supervisor.C2156ab', 'Supervisor', 2, '1 µF private reference bypass', '', 'CAP')
    put(kit, 'Supervisor.U2157', 'Supervisor', 1, 'Reference valid and unpowered isolation veto',
        '', 'LOGIC')


def upright(kit):
    for suffix, units, text, m, allowance in [
        ('R47K', 12, 'Four 47 kΩ 1206 test protection sites per station', 'CRCW120647K0FKEA', 'HV'),
        ('C110', 6, 'Two formed C11000 100 x 16 x 0.40 mm straps per can', '', 'STRAP'),
        ('Pins', 6, 'Upper braze and insulated support', '', 'FOOT'),
        ('Guard', 3, 'Lug cradle vent cowl shield ties and dry protected probe well', '', 'INSERT'),
        ('Lugs', 12, 'Individual protected sense stamping', '', 'FOOT'),
        ('Leads', 9, 'LED control pair and independent midpoint witness', '', 'LEAD'),
    ]:
        put(kit, 'C502.' + suffix, STN, units, text, m, allowance,
            BODY if allowance == 'INSERT' else WIRING)


def residual(kit):
    """A and B remain on separate packages with separate logic and references."""
    for group, project, pairs in [
        (HD, 'HeadZero', [(49, 50), (51, 52), (56, 57), (58, 59)]),
        (STN, 'SourceZero', [(63, 64), (67, 68)]),
    ]:
        for a, b in pairs:
            k = project + '.U901'
            change(kit, k + str(a), 'Residual channels formerly in ' + str(a) + ' and ' + str(b),
                   'TLV9024PWR')
            del kit[k + str(b)]
            put(kit, k + str(a) + '.PU', group, 4 * (1 if group == HD else 3),
                'Individual open-drain pull-up 10k to same local domain', 'CRCW060310K0FKEA')


def crest(kit):
    """Sensitivity only. Open inhibits R535 and R546 retain zero installed units."""
    for r in ('U535', 'R545'):
        del kit['Control.' + r]
    change(kit, 'Control.R544', 'BR_I to BR_FILT 15 kΩ', 'RT0603BRD0715KL', 'PRECR')
    change(kit, 'Control.C539', 'BR_FILT to PGND 120 nF', 'C0603C124K5RACTU', 'CAP')
    change(kit, 'Control.U536', 'Mean limit and latch instead of BR_RMS comparator',
           'TLV3201AIDBVR')
    put(kit, 'Branch.L86', STN, 3, '3.3 µH series after C502 storage before R502',
        'SRP1265A-3R3M')
    put(kit, 'Branch.L86.mount', STN, 3, 'Support and clamp return. Pulse proof open',
        '', 'FOOT', WIRING)
    put(kit, 'Branch.L86.clamp', STN, 3, 'Independent turn-off clamp', '', 'CLAMP')
    put(kit, 'Branch.L86.valid', STN, 3, 'Fault-integral interlock beyond two direct comparators',
        '', 'LOGIC')


def laps(kit):
    """Cold-only alternative. Through bars and blind tail, no change to pilots or clock."""
    for end in ('HeadFace', 'StationA', 'StationB'):
        for ext in ('Ag', 'R', 'B'):
            del kit['Harness.' + end + '.' + ext]
    del kit['Harness.Trunk']
    for name, n, why, code, rate in [
            ('stock', 1, 'C110-H02 12 x 12 x 0.025 in for 18 through and six head blades', '19856', ''),
            ('tee', 18, 'Insulated welded midpoint pad and standoff', '', 'FOOT'),
            ('well', 24, 'Dielectric interleaf boot on each blade', '', 'SPACER'),
            ('frame', 3, 'Six independent insulated spring pressure shoes per joint', '', 'INSERT'),
            ('platen', 6, 'Compression and reaction members', '', 'DIE'),
            ('draw', 12, 'Four captive frame screws per occupied seam', '', 'FAST'),
            ('silver', 36, 'Surface finish allowance per active landing', '', 'PLATE')]:
        put(kit, 'Lap.' + name, DOCK, n, why, code, rate, BODY)


def lean(kit):
    """Pressure test. No credit even for parts retired in this combined scenario."""
    laps(kit)
    crest(kit)
    hybrid(kit)
    for side, scan, controller in [('A', '65', '40'), ('B', '69', '41')]:
        del kit['SourceZero.U901' + scan]
        key = 'Disconnect.U901' + controller
        change(kit, key, 'Lane ' + side + ' dead proof and local scan combined', '', 'ZERO')
        put(kit, key + '.extra', STN, 3, 'Extra scan inputs and independent timeout per lane',
            '', 'MUX')
