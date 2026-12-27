"""Two continuous station substrates and their occupied boards, mm."""
from assemble import D, App, Part, V, apply, bounds, rows
from jointparts import (block, join, NAVY, TEAL, ARCTIC, STEEL, RED, GOLD,
                        ROSE, BLUE, GRAPHITE, BRASS, VIOLET)
from loom import X, Y, Z

# World-side convention. Reverse Control is at the top when installed.
DECK={'CT':(15.6,1),'CB':(14.,-1),'PT':(90.5,1),'PB':(88.9,-1)}
SENSE='Control tap'
BOOST='Power tap'
MOVE={
    'U1801':(49.4,46.30,-90),
    'C1802':(53.4,38.5,0),
    'C1803':(53.4,35.1,0),
    'C1801':(55.8,50.9,0),
    'R701':(39.5,50.9,0),
    'R703':(55.8,52.95,0),
    'R725':(43.38,51.95,0),
    'C706':(43,49.7,90),
}
FRESH='U8200'
# No footprint, signal or component on either side of either moat.
# Exclude the bridge packages themselves, and their dedicated interface pads.
RAW=((8,15.5,37.5,43.75),(58,16.75,77,68))
GAPS=(('Control','raw to P2',8,43.75,39.5,48),
      ('Control','raw to clock',37.5,25,41.6,43.75),
      ('Control','clock to P2',43.9,42.85,55.0,49.75),
      ('Power','raw to P2',58,68,77,73.5))


def control(a):
    # The front ledge shares its full seam with Control, without a ribbon,
    # mezzanine, rigid-flex fold or extra signal connector.
    s=a.parts['DP2_Control'].shape
    extra=block(8,15.5,14,40.5,25,15.6)
    q=s.fuse(extra).removeSplitter()
    edges=[e for e in q.Edges if abs(e.Length-1.6)<1e-6 and
           (e.CenterOfMass.y<16 or (abs(e.CenterOfMass.y-25)<1e-4 and
                                     abs(e.CenterOfMass.x-40.5)<1e-4))]
    assert len(edges)==3
    q=q.makeFillet(1,edges)
    assert len(q.Solids)==1
    a.replace('DP2_Control','Continuous raw guard ledge',q)
    a.moves={}
    loc=rows(D/'Components.csv')
    props={r['ref']:r for r in loc if r['board']=='Control'}
    # Move the monostables and all their local parts together. Preserve
    # original bodies, actual numbered pads, faces and clock-header holes.
    move=MOVE.copy()
    for ref in ('U604','U605','C770','C771','C773','C774','R771','R772','R774','R775'):
        r=props[ref]
        move[ref]=(8+float(r['u'])+15.75,25+float(r['v'])+7.4,0)
    for ref in ('R780','R781','R782','R783'):
        r=props[ref]
        move[ref]=(8+float(r['u']),52.30,0)
    # J7501-08, J7511-18 and J7521-28 are local probeable points after
    # the jaw and analog chains move onto Control. Pull their old copper
    # out of the raw island. Preserve each number and the exact face.
    for first,x0,y0 in [(7501,23.5,93.4),(7511,23.5,96.15),(7521,9.5,49.65)]:
        for i in range(8):
            move['J'+str(first+i)]=(x0+1.9*i,y0,0)
    move['TP1805']=(27.4,117,0)
    for ref,(x,y,angle) in move.items():
        r=props[ref]
        old=V(8+float(r['u']),25+float(r['v']),0)
        rot=App.Rotation(Z,angle)
        tr=App.Placement(V(x,y,0)-rot.multVec(old),rot)
        a.moves[ref]=(old.x,old.y,x,y,angle,tr)
        k='DP2_'+ref
        if k in a.parts:
            a.replace(k,'Relocate with numbered lands',apply(a.parts[k].shape,tr))
        else:
            assert ref.startswith(('J75','TP1805'))
    a.replace('DP2_'+FRESH,'TLV9024PWR replaces TPS3700DDCR')
    # Remove only the obsolete footprint. Identify the moved copper by
    # installed position and face before applying its exact rigid transform.
    d='DP2_Control_Lands'
    pads=list(a.parts[d].shape.Solids)
    index={tuple(round(c,6) for c in p.CenterOfMass):i for i,p in enumerate(pads)}
    complete=[]
    for r in rows(D/'Lands.csv'):
        ref=r['ref']
        if r['board']!='Control' or (ref not in move and ref!=FRESH):continue
        pos=V(8+float(r['u']),25+float(r['v']),13.975 if r['face']=='F.Cu' else 15.625)
        i=index.pop(tuple(round(c,6) for c in pos))
        p,pads[i]=pads[i],None
        if ref!=FRESH:
            complete.append(apply(p,a.moves[ref][-1]))
    a.replace(d,'Retain clock and tap separation',Part.makeCompound([p for p in pads if p is not None]+complete))


def update(a):
    control(a)


def extent(x,y,width,depth,deck,h):
    z,d=DECK[deck]
    return (x,y,min(z,z+d*h),x+width,y+depth,max(z,z+d*h))


def populate(a):
    from station_catalog import PLAN,catalog,EXTERNAL
    from station_front import TEE_DRIVE
    a.sites=catalog()
    a.board_sites={}
    a.handoffs={}
    for r in rows(PLAN):
        ref,k=r['ref'],r['deck']
        assert ref not in a.board_sites
        s=a.sites[ref]
        w,d,h=s.whd
        turn=int(r['quarter_turn'])
        assert turn in (0,1)
        if turn:
            w,d=d,w
        x,y=float(r['x0']),float(r['y0'])
        a.board_sites[ref]=(k,x,y,w,d,h,turn)
        if s.basis=='DNP copper only':
            h=.05
        if s.host=='Control isolated raw protection':
            group,color=SENSE,TEAL
            assert k in ('CT','CB')
        elif s.host.startswith('Power '):
            group,color=BOOST,BLUE
            assert k in ('PT','PB')
        else:
            group='Control new' if k[0]=='C' else 'Power new'
            color=NAVY if ref[0] in 'UXQ' else ROSE if ref[0] in 'CD' else STEEL
        if s.maker=='OPEN':
            color=VIOLET
        if s.basis=='DNP copper only':
            color=GOLD
        key='Site_'+ref
        a.add(key,group,ref+' • '+s.style,block(*extent(x,y,w,d,k,h)),color,s.maker)
    assert a.sites.keys()==EXTERNAL.keys()|TEE_DRIVE.keys()|a.board_sites.keys()
    assert not (EXTERNAL.keys()&a.board_sites.keys() or TEE_DRIVE.keys()&a.board_sites.keys())
    for r in rows(PLAN.with_name('Handoff.csv')):
        name,k=r['ref'],r['deck']
        q=[float(r[v]) for v in 'x0 y0 x1 y1 height'.split()]
        x,y,u,v,h=q
        a.handoffs[name]=(k,*q,r['purpose'])
        if not name.startswith('Boost'):
            a.add('Land_'+name,'Wiring windows',name+' • '+r['purpose'],
                  block(*extent(x,y,u-x,v-y,k,h)),GOLD)
    # Direct high-Z land at X9661. This is an internal fixture contact,
    # accessible only with Power and the cold plate out of the way.
    p=V(67.9,129.1,15.6)
    a.add('J9603','Control new','J9603 • guarded PATH_TEST fixture contact',
          Part.makeCylinder(.8,.05,p),GOLD,'High-Z only')
    a.add('J9603Well','Control new','J9603 • sealed fixture collar',
          Part.makeCylinder(1.35,2.6,p).cut(Part.makeCylinder(.975,3,p)),TEAL)
