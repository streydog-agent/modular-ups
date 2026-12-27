"""Gross placement review only. Deci-mm integer keepouts, no routed copper."""
import csv
from pathlib import Path
from collections import Counter,defaultdict
ROOT = Path(__file__).resolve().parents[2]
# Each row gives required rectangular keepout including body and land pattern / provisional total height.
sizes={
'0402':(1.90,1.0,.6),'0603':(2.6,1.4,1.0),'0805':(3.2,1.8,1.5),'1206':(4.6,2.3,2.0),
'1210':(4.6,3.2,2.2),'2512':(8.,4.,1.4),'SMB':(6.3,4.4,2.6),'SMC':(9.0,6.8,2.8),
'SOT-23':(3.8,3.5,1.3),'SOT-23-3':(3.8,3.5,1.3),'SOT-23-8':(4.1,3.7,1.3),
'WQFN-14+EP':(3.8,3.3,1.),'PG-TDSON-8':(7.,6.,1.4),'TSSOP-14':(7.4,5.8,1.4),
'SO-MOD-16':(12.2,6.8,2.8),'Open lands':(2.6,1.4,0.4),'TSOT-23-6':(3.8,3.5,1.3),
'DIP-4':(10.4,5.5,4.8),'D2PAK-3':(17.0,11.5,4.85),'VQFN-24+EP':(5.,5.,1.1),
'SOIC-16-WB':(12.1,11.1,2.9),'VSSOP-10':(6.1,3.8,1.3),'VSON-8+EP':(4.,4.,1.1),
'SOT-89':(5.5,5.0,1.8),'4026-4T':(12.,8.,1.0),'QFN-39+EP':(8.,8.,1.0),'VSSOP-8':(6.1,3.8,1.3),
}

def rise(ref):
    n=int(ref[1:])
    keep={'U91230','Q91230','R91230','Q91231','Q91232','R91231','R91232','R91233','U91240','R91240','R91241','R91242'}|{'C9124'+str(i)for i in range(7)}|{'R912'+i for i in ('06','09','10','11','13','14')}
    return (91201<=n<=91290 and ref not in keep and not(ref.startswith('Q') and n < 91209) or 91460<=n<=91489 or ref in ['U91011','R2501'])

def host(ref):
    return 'Riser' if rise(ref) else 'Beam'


def overlap(a,b):
    return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]


def in_box(a,b):
    return a[0]>=b[0] and a[1]>=b[1] and a[2]<=b[2] and a[3]<=b[3]


def subtract(options, box):
    """Intersecting free rectangles split at each occupied edge, then prune."""
    i,j,k,l = box
    leftover, trial = [],[]
    for old in options:
        if not overlap(old,box):
            leftover.append(old)
            continue
        x,y,r,s = old
        if x<i: trial.append((x,y,i,s))
        if y<j: trial.append((x,y,r,j))
        if r>k: trial.append((k,y,r,s))
        if s>l: trial.append((x,l,r,s))
    for b in sorted(trial,key=lambda z: (z[0]-z[2])*(z[3]-z[1])):
        if not any(in_box(b,q) for q in leftover):
            leftover.append(b)
    return leftover


def plan(parts):
    types = {r['Ref']:r['Package'] for r in parts if r['Package'] in sizes and r['Ref']!='R2504'}
    areas = {'BeamRear':(7,7,653,373),'BeamFront':(7,7,653,373),
             'RiserTop':(6,6,194,474),'RiserBase':(6,6,194,474)}
    choices = {key:[box] for key,box in areas.items()}
    blocks = defaultdict(list)
    placed = {}

    def add(side,box,label):
        blocks[side].append((label,box))
        choices[side] = subtract(choices[side],box)

    # CS_Beam. Exclude two permanently mounted launch connectors, clock,
    # auxiliary pickup pads, cartridge pins and an edge for a bonded tail.
    for side in ('BeamRear','BeamFront'):
        add(side,(605,0,660,55),'clock')
    with (ROOT/'mechanical/reports/StartupFit.csv').open() as stream:
        for name,x0,_,z0,x1,_,z1,*_ in csv.reader(stream):
            if name.startswith(('Head/CS_Pin','Head/CS_J900')):
                # A 0.8 mm projected guard around the published solids.
                add('BeamFront',(int((float(x0)+73)*10)-8,int((float(z0)-43)*10)-8,
                    round((float(x1)+73)*10)+9,round((float(z1)-43)*10)+9),name)
    add('BeamRear',(465,8,605,37),'run_tabs')
    add('BeamRear',(477,40,617,116),'LV_tail')
    add('RiserBase',(27,8,167,37),'run_tabs')
    # Redundant edge room at local launch pads. No backside lands under THT.
    add('BeamRear',(490,185,630,228),'starter')
    add('BeamRear',(462,331,568,377),'pulse_leads')
    add('BeamRear',(470,134,500,161),'pilot')
    add('RiserTop',(27,0,167,69),'LV_tail')

    def place(ref,side,x,y,turn=False):
        w,h,d = sizes[types[ref]]
        if turn: w,h = h,w
        box = (x,y,x+round(w*10),y+round(h*10))
        assert side.startswith(host(ref)), (ref,side)
        assert d<= {'RiserTop':4.85,'RiserBase':1.45,'BeamFront':3.2,
                    'BeamRear':5.1 if box[2]<=470 else 3.}[side],ref
        assert ref not in placed and in_box(box,areas[side]),(ref,side,box)
        assert all(not overlap(a,box) for _,a in blocks[side]), (ref,side,box,[
            label for label,a in blocks[side] if overlap(a,box)])
        placed[ref]=(side,box)
        add(side,box,ref)
        if types[ref]=='DIP-4':
            assert side=='BeamRear'
            assert all(not overlap(a,box) for _,a in blocks['BeamFront']),ref
            add('BeamFront',box,ref+'_tails')

    # Primary power paths. Allow dedicated hot drain copper and short Kelvin
    # returns in the next layout. Align gate groups across the laminate.
    place('Q91109','BeamRear',9,9)
    place('R91101','BeamRear',188,9)
    place('U91101','BeamRear',190,62)
    place('Q91209','RiserTop',15,71)
    place('R2501','RiserTop',7,191)
    place('U91011','RiserTop',7,278)
    for n,ref in enumerate(('U91371','U91372','U91230')):
        place(ref,'BeamRear',8+110*n,316)
    place('U91373','BeamRear',377,207,True)
    for k,p in enumerate(('911','912')):
        for j,idx in enumerate('12346'):
            place('Q'+p+'0'+idx,'BeamRear',(8+74*j) if k else (76+j*76),132+k*92)
        for j in range(3):
            idx = 91300+k*100+j*20
            x = 86+j*126
            place('U'+str(idx),'BeamFront',x,134+k*88)
            # Adjacent driver reservoirs. Make the high rail and its return
            # local to each source. Fix the paired FETs and gate stopper.
            for m in (1,2):
                pos = 101 if k==0 else 290
                place('C'+str(idx+m),'BeamFront',x+51*(m-1),pos)

    # Descending package priority, type, then reference for stable replay.
    def priority(ref):
        p = types[ref]
        w,h,d = sizes[p]
        return (0 if rise(ref) and d>1.45 else 1,-w*h,-max(w,h),p,ref)
    for ref in sorted(set(types)-set(placed),key=priority):
        w,h,d = sizes[types[ref]]
        candidates = []
        for side in choices:
            if not side.startswith(host(ref)) or side=='RiserBase' and d>1.45:
                continue
            for x,y,r,s in choices[side]:
                for turn,dx,dy in ((False,round(w*10),round(h*10)),(True,round(h*10),round(w*10))):
                    a,b = r-x-dx, s-y-dy
                    if min(a,b)<0: continue
                    score = (min(a,b),max(a,b),y,x,side,turn)
                    candidates.append((score,side,x,y,turn))
        if not candidates:
            raise ValueError(f'No rectangle for {ref} {types[ref]} after {len(placed)}')
        _,side,x,y,rot = min(candidates)
        place(ref,side,x,y,rot)
    assert set(placed)==set(types)
    return placed,blocks


def refine(parts,placed):
    """Greedy deterministic exchanges of like packages. Edges are a location
    aid only. No lengths, clearances, or isolation can be inferred for traces.
    """
    types = {r['Ref']:r['Package'] for r in parts}
    by_type = defaultdict(list)
    signals = defaultdict(set)
    for row in parts:
        ref = row['Ref']
        if ref not in placed: continue
        if types[ref] in {'SOT-23','0402','0805','0603','1206','TSSOP-14','WQFN-14+EP'}:
            if not ref.startswith(('C9130','C9132','C9134','C9140','C9142','C9144')):
                by_type[(host(ref),types[ref])].append(ref)
        for sig in row['Pin_order'].split():
            key = sig.split('=')[-1]
            if key!='NC': signals[key].add(ref)
    weight = defaultdict(Counter)
    for key,group in signals.items():
        if len(group)>11: continue
        for a in group:
            for b in group:
                if a!=b and host(a)==host(b):
                    weight[a][b]+=8 if 'BYPASS' in key or 'PG' in key or 'NG' in key else 2
    for ref in placed:
        if not ref.startswith('C'): continue
        base = 'U'+ref[1:]
        if ref in ('C91201','C91202','C91203','C91204'):
            base = 'U91011'
        if 91240<=int(ref[1:])<=91246: base='U91240'
        if base in placed and host(ref)==host(base):
            weight[ref][base]+=25
            weight[base][ref]+=25
    def score(ref,item,skip):
        side,(x,y,h,k) = item
        n = 0
        for end,w in weight[ref].items():
            if end==skip: continue
            s,(a,b,i,j) = placed[end]
            n += w*(abs((a+i)-(x+h))+abs((b+j)-(y+k))+40*(s!=side))
        return n
    for _ in range(5):
        for group in by_type.values():
            for i,a in enumerate(group):
                for b in group[i+1:]:
                    old = score(a,placed[a],b)+score(b,placed[b],a)
                    new = score(a,placed[b],b)+score(b,placed[a],a)
                    if old>new:
                        placed[a],placed[b]=placed[b],placed[a]


def location(side,box,height):
    x,y,u,v=(a/10 for a in box)
    if side=='BeamRear':
        return (-73+x,37.45,43+y,-73+u,37.45+height,43+v)
    if side=='BeamFront':
        return (-73+x,36.10-height,43+y,-73+u,36.10,43+v)
    if side=='RiserBase':
        return (-28+x,84+y,23.35-height,-28+u,84+v,23.35)
    assert side=='RiserTop'
    return (-28+x,84+y,24.55,-28+u,84+v,24.55+height)


def physical(parts):
    data = {r['Ref']:r for r in parts}
    placed,obstacles = plan(parts)
    refine(parts,placed)
    result = []
    area = Counter()
    def add(ref,room,d):
        result.append(dict(ref=ref,host=room,package=data[ref]['Package'],
            X0=d[0],Y0=d[1],Z0=d[2],X1=d[3],Y1=d[4],Z1=d[5]))
    for ref,(side,box) in sorted(placed.items()):
        p = data[ref]['Package']
        w,h,d = sizes[p]
        add(ref,side,location(side,box,d))
        area[side]+=w*h
    # THT bodies beyond the processing envelope. The upper allocation needs
    # trimmed leads onto isolated formed tabs, not a third populated head PCB.
    for i in (0,1):
        x = -27.5+9.8*i
        add('R9'+str(11+i)+'06','Upper',(x,70.25,67.25,x+5.65,95.25,83.75))
        x = -27.8+9.9*i
        add(f'T9139{i}','Upper',(x,95.60,67.25,x+9.7,104.80,78.00))
    add('R91121','Upper',(-25,97.,79.,-11,100.,82.))
    add('K2501','Guided',(-24,53.5,16.8,-11,83,44.3))
    add('F2501','Sleeve',(-27,85,30.4,-18,130,39.4))
    assert set(data)-set(r['ref'] for r in result)=={
        'R2504','U91001','C91001','C91003','F2101','R2101'}-set(placed)
    # The mechanical census includes R2504 lands once on the beam at
    # X −40.8…−38.2, Z 63.6…65.0. Keep the shared 387-prism interface stable.
    dnp = {'X0':-40.8,'X1':-38.2,'Y0':37.45,'Y1':37.85,'Z0':63.6,'Z1':65.0}
    assert all(any(r[k+'0']>=dnp[k+'1']-1e-6 or dnp[k+'0']>=r[k+'1']-1e-6
                   for k in 'XYZ') for r in result)
    for i,r in enumerate(result):
        for q in result[:i]:
            assert any(r[k+'0']>=q[k+'1']-1e-6 or q[k+'0']>=r[k+'1']-1e-6
                       for k in 'XYZ'),(r,q)
    fill = []
    for side in sorted(area):
        gross = 20*48 if side.startswith('Riser') else 66*39-25
        clips = sum((b[2]-b[0])*(b[3]-b[1])*.01 for label,b in obstacles[side]
                    if label not in placed and label!='clock')
        if side=='BeamRear':
            clips += 2.6*1.4
        fill.append(dict(side=side,count=sum(1 for b,_ in placed.values() if b==side),
            gross_mm2=gross,occupied_mm2=area[side],aperture_mm2=clips,
            remainder_mm2=gross-area[side]-clips,
            component_percent=100*area[side]/gross))
    return result,fill


def leads(parts):
    groups = defaultdict(lambda:defaultdict(set))
    for row in parts:
        ref = row['Ref']
        here = host(ref) if row['Package'] in sizes and ref!='R2504' else 'Offboard'
        for token in row['Pin_order'].split():
            sig = token.split('=')[-1]
            if sig != 'NC':
                groups[sig][here].add(ref)
    for sig,zones in sorted(groups.items()):
        if len(zones)<2: continue
        label = sig.split('/')[-1]
        joint = 'Beam' in zones and 'Riser' in zones
        kind = ('paired force' if label in ('RUN_IN','HEAD_RET_SHARED','RUN12') else
                'paired analog' if label in ('V_P','V_N') else 'control') if joint else 'external'
        yield dict(net=sig,interface=kind,beam=' '.join(sorted(zones['Beam'])),
                   riser=' '.join(sorted(zones['Riser'])),
                   offboard=' '.join(sorted(zones['Offboard'])))
