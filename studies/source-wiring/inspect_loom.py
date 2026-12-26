"""Read the K01 source before overlay, then audit W01. Run in a disposable checkout."""
import sys,itertools,math
from pathlib import Path
D=Path(__file__).resolve().parent
R=D.parents[1]
K=R/'compact-kit'
C=R/'consolidation/mechanical'
sys.path.insert(0,str(K))
import loom as w
from loom import Part,V,App
from model import core,rows,bounds,write
l=w.station()

def out(file,headers,data):
    write(D/(file+'.csv'),headers+' status',[list(row)+['HOLD'] for row in data])
def gap(a,b):
    return math.sqrt(sum(max(a[i]-b[i+3],b[i]-a[i+3],0)**2 for i in range(3)))
def bound_list(k,s):
    if k not in l.axes:return [bounds(s)]
    # Conservative Euclidean support of the cross section about each axis edge.
    r=math.hypot(*l.routes[k][2:])/2+.00001
    return [tuple(v+(-r if j<3 else r) for j,v in enumerate(bounds(e))) for e in l.axes[k].Edges]
def prune(a,b,limit):
    return not any(gap(q,h)<=limit for q in a for h in b)
def tools():
    d=App.openDocument(str(R/'housings/source/Assembly.FCStd'))
    gauges={p.Name:p.Shape.copy() for p in d.Objects if p.Name.startswith('TOOL_')}
    moving={}
    d.Motion.set('B2','24 mm')
    d.recompute()
    for p in d.Objects:
        if p.Name.startswith('MECH_'):moving[p.Name]=p.Placement.Base.z
    d.Motion.set('B2','0 mm')
    d.recompute()
    moving={k:d.getObject(k).Shape.copy() for k,v in moving.items() if v-d.getObject(k).Placement.Base.z>23}
    App.closeDocument(d.Name)
    assert len(gauges)==8 and moving
    return gauges,moving
def check_access(ref,gauges,moving):
    tools=[]
    cache={k:bounds(s) for k,s in {**ref,**l.parts}.items()}
    for k,s in gauges.items():
        hits=[r for r,q in l.parts.items() if gap(bounds(s),cache[r])<1e-4 and s.common(q).Volume>1e-5]
        tools.append([k,'driver','installed',len(hits),' '.join(hits)])
    for h in (.1,1,3,8,15,24,40):
        hits=[]
        for k,s in moving.items():
            t=s.translated(V(0,0,h))
            for r,q in l.parts.items():
                if gap(bounds(t),cache[r])<1e-4 and t.common(q).Volume>1e-5:hits.append(k+'/'+r)
        tools.append(['S05','pan + lids',h,len(hits),' '.join(hits)])
    out('Service','item check lift_mm hits overlaps',tools)
    assert not any(x[-2] for x in tools)
    # Recheck the previous straight probes against the additions, then show the
    # installed vs preclose access to each new elevated pickup.
    trials=[]
    def test(refname,stage,probe,targets):
        b=bounds(probe)
        hits=[k for k,q in targets.items() if gap(b,cache[k])<1e-4 and probe.common(q).Volume>1e-5]
        trials.append([refname,stage,*b,len(hits),' '.join(hits)])
    for p in rows(R/'studies/source-floorplan/Access.csv'):
        x,y,z,u,v,h=(float(p[k]) for k in 'x0 y0 z0 x1 y1 z1'.split())
        test(p['ref'],'R1 gauge vs W01',Part.makeCylinder(.45,h-z,V((x+u)/2,(y+v)/2,z)),l.parts)
    for k,s in l.parts.items():
        if k[0]!='J':continue
        b=bounds(s);d=1 if b[2]>14 else -1
        face=5 if d==1 else 2
        probe=Part.makeCylinder(.24,8,V(*[(b[i]+b[i+3])/2 for i in (0,1)],b[face]),V(0,0,d))
        test(k,'before dock and floor',probe,l.parts)
        if k=='J8401':
            test(k,'inspect before A01',probe,{u:t for u,t in l.parts.items() if u!='A01'})
        test(k,'assembled approach',probe,{**ref,**l.parts})
    for name,x,y,z in [('R8400',51,30,49),('R502',77.5,142,48)]:
        probe=Part.makeCylinder(.75,7,V(x,y,z),V(1,0,0))
        test(name,'+X seated view',probe,{**ref,**l.parts})
        test(name,'+X loose frame only',probe,{k:s for k,s in ref.items() if k in ('MECH_Boards','MECH_Boards001')})
    out('Access','point state x0 y0 z0 x1 y1 z1 hits overlaps',trials)
def fit():
    base={p.key:p.shape for p in core() if p.unit=='Source' and p.family!='W01'}
    assert len(base)==751
    tooling,moving=tools()
    check_access(base,tooling,moving)
    old=dict(base)
    # Expand only R1 land compounds for the exact near checks.
    entries={}
    for k,s in base.items():
        entries[k]=[(bounds(q),q) for q in (s.Solids if k.endswith('_Lands') else [s])]
    broad={k:[bounds(s)] for k,s in base.items()}
    data=[];report=[];hits=[]
    for k,s in l.parts.items():
        b=bound_list(k,s)
        exact=0;near=0
        for other,items in entries.items():
            if prune(b,broad[other],.65):continue
            ds=[];v=0.
            for qbox,q in items:
                if prune(b,[qbox],.65):continue
                exact+=1
                d=s.distToShape(q)[0]
                if d<=.65:ds.append(d)
                if d<1e-6:v+=s.common(q).Volume
            if not ds:continue
            near+=1
            g=min(ds)
            if v>.00001:hits.append((k,other,round(v,8)))
            data.append([k,other,round(g,6),round(v,8),'touch' if g<1e-6 else 'gap',
                '' if g<1e-6 else round(g-.45,6),'' if g<1e-6 else round(g-.50,6)])
        report.append([k,len(entries),exact,near,*bounds(s),round(s.Volume,6),*l.links[k]])
        broad[k]=b
        entries[k]=[(bounds(s),s)]
    out('Features','part pairs narrow_shapes within_0.65 x0 y0 z0 x1 y1 z1 volume_mm3 net start end',report)
    out('Clearances','item other separation_mm overlap_mm3 kind after_0.45 after_0.50',data)
    out('Clashes','item other volume_mm3',hits)
    assert not hits,hits
    # Check actual carried 46 items. Repeat cable gaps and reconstructed terminal
    # insets against current copper rather than relying on original signoff.
    cluster={k:s for k,s in old.items() if k.startswith('MECH_Harness')}
    assert len(cluster)==46
    entries=list(cluster.items())
    cables={f'J{i+570}':entries[i*3+2][1] for i in range(13)}
    checks=[]
    def record(k,r,d,a):
        checks.append([k,r,round(d,6),a,round(d-a,6),round(d-.5,6)])
    for (k,s),(r,t) in itertools.combinations(cables.items(),2):
        record(k,r,s.distToShape(t)[0],.15)
    for k in ['J579','J580']:
        record(k,'S03',cables[k].distToShape(old['MECH_Frame003'])[0],.45)
    points={(p['board'],p['ref']):p for p in rows(K/'Lands.csv')}
    for i,path in enumerate(rows(C/'SignalPaths.csv')):
        for j,(board,ref) in enumerate([('Power',path['power_land']),('Control',path['destination'])]):
            p=points[board,ref]; q=entries[3*i+j][1]
            x,y=(77-float(p['u']),107+float(p['v'])) if not j else (8+float(p['u']),25+float(p['v']))
            b=bounds(q)
            d=min(float(p['width'])/2-max(x-b[0],b[3]-x),float(p['depth'])/2-max(y-b[1],b[4]-y))
            assert q.distToShape(cables[path['power_land']])[0]<1e-5 and d>.19999
            assert p['net'].strip('/')==path['net']
            record(ref,'joint',d,.15)
    assert len(checks)==106 and min(p[4] for p in checks)>=.04999
    out('Retained','item target nominal_mm stack_mm remaining_mm after_0.50',checks)
    reg=[]
    for k,r,dz in [('M561','R1_L703',2.65),('M06','R1_U707',1.7)]:
        v=l.parts[k].translated(V(0,0,dz)).common(old[r]).Volume
        reg.append([k,r,dz,round(v,7),'reject' if v>1e-5 else 'miss'])
    assert all(row[-1]=='reject' for row in reg),reg
    out('Adverse','part target shift_z_mm volume_mm3 detection',reg)
def draw():
    d=App.newDocument('W01')
    out('Vertices','part index x_mm y_mm z_mm R_mm',l.vertices)
    cuts=[]
    for k,s in l.parts.items():
        o=d.addObject('Part::Feature','W01_'+k)
        o.Label=k+' / '+l.links[k][0];o.Shape=s
        o.addProperty('App::PropertyString','EndpointA').EndpointA=l.links[k][1]
        o.addProperty('App::PropertyString','EndpointB').EndpointB=l.links[k][2]
        if k not in l.routes:continue
        L,r,w0,t=l.routes[k]
        cross=3 if w0==5.4 else .96 if t else .0507
        cuts.append([k,*l.links[k],round(L,6),r,w0,t,cross,round(.01724*L/cross*1.3144,5)])
    out('Lengths','part net start end axis_mm radius_mm jacket_mm thickness_mm Cu_mm2 R100_mOhm',cuts)
    d.recompute()
    fn=str(D/'Overlay.FCStd');target=str(D/'Overlay.step')
    d.saveAs(fn)
    Part.makeCompound([p.Shape for p in d.Objects]).exportStep(target)
    App.closeDocument(d.Name)
    d=App.openDocument(fn)
    s=Part.read(target)
    data=[]
    for (k,p),q in zip(l.parts.items(),s.Solids,strict=True):
        row=[k]
        for t in (d.getObject('W01_'+k).Shape,q):
            assert t.isValid() and len(t.Solids)==1
            err=abs(p.Volume-t.Volume);delta=(p.Solids[0].CenterOfMass-t.Solids[0].CenterOfMass).Length
            assert err<.002 and delta<.0001,(k,err,delta)
            row.extend([round(err,9),round(delta,9)])
        data.append(row)
    App.closeDocument(d.Name)
    out('Reopen','part native_delta_mm3 native_centre_mm STEP_delta_mm3 STEP_centre_mm',data)
if __name__=='__main__':
    draw()
    fit()
