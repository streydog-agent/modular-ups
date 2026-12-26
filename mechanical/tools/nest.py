"""Removable DP2 fixture, fit trials and independent exchange audit."""
import sys,math
from assemble import D,App,Part,V,Piece,rows,write,bounds,positive,export,verify,build
from hardware import box,join,coils
def cylinder(x,y,z,r,h):return Part.makeCylinder(r,h,V(x,y,z))

def loose_card():
    doc=App.openDocument(str(D.parent/'Source.FCStd'))
    doc.recompute()
    board=[];stock=[]
    for p in doc.Objects:
        if p.TypeId!='Part::Feature':continue
        k=p.Members
        raw=k in ('DP2_L501','DP2_L502','DP2_C502','MP_L501_Seat','MP_L502_Seat')
        film=p.DeckName=='Cooling' and k.endswith(('_Copper','_Mask','_Film'))
        if not (raw or film) and not (p.DeckName=='Power' and k.startswith('DP2_') and not k.endswith('_Solder')):continue
        # Keep measured solids and placement. Do not pre-fill any PTH.
        c='007D76' if k=='DP2_Power' else 'CAA14D' if k.endswith('_Lands') else '2A3C46'
        if k=='DP2_C502':c='398591'
        if film:c='BC854B' if k.endswith('_Copper') else '128470'
        if k.endswith('_Seat'):c='80C4CC'
        (stock if raw else board).append(Piece('Loose parts' if raw else 'Card','Pin field' if raw else 'Power',k,p.Label,c,p.Shape.copy()))
    assert len(stock)==5 and len(board)==143,(len(stock),len(board))
    App.closeDocument(doc.Name)
    return stock,board

def tools():
    parts=[]
    def put(group,key,s,color):
        assert len(s.Solids)==1 and s.isValid(),key
        parts.append(Piece(group,key,'FX_'+key,key,color,s))
    # Fixed datum plane, round and relieved pilots. The shanks are fitted
    # to measured holes in both work and gauge. Typical routing cannot
    # establish datum transfer tolerance without independent metrology.
    base=join(box(4,104,10,78,66,6),box(9,121,16,39,44,36),box(53,121,16,14,44,8))
    for x,key in ((13.5,'H552'),(72.5,'H551')):
        shaft=join(cylinder(x,111.5,88.9,1.3475,6.1),Part.makeCone(1.3475,.8475,.5,V(x,111.5,95)))
        if key=='H551':shaft=shaft.common(box(x-.65,109,88,1.3,5,9))
        pin=join(cylinder(x,111.5,16,3.5,68.9),cylinder(x,111.5,84.9,2.55,4),shaft)
        put('Locators',key,pin,'A7B7BA')
    for ref,(x,y) in [*coils.items(),('C502',(60,147.5))]:
        agp=ref!='C502'
        z,top,w,d=(52,64.51,18.40,30.0) if agp else (24,29.60,12,28)
        sx,sy=(17.37,27.80) if agp else (9.3,25.3)
        wx,wy=(16.97,26.92) if agp else (8.5,24.5)
        def centered(a,b,c,h):return box(x-a/2,y-b/2,c,a,b,h)
        # Each carrier locates on the measured lead field. Relieve the
        # reservoir vent, adjust liners and select the supporting shim.
        groove=centered(9.6,12,26,7)
        seat=centered(wx,wy,top,1.)
        body=box(x-w/2,122,z,w,y+d/2-122,top-z)
        if not agp:
            seat=seat.cut(groove)
            body=body.cut(groove)
        for j,p in enumerate(seat.Solids):
            put(ref,'Shim_'+ref+str(j),p,'68C7A6')
        rim=centered(w,d,top,7).cut(centered(sx,sy,top-.2,7.4))
        liner=centered(sx,sy,top+1,6).cut(centered(wx,wy,top,8))
        put(ref,'Liner_'+ref,liner,'91CAC0')
        for j,sign in enumerate((-1,1)):
            cx=x+sign*(4.5 if agp else 2.8)
            foot=cylinder(cx,127.5,z-5,1.0,top-z+5)
            bolt=join(foot,cylinder(cx,127.5,top,2.3,2.2))
            base=base.cut(foot)
            body=body.cut(cylinder(cx,127.5,z-.1,1.60,top-z+.2))
            put(ref,'Lock_'+ref+str(j),bolt,'DAB574')
        put(ref,'Carrier_'+ref,join(body,rim),'4E7E98')
    put('Base','Datum',base,'374A5A')
    return parts

def trial(temp):
    stock,card=loose_card()
    fixed=tools()+stock
    items=fixed+card
    size={p.key:bounds(p.shape) for p in items}
    def inspect(k,t):
        if not positive(bounds(k.shape),bounds(t.shape)):return 0
        assert k.shape.common(t.shape).Volume<=1.e-5,(k.key,t.key)
        return 1
    info=[];counts=[]
    for i,p in enumerate(items):
        info.append([p.unit,p.family,p.key,p.title,p.part,*size[p.key],len(p.shape.Solids),round(p.shape.Volume,6),p.color,'HOLD'])
    write(D/'Nest.csv','unit deck key title item x0 y0 z0 x1 y1 z1 solids volume_mm3 rgb release',info)
    # Card-only pairs without solder have already been screened in Source.
    n=sum(inspect(k,t) for i,k in enumerate(fixed) for t in fixed[:i])
    counts.append(['Nest',0,len(fixed),n,0,'HOLD'])
    gauge=Part.read(str(D.parents[1]/'verification/review/Gauge.step'))
    assert gauge.isValid() and len(gauge.Solids)==1 and abs(bounds(gauge)[5]-90.6)<1.e-5
    for group,moving in [('Gauge',[Piece('Tool','Plate','GO','GO plate','D1A944',gauge)]),('Card',card)]:
        for step in [8,4.2,3.5,3,2,1,.5,.1,0]:
            count=0
            for k in moving:
                m=k.placed(k.unit,App.Placement(V(0,0,step),App.Rotation()))
                bm=bounds(m.shape)
                for p in fixed:
                    if not positive(bm,size[p.key]):continue
                    if k.key.endswith('_Lands'):
                        for q in m.shape.Solids:
                            if positive(bounds(q),size[p.key]):
                                assert q.common(p.shape).Volume<=1.e-5,(p.key,m.key)
                        count+=1
                    else:count+=inspect(m,p)
            counts.append([group,step,len(moving),count,0,'HOLD'])
    write(D/'Transfer.csv','moving height_mm items candidates clashes release',counts)
    # The lower pin clearance uses the greatest distance from H552 and the
    # sum of tangential plays on a 59 mm baseline, both insertions included.
    radii=[math.hypot(float(r['X_mm'])-13.5,float(r['Y_mm'])-111.5)+float(r['plate_h_mm'])/2
           for r in rows(D.parents[1]/'verification/review/Gauge.csv') if r['aperture']!='Pilot']
    drift=[]
    for d in [2.695,2.69,2.67]:
        allowance=(2.70-d)/2
        rotation=math.asin(2*allowance/59)
        error=2*(allowance+2*max(radii)*math.sin(rotation/2))
        drift.append([d,round(allowance,6),round(max(radii),6),round(math.degrees(rotation),7),round(error,7),round(.030-error,7),'HOLD'])
    write(D/'Pilot.csv','diameter_mm radial_mm radius_mm yaw_deg one_transfer_mm remaining_mm status',drift)
    assert drift[0][-2]>0 and drift[-1][-2]<0
    print('Nest',len(items),'parts, nominal stroke sampled',flush=True)
    export('Nest',items)
    build.mesh('Nest',items,temp)

if __name__=='__main__':
    from pathlib import Path
    if sys.argv[1]=='build':trial(Path(sys.argv[2]))
    elif sys.argv[1]=='mesh':
        stock,card=loose_card()
        build.mesh('Nest',tools()+stock+card,Path(sys.argv[2]))
    elif sys.argv[1] in ('verify', 'record'):
        verify('Nest', regenerate=(sys.argv[1] == 'record'))
    else:
        raise SystemExit('Use build, mesh, verify or record.')
