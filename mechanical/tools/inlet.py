"""Removable DC dock at x=-80, with its own guides, keys and dead shutters.

Phase 0 is separate packed hardware. 1 is retained but both shutters stay
closed. Phases 2,3 are inspection poses for a relaxed and extended DC plunger
with the shutters fully clear. None implies a safe or authorised state.
"""
from dataclasses import replace
from assemble import D, rows, apply, pose, Piece
from jointparts import (Part,V,X,Y,Z,block,yzrect,pinx,annulus,join,STEEL,TEAL,
                        RED,NAVY,ARCTIC,GOLD,GRAPHITE,BLUE,LIME,BRASS)
from coldparts import oblong


def circuits():
    assignments={r['From']:r['Net']
                 for r in rows(D.parents[1]/'electronics'/'interfaces'/'Bindings.csv')}
    signals={}
    for k in range(24):
        ref='J404.'+str(k+1)
        signals[ref]=(assignments['Head.'+ref],61.85+3.3*(k//2),29.7+3.3*(k%2))
    for k in (1,2):
        ref='J405.'+str(k)
        signals[ref]=(assignments['Head.'+ref],78+4*(k-1),16.5)
    return signals


def dowel(x,y,z,r,h):
    return Part.makeCylinder(r,h,V(x,y,z))


def faces(phase):
    assert phase in range(4)
    # Head wall H04 sits at -76..-73. Inverter cradle K215 at -88..-83.
    cuts={'Head':[],'Inverter':[]}
    new={}
    def add(unit,key,title,s,c,stock):
        p=Piece(unit,'Inverter dock','DC_'+key,title,c,s,stock)
        assert p.uid not in new and s.isValid() and s.Solids, p.uid
        new[p.uid]=p
    def head(*a):
        add('Head',*a)
    def inv(*a):
        add('Inverter',*a)
    for i,(y,z,r) in enumerate(((42,18.5,2.5),(111.5,77,2.0)),1):
        k=str(i)
        a=-87.7+(5.3 if phase else 0)
        pin=join(pinx(a,(y,z),r,5.95),
                 Part.makeCone(r,r-1.2,1.5,V(a+5.95,y,z),X))
        inv('Guide'+k,'Retracting pilot '+k,pin,STEEL,'Cold slide')
        inv('Eye'+k,'Pilot keeper '+k,annulus(-83,(y,z),r+.15,r+1.8,2.9),
            TEAL,'Insulated journal')
        head('Socket'+k,'Guide seat '+k,annulus(-79.90,(y,z),r+.19,r+1.8,6.85),
             TEAL,'Insulating insert')
        cuts['Inverter'].append(pinx(-88.2,(y,z),r+.15,6))
        cuts['Head'].append(pinx(-76.1,(y,z),r+1.8,3.2))
    for i,(y,z) in enumerate(((42,26),(35.6,70),(118,26),(124.4,68)),1):
        for fn,x in ((head,-76),(inv,-83)):
            fn('Stop'+str(i),'Cradle stop '+str(i),yzrect(-80,x,y,z,9,5),ARCTIC,'Matched pad')
    # Quarter-turn safety bolts. Park alongside the wall, pass through the
    # inverter recess only after seating. Pins then trap the individual arms.
    for i,y in enumerate((42,118),1):
        k=str(i)
        shaft=dowel(-78,y,45.8,1.4,58.2)
        head('Shaft'+k,'Draw spindle '+k,shaft,STEEL,'Trapped key')
        head('Crown'+k,'Captive operator '+k,
             block(-79.77,y-3.5,104,-76.23,y+3.5,107.5),GOLD,'Trapped key')
        arm=block(-86.6,y-1.62,47,-78,y+1.62,50.6).cut(shaft)
        arm=arm.cut(dowel(-84.65,y,46,.99,6))
        if phase==0:
            arm.rotate(V(-78,y,0),Z,-90 if i==1 else 90)
        head('Bolt'+k,'Quarter turn bolt '+k,arm,BRASS,'1.9 shoulder seat')
        draw=dowel(-84.65,y,45 if phase else 51.35,.92,12.2)
        inv('Cross'+k,'Captured keeper '+k,draw,STEEL,'Positive retention pin')
        # Full arcuate clearance, including the secondary pin in the open state.
        arc=dowel(-78,y,46.6,9,4.4).common(
            block(-88,y-(2 if i==1 else 9),46,-82.8,y+(9 if i==1 else 2),52))
        cuts['Inverter'] += [arc,dowel(-84.65,y,44.75,1.05,19.15)]
        # A separate two-wire seat probe and a separate lock witness per bolt.
        for n,h in enumerate((36,60),1):
            tag='Seat' if n==1 else 'Lock'
            head(tag+k,tag+' contact '+k,yzrect(-80,-76,y+5,h,4.4,5.6),
                 TEAL if n==1 else GOLD,'Two monitored interfaces')
            inv(tag+k,tag+' target '+k,yzrect(-83,-80,y+5,h,4.4,5.6),
                NAVY,'Floating coded target')
    # Preserve separate, independently sealed monitor pair J405. No coil load.
    hbody=block(-78,53,21,-76,107,75)
    ibody=block(-83,53,21,-80,107,75)
    monitor_a=block(-78,74,13,-76,86,20)
    monitor_b=block(-83,74,13,-80,86,20)
    for k,(name,y,z) in circuits().items():
        pin=join(pinx(-80,(y,z),.45,.5),pinx(-79.5,(y,z),.77,3.5),pinx(-76,(y,z),1,.5))
        pad=join(pinx(-83,(y,z),.7,2.3),pinx(-80.7,(y,z),1.25,.7))
        head(k,k+'  /  '+name,pin,GOLD,'P70-1020045R • potted insert')
        inv(k,k+'  /  '+name,pad,BRASS,'Au/Ni on insulated carrier')
        if k.startswith('J404'):
            hbody=hbody.cut(pinx(-79,(y,z),1.03,4))
            ibody=ibody.cut(pinx(-84,(y,z),1.27,5))
        else:
            monitor_a=monitor_a.cut(pinx(-79,(y,z),1.03,4))
            monitor_b=monitor_b.cut(pinx(-84,(y,z),1.27,5))
    for title,y,z,w,h in [('Seal',54,22,52,52),('Bias',74,13,12,7)]:
        t=1.55 if title=='Seal' else .65
        bead=block(-80,y,z,-78,y+w,z+h).cut(block(-81,y+t,z+t,-77,y+w-t,z+h-t))
        head(title,'Independent seal • '+title,bead,LIME,'VMQ compressed')
    head('Monitor','J405 • auxiliary monitor only',monitor_a,BLUE,'Secondary carrier')
    inv('Monitor','J405 • auxiliary monitor only',monitor_b,TEAL,'Secondary carrier')
    # No spindle drive, latch wall or conductor occupies a vendor cooling chase.
    # J401 pads in rear support, extending spring contacts in head. These are
    # terminal gauges. DC breaking, current and compliance remain unqualified.
    for i,(y,port,c) in enumerate(((68,96.5,RED),(92,110.5,GRAPHITE)),1):
        k='J401.'+str(i)
        p=pinx(-85.5,(y,48),4,3.5)
        inv(k,k+' • guarded seat',p,c,'Ag pressure contact RFQ')
        ibody=ibody.cut(pinx(-84,(y,48),4.9,5))
        hbody=hbody.cut(pinx(-79,(y,48),4.98,5))
        h=69 if i==1 else 62
        runs=join(block(-94.5,port-2.75,h,-85.4,port+2.75,h+1.45),
                  block(-86.95,y-2.75,h,-85.4,port+2.75,h+1.45),
                  block(-86.95,y-2.75,45.25,-85.5,y+2.75,h+1.45))
        # The strips are cleated inside the add-on insulated support, and
        # terminate at the existing vendor termination chases, never at mains.
        inv('Lead'+str(i),k+' • insulated strap allowance',runs,c,
            'C11000 0.8 × 4.5 plus jacket, formed elbow RFQ')
        cuts['Inverter'] += [p,runs]
        x=-82 if phase==3 else -78.5
        plunger=pinx(x,(y,48),4,4.9)
        head(k,k+' • additional travel after shutters',plunger,c,'Ag sliding pressure stud RFQ')
        head('SeatCup'+str(i),k+' • plated sleeve',annulus(-77.85,(y,48),4.03,4.85,4.85),
             BRASS,'Rear force exit and spring seat RFQ')
    for i,(unit,x) in enumerate((('Head',-79.65),('Inverter',-80.98))):
        if unit=='Inverter':
            ibody=ibody.cut(block(x-.1,57.6,35.45,x+.8,102.4,60.55))
        for n,sgn in enumerate((-1,1),1):
            z=48+(6.15 if phase>=2 else 0)*sgn
            shutter=yzrect(x,x+.63,80,z+3*sgn,44,6)
            add(unit,'Guard'+str(n),'J401 • dead shutter '+str(n),shutter,NAVY,'Independent guided leaf')
    head('Carrier','J401 / J404 pressure insert',hbody,BLUE,'Back-sealed cradle')
    inv('Carrier','J401 / J404 passive seats',ibody,TEAL,'Insulated carrier')
    return new,cuts


def install(parts,packed,phase=None):
    if phase is None:
        phase=0 if packed else 1
    new,cuts=faces(phase)
    active=set()
    # Previous keepouts were flush blanks and lock targets. The replacement
    # uses the K215 cradle and H04 machined wall, not the inverter case itself.
    for k in range(216,230):
        del parts['Inverter/K'+str(k)]
    for k in range(2,13):
        del parts['Head/MECH_Shutter'+f'{k:03}']
    for unit,keys in (('Head',('MECH_Frame007','MECH_Frame021','MECH_Frame022')),
                      ('Inverter',('K215',))):
        tr=pose(unit,packed).multiply(pose(unit,False).inverse())
        for k in keys:
            p=parts[unit+'/'+k]
            s=p.shape
            tools=cuts[unit]
            if k=='MECH_Frame021':
                tools=[pinx(-78,(y,48),4.99,6) for y in (68,92)]
                tools += [pinx(-77,(y,z),1.03,1.65) for _,y,z in circuits().values() if z>20]
            elif k=='MECH_Frame022':
                tools=[pinx(-77,(y,z),1.03,1.65) for _,y,z in circuits().values() if z<20]
            for tool in tools:
                s=s.cut(apply(tool,tr))
            assert s.isValid() and s.Solids and s.Volume<p.shape.Volume,k
            parts[p.uid]=replace(p,shape=s,title='Machined • '+p.title)
            active.add(p.uid)
        for p in new.values():
            if p.unit==unit:
                assert p.uid not in parts
                parts[p.uid]=p.placed(unit,tr)
                active.add(p.uid)
    return active
