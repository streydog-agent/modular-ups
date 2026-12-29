"""Check actual contact solids against the packed housings.

Source geometry is never modified on disk.
"""
from datum import *
from sources import catalogue,targets,imported,files
from tapes import ROW_GAUGE
from pillows import support,edge_strips
from transit import solids,check
from gauge import frame_box,box,contained


def contacts():
    m=Model('HousingContacts')
    support(m,False)
    support(m,True)
    edge_strips(m)
    return m


def check_edges():
    s=imported('Station')
    t=s.items
    x0,x1=1.,125.
    for y in (40.-3.7,177.-3.7):
        for x in (x0,x1):
            a=block(x,y-10.,4.,x+(.10 if x==x0 else -.10),y+10.,12.35)
            assert abs(a.Volume-intersection(a,t['Tray'].shape))<.001
    for x in (4.15,121.85):
        for y,dy,name in ((.70,.10,'Front'),(203.3,-.10,'Rear')):
            a=block(x-2.,y,13.1,x+2.,y+dy,22.1)
            assert abs(a.Volume-intersection(a,t[name].shape))<.001
    print('Station edge bearing strips verified over metal')


def check_approach():
    m=contacts()
    b=solids(m)
    walls={k:r for k,r in b.items() if k.startswith(('End','Side'))}
    # If the full component prism clears, so does a straight vertical lift.
    # A top pilot withdraws from a constant-section bore in +Z.
    stock=list(catalogue())
    seen=set()
    guide_candidates=[]
    cards={}
    for label,kind,f,layer in targets('Packed'):
        if layer not in ('Stations','Inverter'):
            continue
        if kind in ('Power','Control','Inverter'):
            # The KiCad files have no case-side piece rows. Check each
            # occupied STEP boundary against the same supports and slings.
            if kind not in cards:
                cards[kind]=dim(Part.read(str(files()[kind])))
            cube=frame_box(f,cards[kind])
            limit=ROW_GAUGE if layer=='Stations' else frame_box(LOAD,RESERVE)
            assert contained(cube,limit),label
            assert not any(positive_overlap(cube,t) for t in b.values()),label
            assert not any(positive_overlap((*cube[:5],200.),t) for t in walls.values()),label
            print(label,'full occupied board',tuple(round(n,4) for n in cube),flush=True)
            continue
        for row in stock:
            if row['Assembly']!=kind:
                continue
            cube=frame_box(f,box(row))
            tag=label+'_'+row['Instance']
            if layer=='Stations':
                assert contained(cube,(2.4,1.2,1.7,L-2.4,208.1,SHELF)),(tag,cube)
                swept=(*cube[:5],200.)
                for k,r in walls.items():
                    if positive_overlap(swept,r):
                        guide_candidates.append((tag,k))
            else:
                assert contained(cube,frame_box(LOAD,RESERVE)),(tag,cube)
            if not any(positive_overlap(cube,t) for t in b.values()):
                continue
            a=f.apply(imported(kind).items[row['Instance']].shape)
            assert not check(tag,a,m,b),tag
            seen.add(tag)
    assert not guide_candidates,guide_candidates
    assert set(cards)=={'Power','Control','Inverter'}
    print('Broad-phase candidates against bearing solids',len(seen))
    print('Station and Load vertical corridors after removing cassette verified')


if __name__=='__main__':
    check_edges()
    check_approach()
