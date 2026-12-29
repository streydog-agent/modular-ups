"""Placement of case parts with the two supplier exchange tables."""
from datum import *
from sources import targets
from loom import packed,deployed,bundle
from clamp import jaw,blind
from lead import stock
from pan import bowl,lid,shelf
from reach import fixture as stand,bench
from breakout import breakout,mouth
from nests import cradles
from tapes import slings,folded


def tab(state):
    initial=state=='Packed'
    for item,k,f,layer in targets(state):
        if layer=='Park':
            f=tr((620.,270.,2.1)).at(f)
        yield item,k,f,layer
    hold=tr() if initial else tr((620.,270.,2.1))
    yield 'Lift','Slings' if initial else 'Folded',hold,'Base' if initial else 'Park'
    for key,layer in (('Base','Base'),('Roof','Lid'),('Shelf','Tray')):
        yield key,key,hold,layer if initial else 'Park'
    for j in range(3):
        orig=lane(j) if initial else tr(126.*j*X)
        tag='S0'+str(j+1)+'_'
        yield tag+'Retention','Seats',lane(j) if initial else hold.at(lane(j)),'Tray' if initial else 'Park'
        if not initial:
            yield tag+'Witness','Fixture',bench(j),'Fixture'
        for i,pole in enumerate('PN'):
            u=packed(i) if initial else deployed(i,j)
            f=orig.at(u.frame())
            name=state+pole+('' if initial else str(j+1))
            yield tag+'Cable'+pole,name,orig,'Leads'
            yield tag+'Jaw'+pole,('Jaw' if initial else 'Open')+pole,f,'Leads'
            lead=orig.at(PACK_PLUG if initial else boot())
            yield tag+'Grip'+pole,'Fanout'+pole,lead,'Internal'
            yield tag+'Heel'+pole,'Heel'+state+pole,f,'Leads'
            g=f.at(stock(i)) if initial else hold.at(tr((-50.+38.*i+126.*j,181.50,15.05)))
            yield tag+'JawBlind'+pole,'JawBlind',g,'Leads' if initial else 'Park'


def poses():
    return {state:list(tab(state)) for state in ('Packed','Deployed')}


def parts(cores=False):
    for m in (bowl(),lid(),shelf(),slings(),folded(),jaw(0),jaw(1),jaw(0,10.),jaw(1,10.),blind(),stand(),cradles()):
        yield m
    if cores:
        for i in (0,1):
            yield breakout(i)[0]
    for state in ('Packed','Deployed'):
        for i in (0,1):
            yield mouth(i,state)[0]
            for j in ((1,) if state=='Packed' else range(3)):
                yield bundle(state,i,cores=cores,j=j)[0]


if __name__=='__main__':
    from facets import fixture,shell
    folder=Path(sys.argv[1])
    for m in parts(cores=True):
        print(m.name,len(m.items),dim(m.shape),flush=True)
        shell(folder/(m.name+'.tri'),m)
    fixture(folder,poses())
