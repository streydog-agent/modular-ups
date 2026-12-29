"""One mechanical station, its selectable parts and unpopulated wire spaces."""
from solid import *
import supports
import boot,comb,deck,ends,key,keeper,rail,role,roof,service,shields,stop,structure,thermal
from connectors import d2f
from datums import HERE,SWITCHES


def body():
    m,c=structure.base()
    comb.saddle(m,c)
    boot.feed_clamp(m,c)
    supports.mount(m,c)
    l=roof.hood()
    front,rear=ends.ends(m,c,l)
    thermal.resistors(m,front,rear)
    thermal.auxiliaries(m)
    ends.probe(m)
    ends.fan_relief(m,rear)
    bay=service.service()
    service.support(bay,front,l)
    m.merge(bay)
    stop.build(m,c,l)
    role.watchers(m,l)
    roof.mount(m,l,False)
    deck.install(m,c,l)
    front.finish(m,'Front','Intake • plate',LID)
    rear.finish(m,'Rear','Exhaust • plate',SHELL)
    c.finish(m,'Tray','Folded lower chassis',SHELL)
    l.finish(m,'Lid','Shroud • folded lid',LID)
    for side,x in (('A',0.),('B',126.)):
        m.merge(rail.Rail(side).build(),v=x*X,prefix=side+'_')
    return m


def extract(m,name,refs):
    n=Model(name)
    for k in refs:
        n.items[k]=m.items.pop(k)
    return n


def levers(name,refs,travel):
    n=Model(name,'Switch positions')
    for ref in refs:
        d2f(n,ref,travel=travel)
    return extract(n,name,[r+'_act' for r in refs])


def inventory():
    core=body()
    member=extract(core,'Member',('S9685_act','Blank'))
    p=Model('Pilot')
    roof.token(p,roof.hood(),[],True)
    pilot=extract(p,'Pilot',('S9685_act','PilotToken'))
    present=extract(core,'EndRole',tuple(k+suffix for k in ('S9671','S9673')
                                        for suffix in ('_act','Stop','Grade')))
    free=levers('VacantRole',('S9671','S9673'),5.95)
    role.buttons(free,role.FREE)
    locked=extract(core,'Engaged',('S9402_act','S9403_act'))
    absent=levers('Disengaged',('S9402','S9403'),deck.FREE)
    pieces=[core,member,pilot,present,free,locked,absent,
            shields.station_cap(),shields.plug(),shields.lead_cap(),key.cap(),
            rail.locks('station'),rail.locks('Key')]
    assemblies={p.name:p for p in pieces}
    assert len(assemblies)==len(pieces)
    return assemblies


def reserves():
    m=Model('Space','Harness • reservation')
    m.merge(comb.routes()[0])
    m.merge(boot.feeds()[0])
    m.merge(stop.gauges()[0])
    return m


def assemble(parts,number=3,packed=True):
    """Station body only. Add each joint, end, transport cap and plug separately."""
    m=Model('S0'+str(number),'Station '+str(number))
    for name in ('Station','Pilot' if number==2 else 'Member',
                 'EndRole' if number==3 else 'VacantRole',
                 'Disengaged' if packed else 'Engaged'):
        m.merge(parts[name])
    if packed:
        m.merge(parts['InletGuard'],prefix='Guard_')
    else:
        boot.deploy(m,parts['Plug'])
    return m
