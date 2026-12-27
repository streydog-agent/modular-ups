"""M1 Control review variant. Use Q01 as drawn, CSB on the source side."""
from pathlib import Path
import re

LAND = 'CSS4J_4026_K_Q01.kicad_mod'
AUTHORITY = Path(__file__).resolve().parents[2] / 'Power/WireHands.pretty' / LAND
# Front paths from the existing 0.6 mm vias onto the two Kelvin pads.
# Leave both test exits, the force planes and all 0.8 mm current vias intact.
FIX = {
    'LV_FAST': ('CSB1', 'R8210', '535.94',
                '146.6,123.1 149,125.5 157.1,125.5 157.6,125 157.6,124.075 158.2,123.475'),
    'L_IN':    ('CSA1', 'R8211', '554.99',
                '147.4,133.9 147.4,130.3 148.2,129.5 157.1,129.5 157.6,130 157.6,130.925 158.2,131.525'),
}


def schematic(source):
    for old,(new,_,y,_) in FIX.items():
        entry = f'(global_label "{old}" (shape bidirectional) (at 558.8 {y} '
        assert source.count(entry) == 1
        source = source.replace(entry,entry.replace(old,new))
    return source


def modify(block,kind,ids,ref):
    if kind == 'footprint':
        for old,(new,component,_,_) in FIX.items():
            if ref == component:
                token = f'(net {ids[old]} "{old}")'
                assert block.count(token) == 1
                return block.replace(token,f'(net {ids[new]} "{new}")')
        return block
    code = int(re.search(r'\(net (\d+)\)',block)[1])
    for old,(new,_,_,path) in FIX.items():
        if code != ids[old]:
            continue
        if kind == 'via':
            via = path.split()[0].replace(',',' ')
            if f'(at {via})' not in block:
                return block
            assert '(size 0.6)' in block
        elif '(width 0.2)' not in block:
            return block
        elif '(layer "F.Cu")' in block:
            # Remove only thin pickup stubs terminating on the force copper.
            return ''
        else:
            assert '(layer "B.Cu")' in block
        return block.replace(f'(net {code})',f'(net {ids[new]})')
    return block


def routes(ids,segment):
    for net,_,_,path in FIX.values():
        points = [s.replace(',', ' ') for s in path.split()]
        for start,end in zip(points,points[1:]):
            yield segment(ids[net],'F',.2,start,end)
