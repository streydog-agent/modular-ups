"""Power-only prewire and vertical Control placement while upper tails are free."""
from math import pi
import numpy as np
from forming import Axis
from shop import flip
from tubes import sweep
from terminals import Z
from solid import block, positive_overlap, bounds
import boards


def spare(p):
    """Park full untrimmed stock at an upright before making the upper end.

    The lower solder form remains as installed. Gauge an additional 6 on
    the unmade end with full jacket carried through the future strip.
    """
    if p.mark.startswith('B') and p.mark[1:].isdigit():
        side, end = 'A', p.a
        f = Axis(end.p, end.t)
        for e in p.core.elements[:2]:
            f.plus(e)
    else:
        side, end = 'B', p.b
        f = Axis(end.p, end.t)
        if p.a.method == 'PP':
            for e in reversed(p.core.elements[-2:]):
                f.plus(flip(e))
        elif p.a.method == 'BLADE':
            f.line(p.core.elements[-1].l).arc(Z,6.45,pi/2)
    assert f.t @ Z > .999999, p.mark
    for r in f.radii:
        assert r>=p.stock.min_rad
    at = f.p
    f.line(p.cut-end.debit+6.-f.l)
    return side, f, at


def power(items, loom):
    """One installation sequence. No attached plugs or gallery supports yet."""
    parked = {}
    temporary = {}
    for k, p in items.items():
        if not any(e.pin.startswith('Power.') for e in (p.a,p.b)):
            continue
        if p.a.method == 'RH':
            # Both thermal banks are temporarily on their final axes.
            for key, shape in loom.items():
                if key.startswith(k+'_') and not key.endswith('_Foot'):
                    parked[key] = shape
            continue
        side, f, at = spare(p)
        for suffix in ('_Metal', '_Join'):
            key = k+suffix+side
            parked[key] = loom[key]
        parked[k+'_Upright'] = sweep(f,p.stock.od)
        temporary[k] = (side, f, at)
    assert len(temporary)==39
    return parked, temporary


def placement(parked, temporary, loom):
    # For a vertical lowering the union of every descending AABB is an
    # upper semi-infinite prism. The outboard resistors have their own jig.
    movement = {k: bounds(r.shape) for k,r in boards.board_budget('Control').items.items()}
    fixed = {k: r.shape for k,r in boards.board_budget('Power').items.items()}
    fixed.update({k:s for k,s in parked.items() if not k.endswith('_Upright')})
    boxes = {k:bounds(v) for k,v in fixed.items()}
    masks = {k: bounds(v) for k,v in parked.items()}
    # Adverse: finish the second 90° before placing Control. The board
    # sweeps directly through the 31 upper ends.
    a,b,c,d,e,_ = movement['ControlSubstrate']
    floor = block(a,b,c,d,e,300.)
    witness = [k for k in temporary if k[0]=='B' and k[1:].isdigit()
               and abs(loom[k+'_MetalB'].common(floor).Volume)>.01]
    assert len(witness)==31
    print('Rejected',len(witness),'pre-closed upper comb ends',flush=True)
    for key, piece in parked.items():
        box = masks[key]
        assert box[5]<300.
        for j,(a,b,c,d,e,f) in movement.items():
            if positive_overlap(box,(a,b,c,d,e,300.)):
                v = abs(piece.common(block(a,b,c,d,e,300.)).Volume)
                assert v<.00001,(key,j,v)
        if not key.endswith('_Upright'):
            continue
        for j,v in boxes.items():
            if positive_overlap(box,v):
                volume = abs(piece.common(fixed[j]).Volume)
                assert volume<.00001,(key,j,volume)
        fixed[key],boxes[key]=piece,box
    for k,(side,f,at) in sorted(temporary.items()):
        vals = [*f.elements[0].p,*at,*f.p,f.l]
        yield [k,side,*[round(n,5) for n in vals],6.,len(movement),0,'HOLD']
