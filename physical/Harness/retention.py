"""Physical volumes for insulation and load transfer at the harness checkpoint."""
from terminals import WIRE
from joining import add
from tubes import s
from solid import block, bore, union, cyl, Y, Z


def support(r, key, shape, part, label, material=s.GF):
    add(r.model, key, label, shape, 'Retention', family='Support', color=s.SHELL,
        material=material, process='machine', part=part)


def bed(r, key, shape, label):
    add(r.model, key, label, shape, 'Retention', family='Bed', color=s.WHITE,
        material='SI 5145', process='bond', part='Retaining bed')


def rear(r):
    # Suspended from UpperRear rather than from any terminal. Straddle TH5.
    body = union(block(61.35, 112.45, 80.50, 68.95, 151., 82.65),
                 block(61.35, 112.45, 77.20, 68.95, 115., 80.75),
                 block(61.35, 116.35, 76.75, 68.95, 121.55, 80.75),
                 block(61.35, 131.35, 76.75, 68.95, 132.10, 80.75),
                 block(61.35, 143.40, 77.05, 68.95, 150.60, 80.75))
    support(r, 'RearCarrier', body, 'H-REAR', 'Suspended bus and signal carrier')
    bed(r, 'TieBed', block(61.35, 112.20, 77.20, 68.95, 112.45, 82.65), 'UpperRear aft')
    for key, a, b, z in (('BUS1', 116.35, 121.55, 76.50),
                         ('BUS2', 131.35, 132.10, 76.50),
                         ('Rear', 143.40, 150.60, 76.80)):
        bed(r, key+'Bed', block(61.35, a, z, 68.95, b, z+.25), key+' carrier')
    support(r, 'SideCarrier', block(86.35, 108., 66.15, 89.65, 111.90, 82.75),
            'H-SIDE', 'Interlock hanger')
    for mark, z in (('Low', 65.90), ('High', 82.75)):
        bed(r, 'Side'+mark, block(86.35, 108., z, 89.65, 111.90, z+.25), 'S7 bridge '+mark)
    support(r, 'WetCarrier', union(block(82.25, 35., 74.85, 87.95, 43.80, 75.95),
                                   block(84.45, 43., 74.85, 87.95, 46.70, 75.95)),
            'H-WET-BRIDGE', 'Common strip hanger')
    bed(r, 'WetLow', block(82.25, 35., 74.60, 85.45, 43.80, 74.85), 'WET strip')
    bed(r, 'WetHigh', block(84.45, 42., 75.95, 87.95, 46.70, 76.20), 'StopPost1 underside')


def battery(r):
    # The west of J7840 is covered before the negative feed is dressed.
    bed(r, 'PostBond', block(107.60, 39.70, 9.20, 112.10, 46.50, 9.30), 'J7840 separator bed')
    shield = block(107.60, 39.70, 9.30, 112.10, 46.50, 9.70)
    add(r.model, 'PostBarrier', 'BATN over J7840', shield, 'Protection', family='Shield',
        color=s.AMBER, material='FR-4 bare', process='route', part='H-POST')
    bed(r, 'SaddleBed', block(107.35, 52.30, 9.20, 117.40, 60.30, 9.45), 'Twin feed offload to mask')
    tools = [cyl(WIRE[10].od, (x, 52.10, 11.64), 8.40*Y) for x in (109.80, 114.15)]
    for key, a, b in (('Bottom', 9.45, 11.64), ('Top', 11.64, 14.10)):
        saddle = bore(block(107.35, 52.30, a, 117.40, 60.30, b), *tools)
        support(r, 'Feed'+key, saddle, 'H-FEED-'+key.upper(), 'Bonded battery saddle '+key)


def risers(r):
    for m, piece in r.material.items():
        e = piece.b
        if e.method != 'RISE' or not e.pin.startswith('Power.'):
            continue
        x, y, z = map(float, e.p)
        if piece.stock.awg == 14:
            diameter, finish = (3.70, 16.10) if m == 'OUT_F' else (3.98, 17.40)
        else:
            diameter, finish = (2.80 if m == 'RH_R504_1' else 3.80), 16.10
        tools = [m+'_MetalB', m+('_JacketB' if piece.window else '_Jacket'), m+'_JoinB']
        r.cover(m+'_Foot', e.pin+' · strain fillet', cyl(diameter, (x, y, 9.20), (finish-9.20)*Z), tools)


def intake(r):
    # No potting at the NTC. Two mirrored open side shells capture the elbow
    # against a central divider. End apertures relieve the bare leads.
    support(r, 'InletWeb', block(62.92, 12.10, 47.05, 63.62, 19.65, 56.70),
            'H-AIR-WEB', 'NTC lead divider')
    for x, sign, side in ((62., -1, 'Left'), (64.54, 1, 'Right')):
        split = x-.92*sign
        body = block(split, 12.10, 47.05, x+1.35*sign, 19.65, 56.70)
        void = block(split-.1*sign, 12.55, 47.55, x+.87*sign, 19.10, 56.75)
        entry = block(split-.1*sign, 12.0, 47.40, x+.55*sign, 12.60, 48.60)
        body = bore(body, void, entry, cyl(1.40, (x, 18.65, 54.90), 1.90*Z))
        support(r, 'Inlet'+side, body, 'H-AIR-'+side.upper(), 'NTC vented guard '+side)
    bed(r, 'InletBed', block(62.92, 11.85, 47.15, 63.62, 12.10, 48.85),
        'Divider to InletClip only. Keep off sensor')


def retain(r):
    rear(r)
    battery(r)
    risers(r)
    intake(r)
    r.cover('FanEnds', 'Two individually blinded fan tails',
            block(92., 197., 20.26, 94.40, 199., 23.40), ['PARK_3_Jacket', 'PARK_4_Jacket'])


def hardware(r):
    r.terminals()
    r.sensor()
    r.thermal()
    r.signals()
    r.common()
    r.buses()
    r.positive()
    retain(r)
    return r.model
