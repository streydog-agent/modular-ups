"""Clearance reservations and rectangular stock, mm. No solid-model claim."""
from decimal import Decimal as D
from math import ceil, pi, sqrt
from itertools import combinations
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STOCK = dict(Al=(1219, 914, 10, 2), Cu=(304, 304, 4, 1),
             GPO=(304, 304, 4, 2), Gap=(150, 150, 2, 1))


def boards(inputs, stations):
    result = []
    for record in inputs:
        host = record['host']
        count = stations if host in 'PC' else int(record['pcs'])
        w, d, layers = (int(record[f]) for f in ('w_mm', 'd_mm', 'layers'))
        area = D(w*d)/D('645.16')
        lot = count * area
        # Split expansions across packs if over the maximum pool area.
        per_pool = int(D(60)/area)
        if not 10 <= area <= 60 or per_pool < 1 or max(w,d) > 381:
            raise ValueError('outside printed schedule')
        last, left, full = count % per_pool, count // per_pool, ceil(per_pool*area)
        charged = left*full + ceil(last*area)
        n = ceil(count/per_pool)
        rate = {4:D('1.00'), 2:D('.50')}[layers]
        # Comparison to one 50 in² single-design special. No shared multi-design panel.
        special = ceil(count/int(D(50)/area))
        result.append(dict(host=host, board=record['board'], copies=count, w_mm=w, d_mm=d,
                           layers=layers, copper_oz=1, drill_mil=8 if layers==4 else 12,
                           ring_mil=8, space_mil=5, area_in2=round(area,4), lot_in2=round(lot,4),
                           pools=n, billed_in2=charged, USD_in2=rate, pool=charged*rate,
                           separate_orders=count*ceil(area)*rate,
                           single_design_50=special*D('79.99' if layers==4 else '39.99'),
                           six_layer_lot=special*D('119.99'), status='Schedule only'))
    return result


def inside(a, b):
    x, y, w, h = a
    l, t, u, v = b
    return l <= x and t <= y and x+w <= l+u and y+h <= t+v


def overlap(a, b):
    x, y, w, h = a
    l, t, u, v = b
    return x < l+u and l < x+w and y < t+v and t < y+h


def split(a, b):
    """Split a free rectangle at every edge of one newly occupied rectangle."""
    if not overlap(a, b):
        return [a]
    x, y, w, h = a
    l, t, u, v = b
    return [p for p in ((x,y,l-x,h), (l+u,y,x+w-l-u,h),
                        (x,y,w,t-y), (x,t+v,w,y+h-t-v)) if min(p[2:]) > 0]


def nest(code, blanks):
    w, h, border, cut = STOCK[code]
    for sorter in (lambda r:max(r[:2]), lambda r:r[0]*r[1], lambda r:min(r[:2])):
        for rank in (0,1,2):
            spots = [(border,border,w-2*border+cut,h-2*border+cut)]
            out = []
            for a,b,tag in sorted(blanks, key=sorter, reverse=True):
                options = []
                for x,y,fw,fh in spots:
                    for l,t in ((a+cut,b+cut),(b+cut,a+cut)):
                        if l <= fw and t <= fh:
                            score = (min(fw-l,fh-t), fw*fh-l*t, y+t)
                            options.append((score[rank:]+score[:rank], (x,y,l,t)))
                if not options:
                    break
                _, rect = min(options)
                x,y,l,t = rect
                out.append(dict(stock=code, piece=tag, x=x, y=y, w=l-cut, d=t-cut))
                next_spots = {r for p in spots for r in split(p,rect)}
                spots = sorted(r for r in next_spots if not any(
                    r != q and inside(r,q) for q in next_spots))
            if len(out)==len(blanks):
                return out
    raise ValueError('cannot nest ' + code)


def stock():
    with (ROOT/'Blanks.csv').open() as f:
        blanks = list(csv.DictReader(f))
    layouts = []
    for code in STOCK:
        rectangles = [(int(r['w']), int(r['d']), r['tag']+'.'+str(i+1))
                      for r in blanks if r['stock']==code for i in range(int(r['count']))]
        layouts.extend(nest(code, rectangles))
    return layouts


def fits():
    # Local envelopes. Every row is a reservation. mm. All closures must stay within them.
    bounds = dict(Kit=(304,272,212), Station=(86,167,105), Controller=(300,98,105),
                  Outlet=(300,138,100), Harness=(300,128,32))
    boxes = []
    def add(group, name, x,y,z,w,d,h):
        boxes.append(dict(frame=group, item=name, x=x,y=y,z=z,w=w,d=d,h=h))
    for i in range(3):
        add('Kit', 'Station'+str(i+1),2+86*i,1,0,86,167,105)
        add('Kit', 'Harness'+str(i+1),2,142,109+33*i,300,128,32)
    add('Kit','Tail with guarded cap',260,1,0,19,167,105)
    add('Kit','Guide hardware and covered spares',279,1,0,23,167,105)
    add('Kit','Controller',2,171,0,300,98,105)
    add('Kit','Open deck support ledges and padded rails',0,0,105,304,272,3)
    add('Kit','Outlet',2,1,109,300,138,100)
    add('Station','Front service island',4,0,3,75,18,95)
    add('Station','Power P laminate',16,18,4,2,144,78)
    add('Station','Control C laminate',67,19,6,2,136,74)
    add('Station','Power two coils and P devices',18,19,4,30,143,75)
    add('Station','Control components inside',55,20,6,12,100,73)
    add('Station','Control outside and loom',69,19,6,14,136,74)
    add('Station','C502 upright and relief',49,122,8,14,32,70)
    add('Station','Four sink sections',1,65,8,15,75,60)
    add('Station','Overhead fan',1,18,82,40,40,20)
    add('Station','Six through bars and guards',0,63,82,86,85,22)
    add('Controller','Bank B bottom components',2,4,2,248,92,9)
    add('Controller','Bank B laminate',2,4,11,248,92,2)
    add('Controller','Six cans vent and support',3,5,13,212,36,57)
    add('Controller','Lower hardware and pulse bar',3,42,13,246,47,54)
    add('Controller','H lower face',4,6,70,244,88,5)
    add('Controller','H laminate',4,6,75,244,88,2)
    add('Controller','UWE power and logic',4,6,77,244,88,26)
    add('Controller','Start and panel lock',251,1,1,48,96,102)
    add('Outlet','Insulation and dock keepout or optional AC board',3,5,2,175,103,35)
    add('Outlet','Inverter and keepers',2,2,38,215,134,60)
    add('Outlet','Cable guards or optional AC jumper',3,109,2,209,25,33)
    add('Outlet','Outlet shroud or optional external GFCI',222,5,42,76,127,56)
    add('Outlet','Detached plug DC and guards',218,2,1,80,134,40)
    add('Harness','Positive protected jaw',0,2,2,115,60,27)
    add('Harness','Negative protected jaw',0,66,2,115,60,27)
    add('Harness','Two separate cable spirals',117,3,1,122,122,28)
    add('Harness','Fuse guard pocket',244,2,2,54,19,22)
    add('Harness','Force sense and cap',242,25,1,57,92,29)
    for r in boxes:
        limits=bounds[r['frame']]
        for i,key in enumerate('xyz'):
            if r[key] < 0 or r[key]+r['wdh'[i]] > limits[i]:
                raise ValueError(r)
    for p,q in combinations(boxes, 2):
        if p['frame']==q['frame'] and all(
            p[a] < q[a]+q[b] and q[a] < p[a]+p[b] for a,b in zip('xyz','wdh')):
            raise ValueError((p,q))
    return boxes


def geometry():
    case = []
    for label,w,d,h in [('Nominal',312,280,220),('High',313.5,281.5,222),
                        ('Latches proud',313.5,281.5,227)]:
        litres = w*d*h/1e6
        case.append(dict(state=label, X=w,Y=d,Z=h, litres=round(litres,6),
                         vertical_spare_mm=round(20e6/(w*d)-h,4),
                         screen='Within allocation' if litres<20 else 'Refuse'))
    wire = []
    for radius in (35,36,40,50):
        pitch=9.5
        thickness=8.8
        k = pitch/(2*pi)
        # Centreline of a planar Archimedean spiral with two turns (Simpson integration).
        dr=[sqrt((radius+k*i*pi/128)**2+k*k) for i in range(513)]
        arc=(dr[0]+dr[-1]+4*sum(dr[1:-1:2])+2*sum(dr[2:-1:2]))*pi/384
        dia=2*(radius+2*pitch+thickness/2)
        wire.append(dict(inner_radius_mm=radius, pitch_mm=pitch,
                         conservative_diameter_mm=round(dia,2),
                         two_turn_arc_mm=round(arc,2), leads_left_mm=round(690-arc,2),
                         fits_122_mm='Screen only' if dia<=122 and 690-arc>=110 else 'Refuse'))
    return dict(Stock=stock(), Packing=fits(), Volume=case, Bends=wire)


def occupation(option, sites, boards):
    """Provisional land boxes only. No pin field, isolation, current or route approval."""
    with (ROOT/'Area.csv').open() as f:
        shapes = list(csv.DictReader(f))
    totals = {b['host']:[0,0,0,0] for b in boards}
    # Reserve clearance for through pins on the opposite face. Largest casings sit
    # above the board. For a full no-backside rule compare the second percentage.
    underside={'0324':160, 'MP006005':176, 'CAW10':176, 'LLS1K':280,
               'LTO10':216, 'EEUFS':96, 'EEU-':80, 'B10B':196}
    for r in sites:
        if r['process'] not in ('hole','smt'):
            continue
        host = dict(S='C',R='H').get(r['zone'],r['zone'])
        shape = next((row for row in shapes if r['item'].startswith(
            tuple(row['prefix'].split()))),None)
        if shape is None:
            raise ValueError(r['item'])
        box=float(shape['w'])*float(shape['d'])*int(r['per'])
        totals[host][0 if r['process']=='smt' else 1]+=box
        totals[host][2]+=int(r['per'])
        if r['process']=='hole':
            opposite=next((m for kind,m in underside.items() if r['item'].startswith(kind)),None)
            totals[host][3]+=box if opposite is None else int(r['per'])*opposite
    for b in boards:
        key=b['host']
        smt,pth,count,shadow=totals[key]
        # Reserve a through lead field on both faces and add a pad row per wire.
        pad=dict(P=80,C=30,H=24,B=40,D=12)[key]*5.
        if option == 'Bench':
            # Move the input tap and its protected charge resistor to Control.
            # All station and bank logic links terminate directly on paired lands.
            pad = dict(P=92, C=124, H=64, B=40)[key]*5.
        area=b['w_mm']*b['d_mm']
        share=(smt+pth+shadow+2*pad)/(area*2)
        full=(smt+2*(pth+pad))/(area*2)
        yield dict(option=option,host=key,placements=count,smt_area=round(smt,2),
                   pth=round(pth,2),underside=round(shadow,2),
                   pads_twice=pad*2,both_mm2=2*area,no_backside_pct=round(full*100,2),
                   allocated_pct=round(share*100,2),free_pct=round(100*(1-share),2),
                   sixty_pct_trial='Refuse' if share>.60 else 'Rectangles only')


def major(boards):
    """Top-side high-volume devices only. Verify opposite-face and full escape separately."""
    footprints = []
    bounds={x['host']:(x['w_mm'],x['d_mm']) for x in boards}
    def add(host,name,x,y,w,h):
        rect=(x,y,w,h)
        if not inside(rect,(1,1,bounds[host][0]-2,bounds[host][1]-2)):
            raise ValueError(name)
        for r in footprints:
            if r['host']==host and overlap(rect,tuple(r[k] for k in ('x','y','w','h'))):
                raise ValueError((name,r))
        footprints.append(dict(host=host,site=name,x=x,y=y,w=w,h=h))
    for i in range(6):
        x=3+34*i
        add('B','C'+str(2101+i),x,4,33,33)
        add('B','F'+str(2111+i),x,40,10,45)
        add('B','R'+str(2111+i),x+11,40,11,40)
    for i,name in enumerate(('F2101','F2401','F2501','F5010','F5011')):
        add('B',name,3+34*i+23,40,10,45)
    add('B','R24z',196,40,11,40)
    add('B','R2402',212,5,25,18)
    add('B','UK9',212,26,16,10)
    for i in range(2):
        add('P','L'+str(501+i),4+34*i,2,32,31)
    for i in range(4):
        add('P','C'+str(410+i),4+17*i,36,15,15)
        add('H','C91001.'+str(i+1),4+17*i,32,15,15)
        add('H','Cbulk.'+str(i+1),112+14*i,32,12,12)
    add('P','R410a',2,82,25,18)
    add('P','R410b',32,82,25,18)
    add('H','U91001',4,3,62,26)
    add('H','R91101',70,3,25,18)
    add('H','R91206',98,3,25,18)
    add('H','FU86',3,52,45,10)
    add('H','Fpin',118,52,45,10)
    for i in range(3):
        add('H','RegL'+str(i+1),127+20*i,3,15,15)
    return footprints
