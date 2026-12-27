"""Check IO1 against R0 footprint courtyards, occupied head gauges and both shipping poses."""
from pathlib import Path
from capture import read, rows, sync
from head import P, create

HERE = Path(__file__).resolve().parent
REPORTS = HERE.parents[1]/'mechanical/reports'
SUP = P.parents[1]/'Supervisor'
REPLACED = {'U2121','R2150','R2151','R2152','C2150'}


def coordinates(box):
    return tuple(round(x,4) for x in box)


def packed(box):
    x,y,z,u,v,w=box
    return coordinates((299-v,262+x,6+z,299-y,262+u,6+w))


def intersects(a,b):
    return all(a[i]<b[i+3]-1e-6 and a[i+3]>b[i]+1e-6 for i in range(3))


def old_pads():
    import pcbnew
    board = pcbnew.LoadBoard(str(SUP/'Supervisor.kicad_pcb'))
    for part in sorted(board.GetFootprints(),key=lambda p:p.GetReference()):
        bb=part.GetBoundingBox(False,False)
        l,t,r,b=[pcbnew.ToMM(n) for n in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())]
        # Board coordinates in the exported solid. Keep all plated and unplated
        # holes and connector pads clear on both faces, even for omitted parts.
        through = part.GetReference().startswith(('H','J')) or any(
            pad.GetDrillSize().x or pad.GetDrillSize().y for pad in part.Pads())
        yield part.GetReference(),int(bool(through)),*coordinates((90-r,t-5,90-l,b-5))


def sites():
    # X/Y lower left in deployed deck. Every envelope includes proposed lands.
    # z0=88 mm is the lower face. 1.5 mm A/B clearance inside the rear reserve.
    # Stay outside the Y45…65 CAN region and the Y121…133 isolators below.
    def site(k,x,y,w,d,h,back=False):
        z = 88.-h if back else 89.6
        return k,'rear' if back else 'top',coordinates((x,y,z,x+w,y+d,z+h))
    for n in range(2):
        y=68+18*n
        yield site('U9860'+str(n),-65.85,y,7.35,6.4,1.5,True)
        yield site('C9860'+str(n),-58.1,y,3.1,1.6,1.05,True)
        for j in range(8):
            for i in range(2):
                k=n*8+j+16*i
                yield site(f'R986{k:02}',-65.85+2.7*(j%4),y+7.2+1.55*(j//4+2*i),2.15,1.15,.85,True)
    for i in range(3):
        yield site(f'R986{32+i}',-65.85+3.65*i,81.6,3.1,1.6,1.05,True)
    yield site('U98604',-65.85,100.4,6.65,4.15,1.45,True)
    yield site('C98604',-58.8,100.4,3.1,1.6,1.05,True)
    yield site('R98635',-58.1,89.6,3.1,1.6,1.05,True)
    yield 'S98603','insert',(-10.,72.6,28.5,0.,78.6,35.5)
    yield site('U98611',-47.85,146.15,3.8,6.6,1.75)
    for index,y in enumerate((150,147,144)):
        yield site(f'R986{40+index}',-22.65,y,3.5,2.,1.1)
    yield site('U98613',-65.5,136.15,7.75,5.82,1.95)
    yield site('U98612',-43.35,146.15,6.65,4.15,1.55)
    for index,x in enumerate((-65.5,-61.5)):
        yield site(f'C986{17+index}',x,142.4,3.5,2.05,1.6)
    for i in range(4):
        yield site(f'C986{13+i}',-57.3+5.45*(i%2),136.6+3.1*(i//2),4.95,2.6,1.75)
    for i,(x,y) in enumerate([(-53.9,146.55),(-35.9,146.45),(-35.9,148.55),
                              (-35.9,150.65),(-53.9,148.65),(-53.9,150.75),
                              (-57.1,142.6),(-43.35,152.75),(-39.75,152.75)]):
        yield site(f'R986{43+i}',x,y,3.1,1.6,1.05)
    for key,x,y in [('C98612',-43.35,150.7),('C98619',-39.75,150.7),('C98620',-50.,142.65)]:
        yield site(key,x,y,3.1,1.6,1.05)


def check(write=False,cad=False):
    old=HERE/'Pads.csv'
    if cad:
        sync(old,rows('Pad Through X0 Y0 X1 Y1'.split(),old_pads()),write)
    base=[]
    for row in read(old):
        if row['Pad'] in REPLACED:
            continue
        x,y,u,v=[float(row[k]) for k in 'X0 Y0 X1 Y1'.split()]
        base.append((row['Pad'],(x,y,80 if int(row['Through']) else 89.6,u,v,95)))
    poses={}
    for mode in ('Deployed','Packed'):
        poses[mode] = [(r['key'],tuple(float(r[k]) for k in 'x0 y0 z0 x1 y1 z1'.split()))
                       for r in read(REPORTS/(mode+'.csv')) if r['unit']=='Head' and
                       r['deck']!='Supervisor']
    sel=[(r['member'],tuple(float(r[k]) for k in 'X0 Y0 Z0 X1 Y1 Z1'.split()))
         for r in read(REPORTS/'SelectionFit.csv')]
    a = create()
    rows_out=[]
    for k,where,b in sites():
        if k!='S98603':
            assert -69<=b[0]<b[3]<=-11 and 46<=b[1]<b[4]<=156
            for owner,ob in base+poses['Deployed']+sel:
                assert not intersects(b,ob),(k,owner,b,ob)
            for owner,ob in poses['Packed']:
                assert not intersects(packed(b),ob),(k,owner,b,ob)
            base.append((k,b))
        # S98603 needs an insert pocket and independent meeting-pad proof in #80.
        rows_out.append((k,where,a.items[k].mpn,*b,*packed(b),'insert relief' if k=='S98603' else
                         'rectangle only','HOLD'))
    assert {r[0] for r in rows_out}=={k for k,i in a.items.items() if i.kind!='ALIAS'}
    assert len(rows_out)==len(set(r[0] for r in rows_out))
    sync(HERE/'Positions.csv',rows('Ref Zone MPN X0 Y0 Z0 X1 Y1 Z1 PackX0 PackY0 PackZ0 PackX1 PackY1 PackZ1 Test Status'.split(),rows_out),write)
    return len(rows_out)
