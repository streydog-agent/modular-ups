"""Cold gravity load hypotheses and staging moment screen. No lift rating."""
from load_exchange import *
from bill import weights,BASE,FULL,OEM
from collections import defaultdict
from clearance import nodes
from braces import EDGE
from branch_shell import HOOK_X
import math
import numpy as np

CG='Assumption Region Mass_g X_mm Y_mm Z_mm State'
BUNDLE=('Inlet','Outlet','FG','INV48_P','DCN','RC1','RC2')

def cg(a):
    v=O
    for s in a.Solids:
        v=v+s.CenterOfMass*s.Volume
    return np.asarray(tuple(v/a.Volume))

def centre(u):
    # Reproduce the loading trial with the four station exchange assemblies.
    m=scene(u)
    for k in ('INV','INVguard','INVlock','INVrear'):
        m.add(k,'Shared joint',station_body(k))
    for owner,asm,name,item,count,method,g,state in weights():
        if not g or owner=='Case tools':continue
        if asm=='Inverter':name='Inverter'
        a=m.items[name]
        if name=='INV90001':p=np.array([-201.75,133.5,31.80])
        elif name in SIDES:
            # Bodies include dense brass and fastening steel. Preserve the
            # differential material estimate used in the station subassembly.
            from bill import density
            allparts=[t for k,t in m.items.items() if k.startswith(name+'_')]
            values=np.array([density(t.material)*t.shape.Volume for t in allparts])
            p=np.average([cg(t.shape) for t in allparts],weights=values,axis=0)
        else:p=cg(a.shape)
        if name in ('GateStem','Gate','SwitchDoor'):
            owner=OEM
        yield name,a,owner,g,p

def samples(body):
    for name,a,owner,g,p in body:
        if name not in BUNDLE:
            yield name,owner,g,p
            continue
        q=nodes(a.native,.75)
        w=np.linalg.norm(np.diff(q,axis=0),axis=1)
        w=w*g/np.sum(w)
        points=.5*(q[1:]+q[:-1])
        # Trial ownership at closest support. Physically, each run can
        # instead load both endpoints. Include that case independently.
        for k,v in [(BASE,points[:,0]>-96.75),(FULL,points[:,0]<-306.75),
                    (OEM,(points[:,0]>=-306.75)&(points[:,0]<=-96.75))]:
            if np.any(v):yield name,k,w[v].sum(),np.average(points[v],weights=w[v],axis=0)

def data(u):
    allparts=list(centre(u))
    exact=[(k,o,g,p) for k,a,o,g,p in allparts]
    fixed=[r for r in exact if r[0] not in BUNDLE]
    zoned=list(samples(allparts))
    def stats(case,points):
        for label in (BASE,OEM,FULL,'Combined'):
            group=[(g,p) for _,o,g,p in points if o==label or label=='Combined']
            mass=np.sum([g for g,p in group])
            center=np.average([p for g,p in group],weights=[g for g,p in group],axis=0)
            yield (case,label,mm(mass),*vec(center),HOLD)
    yield from stats('Rigid only',fixed)
    yield from stats('Split spans',zoned)
    yield from stats('All spans at QF',exact)
    # Sensitivity to true appliance mass. Type specific net mass is unknown.
    delta=[(k,o,1300. if k=='INV90001' else g,p) for k,o,g,p in zoned]
    yield from stats('1300 g OEM',delta)
    # Relative to the edge of the empty case, +X towards the plug ends.
    q=[r for r in fixed if r[1]==FULL]
    after=[r for r in q if not r[0].startswith(('J9301','J9302','GripPad','Key','Transfer','Keeper','Spring','Guide'))]
    yield from stats('Box only',after+[(k,o,g,p) for k,o,g,p in fixed if o!=FULL])
    for k,group in [('Both plugs',q),('Bare',after)]:
        M=sum(g*9.81e-3*(p[0]-EDGE) for _,_,g,p in group)
        print(k,'about case edge',mm(M),'N mm and capacity before extra force',mm(-M/85.),'N')
    assert abs(sum(g for k,o,g,p in zoned)-sum(g for k,o,g,p in exact))<.001

def run(u,save):
    rows=list(data(u))
    schedule(HERE/'Centres.csv',CG,rows,save)
    for r in rows:print(*r)

if __name__=='__main__':run(inventory(),'--write' in sys.argv)
