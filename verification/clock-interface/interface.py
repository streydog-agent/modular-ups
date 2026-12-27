"""Derive P40 geometry and electrical lengths from captured coordinates."""
from collections import defaultdict
from itertools import pairwise, permutations
from math import dist, hypot

from route import MECH, NETS, ROOT, read

E = ROOT / 'electronics'
PITCH = 86


def binding(pads):
    pin = {(r['ref'],int(r['pin'])): r for r in pads}
    def check(ref, expected):
        assert tuple(pin[ref,i+1]['net'] for i in range(len(expected))) == tuple(expected), ref
    for ref in ('J3801','J1801','J1802'):
        check(ref, NETS)
    check('J3804', ('CLK3_H','HEAD_RET','CLK_RST'))
    check('J3805', NETS[::3])
    check('R3803', ('CLK3_H','CLK_RST'))
    supervisor = {(r['reference'],r['pin']):r['net'] for r in read(E/'Supervisor/Pins.csv')}
    assert supervisor['U2207','2']=='NRST'
    assert supervisor['U2207','4']==supervisor['J2205','3']=='CLK_RST'
    check('X3801', ('CLK3_H','HEAD_RET','XO_10M','CLK3_H'))
    check('U3805', 'XO_10M CLK_RST CLK_2 CLK_2 - - CLK_10 HEAD_RET - CLK_TX - CLK_20 CLK_20 CLK_RST CLK_10 CLK3_H'.split())
    check('U3801', 'CLK3_H HEAD_RET - CLK3_H CLK3_H CLK_TX - HEAD_RET CLK_R_ISO - - CLK_A CLK_B - CLK_R_ISO CLK5_ISO'.split())
    check('U1801', 'V3V3 PGND CLK_RX PGND PGND PGND - PGND CLK_R_ISO - - CLK_A CLK_B - CLK_R_ISO CLK5_ISO'.split())
    for ref in ('J1806','R1803','R3801'):
        check(ref, NETS[1:3])
    for ref in ('R1301','R1803','R3801'):
        assert pin[ref,1]['value'] == '120R 1% 0.5W'
    for i, names in enumerate(('CANH CANL','HEALTH_F_B HEALTH_R','DOCK_F_B DOCK_R'),1):
        for prefix in 'JR':
            check(prefix+'130'+str(i), names.split())
    for r in read(E/'ClockHead/FrontPads.csv'):
        p = pin[r['ref'],int(r['pin'])]
        assert p['net'] == r['net'][1:] and r['layers'] == 'F.Cu F.Mask'
        assert (float(r['u'])+100, float(r['v'])+70) == (float(p['x_mm']),float(p['y_mm']))
        assert (float(r['across']),float(r['along'])) == (1.6,3.)
    for ref in ('J1801','J1802','J1806','J3801','J3804','J3805'):
        assert pin[ref,1]['shape'] != pin[ref,2]['shape']
    # The only line return bond is at the head. The primary floats separately.
    links = {(r['From'],r['To']):r['Net'] for r in read(E/'distribution/Assembly/Handoff.csv')}
    for k in ('ClockHead.J3804.2','ClockHead.J3805.2'):
        assert links['NT91001.1', k] == 'HEAD_RET_SHARED'
    assert links['J9106.P2','NT91001.2'] == 'SYS_RET'
    assert links['U93003.4','HeadBias.U3803.1'] == 'CLOCK_5V'
    assert links['U93003.5','ClockHead.J3804.1'] == 'CLOCK_3V3'
    assert any(r['Ref']=='U3802' and r['Compact_new']=='0'
               for r in read(E/'distribution/Assembly/Population.csv'))
    ends = {(r['Scope'],r['From'],r['To']): r['Net'] for r in read(E/'interfaces/Bindings.csv')}
    for n in (1,3):
        for p, name in enumerate(NETS,1):
            for i in range(n+1):
                left = ('ClockHead.J3801' if not i else f'S{i:02}.Control.J1802')+f'.{p}'
                tail = 'insulated NC' if p in (1,4) else 'Tail.J1806.'+str(p-1)
                right = f'S{i+1:02}.Control.J1801.{p}' if i<n else tail
                assert ends['N'+str(n),left,right] == name
    assert pin['R1302',1]['value']=='2k20 1%' and pin['R1303',1]['value']=='3k32 1%'
    for i,v in ((1802,'100n'), (1803,'1u'), (3802,'100n'), (3803,'1u'), (3806,'10u')):
        key = 'C'+str(i)
        assert pin[key,1]['value']==v+' X7R'
        check(key,NETS[::3])
    sources = {(r['ref'],int(r['pin'])): r['net'] for r in read(E/'distribution/Pins.csv')
               if r['project']=='SharedHead' and r['ref'] in ('U93003','U93004')}
    assert tuple(sources['U93003',i] for i in (4,5,6))==('/CLOCK_5V','/CLOCK_3V3','/CLK_OK')
    assert sources['U93004',4]=='/CLK_PROOF'
    bias = {(r['Ref'],int(r['Pin'])):r['Net'] for r in read(E/'interfaces/Pins.csv')
            if r['Assembly']=='HeadBias'}
    for ref, names in (
        ('U3803','CLK_RAW CLK_R_ISO CLK_RAW CLK_FLT_N CLK_SET CLK5_ISO'),
        ('R90031','CLK_SET CLK_R_ISO'),
        ('C90029','CLK5_ISO CLK_R_ISO'),
        ('J3805','CLK5_ISO CLK_R_ISO'),
        ('R3802','CLK_FLT_N CLK_RAW'),
        ('R90032','CLK_FLT_N CLK_LINE_OK_LED'),
        ('U90009','CLK_LINE_OK_LED CLK_R_ISO CLK_LINE_OK HEAD_3V3'),
        ('R90033','CLK_LINE_OK HEAD_RET'),
    ):
        assert all(bias[ref,i]==net for i,net in enumerate(names.split(),1))
    mpn = {r['Ref']:r['MPN'] for r in read(E/'interfaces/Parts.csv')}
    assert mpn['U3803']=='TPS2553DBVR' and mpn['U90009']=='LTV-817S'
    assert mpn['R90031']=='RC0603FR-07100KL'
    assert mpn['R3802']==mpn['R90033']=='RC0603FR-0710KL' and mpn['R90032']=='RC0603FR-071KL'
    return pin


def physical(pin):
    contacts = {r['alias']:r for r in read(MECH/'DockContacts.csv') if r['bank']=='Clock'}
    cuts = {r['start']:r for r in read(MECH/'DockCuts.csv') if r['part'].startswith('Tail_C')}
    bodies = {r['member']:r for r in read(MECH/'DockDeployed.csv')}
    leads = {r['lead']:r for r in read(E/'ClockHead/Leads.csv')}
    holes = {(r['ref'],int(r['pin'])):r for r in read(MECH/'StationHoles.csv') if r['ref'] in ('J1801','J1802')}
    terminal = []
    for p, net in enumerate(NETS,1):
        c = contacts['C'+str(p)]
        y, z = 24.5, 30.5+4*p
        assert (c['function'],float(c['Y']),float(c['Z'])) == (net,y,z)
        for i in range(4):
            left = ('Head' if not i else 'Source'+str(i))+'/JB_C'+str(p)
            right = ('Tail' if i==3 else 'Source'+str(i+1))+'/JA_C'+str(p)
            blank = i==3 and p in (1,4)
            if blank:
                assert right not in bodies and c['tail']=='No terminal'
            for tag in [left] if blank else [left,right]:
                r = bodies[tag]
                assert (r['title'],(float(r['y0'])+float(r['y1']))/2,
                        (float(r['z0'])+float(r['z1']))/2)==(net,y,z)
                assert float(r['x1' if tag==left else 'x0']) == i*PITCH
            if not i:
                lead = leads[f'J3801.{p}']
                h = pin['J3801',p]
                assert (float(lead['x']),float(lead['y'])) == (float(h['y_mm'])-121,float(h['x_mm'])-54)
            for ref in ('J1801','J1802'):
                h, k = holes[ref,p], pin[ref,p]
                assert (float(h['x']),float(h['y'])) == (float(k['x_mm'])-92,float(k['y_mm'])-25)
            if i==3 and not blank:
                t = cuts['J1803.'+str(p)]
                assert t['end']=='J1806.'+str(p-1) and t['net']==net
                assert (float(t['y1']),float(t['z1']),float(t['centreline_mm']))==(y,z,3.4)
                tail = pin['J1806',p-1]
                assert float(tail['x_mm'])-82 == y and 142-float(tail['y_mm']) == z
            terminal.append([i,i*PITCH,y,z,net,left,right if not blank else 'insulated',
                             f'J3801.{p}' if i==0 else f'S{i:02}.J1802.{p}',
                             (f'S{i+1:02}.J1801.{p}' if i<3 else ('none' if blank else t['end']))])
    return terminal


def taps(pin):
    # Actual new terminals result from the rigid -90 degree rotation of U1801.
    move = next(r for r in read(MECH/'StationMoves.csv') if r['ref']=='U1801')
    old_x, old_y, x, y, turn = (float(move[k]) for k in 'x_old y_old x_new y_new delta_angle'.split())
    assert turn == -90
    stubs = []
    for j, side in enumerate((1,-1)):
        p = pin['U1801',12+j]
        u = round(x+float(p['y_mm'])-25-old_y,5)
        v = round(y-(float(p['x_mm'])-92-old_x),5)
        assert (u,v) == (round(49.4+side*.635,5),41.65)
        assert dist((u,v),(float(p['x_mm'])-92,float(p['y_mm'])-25))>15
        start = 35-4*j
        stubs.append([(49.5,start),(49.5+side*1.5,start+1.5),
                      (49.5+side*1.5,40.),(u,40.965 if j==0 else 40.765),(u,v)])
    rows, lengths = [], []
    for net, stub in zip(NETS[1:3], stubs):
        length = 0
        for a,b in pairwise(stub):
            rows.append([net,'F.Cu',*a,*b,.25])
            length += dist(a,b)
        lengths.append(length)
    return rows, max(lengths)


def lengths(paths, traces, stub):
    groups = defaultdict(float)
    for r in traces:
        board = r['board']
        a,b,c,d = [float(r[k+'_mm']) for k in 'x0 y0 x1 y1'.split()]
        if board == 'Control' and min(a,c)<134.5:
            continue  # retired U1801 stub
        key = {'Control':'through','ClockHead':'head','Tail':'tail'}[board]
        if board=='ClockHead' and a==c==161:
            key = 'shunt'
        groups[key,r['net']] += hypot(c-a,d-b)
    heads = {r['net']:float(r['pad_to_boundary_mm']) for r in read(E/'ClockHead/Leads.csv')}
    # Reference plane is the NEXT station's outgoing PTH. Count both
    # 4 mm cup inserts and both solder entries, including the two end plugs.
    rows=[]
    for j, name in enumerate(NETS[1:3],2):
        head, shunt, through, tail = (groups[k,name] for k in ('head','shunt','through','tail'))
        assert abs(head-19.13079)<1e-5 and abs(shunt-1.9375)<1e-5
        assert abs(through-8.34619)<1e-5 and abs(tail-7.32944)<1e-5
        before = paths[f'J1801.{j}']+4+1
        after = paths[f'J1802.{j}']+4+1
        first = head+heads[name]+4+before+through
        pitch = after+before+through
        final = after+4+3.4+2.6+tail
        rows.append([name,head,shunt,through,stub,tail,first,pitch,final])
    return rows


def clearance():
    """Separate YZ projections hold over every straight X seating stroke."""
    bodies = read(MECH/'DockDeployed.csv')
    keys = ('Head/JB_', 'Source1/JA_', 'Source1/JB_', 'Tail/JA_')
    groups = ('Alignment', 'Latch', 'Station starter', 'Operating key',
              'Moving poles', 'Cassette', 'Signals', 'Press proof', 'Metal followers')
    for k in keys:
        cup = next(r for r in bodies if r['member']==k+'Clock')
        assert tuple(float(cup[i]) for i in ('y0','y1','z0','z1')) == (17,32,31,50)
        for group in groups:
            def gap(p):
                return hypot(*(max(0,float(cup[d+'0'])-float(p[d+'1']),
                                   float(p[d+'0'])-float(cup[d+'1'])) for d in 'yz'))
            hits = [(gap(p),p['member']) for p in bodies
                    if p['member'].startswith(k) and p['group']==group]
            if not hits:
                assert group not in ('Alignment', 'Cassette')
                continue
            d, tag = min(hits)
            assert d > .3829, (tag,d)
            yield [k+'Clock',group,tag,d,d-.3829]


def fit():
    registration = read(MECH/'DockRegistration.csv')
    off = max(float(r['required_lateral_mm']) for r in registration if r['item']=='Clock')
    assert abs(off-.3829)<1e-5
    load = next(r for r in read(MECH/'DockLoads.csv') if r['element']=='Mating demand on worse latch')
    assert float(load['trial']) <= float(load['target']) == 300
    # DRG-02618 issue 5. Include separate radial tolerance for pad, pin and insert.
    for label, residual, expect in (
        ('tip on 2.30 pad',1.15-off-.35/2-.50-.060,True),
        ('extra .04 error',1.15-off-.35/2-.50-.100,False),
        ('1 mm bead overlap',1.-off,True),
        ('old gap, no squeeze',-.04,False),
        ('worst latch RFQ',float(load['margin']),True),
    ):
        assert (residual>0)==expect
        yield [label,'N' if 'latch' in label else 'mm',residual,expect]
    for face, depth in (('metal or flush dielectric',0), ('recessed dielectric',.52)):
        for err in (-.14,.14):
            h = 2.90+depth+err
            room = min(h-2.70,3.10-h)
            assert (room>0) == (depth==0)
            yield [f'{face} at {err:+.2f}', 'mm',room,room>0]
    for name,free,seat in (('aged thin',2.43-.02-.04,1.94+.14), ('fresh thick',2.43+.02,1.94-.14)):
        squeeze = 100*(free-seat)/free
        room = min(squeeze-12,27-squeeze)
        assert room>0
        yield ['squeeze '+name,'percentage point',room,room>0]


def swapped():
    """Wire-map challenge. Idle DC termination alone misses pair reversals."""
    for positions in (1,3,4,6):
        for at in range(positions+1):
            # The tail contains no electronics and only a resistor across C2/3.
            # Swapping the two insulating blanks leaves no electrical signature.
            n_bad = code = undetected = 0
            for order in permutations(range(4)):
                if order==tuple(range(4)):
                    continue
                n_bad+=1
                dc = set(order[1:3])=={1,2}
                if at<positions and order==(0,2,1,3):
                    # All receivers downstream sense a 6 us high waveform.
                    code+=1
                elif dc and at==positions:
                    undetected+=1
            assert n_bad==23 and code+undetected==(3 if at==positions else 1)
            yield [positions,at,n_bad,code,undetected,2 if at==positions else 4,'cold four-wire and keyed fixture']


def artwork(pin, rows):
    """Clearance to every selected Control pad in its S20 trial location."""
    moves = {r['ref']:r for r in read(MECH/'StationMoves.csv')}
    points = defaultdict(list)
    for net, _, x,y,u,v,width in rows:
        assert width==.25
        # .02 mm maximum interval, hence .01 mm per sampled centre line.
        n = int(hypot(u-x,v-y)/.02)+1
        points[net].extend((x+(u-x)*j/n,y+(v-y)*j/n) for j in range(n+1))
    for net, path in points.items():
        hits = []
        for (ref,i),r in pin.items():
            if r['board']!='Control' or r['net']==net:
                continue
            x,y = float(r['x_mm'])-92,float(r['y_mm'])-25
            w,h = float(r['w_mm'])/2,float(r['h_mm'])/2
            if ref in moves:
                m = moves[ref]
                u,v = x-float(m['x_old']),y-float(m['y_old'])
                if float(m['delta_angle'])==-90:
                    u,v,w,h = v,-u,h,w
                else:
                    assert float(m['delta_angle'])==0
                x,y = float(m['x_new'])+u,float(m['y_new'])+v
            else:
                assert ref in ('J1801','J1802')
            d = min(hypot(max(0,abs(a-x)-w),max(0,abs(b-y)-h)) for a,b in path)
            hits.append((d-.125-.01,ref+'.'+str(i)))
        pad, name = min(hits)
        gap = min(dist(p,q) for p in path for k,other in points.items() if k!=net for q in other)-.25-.02
        assert min(pad,gap)>.2, (net,pad,name,gap)
        yield [net, name, pad, gap]
