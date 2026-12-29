"""Translation and four rolling paths. Both modules on the same level bed."""
from release_fit import fixed
from protect import door
from remote import loop,roll,NOMINAL,OEM_MOVE
from load_exchange import *
from carrier import board
from clearance import Stock
from itertools import combinations

FIELDS='Trial Dock Appliance Sample_mm SpanStart_mm SpanEnd_mm Bound_mm State'

def blocks():
    dock=fixed('LoadAdapter').merge(station(True)).merge(fixed('LoadParking'))
    dock.add('Inverter','Carrier',board())
    appliance=fixed('LoadOEM').merge(door())
    return [tuple((n,p.shape,bounds(p.shape)) for n,p in unit.items.items()) for unit in (dock,appliance)]

def sweeps():
    # The true distance can decrease by no more than the translation.
    # At interval centres, reduce the measured distance by the half stroke.
    # Subdivide when needed and report the least bound within each pair.
    dock,appliance=blocks()
    for k,a,u in dock:
        for j,b,v in appliance:
            low=max(0.,v[0]-u[3]-.50)
            high=min(-OEM_MOVE.x,v[3]-u[0]+.50)
            if high<low or any(u[c]>v[c+3]+.50 or u[c+3]+.50<v[c] for c in [1,2]):continue
            count=[0]
            def limit(start,end):
                m=.5*(start+end)
                count[0]+=1
                d=a.distToShape(shift(b,-m*X))[0]
                if d>.5*(end-start)+.025:
                    return d-.5*(end-start),m,start,end
                assert d>.025 and end-start>.002,(k,j,start,end,d)
                return min(limit(start,m),limit(m,end))
            lower,t,s,e=limit(low,high)
            print('Rigid',k,j,'bound',mm(lower),'using',count[0],'samples',flush=True)
            yield ('Rigid',k,j,*vec((t,s,e,lower)),HOLD)

def cables():
    worst={}
    lengths={}
    for t in range(int(-OEM_MOVE.x)+1):
        paths=[(k,roll(k,t),10) for k in ('DCP','DCN')]
        paths.extend(('RC'+str(pin),loop(pin,t)[0],24) for pin in (1,2))
        wires=[]
        for name,run,awg in paths:
            assert abs(lengths.setdefault(name,run.length)-run.length)<1.e-6
            wires.append(Stock(name,run,NOMINAL[awg][1]))
        for a,b in combinations(wires,2):
            key=a.key,b.key
            d=a.apart(b)
            if key not in worst or d<worst[key][0]:worst[key]=(d,t)
            assert d>0.,(key,t,d)
    for (a,b),(d,t) in worst.items():
        print('Rolling',a,b,mm(d),t,flush=True)
        yield ('Wire pair',a,b,t,0,196,mm(d),HOLD)

if __name__=='__main__':
    rows=list(cables())
    if '--paths' not in sys.argv:
        rows+=list(sweeps())
        schedule(HERE/'Motion.csv',FIELDS,rows,'--write' in sys.argv)
