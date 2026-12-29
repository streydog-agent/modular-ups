"""Generate exact OCCT sections and registered centres for the review sheets."""
import json
from datum import *
import locks,handwell,keys,fieldkit,lead,clamp,bead,holder,nests
from loom import packed,bundle,deployed
from breakout import mouth
from sources import imported,targets
from reach import points


def section(m,axis,value):
    normal=(X,Y,Z)[axis]
    result=[]
    for item in m.items.values():
        b=item.shape.BoundBox
        if not ((b.XMin,b.YMin,b.ZMin)[axis]<value<(b.XMax,b.YMax,b.ZMax)[axis]):
            continue
        paths=[]
        for wire in item.shape.slice(normal,value):
            if not wire.isClosed():
                continue
            pts=wire.discretize(Deflection=.025)
            path=[tuple(round(t,5) for i,t in enumerate(p) if i!=axis) for p in pts]
            if len(path)>3:
                paths.append(path)
        if paths:
            result.append([item.ref,item.color,paths])
    assert result
    return result


def lock():
    m=Model('Lock')
    m.add('Wall','Wall',bore(block(0.,-9.,90.,1.20,9.,123.80),locks.panel_bore()),INK)
    m.add('Seat','Ring',locks.bush(),AL)
    m.add('Transfer','Receiver',locks.receiver(True),'557C8C')
    m.add('Peg','Travel stop',locks.peg(),STEEL)
    m.add('Bolt','Shoulder',locks.reverse(),AMBER)
    m.add('Inhibit','Rod',locks.inhibit(),ACCENT)
    m.add('Trap','Keeper',locks.keeper(),STEEL)
    m.add('Closure','Closure',locks.closure(),AMBER)
    m.add('Roof','Lid',bore(block(0.,-9.,123.80,24.,9.,125.),locks.lid_hole()),LID)
    m.add('Shelf','Foot',block(3.5,-9.,89.95,24.,9.,90.95),AL)
    return m


def grip():
    m=Model('Grip')
    m.add('Skin','Cover',bore(block(60.,35.,123.80,190.,102.,125.),handwell.hole()),LID)
    m.add('Well','Handwell',handwell.pocket(),INK)
    m.add('BaseFilm','Pad',handwell.pad(),ACCENT)
    m.add('Floor','Deck',block(60.,35.,SHELF,190.,102.,SHELF+1.),AL)
    return m


def tooling():
    m=fieldkit.field()
    return section(m,2,13.01)


def leads():
    m=Model('Tops')
    for r,k,f,layer in targets('Packed'):
        if r in ('S01_Plug','S01_LeadGuard'):
            a=lane(0).inverse().at(f)
            m.merge(imported(k),basis=a.basis(),prefix=r+'_')
    inline=None
    for i in (0,1):
        f=packed(i).frame()
        m.merge(bundle('Packed',i,cores=False)[0])
        heel=mouth(i,'Packed')[0]
        m.merge(heel,basis=f.basis(),prefix='PN'[i]+'_')
        m.merge(clamp.stored(i),basis=f.basis(),prefix='PN'[i]+'_')
        if not i:
            inline=section(heel,2,lead.Z_POWER+.0001)
    pad=Model('Temperature')
    bead.install(pad,0)
    return section(m,2,ZLOOM+lead.Z_POWER+.0001),inline,section(pad,2,bead.RZ+.0001)


def all_data():
    a=lock()
    sections={'lock':section(a,1,.0001),'cap':section(a,1,-3.1999),
            'well':section(grip(),0,124.),'tools':tooling()}
    print('Hardware',flush=True)
    sections['lane'],sections['inline'],sections['bead']=leads()
    sections['routes']=[[[round(x,4),round(y,4)] for x,y,z in points(deployed(i,0))[::3]]
                        for i in (0,1)]
    print('Cable geometry',len(sections['lane']),flush=True)
    return sections


if __name__=='__main__':
    Path(sys.argv[1]).write_text(json.dumps(all_data(),separators=(',',':')),encoding='ascii')
