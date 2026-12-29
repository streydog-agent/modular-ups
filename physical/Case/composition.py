"""Placement of case parts with the two supplier exchange tables."""
from datum import *
from sources import targets
from loom import packed,deployed,bundle
from clamp import jaw,blind
from pan import bowl,lid,shelf


def tab(state):
    initial=state=='Packed'
    for item,k,f,layer in targets(state):
        if layer=='Park':
            f=tr((620.,270.,0.)).at(f)
        yield item,k,f,layer
    hold=tr() if initial else tr((620.,270.,0.))
    for key,layer in (('Base','Base'),('Roof','Lid'),('Shelf','Tray')):
        yield key,key,hold,layer if initial else 'Park'
    for j in range(3):
        orig=lane(j) if initial else tr(126.*j*X)
        tag='S0'+str(j+1)+'_'
        for i,pole in enumerate('PN'):
            u=packed(i) if initial else deployed(i,j)
            f=orig.at(u.frame())
            name=state+pole+('' if initial else str(j+1))
            yield tag+'Cable'+pole,name,orig,'Leads'
            yield tag+'Jaw'+pole,'Jaw'+pole,f,'Leads'
            g=f if initial else hold.at(tr((20.+60.*j+25.*i,70.,13.25)))
            yield tag+'JawBlind'+pole,'JawBlind',g,'Leads' if initial else 'Park'


def poses():
    return {state:list(tab(state)) for state in ('Packed','Deployed')}


def parts(cores=False):
    for m in (bowl(),lid(),shelf(),jaw(0),jaw(1),blind()):
        yield m
    for state in ('Packed','Deployed'):
        for i in (0,1):
            for j in ((1,) if state=='Packed' else range(3)):
                yield bundle(state,i,cores=cores,j=j)[0]


if __name__=='__main__':
    from facets import fixture,shell
    folder=Path(sys.argv[1])
    for m in parts():
        print(m.name,len(m.items),dim(m.shape),flush=True)
        shell(folder/(m.name+'.tri'),m)
    fixture(folder,poses())
