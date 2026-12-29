"""Station tools and shared 2 AF L key in the lower pan, behind the divider."""
from datum import *
from keys import wrench,XK,ZK

BOUND=(12.,232.,1.70,71.,300.,15.30)
BASE=4.70
TOP=14.40
SEAT='dielectric VMQ'
XHEX=46.


@lru_cache(None)
def supplied():
    """Import the station writer's actual assembled tool STEP and manifest."""
    root=STATION/'Exchange'
    specs=rows(root/'Tools.csv')
    m=Model('Tools','Field kit • Station')
    bodies=Part.read(str(root/'Tools.step')).childShapes()
    for r,s in zip(specs,bodies,strict=True):
        b=[float(r[k+t+'_mm']) for t in '01' for k in 'XYZ']
        assert max(abs(a-v) for a,v in zip(bounds(s),b))<.001
        assert abs(float(r['Volume_mm3'])-s.Volume)<.001
        m.add(r['Instance'],r['Description'],s,r['RGB'],r['Material'],r['Process'],
              r['Part'],origin='Station/Exchange/Tools.step')
    assert len(m.items)==4
    return m


def tools():
    a=Model('Field','Field kit • three service tools')
    # The exchange Z axes point towards the positive Y edge of the box.
    f=Frame(V(16.,236.,14.10),X,-Z,Y)
    a.merge(supplied(),basis=f.basis(),prefix='Field')
    base=Frame(V(XHEX,241.,13.),-Z,Y,X).at(tr((-XK,-52.,-ZK)))
    a.add('FieldHex','Common key • 2 AF, short',base.apply(wrench(2.)),STEEL,'S2 steel',
          'form','CK-Wrench-2',note='Shared M3 service key. Same R4 and 17.5 / 27.5 straights.')
    return a


def block_set():
    m=Model('Rack','Field kit • bonded tool rack')
    x,y,z,a,b,h=BOUND
    # Grip and blade windows. Both edges of each opening are reachable
    # without prying on the driver blades or the wedge nose.
    stock=roundrect(x,y,z,a-x,b-y,TOP-z,2.)
    middle=block(x-.1,265.,BASE,42.,273.,TOP+1.)
    key=union(block(44.5,240.50,11.80,47.50,274.,TOP+1.),
              block(44.5,267.,11.80,51.,274.,TOP+1.),
              block(49.,271.,11.80,68.,274.,TOP+1.))
    stock=bore(stock,block(15.7,235.7,BASE,25.3,276.2,TOP+1.),
               block(29.7,235.7,BASE,39.6,294.3,TOP+1.),middle,key,
               block(42.5,243.,8.5,55.,250.,TOP+1.))
    m.add('ToolTray','Tool rack • compliant fitted block',stock,SEAL,SEAT,'mould','CK-ToolTray',
          note='Nominal compressed block from Z1.70 to 14.40. Bond only to insulating floor liner.')
    # One die-cut sheet split above each slot. Each short lip flexes
    # independently. Nothing projects into the tool in nominal storage.
    for j,(lo,hi) in enumerate(((12.,16.65),(24.35,30.65),(38.65,45.25),(46.75,51.))):
        strip=block(lo,257.,TOP,hi,264.,h)
        m.add('ToolTab'+str(j),'Pliable retainer • '+str(j+1),strip,ACCENT,SEAT,'die cut',
              'CK-Tab-%g'%(hi-lo),note='Bond on lands only. Finger deflection and tear-life proof open.')
    return m


def field():
    return block_set().merge(tools())


if __name__=='__main__':
    items=rows(STATION/'Tools.csv')
    assert [(r['Instance'],r['Qty']) for r in items]==[('Wedge','1'),('Driver','1'),('Common 2 AF','1')]
    stock=field()
    assert not stock.strict()
    assert stock.check()==([],[])
    assert dim(stock.shape)==BOUND
    assert BOUND[3]<LOAD.p.x+RESERVE[0]
    assert not list(tools().collisions(block_set()))
    for k,p in tools().items.items():
        if k in ('FieldFine','FieldWide'):
            continue
        raised=shift(p.shape,1.5*Z)
        assert any(intersection(raised,t.shape)>.001 for n,t in block_set().items.items()
                   if n.startswith('ToolTab')),k
    print('Rigid lift rejected by each pair of pliable lips. Flex outwards before removal.')
