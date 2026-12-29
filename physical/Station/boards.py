"""Independent installed PCB checks using native STEP and maximum CSV budgets."""
from datums import PHYSICAL, read
from solid import *
import supports


DEFAULT={
    'Power':(9.2,118.,1866),
    'Control':(52.8,88.,2397),
}
PPBORES=((32.4,122.9),(58.6,170.1))


def board_budget(board):
    top,edge,_=DEFAULT[board]
    m=Model(board,'PCB allowance')
    holes=[cyl(2.7,(x,y,top-2.),3.*Z) for x in (22.,edge-4.) for y in (24.,176.)]
    if board=='Power':
        holes+=supports.pinholes()
        holes+=[cyl(4.2,(x,y,top-2.),3.*Z) for x,y in PPBORES]
    m.add(board+'Substrate',board+' • 1.60 nominal',
          bore(block(18.,20.,top-1.6,edge,180.,top),*holes),GREEN,
          'FR-4 + Cu','reference',role='space')
    for row in read(PHYSICAL/board/'Assembly.csv'):
        if row['Population']!='FIT':
            continue
        k=row['Ref']
        y,x,b,a,h,below=[float(row[key+'_mm']) for key in
                         ('Left','Top','Right','Bottom','Height','Underhang')]
        x,a=x+18,a+18
        y,b=y+20,b+20
        high=row['Side']=='F'
        z0=top if high else top-1.67
        volume=block(x,y,z0,a,b,z0+(h if high else -h))
        if below>0:
            # Conservative whole courtyard, split above and below the laminate.
            volume=combine(volume,block(x,y,top-1.67,a,b,top-1.67-below))
        if k=='U9652':
            # Exclude only the two installed M3 axes and PE washer pockets.
            volume=bore(volume,*[cyl(d,(u,v,z),t*Z) for u,v in PPBORES
                                for d,z,t in ((3.,top-.01,h+.02),(6.3,top-4.8,3.2))])
        m.add(board+'_'+k,k,volume,BLACK,'envelope','reference',role='space')
    return m


def native(board,valid=True):
    top,edge,n=DEFAULT[board]
    pcb=Part.read(str(PHYSICAL/board/(board+'.step')))
    if valid:
        assert pcb.isValid(),board
    assert len(pcb.Solids)==n,(board,len(pcb.Solids),n)
    result=orient(pcb,V(18.,20.,top-1.585),Y,-X,Z)
    x,y,z,a,b,c=bounds(result)
    assert max(abs(e-f) for e,f in zip((x,y,a,b),(18.,20.,edge,180.)))<1e-4
    return result


def native_groups(shape,board):
    # Test individual imported children without relying on STEP name or ordering.
    for i,c in enumerate(shape.childShapes()):
        if len(c.Solids)<120:
            yield f'{board}/child{i}',c
        else:
            for j,s in enumerate(c.Solids):
                yield f'{board}/child{i}/solid{j}',s


def critical():
    m=Model('Air','Functional clearance')
    m.add('C502Vent','High-side capacitor • 10 clear',
          block(90.825,95.325,70.6,116.175,104.675,80.60),RED,'air','clearance')
    m.add('K501Limit','No conductive hardware underneath',
          block(81.,142.5,2.05,89.,147.5,7.53),AMBER,'air','clearance')
    return m


def filters(p):
    # Broad-phase culling only. Every accepted candidate is intersected with
    # the final installed shape. Folded metal only loses material after forming.
    if p.native is not None and hasattr(p.native,'formed'):
        return [bounds(s) for s in p.native.formed]
    return [bounds(p.shape)]


def intersects(model,objects):
    zones={p.ref:filters(p) for p in model.items.values()}
    count=0
    errors=[]
    for name,shape in objects:
        box=bounds(shape)
        for ref,mask in zones.items():
            if any(positive_overlap(b,box) for b in mask):
                count+=1
                v=shape.common(model.items[ref].shape).Volume
                if v>1.e-5:
                    errors.append((name,ref,round(v,6)))
    return count,errors


def installed(model,native_steps=False):
    failures=[]
    maximum=supports.conservative(model)
    for name in ('Power','Control','Clearance'):
        board=board_budget(name) if name!='Clearance' else critical()
        tests,errors=intersects(maximum,((p.ref,p.shape) for p in board.items.values()))
        print('Budget',name,len(board.items),tests,errors,flush=True)
        failures.extend(errors)
    if native_steps:
        for name in DEFAULT:
            pcb=native(name)
            tests,errors=intersects(model,native_groups(pcb,name))
            print('STEP',name,len(pcb.Solids),tests,errors,flush=True)
            failures.extend(errors)
    return failures
