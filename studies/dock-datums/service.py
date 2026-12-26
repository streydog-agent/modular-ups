"""Independent native-state readback. Discrete service poses, adverse driver and tolerance probes."""
from core import *

def check(name):
    folder=ROOT/'housings'/name
    d=App.openDocument(str(folder/'Assembly.FCStd'))
    entries=[]
    base_z={}
    tools=[]
    for g in d.Objects:
        if not hasattr(g,'Group'):continue
        for p in g.Group:
            if p.Name.startswith('MECH_'):
                base_z[p.Name]=p.Placement.Base.z
                entries.append((p,g.Name,p.Label,p.Shape.copy(),bounds(p.Shape)))
            if p.Name.startswith('TOOL_'):
                tools.append((p.Label,p.Shape.copy()))
    rows=[]
    for distance in (0.1,1,3,8,15,24,40):
        d.Motion.set('B2',str(distance)+' mm')
        d.recompute()
        moving=[]
        fixed=[]
        for p,g,n,s,b in entries:
            if g=='Fasteners' and n.startswith('F08') and b[2]>50:continue
            dz=p.Placement.Base.z-base_z[p.Name]
            if dz>0:
                assert abs(dz-distance)<1e-4
                moving.append((n,p.Shape,[v+dz if i%3==2 else v for i,v in enumerate(b)]))
            else:fixed.append((n,s,b))
        assert moving and fixed
        hits=[]
        narrow=0
        for n,s,b in moving:
            for m,t,a in fixed:
                if not positive(b,a):continue
                narrow+=1
                v=s.common(t).Volume
                if v>1e-5:hits.append(n+' / '+m+' '+str(round(v,5)))
        rows.append(['Cover lift',distance,len(moving),len(fixed),narrow,len(hits),' | '.join(hits),'HOLD'])
    if name=='controller':
        n,tool=next((n,s) for n,s in tools if 'Board driver at (-67, 48)' in n)
        s=cyl(-67,48,bounds(tool)[2],2.60,40)
        hits=[]
        for p,g,m,t,b in entries:
            if g=='Shutter' and positive(bounds(s),b) and s.common(t).Volume>1e-5:
                assert abs(p.Placement.Base.z-base_z[p.Name]-40)<1e-4
                hits.append(m)
        assert len(hits)==2
        rows.append(['Adverse / actuator retained',40,1,len(entries),'',len(hits),', '.join(hits),'REJECT'])
    output(folder/'Service.csv','case lift_mm moving fixed narrow hits descriptions_mm3 release',rows)
    App.closeDocument(d.Name)
    # These are independent production gauge limits, not a full tolerance closure.
    env=[]
    for axis,j in zip('XYZ',range(3)):
        lo=min(b[j] for *_,b in entries);hi=max(b[j+3] for *_,b in entries)
        inc=.15 if axis=='X' else .25
        env.append([axis,lo,hi,round(hi-lo,4),inc,round(hi-lo+inc*2,4),'HOLD'])
    output(folder/'Envelope.csv','axis minimum maximum span per_face_budget max_span_if_gauged status',env)

if __name__=='__main__':
    for kind in ['controller','source']:check(kind)
