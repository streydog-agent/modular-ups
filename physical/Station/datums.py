"""Station design inputs in millimetres. No CAD dependency for wiring consumers."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import csv
import io
from math import cos, sin, radians
import sys

HERE = Path(__file__).resolve().parent
PHYSICAL = HERE.parent
INTERCONNECT = PHYSICAL.parent / 'electronics' / 'Interconnect'
PITCH = 126.
STOPS = {'INV': 0., 'A': 0., 'B': PITCH, 'Cap': PITCH}
INWARD = {'INV': -1, 'A': 1, 'B': -1, 'Cap': 1}
BASE_Z = 59.5
BOLTS = (84., 98., 105., 159.5)
# Station side bearing axes. BOLTS are the separate INV underside pattern.
STUDS = (88.5, 98., 105., 159.5)
STUD_Z = 55.65
LOCK_Y = (87.5, 159.5)
GUIDES = ((108., 71.5, 5.5), (159.5, 71.5, 4.5))
PP_DEPTH = 20.60
MF_PLUG = 13.80
MF_SOCKET = 24.77 - MF_PLUG
CUP_DEPTH = 7.50
MATE_Z = 71.5
FUSE_X = (26.5, 51.5)
STOP = (104.30, 40.70, 59.80)
STOP_PORT = 34.28
STOP_DEPTH = 43.0
BOOT = 59.5
PITCH_UP = 15.
BOOT_HEIGHT = 79.
BATTERY = ((84.6, 0.), (93.6, 0.))
THERMAL = (95.1, 92.1, 89.1, 86.1, 83.1)
MF_HEIGHT = -12.5


def boot_point(u,y,w):
    angle=radians(PITCH_UP)
    c,s=cos(angle),sin(angle)
    return (BOOT+c*u+s*w,y,BOOT_HEIGHT-s*u+c*w)

# mid-point between the two cross pin centres, COM to NC axis, actuator axis
SWITCHES = {
    'S90071': ((121.4,96.8,76.45), '+Y', '+Z'),
    'S90072': ((4.6,96.8,76.45), '+Y', '+Z'),
    'S9404': ((18.,157.,76.45), '+Y', '+Z'),
    'S9405': ((108.,157.,76.45), '+Y', '+Z'),
    'S9671': ((118.5,181.,66.), '+Y', '+X'),
    'S9673': ((118.5,181.,78.), '+Y', '+X'),
    'S9672': ((74.,26.50,74.), '+Y', '+Z'),
    'S9401': ((74.,41.60,71.), '+Y', '+Z'),
    'S9685': ((74.,56.60,71.), '+Y', '+Z'),
    'S9402': ((33.65,72.00,70.), '+X', '+Z'),
    'S9403': ((33.65,106.20,70.), '+X', '+Z'),
    'S9406': ((54.35,107.70,70.), '+X', '+Z'),
    'S9407': ((14.55,69.90,70.), '+X', '+Z'),
    'S9408': ((18.00,109.05,70.), '+X', '+Z'),
}
# Chassis resistor midpoint on base, terminal direction and body outward normal.
HEAT = {
    'R414': ((21.,2.2,31.), '+Z', '+Y'),
    'R415': ((73.,2.2,20.), '+X', '+Y'),
    'R503': ((21.,201.8,31.), '+Z', '-Y'),
    'R504': ((105.,201.8,31.), '+Z', '-Y'),
}
# Vishay 30201, 02-Sep-2026 p2. A B C D E F G H J L N.
RH = {
    'RH025': (18.26,19.84,26.97,49.23,13.97,27.43,13.87,1.91,5.87,3.18,2.16),
    'RH050': (39.67,21.44,49.99,70.64,16.0,28.96,15.49,2.24,6.60,3.18,2.16),
}
# Cantherm F series p3 G410-ACFA. Hole centre at base, tail direction, normal.
SENSORS = {
    'TS414': ((28.2,11.2,29.5), '+Z', '+X'),
    'TS415': ((71.5,11.2,28.2), '+X', '+Z'),
    'TS503': ((28.2,192.8,29.5), '+Z', '+X'),
    'TS504': ((97.8,192.8,29.5), '+Z', '-X'),
    'TS9410': ((18.2,29.,71.5), '+Y', '-X'),
    'TS9411': ((59.8,29.,71.5), '+Y', '+X'),
    'TS9413': ((122.25,110.,39.5), '+Y', '-X'),
    'TS9414': ((103.5,104.8,55.), '-Z', '+Y'),
    'TS9415': ((12.,133.65,75.9), '+X', '+Z'),
}


def read(file):
    with open(file, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def unit(direction):
    return tuple((1 if direction[0] == '+' else -1) if c == direction[-1] else 0
                 for c in 'XYZ')


def offset(point, direction, distance):
    return tuple(v+d*distance for v,d in zip(point, unit(direction), strict=True))


def opposed(direction):
    return ('-' if direction[0] == '+' else '+')+direction[-1]


def cross(a,b):
    x,y,z = unit(a)
    u,v,w = unit(b)
    d = (y*w-z*v,z*u-x*w,x*v-y*u)
    return next(('+' if val>0 else '-')+c for val,c in zip(d,'XYZ') if val)


def seats():
    for row in read(INTERCONNECT/'Seats.csv'):
        face = row['Face']
        yield (face, row['Connector'], row['Net'], float(row['Y_mm']),
               float(row['Z_mm'])+42., row['Contact'])


@dataclass(frozen=True)
class Entry:
    group: str
    name: str
    pos: tuple
    way: str
    note: str
    state: str = 'trial'


def anchors():
    # Board entries mark F.Cu land centres, NOT wire centre heights.
    p = []
    for row in read(PHYSICAL/'Interface.csv')[:2]:
        board = row['Board']
        for term in read(PHYSICAL/board/'Terminals.csv'):
            assert term['Side'] == 'F'
            pos = (float(term['Y_mm'])+float(row['x0_mm']),
                   float(term['X_mm'])+float(row['y0_mm']), float(row['z0_mm']))
            ref = board+'.'+term['Ref']+'.'+term['Pin']
            way = ('-X' if pos[0] < 30 else '+X')
            if term['Ref'].startswith('R'):
                way = '-Y' if pos[1] < 100 else '+Y'
            if term['Ref'] in ('J1401','J1402','J7411','J7412'):
                way = '+Y'
            p.append(Entry(board,ref,pos,way,'F.Cu land centre '+term['Net'],'board'))
    for face,pin,net,y,z,contact in seats():
        if net == 'NC' or pin.startswith('J919'):
            continue
        side = INWARD[face]
        family = pin.split('.')[1][0]
        depth = {'P': PP_DEPTH,'S': MF_PLUG if side<0 else MF_SOCKET,
                 'C': CUP_DEPTH}[family]
        p.append(Entry(face,pin,(STOPS[face]+side*depth,y,z), '+X' if side>0 else '-X',
                       'rear exit '+contact,'seat'))
    for i,(y,z) in enumerate(BATTERY,1):
        for fix in (False,True):
            p.append(Entry('Boot' if fix else 'Plug','JBAT'+('2.' if fix else '1.')+str(i),
                           boot_point((1 if fix else -1)*PP_DEPTH,y,z),'+U' if fix else '-U',
                           'PP rear exit'))
    for i in (4,5,9,10):
        y,z = THERMAL[(i-1)%5], MF_HEIGHT+(-1.5 if i<=5 else 1.5)
        p.append(Entry('Plug','J110.'+str(i),boot_point(-MF_PLUG,y,z),'-U','43020-1000 rear exit'))
        p.append(Entry('Boot',('J102.' if i<=5 else 'J103.')+str(i),
                       boot_point(MF_SOCKET,y,z),'+U','43025-1000 rear exit'))
    for ref,(origin,u,w) in SWITCHES.items():
        for i,dist in ((1,-5.08),(3,0),(2,5.08)):
            if i == 2 and ref not in ('S9671','S9673','S9685'):
                continue
            tip = offset(offset(origin,u,dist),w,-5.)
            p.append(Entry('Operator',ref+'.'+str(i),tip,opposed(w),
                           'D2F-01 straight tail' if ref=='S9672' else 'D2F-D3 lug tip'))
    for ref,(origin,u,w) in SENSORS.items():
        for i,dist in ((1,-1.57),(2,1.57)):
            pos = offset(offset(offset(origin,u,14.),w,3.),cross(w,u),dist)
            p.append(Entry('Trip',ref+'.'+str(i),pos,u,'G410-ACFA integral tail OD1.57'))
    for ref,(origin,u,w) in HEAT.items():
        dims = RH['RH050' if ref=='R415' else 'RH025']
        for i,s in ((1,-1),(2,1)):
            pos = offset(offset(origin,u,s*(dims[3]/2-1.7)),w,dims[8])
            p.append(Entry('Resistor',ref+'.'+str(i),pos,w,'lug eye centre'))
    for ref,x in zip(('FH501','FH1101'),FUSE_X):
        # Slotted variant. 1 to deep on FH501 and near on FH1101.
        for i in (1,2):
            deep = (i == 1) == (ref == 'FH501')
            p.append(Entry('Fuse',ref+'.'+str(i),(x,59.5 if deep else 55.,
                           MATE_Z+(-4.5 if deep else 6.)), '+Y','insulated solder tab'))
    for i,x in enumerate((STOP[0]-10.,STOP[0]+10.),1):
        # White catch on the NC1 end. Confirm against molded numbering.
        for j,dz in enumerate((15.70,-16.30),1):
            p.append(Entry('Stop','S9400.'+str(i)+str(j),(x,STOP[1]+STOP_PORT,STOP[2]+dz),
                           '+Z' if j==1 else '-Z','ZBE102 mouth. 10 deg towards +Y. See Stop.csv'))
    for i in range(4):
        p.append(Entry('Fan','B1401.'+str(i+1),(84.,198.,18.2+i*1.4),'+X',
                       'AWG26 integral 320…350'+(' isolate' if i>=2 else '')))
    for i,x in enumerate((62.,64.54),1):
        p.append(Entry('Inlet','RT1401.'+str(i),(x,11.,48.),'+Y','NTC integral lead'))
    assert len(p)==len({r.name for r in p})
    return p


def table():
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(('Group','Terminal','X_mm','Y_mm','Z_mm','Exit','Reference','Datum'))
    for e in anchors():
        w.writerow([e.group,e.name,*[f'{v:.3f}' for v in e.pos],e.way,e.note,e.state])
    return buf.getvalue()


if __name__=='__main__':
    target=HERE/'Anchors.csv'
    if sys.argv[1:]==['--write']:
        target.write_text(table())
    else:
        assert table()==target.read_text()
    print(len(anchors()),'wiring entries, board lands reconciled, HOLD')
