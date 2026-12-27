"""C502 terminal-side contacts. Fitted gauges only, all dimensions in mm."""
from math import pi, exp, cos, sin, radians
from assemble import D, Part, V, bounds, box, positive
from hardware import join
from fitcheck import report, lower
from loom import Loom, X, Y

# Nominal finished dimensions, after deburr and plating.
BORE=1.28
RECESS=.55
DIE=1.05
CAP=16.00
LAYER=(15.25,15.85)
RINGS=('PA','PB','NA','NB')
K_PADS=('PadLED1','PadLED2','Post','Mid')
TOOL_ID,TOOL_OD=1.92,2.14
ALIGN,EDGE,FILLET=.025,.010,.015


def eye(cy,depth,along_y,bore=BORE):
    """Step down beside the seal and return the stamping to the terminal plane."""
    low=depth-RECESS
    tab=Part.makeCylinder(1.15,.20,V(60,cy,low))
    # Form two joggles. Preserve the constant thickness at each bend.
    # Centreline rises 0.55 across the 0.80 inclined tangent.
    strip=Loom()
    origin=V(60,cy,low+.10)
    d=Y if along_y else X
    v=[origin+d*t+V(0,0,h) for t,h in
       ((.95,0),(1.40,0),(2.20,RECESS),(2.55,RECESS))]
    strip.sweep('Step','Local','Eye','Tab',v,.45,.80,.20,X if along_y else Y)
    return join(tab,strip.parts['Step']).cut(Part.makeCylinder(bore/2,1,V(60,cy,low-.1)))


def fillet(cy,depth,lead,bore=BORE):
    """Seat a plated annulus and two tapered menisci directly on the free wire."""
    z=depth-RECESS
    metal=join(Part.makeCylinder(bore/2,.20,V(60,cy,z)),
               Part.makeCone(.74,.88,.08,V(60,cy,z-.08)),
               Part.makeCone(.88,.74,.08,V(60,cy,z+.20)))
    return metal.cut(lead).removeSplitter()


def relay(add):
    """AQY410EHAX. View the marked top from -X. 1,2 LED. 3,4 drain."""
    # 2.75 maximum body, .40 maximum standoff and .10 joint. Pad X68.25.
    body=box(65.,149.28,19.85,2.75,5.08,6.70)
    solder=[]
    for k,(cy,high) in enumerate([(150.55,True),(153.09,True),
                                  (153.09,False),(150.55,False)],1):
        # Width 1.00 neck, .47 foot. Bend centre spacing 7.62. The
        # shoe extends one mm to the outside. Corner radii and actual toe
        # profile need supplier inspection before a land can be released.
        def pin(x0,x1,y0,y1,z0,z1):
            if high:
                z0,z1=46.4-z1,46.4-z0
            return box(x0,cy+y0,z0,x1-x0,y1-y0,z1-z0)
        toe=join(pin(66.25,66.45,-.50,.50,19.29,19.97),
                 pin(66.25,68.15,-.235,.235,19.29,19.49),
                 pin(67.95,68.15,-.235,.235,18.39,19.49))
        body=join(body,toe)
        q=pin(68.15,68.25,-.39,.39,18.27,19.59)
        add('Shoe'+str(k),'Witness',f'K90007.{k}   /   0.10 reflow seat',q,'B7C3CB','P33')
        solder.append(q)
    add('K90007','Witness','AQY410EHAX   /   max package and formed feet',
        body,'202E3B','K90007')
    return [body,*solder]


def annulus(y,z,h,r,inside=.50):
    v=V(60,y,z)
    return Part.makeCylinder(r,h,v).cut(Part.makeCylinder(inside,h,v))


def cable(y,d,dx=0.,dy=0.,z=10,h=9.):
    return Part.makeCylinder(d/2,h,V(60+dx,y+dy,z))


def regress(s,record):
    """Original concentric Ø1 lug, rigid cowl and poured boot as fixed bores.

    Reconstruct the original metal and polymer within the 1.10 radius
    around each lead. Only this volume can intersect any test wire. The
    old pass-through involved two 0.20 lugs and 0.90 of polymer. Preserve
    the original lower boot minus the slot joint and folded copper.
    """
    table=[]
    for i,pole in enumerate(('P','N'),1):
        cy=s['Lead'+str(i)].CenterOfMass.y
        rings=[annulus(cy,z,.20,1.10) for z in LAYER]
        old=annulus(cy,14.90,1.30,1.10).cut(rings)
        boot=annulus(cy,10.70,4.20,1.10)
        for k in ('Joint','Foil'):
            boot=boot.cut(s[k+str(i)])
        for tag,part in zip(('A','B',' cowl',' boot'),[*rings,old,boot]):
            for d,dy,expect in [(1.05,0,.01610066235),(1.,.04,.00799786615),(.95,0,0)]:
                v=cable(cy,d,0,dy,12,5)
                value=part.common(v).Volume
                gap=v.distToShape(part)[0]
                if tag in ('A','B'):
                    assert abs(value-expect)<1e-7
                if d==.95:
                    assert abs(value)<1e-7 and abs(gap-.025)<1e-6
                else:
                    assert value>1e-5 and gap<1e-6
                status='interference' if value>1e-5 else ('open' if tag in ('A','B') else 'clear')
                table.append([pole+tag,1.,d,dy,round(value,9),round(gap,6),status])
    report(D/'ReservoirOldBores.csv','member hole_mm lead_mm offset_y_mm '
           'intersection_mm3 gap_mm trial',table,record)


def gauge(s,record):
    """Verify free insertion first. Then require independent electrically
    continuous solder paths. Use the actual stepped terminal and fixed parts
    plus inspection sleeves for the minimum and maximum finished bore.
    """
    checks=[]
    joints=[]
    for i,pole in enumerate(('P','N'),1):
        lead=s['Lead'+str(i)]
        cy=lead.CenterOfMass.y
        boss=s['Boss'+str(i)]
        cast=s['Cast'+str(i)]
        boot=s['Seal'+str(i)]
        for n,level in enumerate(('A','B')):
            depth=LAYER[n]
            key=pole+level
            q=s['Lug'+key]
            fill=s['Fill'+key]
            pad=q.common(annulus(cy,depth-RECESS,.20,.96,.60))
            assert abs(pad.Volume-pi*(.96**2-(BORE/2)**2)*.20)<1e-6
            assert abs(lead.distToShape(q)[0]-.14)<1e-6
            assert all(fill.distToShape(w)[0]<1e-6 for w in (lead,q,cast))
            assert all(abs(fill.common(w).Volume)<1e-6 for w in (lead,q,cast,boss))
            # The two independent paths may join only through the actual
            # terminal. Encapsulant touches the fillet and leaves a gap to
            # the boss. No current is attributed to the molded barrier.
            other=pole+('B' if n==0 else 'A')
            web=s['Fill'+other].distToShape(fill)[0]
            assert abs(web-.24)<1e-6
            assert abs(cast.distToShape(boss)[0]-.50)<1e-6
            clearance=fill.distToShape(boss)[0]
            assert clearance>.91
            joints.append([key,round(bounds(q)[2],5),round(bounds(fill)[2],5),
                           round(bounds(fill)[5],5),round(fill.Volume,7),round(web,5),
                           round(clearance,5),.50,'Lead'+str(i),'Fill'+key,'Lug'+key])
            # ±0.04 displacement at either end when pitch is centered,
            # plus 0.03 composite radial position and fixture uncertainty.
            for d,h,delta in ((1.,BORE,0.),(1.05,1.25,.07),(.95,1.31,-.07),
                              (1.05,1.25,-.07),(1.05,1.25,.50)):
                shaft=cable(cy,d,0,delta)
                trial=annulus(cy,depth-RECESS,.20,1.15,h/2)
                hit=trial.common(shaft).Volume
                g=(h-d)/2-abs(delta)
                if delta==.50:
                    assert g<0 and hit>1e-5
                    checks.append([key,h,d,delta,round(hit,8),round(g,4),'','','','','reject'])
                    continue
                assert hit<1e-6 and abs(trial.distToShape(shaft)[0]-g)<1e-6 and g>0
                free=[]
                for guide in (s['Cowl'],boot):
                    window=guide.common(box(58.6,cy-1.4,10.70,2.8,2.8,5.5))
                    v=window.distToShape(shaft)[0]
                    assert abs(window.common(shaft).Volume)<1e-6 and v>.45
                    free.append(round(v,5))
                f=fillet(cy,depth,shaft,h)
                assert len(f.Solids)==1 and f.isValid()
                for m in (trial,shaft):
                    assert f.distToShape(m)[0]<1e-6 and abs(f.common(m).Volume)<1e-6
                checks.append([key,h,d,delta,round(hit,8),round(g,4),round(g+2*abs(delta),4),
                               *free,round(f.Volume,7),'clear'])
    report(D/'ReservoirInsertion.csv','lug finished_mm lead_mm offset_y_mm overlap_mm3 '
           'min_radial_mm max_radial_mm cowl_mm boot_mm fill_mm3 pre_solder',checks,record)
    report(D/'ReservoirFillets.csv','contact eye_bottom_z fillet_bottom_z fillet_top_z '
           'solder_mm3 gap_to_other_mm gap_to_boss_mm pot_to_boss_mm source bond terminal',joints,record)


def upward(a,b,depth=0):
    """Cover the entire path of a from below b with conservative XY tiles.

    Where projections overlap, compare the maximum mobile Z with the
    minimum installed Z in the same tile. Subdivide only uncertain tiles.
    """
    x,y,z,u,v,w=bounds(a)
    p,q,r,h,k,l=bounds(b)
    if w+.20<r:
        return 1
    i,j=max(x,p),max(y,q)
    m,n=min(u,h),min(v,k)
    if i>=m-1e-7 or j>=n-1e-7:
        return 1
    assert depth<14,(bounds(a),bounds(b))
    if m-i>n-j:
        c=(m+i)/2
        tiles=[(i,j,c,n),(c,j,m,n)]
    else:
        c=(j+n)/2
        tiles=[(i,j,m,c),(i,c,m,n)]
    count=0
    for x0,y0,x1,y1 in tiles:
        mask=box(x0,y0,10.,x1-x0,y1-y0,70.)
        da=a.common(mask)
        db=b.common(mask)
        if da.Solids and db.Solids:
            count+=upward(da,db,depth+1)
        else:
            count+=1
    return count


def tools(s,record):
    """B, then A on both wires with a temporary support behind the pads."""
    installed={k:s[k] for k in ('Boss1','Boss2','Can','Wrap')}
    gauges=[]
    for i in (1,2):
        y=s['Lead'+str(i)].CenterOfMass.y
        gauges.append(cable(y,1.05+2*.07,z=-23.,h=39.5))
    data=[]
    taps=[]
    for idx,layer in ((1,'B'),(0,'A')):
        items=[name+pole+layer for name in ('Lug','Probe','Limit') for pole in ('P','N')]
        if not idx:
            items+=['Bleed','K90007','Post','Mid','PadLED1','PadLED2',
                    'ExitMID','ExitLED1','ExitLED2','SkinMID','SkinLED1','SkinLED2',
                    'Shoe1','Shoe2','Shoe3','Shoe4']
        for k in items:
            q=s[k]
            count=sum(upward(q,r) for r in installed.values())
            # The large lead substitutes the swept radial registration
            # disk. This tests the full length before final trimming.
            gap=min(w.distToShape(q)[0] for w in gauges)
            assert gap>=.0449,(k,gap)
            data.append([layer,k,len(installed),count,round(gap,6)])
        installed.update({k:s[k] for k in items})
        for i,pole in enumerate(('P','N'),1):
            name=pole+layer
            lug='Lug'+name
            cy=s['Lead'+str(i)].CenterOfMass.y
            z=LAYER[idx]-RECESS
            # A hollow preform tool lands on the outer eye. The Ø3 body
            # follows the 2-long tip. Expand the solid for signed radial
            # tool error plus fixture registration in every direction.
            inside=TOOL_ID/2-ALIGN-EDGE
            outside=TOOL_OD/2+ALIGN+EDGE
            probe=join(annulus(cy,z-2,2,outside,inside),
                       annulus(cy,z-45,43,1.50+ALIGN+EDGE,inside))
            hit=[]
            touching=[]
            for k,v in installed.items():
                if probe.distToShape(v)[0]<1e-6:
                    touching.append(k)
                if positive(bounds(v),bounds(probe)) and abs(probe.common(v).Volume)>1e-5:
                    hit.append(k)
            assert touching==[lug] and not hit,(name,touching,hit)
            # Bound the finished fillet and eye edge separately. Require
            # both withdrawal clearance and a supported annular footprint.
            clearance=s['Fill'+name].distToShape(probe)[0]-FILLET
            seating=1.15-FILLET-outside
            wall=(TOOL_OD-TOOL_ID)/2-2*EDGE
            wire=min(w.distToShape(probe)[0] for w in gauges)
            assert min(clearance,seating)>.0299 and wall>.0899 and wire>.3299
            taps.append([name,round(z,4),TOOL_ID,TOOL_OD,3.,ALIGN,EDGE,FILLET,
                         *[round(x,5) for x in (wire,clearance,seating,wall)],*touching])
            installed['Fill'+name]=s['Fill'+name]
    report(D/'ReservoirLayers.csv','stage member fixed covers worst_lead_gap_mm',data,record)
    report(D/'ReservoirTool.csv','post seat_z tip_id_mm tip_od_mm body_od_mm '
           'alignment_mm tool_edge_mm joint_edge_mm lead_free_mm fillet_free_mm '
           'eye_support_mm min_wall_mm seat',taps,record)


def mounted(s,record):
    seats=[]
    for j,k in enumerate(K_PADS,1):
        plate=s[k]
        joint=s['Shoe'+str(j)]
        relay=s['K90007']
        q=bounds(joint)
        gap=plate.distToShape(relay)[0]
        assert abs(gap-.10)<1e-5
        assert abs(q[3]-q[0]-.10)<1e-5
        assert abs(q[3]-68.25)<1e-5
        assert all(abs(u.common(joint).Volume)<1e-6 and u.distToShape(joint)[0]<1e-6
                   for u in (plate,relay))
        # Recover the area touching solder on both sides.
        areas=[u.translated(V(t,0,0)).common(joint).Volume/.01
               for u,t in ((plate,-.01),(relay,.01))]
        assert min(areas)>.50 and max(areas)>.99,areas
        seats.append([j,k,round((q[1]+q[4])/2,4),27.35 if j<3 else 19.05,
                      q[3],round(gap,5),*[round(a,6) for a in areas]])
    report(D/'ReservoirRelay.csv','pin contact centre_y pad_z pad_x solder_mm '
           'plate_area_mm2 foot_area_mm2',seats,record)
    d=[]
    for a,b,budget in [
            ('K90007','Cowl',.20),('K90007','Can',.20),('K90007','Wrap',.20),
            ('PadLED1','Mid',.20),('PadLED2','Post',.20),('PadLED1','PadLED2',.20),
            ('Post','Mid',.20),('Post','LugNA',.20),('LugPA','LugNB',.20),
            ('LugPA','LugNA',.20),('LugPB','LugNB',.20),('FillPA','FillPB',.10),
            ('FillNA','FillNB',.10),('Cast1','Boss1',.20),('Cast2','Boss2',.20),
            ('FillPB','Boss1',.20),('FillNB','Boss2',.20),('Bleed','K90007',.20)]:
        gap=s[a].distToShape(s[b])[0]
        assert gap>budget,(a,b,gap)
        d.append([a,b,round(gap,5),budget,round(gap-budget,5)])
    # Two stacked copper runs cross only with a continuous web.
    cross=box(62.60,152.40,15.45,.80,.80,.40)
    assert abs(cross.cut(s['Cowl']).Volume)<1e-6
    assert all(cross.distToShape(s[k])[0]<1e-6 for k in ('LugPA','LugNB'))
    report(D/'ReservoirBarrier.csv','part against gap_mm approach_mm remaining_mm',d,record)


def pockets(s,record):
    """Each post contains four disconnected pockets. Provide independent
    feed and vent corridors before closing the outer housing. These
    sacrificial channels belong to tooling, not to the final dielectric.
    """
    fixed={k:q for k,q in s.items() if not k.startswith(
           ('Cast','Cowl','Seal','Shield','Stay','Tie'))}
    data=[]
    for i in (1,2):
        y=s['Lead'+str(i)].CenterOfMass.y
        cells=sorted(s['Cast'+str(i)].Solids,key=lambda q:bounds(q)[2])
        assert len(cells)==4
        for j,(cell,z) in enumerate(zip(cells,(11.15 if i==1 else 12.,14.,15.10,15.70))):
            angle=45 if j==0 else 120
            for channel,azimuth in (('feed',angle),('vent',angle+180)):
                d=V(cos(radians(azimuth)),sin(radians(azimuth)),0)
                tip=V(60,y,z)+d*.80
                gate=Part.makeCylinder(.06,8.,tip,d)
                # The inner length enters the intended cell. A different
                # pocket on the same wire cannot share the passage.
                assert cell.common(gate).Volume>.0025
                for other in cells:
                    if cell is not other:
                        assert other.distToShape(gate)[0]>.05
                b=bounds(gate)
                gap=min([.20]+[q.distToShape(gate)[0] for q in fixed.values()
                               if lower(b,bounds(q))<=.20])
                assert gap>.05,(i,j,channel,gap)
                data.append([i,j+1,round(cell.Volume,6),channel,z,azimuth,.12,8.,
                             round(gap,5),.05,round(gap-.05,5)])
    report(D/'ReservoirPockets.csv','wire cell fill_mm3 path z azimuth_deg diameter_mm '
           'travel_mm gap_capped_at_0.20_mm budget_mm residual_mm',data,record)


def seats(fit):
    """Reject even a zero-volume extra contact bypassing a limiter, eye or
    relay pad. Metal paths are checked at component boundaries only.
    """
    chains=[('LugPA','Post','Shoe3','K90007','Shoe4','Mid','Bleed','LugNA'),
            ('K90007','Shoe1','PadLED1','ExitLED1'),
            ('K90007','Shoe2','PadLED2','ExitLED2'),('Mid','ExitMID')]
    for i,p in enumerate(('P','N'),1):
        lead='Lead'+str(i)
        chains.append((lead,'Joint'+str(i),'Foil'+str(i),'Stud'+str(i)))
        for k in (p+'A',p+'B'):
            chains.append((lead,'Fill'+k,'Lug'+k,'Limit'+k,'Probe'+k))
    metal={k for path in chains for k in path}
    pairs={tuple(sorted((a,b))) for path in chains for a,b in zip(path,path[1:])}
    contacts={row[0][3:]:{k[3:] for k in row[-1].split() if k.startswith('CR_')}
              for row in fit if row[0].startswith('CR_')}
    for a in metal:
        adjacent={b for b in metal if tuple(sorted((a,b))) in pairs}
        assert contacts[a]&metal==adjacent,(a,contacts[a],adjacent)


def limits(record):
    # Temperature at the relay's local environment, not semiconductor
    # junction or the capacitor temperature. Bound a continuously stuck
    # branch without assigning the real heat path an invented K/W.
    R=8200*(1-.03)
    P=52.5**2/R
    assert .346<P<.347
    power=.347
    hot=[]
    for t in (25,50,65,70,75,80,85,105):
        for extra in (0,5):
            headroom=85-t-extra
            cap=headroom/power if headroom>0 else ''
            hot.append([t,extra,round(P,6),power,headroom,round(cap,5) if cap else '',
                        'measure' if cap else 'reject'])
    report(D/'ReservoirHeat.csv','ambient_C combined_error_and_self_C resistor_W '
           'screen_W headroom_K max_mutual_K_W result',hot,record)
    t=60
    v=52.5
    capacity=.0011316
    r=8200*1.03+50
    f=exp(-t/(capacity*r))
    limits=[]
    for ceiling in (.50,.45,.40,.30):
        threshold=(ceiling-v*f)/(r*(1-f))*1e6
        for inject in (0,30,40,45,50):
            actual=v*f+r*inject*1e-6*(1-f)
            assert (actual>=ceiling)==(inject>=threshold)
            limits.append([ceiling,round(threshold,6),inject,round(actual,7),
                           'reject' if actual>=ceiling else 'voltage only'])
    report(D/'ReservoirLeak.csv','max_at60s_V equality_uA injected_uA actual_V '
           'screen',limits,record)


def verify(scene,record):
    s={k[3:]:v for k,v in scene.shapes.items() if k.startswith('CR_')}
    assert len(s)==59
    regress(s,record)
    gauge(s,record)
    tools(s,record)
    mounted(s,record)
    pockets(s,record)
    limits(record)


def controls(doc,cells,objects):
    """Native tolerance worksheet. Gauge inputs do not deform the lead."""
    cells.setColumnWidth('A',395)
    cells.setColumnWidth('B',140)
    for row,(name,value) in enumerate([
            ('Incoming diameter • 0.95 to 1.05','1.05 mm'),
            ('Finished eye diameter • 1.25 to 1.31','1.25 mm'),
            ('Measured pitch • 9.92 to 10.08','10.08 mm'),
            ('Total radial registration error','0.03 mm'),
            ('Maximum eccentricity','=abs(B5 - 10 mm) / 2 + B6'),
            ('Tight side • require positive gap','=(B4 - B3) / 2 - B7'),
            ('Wide side • qualify complete wetting','=(B4 - B3) / 2 + B7'),
            ('Free seal space over compliant fill','0.50 mm'),
            ('K90007 body with spacer and solder','3.25 mm'),
            ('Worksheet only • model shown nominally','')],3):
        cells.set('A'+str(row),name)
        if value:
            cells.set('B'+str(row),value)
    cells.setStyle('A3:B6','bold','add')
    doc.recompute()


def worksheet(doc,objects):
    for lead,bore,pitch,error in [(1.00,1.,10.,.04),(.95,1.31,9.92,.03),
                                  (1.05,1.25,9.,0.),(1.05,1.25,10.08,.03)]:
        for j,value in enumerate((lead,bore,pitch,error),3):
            doc.Review.set('B'+str(j),f'{value:g} mm')
        doc.recompute()
        miss=abs(pitch-10)/2+error
        for row,target in [(7,miss),(8,(bore-lead)/2-miss),(9,(bore-lead)/2+miss)]:
            actual=doc.Review.get('B'+str(row)).Value
            assert abs(actual-target)<1e-6,(row,target,actual)
    for key in RINGS:
        filled=objects['Source1/CR_Fill'+key].Shape
        assert len(filled.Solids)==1 and filled.Volume>.30


def drawing(items,record,path=None):
    """Detail the separate eye joints and the four stamped relay lands."""
    from dataclasses import replace
    from jointviews import section, list_block
    from sections import Sheet, INK, TEXT, RULE, BLUE, AMBER
    sheet=Sheet('SOURCE    /    54    /    C502     •     TERMINAL DETAIL',
                'Two soldered witnesses at each straight terminal',
                'The capacitor and the folded pair are independently supported. '
                'Gauge and solder both eyes before forming the compliant barrier.',1700,1250)
    parts=[]
    for k,p in sorted(items.items()):
        if not k.startswith('CR_'):
            continue
        if k.startswith('CR_Fill'):
            p=replace(p,color='FAB346')
        elif k.startswith('CR_Shoe'):
            p=replace(p,color='E54F35')
        elif k.startswith('CR_Lead'):
            p=replace(p,color='D4E4EA')
        elif k=='CR_Cowl':
            p=replace(p,color='D2E3E8')
        elif k.startswith('CR_Cast'):
            p=replace(p,color='4C8F94')
        elif k=='CR_K90007':
            p=replace(p,color='264559')
        parts.append(p)
    def view(title,axis,offset,x,y,w,h,u,v,scale):
        sheet.text(x,y-46,title,19,BLUE,bold=True)
        sheet.box(x,y,w,h,'#f9fbfc',RULE,1)
        return section(sheet,parts,axis,offset,x,y,w,h,u,v,scale)
    h,z=view('A     CAP_P eye stack   /   Y = 152.80','Y',152.8,
             38,223,778,522,60.60,15.30,160.)
    sheet.hdim(h(59.36),h(60.64),208,z(16.65),'Ø1.28')
    sheet.vdim(z(16.50),z(16.00),839,h(61.05),'0.50')
    sheet.vdim(z(15.50),z(14.90),839,h(61.8),'0.60 pitch')
    sheet.vdim(z(14.90),z(14.70),839,h(62.4),'0.2')
    sheet.hdim(h(58.95),h(61.05),771,z(14.35),'Ø2.10 cast bore')
    sheet.text(65,z(15.40)+5,'B',20,INK,bold=True)
    sheet.text(65,z(14.80)+5,'A',20,INK,bold=True)
    sheet.text(h(60),z(15.74),'Ø1',16,INK,'middle',True)
    sheet.text(h(61.86),z(16.73),'Seal boss',15,'#ffffff','middle',True)
    sheet.line(884,166,884,777,RULE,1.5)
    h,z=view('B     K90007   /   Y = 150.55','Y',150.55,
             915,223,349,522,67.1,23.20,44.)
    sheet.hdim(h(65.),h(68.25),207,z(26.5),'3.25 max.')
    sheet.vdim(z(27.35),z(19.05),1281,h(68.25),'8.30')
    sheet.text(h(66.38),z(23.2)+6,'AQY410',17,'#ffffff','middle',True,90)
    sheet.text(h(69.90),z(28.08),'1',16,INK,'middle',True)
    sheet.text(h(69.90),z(19.78),'4',16,INK,'middle',True)
    list_block(sheet,1313,223,346,'STACK    /    X68.25 seat',[
        ('Body','2.75 max.'),('Standoff','0.20–0.40'),('Solder','0.10 trial'),
        ('Wing pitch','7.62'),('Foot','0.47 × 1.00'),('Pad','1.50 × 1.90')])
    list_block(sheet,1313,467,346,'PIN   /   seen from −X',[
        ('1    LED','Y150.55'),('2    LED','Y153.09'),
        ('3    CAP_P','Y153.09'),('4    CAN_BLEED','Y150.55')])
    sheet.box(1313,645,346,100,'#fff1df')
    for j,text in enumerate(('85 °C ambient limit','Prove the stuck-on case','and the thermal coupling.')):
        sheet.text(1327,673+j*27,text,16,AMBER,bold=j==0)
    sheet.line(38,808,1660,808,RULE,1.4)
    list_block(sheet,38,844,495,'01     SORT   /   measure before trim',[
        ('Terminal diameter','0.95–1.05'),('Lead pitch','9.92–10.08'),
        ('Eye after plating','1.25–1.31'),('Added radial error','≤0.03'),
        ('Tight side','0.03 min.'),('Wide side','0.25 max.')])
    list_block(sheet,551,844,516,'02     JOIN   /   upper B first, then A',[
        ('Hollow tool ID × OD',f'{TOOL_ID:.2f} × {TOOL_OD:.2f}'),
        ('Ring seating Z, B then A','15.30 / 14.70'),
        ('Eye OD × thickness','2.30 × 0.20'),('Fillet extension, each side','0.08'),
        ('Clear web between fillets','0.24'),('Formed step','0.55 at R0.45')])
    list_block(sheet,1085,844,574,'03     VERIFY   /   individual paths',[
        ('Through link','Lead → fill → eye → 47 kΩ'),('Rear order at rising X','PB / NB / PA / NA'),
        ('NC output','PA → 3 / 4 → 8.2 kΩ → NA'),('Sleeve and cowl','Cast after inspection'),
        ('Open or conflicting contact','Keep locked'),('Original Ø1.00 bore','Reject')])
    for j,(tint,label) in enumerate([('#FAB346','Soldered annulus'),('#4C8F94','Post-cure insulation'),
                                    ('#D2E3E8','Insulating cowl'),('#E54F35','Relay solder seat')]):
        sheet.box(38+j*346,1110,22,22,tint,INK,1)
        sheet.text(72+j*346,1128,label,17,TEXT)
    sheet.finish(path or D.parent/'views'/'ReservoirPosts.svg',record)
