"""Cold-start parts, in installed mm. X runs from the controller to the tail.

J9671 and J91005 are proposed custom contact systems. The contact shapes are
seated tooling gauges. They imply no penetration of the mating conductors.
"""
from model import Part, V, Piece, bounds
from loom import X, Y, Z, box
from hardware import join
from fusebay import pin, rim

GOLD, GRAPHITE, DEEP, SILVER = 'D5A354', '26353D', '132736', '9DAEB3'
TEAL, RED, YELLOW, BLUE = '05877D', 'CA4131', 'F4AB39', '2386A2'
PALE, COBALT, TAN = 'D3E2E3', '3165A0', 'D9AD71'
POSITIONS = {1: (20.5, 55.75), 2: (28.5, 61.75)}
DOG = (20.5, 66.75)
START = (15.25, 60)
BRICK = 'CQB100W8-36S12N'
# Cincon CQB100W8, May 2026 V12 p10. Bottom view faces +Y, so +X is
# drawing left. Nominal body and terminals, separate approach study.
BODY = (-41.25, 17.5, 62.75)
MOUNTS = [(BODY[0]+i*23.6, BODY[2]-i*13.1) for i in (1, -1)]
PINS = ((1, +1, -2, '+VIN'), (2, +1, 0, 'ON/OFF'), (3, +1, 2, '-VIN'),
        (4, -1, 2, '-VOUT'), (5, -1, 1, '-Sense'), (6, -1, 0, 'Trim'),
        (7, -1, -1, '+Sense'), (8, -1, -2, '+VOUT'))


def pinx(x, yz, r, length):
    return Part.makeCylinder(r, length, V(x, *yz), X)


def annulus(x, yz, inner, outer, length):
    return pinx(x, yz, outer, length).cut(pinx(x-1, yz, inner, length+2))


def oblong(x, y, z, w, d, h, along, r):
    s = box(x, y, z, w, d, h)
    return s.makeFillet(r, [e for e in s.Edges if getattr(e.BoundBox, along+'Length')
                            > {'X': w, 'Y': d, 'Z': h}[along] - .01])


def machine(items):
    """Only these physical surfaces change. Keep both board seats in place."""
    pockets = []
    for unit, key, tools in [
        ('Source1', 'MECH_Frame', [pin(START[0], 6, START[1], 2.8, 10)]),
        ('Source1', 'MECH_Frame002', [pinx(3, q, 2.7, 4) for q in (*POSITIONS.values(), DOG)]),
        ('Head', 'MECH_Frame006', [pinx(-8, q, 2.7, 5) for q in POSITIONS.values()]),
        ('Source1', 'MECH_Reserved003', [
            box(7.6, 21.1, 50.6, 21.8, 13.8, 15.8),  # K
            box(7.6, 21.1, 66.4, 15.8, 13.8, 9.0),   # cutoff
            box(24.1, 15, 66.4, 13.8, 6.9, 7.0), box(24.6, 16.6, 65.6, 4.3, 8.3, 1.8),     # fuse and tap
            box(20.6, 15.5, 51.6, 8.0, 5.6, 2.3), box(24.6, 15.5, 54.1, 4.8, 5.6, 11.3),   # R, raw
            box(6.25, 18.3, 53.55, 6.15, 2.8, 15.95),
            box(6.25, 17.55, 52.8, 2.2, 14, 16.9),
            pin(START[0], 15, START[1], 1.9, 6.1)])]:
        item = items[unit+'/'+key]
        old = item.shape.Volume
        for cutter in tools:
            item.shape = item.shape.cut(cutter)
        item.shape = item.shape.removeSplitter()
        assert item.shape.isValid() and len(item.shape.Solids) == 1
        assert 0 < item.shape.Volume < old
        item.title += ' / starter relief'
        if item.family == 'Reserved':
            item.title = 'M02P M02N M03 / available volume reduced'
        pockets.append([unit, key, round(old, 5), round(item.shape.Volume, 5),
                        round(old-item.shape.Volume, 5), 'HOLD'])
    return pockets


def dock(add):
    # Left side of every source. Active state and finger safety still require
    # the contact supplier's shutter, float and stroke design.
    socket = oblong(.40, 16.5, 51.75, 3.6, 16, 19, 'X', 1.6)
    plug = oblong(-4, 16.5, 51.75, 3.60, 16, 19, 'X', 1.6)
    seal = oblong(-.40, 16.5, 51.75, .80, 16, 19, 'X', 1.6)
    seal = seal.cut(oblong(-.5, 17.4, 52.65, 1, 14.2, 17.2, 'X', 1.3))
    for i, yz in POSITIONS.items():
        net, color = ('positive', RED) if i == 1 else ('return', DEEP)
        # Concentric insulation. Nominal nose radial room .55 each way.
        socket = socket.cut(pinx(0, yz, 3.2, 3.2)).cut(pinx(0, yz, 1.25, 5))
        plug = plug.cut(pinx(-5, yz, 1.25, 6))
        add('Source1', 'J9671', f'Contact{i}', f'J9671.{i}  /  {net} recessed',
            pinx(2.4, yz, 1.25, 5.6), GOLD)
        add('Source1', 'J9671', f'Sleeve{i}', f'J9671.{i}  /  wall bushing',
            annulus(4, yz, 1.25, 2.45, 4), color)
        add('Head', 'J91005', f'Contact{i}', f'J91005.{i}  /  {net} spring envelope',
            pinx(-8, yz, 1.25, 10.4), GOLD)
        add('Head', 'J91005', f'Sleeve{i}', f'J91005.{i}  /  wall bushing',
            annulus(-8, yz, 1.25, 2.45, 4), color)
        add('Head', 'J91005', f'Nose{i}', f'J91005.{i}  /  projecting shroud',
            annulus(-.40, yz, 1.25, 2.65, 3.05), color)
        # A formed insulated contact turns onto the rear transfer insert.
        y, z = yz
        add('Head', 'Transfer', f'Flag{i}', f'J91005.{i}  /  sealed {net} turn',
            box(-10.55, y-1.7, z-1.7, 2.55, 36.1-y+1.7, 3.4), color)
    socket = socket.cut(pinx(0, DOG, 2.25, 5))
    add('Source1', 'J9671', 'Socket', 'J9671  /  fixed keyed receptacle', socket, BLUE)
    add('Source1', 'J9671', 'Guide', 'J9671  /  permission plunger guide',
        annulus(4, DOG, 1.65, 2.45, 4), GRAPHITE)
    add('Source1', 'J9671', 'Plunger', 'J9671  /  held permission rod',
        pinx(2.8, DOG, 1.5, 5.2), SILVER)
    add('Head', 'J91005', 'Coupler', 'J91005  /  head end only', plug, GRAPHITE)
    add('Head', 'J91005', 'Dog', 'J91005  /  asymmetric enabling dog',
        pinx(-.40, DOG, 1.6, 3.2), YELLOW)
    add('Head', 'J91005', 'Bead', 'J91005  /  compressed perimeter', seal, TEAL)


def start_switch(add):
    unit, family = 'Source1', 'Starter'
    def put(key, name, shape, c):
        add(unit, family, key, name, shape, c)
    x, z = START
    put('Collar', 'START  /  guard',
        join(rim(x, 1.1, z, 2.7, 3.15, 4.9), rim(x, 6, z, 1.9, 3.15, 1), rim(x, 7, z, 1.9, 2.55, 8)), DEEP)
    put('Button', 'START  /  held position',
        join(pin(x, .5, z, 2.45, 3.6), pin(x, 4.1, z, 1.5, 17.4)), YELLOW)
    # 0.75 mm nominal stroke. Integral keyed cam retracts the permission
    # plunger when seated. Cam internals and contact travel remain open.
    put('K9671', 'K9671  /  two poles NO  /  RFQ', box(8, 21.5, 51, 21, 13, 15), TEAL)
    put('X9671', 'X9671  /  timed cutoff  /  RFQ', box(8, 21.5, 67, 15, 13, 5.8), COBALT)
    for i in range(2):
        ref = 'Q967'+str(i+1)
        put(ref, ref+'  /  local cutoff gauge', box(8.6+i*7.2, 24, 72.8, 6.6, 8, 2.2), DEEP)
    put('DogCam', 'J9671  /  keyed block to K9671', box(8, 19, 64, 4, 2.5, 5), GRAPHITE)
    put('F9671', 'F9671  /  upstream fused tap  /  RFQ',
        box(24.5, 15.5, 67, 13, 6, 6), YELLOW)
    put('R9670', 'R9670  /  Kelvin gauge', box(21, 16, 52, 7.2, 4.25, 1.5), SILVER)
    put('KeyedFeed', 'J101  /  raw tap seat  /  lower junction reserved',
        box(25, 15, 54.5, 4, 6.5, 10.5), GRAPHITE)
    put('FuseShoe', 'J101  /  protected positive seat', box(28, 15, 67, 6, .5, 6), RED)
    put('FuseLink', 'F9671  /  fused input link to K9671', box(25, 17, 66, 3.5, 7.5, 1), RED)
    put('Stem1', 'X9671  /  K9671 control post', box(18, 22, 66, 3, 3, 1), GOLD)
    put('Stem2', 'X9671  /  protected outlet', box(12, 29, 66, 3, 3, 1), GOLD)
    put('Shoe', 'J9671.1  /  protected outlet turn', box(8, 18.8, 54.05, 4, 2.7, 3.4), RED)


def carrier(add):
    def put(key, name, shape, color, family='SYS12'):
        add('Head', family, key, name, shape, color)
    x, y, z = BODY
    # Terminal tails +Y, baseplate against H01 spreader. No protruding bolt
    # heads outside the stop rail. The two tapped positions have clearance
    # through the shim and web. Inserts are simplified nominal M3 bores.
    cold = box(-71, 15, 43.9, 59, 2.2, 37.7)
    film = box(x-28.95, y-.3, z-18.4, 57.9, .3, 36.8)
    base = box(x-28.95, y, z-18.4, 57.9, 1.4, 36.8)
    body = box(x-28.95, y+1.4, z-18.4, 57.9, 11.3, 36.8)
    web = box(x-30, y+12.7, z-21, 60, 1.6, 42)
    for j, (cx, cz) in enumerate(MOUNTS, 1):
        hole = pin(cx, y-1, cz, 1.5, 15)
        base, body = base.cut(hole), body.cut(hole)
        relief = pin(cx, 14, cz, 1.7, 20)
        cold, film = cold.cut(relief), film.cut(relief)
    for n, side, pitch, net in PINS:
        cx, cz = x+side*25.4, z+pitch*3.81
        radius = .75 if n in (4, 8) else .5
        web = web.cut(pin(cx, y+12.5, cz, (.925 if n in (4, 8) else .625), 2.2))
        put(f'Pin{n}', f'U91001.{n}  /  {net}', pin(cx, y+12.7, cz, radius, 4.8), GOLD)
    put('Spreader', 'H01  /  conduction plate', cold, SILVER)
    put('Film', 'H01  /  0.30 insulating pad', film, TEAL)
    put('Base', 'U91001  /  aluminum face allocation', base, SILVER)
    put('U91001', f'U91001  /  {BRICK}', body, DEEP)
    put('Launch', 'PCB2501  /  Carrier 60 x 42', web, TEAL)
    # Reserve the B-side terminal land stack and extend past pin tails.
    for n, (u, v) in enumerate([(11, 6), (17, 6), (43, 6), (49, 6), (12, 17)], 1):
        put(f'J900{n}', f'J900{n}  /  formed tab allowance',
            box(x+30-u-1.6, 31.8, z+v-21-3, 3.2, 4.3, 6), GOLD, 'Transfer')
    # Back-side support and stamped current paths. Separate from Carrier PCB.
    put('Beam', 'M2501  /  transfer leadframe reserve',
        box(-73, 36.1, 43, 66, 1.35, 39).cut(box(-12, 36, 42, 6, 2, 6)), BLUE, 'Transfer')
    for i, bank in enumerate(('911', '912')):
        for j, index in enumerate((1,2,3,4,6)):
            ref = 'Q'+bank+f'{index:02d}'
            put(ref, f'{ref}  /  '+('bus' if i else 'module 1'),
                box(-69.5+8.8*j, 37.45, 54+8*i, 8, 2.2, 6.6),
                BLUE if i else GRAPHITE, 'Transfer')
    put('Q91109', 'Q91109  /  cold pass FET', box(-37.5, 37.45, 71, 8, 2.2, 6.6), GRAPHITE, 'Transfer')
    put('U91101', 'U91101  /  LM5069', box(-45, 37.45, 44, 6.5, 2, 5), BLUE, 'Transfer')
    put('R91101', 'R91101  /  cold shunt gauge', box(-37.5, 37.45, 44, 8, 2, 5), SILVER, 'Transfer')
    put('R91106', 'R91106  /  pulse window', box(-67, 37.45, 71, 12, 5, 6), TAN, 'Transfer')
    put('R91206', 'R91206  /  bus pulse sink  /  allowance', box(-53, 37.45, 71, 13, 5, 8), SILVER, 'Transfer')
    put('Control', 'Transfer controls  /  unresolved envelope',
        box(-67, 37.45, 44, 21, 6.5, 8), COBALT, 'Transfer')
    put('Gate', 'Gate control  /  unresolved envelope',
        box(-25, 37.45, 48, 15, 3.5, 27), GRAPHITE, 'Transfer')
    # Panasonic FS. Ø10±0.5 × 20±2.0. Use max body and lead diameter,
    # nominal pitch, no allowance for off-grid wire splay.
    shelf = box(-72, 39.5, 81, 64, 1.25, 16)
    for n in (1, 2):
        put('Riser'+str(n), 'Reservoir riser '+str(n),
            box(-39+n*5, 37.45, 81, 3, 2.05, 1), RED if n == 1 else DEEP, 'Reserve')
    for i, ref in enumerate(['C91003A','C91003B','C91001A','C91001B','C91001C','C91001D']):
        cx, cz = -66.5+i*10.6, 89.6+3.35*(i%2)
        for j, sign in enumerate((-1, 1), 1):
            shelf = shelf.cut(pin(cx, 39.35, cz+2.5*sign, .50, 2))
            put(ref+'_'+str(j), f'{ref}  /  lead {j}',
                pin(cx, 39.5, cz+2.5*sign, .325, 1.75), GOLD, 'Reserve')
        part = 'EEU-FS1E122' if i < 2 else 'EEU-FS1K181'
        put(ref, f'{ref}  /  {part}', pin(cx, 17.5, cz, 5.25, 22),
            SILVER if i < 2 else GRAPHITE, 'Reserve')
    put('Shelf', 'Reservoir seat  /  insulating insert', shelf, TEAL, 'Reserve')
