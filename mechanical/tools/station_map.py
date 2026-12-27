"""Coverage, handoffs and exclusions for the occupied two-board trial."""
from collections import Counter,defaultdict
from assemble import D, bounds, rows, V, Part, apply
from fitcheck import report
from station_catalog import EC,DIST,EXTERNAL,FAMILIES,WALK,SS,TAP
from station_front import TEE_DRIVE
from station_deck import DECK,GAPS
from jointparts import block
from loom import Z
import station_port

COORD='x0 y0 z0 x1 y1 z1'


def table(name,fields,data,record):
    report(D/('Station'+name+'.csv'),fields,data,record)


def coverage(a,record):
    """Cross-map by site and compare physical ownership with the source sheets."""
    register={}
    def add(ref,location,basis,members,note):
        assert ref not in register,ref
        assert set(members.split())<=a.parts.keys(),(ref,set(members.split())-a.parts.keys())
        register[ref]=(location,basis,members,note)
    absent={r['key']:r['reason'] for r in rows(D/'SharedOmissions.csv') if r['unit']=='Source1'}
    assert not absent.keys()&a.parts.keys()
    active=rows(DIST/'Assembly'/'Population.csv')
    pop={(r['Project'],r['Ref']):r for r in active if r['Project'] in FAMILIES}
    omitted={k:v['Reason'] for k,v in pop.items() if int(v['Compact_new'])==0}
    old=rows(D/'Components.csv')
    lands={r['ref'] for r in rows(D/'Lands.csv')}
    assert len({r['ref'] for r in old})==len(old)
    for r in old:
        board,ref=r['board'],r['ref']
        loc=board+' '+r['face']
        k='DP2_'+ref
        pad='DP2_'+board+'_Lands'
        note=r['value']
        if ref=='U8200':
            assert k not in a.parts and ref in a.sites
            continue
        if k in absent or int(r['dnp']):
            assert k not in a.parts
            add(ref,loc,'Omit body and paste',pad if ref in lands else '',absent.get(k,note))
        elif ref=='C502':
            add(ref,'Clamped','Direct reservoir','CR_Can CR_Foil1 CR_Foil2',note)
        elif ref in ('H551','H552'):
            add(ref,loc,'NPTH','DP2_Power',note)
        elif k in a.parts:
            add(ref,loc,'Moved model' if ref in a.moves else 'Existing model',k,note)
        else:
            assert ref in lands and not r['model'] and ref.startswith(('J','TP')),ref
            add(ref,loc,'Moved land' if ref in a.moves else 'Existing land',pad,note)
    for ref,s in sorted(a.sites.items()):
        if ref in a.board_sites:
            key='Site_'+ref
            owner=a.board_sites[ref][0]
        elif ref in TEE_DRIVE:
            key,owner=ref,'Tee stamping'
        else:
            key,owner=EXTERNAL[ref],'Mounted'
        add(ref,owner,s.basis,key,s.purpose)
    assert len(a.sites)==590 and len(register)==len(a.sites)+len(old)-1
    # Top-sheet abstract symbols are decompositions, never extra devices.
    aliases={
      'B1401':'Fan', 'X9611':'J7821', 'X9612':'J7801 U90163', 'X9613':'J7811 U90167',
      'X9614':'J7451 J7404','X9615':'J7453','X9616':'J670 J570 U501',
      'X9617':'U90089 U90092','X9620':'U90098 U90108','X9622':'U90146 U90146.logic '
      'U90147 RT1401 RT1402 RT1403 RT1404 RT1405',
      'X9630':'U90096 U90097','X9631':'U401 Q401 Q402 R401',
      'X9632':'U501 L501 L502 Q502 Q503 Q602 Q603','X9633':'U90098 U404',
      'X9640':'U90170','X9651':'U90134','X9660':'U90139',
      'R96510':'X9650.Rdown','R96512':'X9652.Rdown',
      'R96520':'X9650.Rgs.1 X9650.Rgs.2','R96522':'X9652.Rgs.1 X9652.Rgs.2'}
    choices={
      'J101':'J101_1 J101_2','J104':'MECH_Interfaces007 T19_Jaw T21',
      'J9601':' '.join('J'+side+'_P'+str(i) for side in 'AB' for i in range(1,7)),
      'J9602':'JA_Clock JB_Clock J102_103','J9603':'J9603 J9603Well'}
    root={}
    for r in rows(DIST/'Pins.csv'):
        if r['project']=='SharedStation' and r['sheet']=='SharedStation.kicad_sch':
            key=r['ref']
            assert root.setdefault(key,(r['value'],r['dnp']))==(r['value'],r['dnp'])
    pins=[]
    for key,(purpose,open_) in sorted(root.items()):
        ids=aliases.get(key,key)
        if key=='X9621':
            ids+=' X9621.N X9621.IsolationP X9621.IsolationN K90009 K90010 U1801'
        if int(open_):
            assert key in {r for _,r in omitted}
            location='Physical omission'
            members='JP401' if key=='JP401' else ''
            method='Empty barrier. No metal or paste' if members else 'No footprint assigned. Keep absent'
        elif key in choices:
            location='Mounted'
            members=choices[key]
            method='Interface'
        else:
            sites=[register[r] for r in ids.split()]
            location=' / '.join(sorted({s[0] for s in sites}))
            members=' '.join(dict.fromkeys(m for s in sites for m in s[2].split()))
            method='Decomposition' if ids!=key else sites[0][1]
        assert members or int(open_)
        assert set(members.split())<=a.parts.keys()
        pins.append([key,purpose,ids,location,members,method])
    assert len(pins)==77
    table('Functions','ref intent assignments location members basis',pins,record)
    table('Coverage','ref host basis members function',[[r,*register[r]] for r in sorted(register)],record)

    # Cross-walk the legacy interface inventory, including every module
    # estimate that is now too large for its replacement package limit.
    replacements={'U90164':'U90163','U90168':'U90167','K90012':'R90203 R90203.sense'}
    old_allowances=[]
    for r in rows(EC/'interfaces'/'Envelopes.csv'):
        project,ref=r['Assembly'],r['Ref']
        if project not in FAMILIES or float(r['Compact_qty'])<=0:
            continue
        p=tuple(float(r[k+'_mm']) for k in 'LWH')
        target=''
        if (project,ref) in omitted:
            method=omitted[(project,ref)]
            result='Removed'
        elif ref in replacements:
            method='R1 conditional substitution'
            target=replacements[ref]
            result='Review substitution'
        elif ref.startswith('INT'):
            assert r['Function']=='integration labour and carrier'
            method='Distributed assembly operations'
            result='Labour only'
        else:
            target=ref
            s=a.sites[ref]
            method=s.basis
            if ref in EXTERNAL:
                result='See occupied mount'
            elif any(old>new+.001 for old,new in zip(sorted(p),sorted(s.whd))):
                result='Legacy size fails trial ceiling'
            else:
                result='Axis size only'
        assert set(target.split())<=a.sites.keys()
        old_allowances.append([project,ref,*p,target,method,result])
    assert len(old_allowances)==546
    table('Original','host ref L W H assignment treatment disposition',old_allowances,record)
    exclusions=[]
    for k,r in sorted(pop.items()):
        if int(r['Compact_new'])==0:
            assert r['Ref'] not in a.sites
            exclusions.append([*k,r['Reason'],'DNP or removed'])
        else:
            assert r['Ref'] in register
    table('Omissions','sheet ref control decision',exclusions,record)
    assert 'K90011' not in register and 'K90012' not in register
    assert all('K90011' not in p.title for p in a.parts.values())

    # Keep both the legacy and refreshed clamp assumptions visible. The
    # split-jaw envelope is fully occupied. The active jaws, isolation,
    # source fuse, wear and M8 fixtures have no internal layout here.
    extra=[]
    for r in rows(WALK/'Kit.csv'):
        label,ref=r['site'].split('.',1)
        if label=='HKey':
            k='H'+ref
            assert k in station_port.plug()
            owner='Harness1/'+k
            method='Encapsulated boot, pilot contact timing RFQ'
        elif label=='Clip':
            owner='Harness1/P and N'
            method='Split jaw exterior only. Internal terminations unplaced'
            if ref in ('Force','Sense','Bundle'):
                owner='Harness1/LeadP and LeadN'
                method='Composite OD only. Internal copper and signal stack RFQ'
            if ref=='Posts':
                owner='Outside kit'
                method='Guarded M8 interface unplaced'
        elif label=='C502':
            owner={'C110':'CR_Foil1 CR_Foil2','Guard':'CR_Shield CR_Cowl',
                   'Leads':'CR_ExitLED1 CR_ExitLED2 CR_ExitMID',
                   'Lugs':'CR_LugPA CR_LugNA CR_LugPB CR_LugNB',
                   'Pins':'CR_ProbePA CR_ProbeNA CR_ProbePB CR_ProbeNB',
                   'R47K':'CR_LimitPA CR_LimitNA CR_LimitPB CR_LimitNB'}[ref]
            method='Direct clamped carrier. Both sense channels in Reservoir'
        elif label=='SharedStation' and ref not in {s.origin.split('.',1)[1] for s in a.sites.values()}:
            owner={'J9671.1327FP':'JA_Start1','J9671.1327G6FP':'JA_Start2',
                   'J9680.SXH-001T-P0.6':'Harness1/Key','J9680.XHP-10':'Harness1/Key',
                   'J9680.tails':'KeyBack','S9674_5.cams':'Head/JB_Home1 Head/JB_Home2',
                   'U97320.valid':'Site_U97320','R97031':'Removed','R97032':'Removed',
                   'R97036':'Removed'}[ref]
            method='S4 controls fitted assignment and quantity'
        else:
            continue
        extra.append([r['site'],owner,r['function'],method])
    table('Accessories','source member scope handling',extra,record)


def dimensions(a,record):
    bodies=[]
    stats=defaultdict(list)
    for ref,s in sorted(a.sites.items()):
        if ref in a.board_sites:
            deck,x,y,w,d,h,turn=a.board_sites[ref]
            member='Site_'+ref
            stats[deck].append(s)
        else:
            member=EXTERNAL.get(ref,ref).split()[0]
            deck='Stamp' if ref in TEE_DRIVE else 'Mount'
            turn=''
        shape=a.parts[member].shape
        b=bounds(shape)
        bodies.append([ref,s.origin,s.maker,s.style,s.host,s.basis,deck,turn,member,*b,
                       *[round(b[i+3]-b[i],5) for i in range(3)]])
    table('Positions','ref source part package domain basis face quarter_turn primary_member '
          +COORD+' dx dy dz',bodies,record)
    table('Moves','ref x_old y_old x_new y_new delta_angle',
          [[ref,*[round(q,5) for q in a.moves[ref][:-1]]] for ref in sorted(a.moves)],record)
    tally=[]
    for face in DECK:
        data=stats[face]
        q=a.parts['DP2_'+('Power' if face[0]=='P' else 'Control')].shape
        tally.append([face,len(data),sum(s.maker=='OPEN' for s in data),
                      round(sum(s.area for s in data),4),round(q.Volume/1.6,4),
                      max(s.whd[2] for s in data)])
    table('Area','face additions RFQ sum_rectangles_mm2 laminate_mm2 tallest_new_mm',
          tally,record)


def board_outlines(a,scene,record):
    """Export measured outer loops, finished holes and both face exclusions."""
    from assemble import positive
    perimeter,holes,screen,keep=[],[],[],[]
    for n,z in (('Control',14.80),('Power',89.70)):
        q=a.parts['DP2_'+n].shape
        assert q.isValid() and len(q.Solids)==1
        profiles=sorted(q.slice(Z,z),key=lambda t:-t.Length)
        assert all(w.isClosed() for w in profiles)
        # Pick a deterministic start vertex and orientation, independently
        # of the order returned by the section engine.
        def xy(v):
            return tuple(round(c,5) for c in (v.x,v.y))
        edges=[]
        for edge in profiles[0].Edges:
            start,end=edge.FirstParameter,edge.LastParameter
            first=xy(edge.valueAt(start))
            last=xy(edge.valueAt(end))
            middle=xy(edge.valueAt((start+end)/2))
            edges.append((first,last,middle,type(edge.Curve).__name__))
        anchor=min(p for e in edges for p in e[:2])
        base=anchor
        while edges:
            choices=sorted((v if u==base else u,i) for i,(u,v,_,_) in enumerate(edges)
                           if base in (u,v))
            dest,i=choices[0]
            _,_,mid,kind=edges.pop(i)
            assert kind in ('Line','Circle')
            perimeter.append([n,z,len(perimeter)+1,kind,*base,*mid,*dest])
            base=dest
        assert base==anchor
        locations=[]
        for r in rows(D/'Drills.csv'):
            if r['board']!=n:
                continue
            u,v=float(r['u']),float(r['v'])
            x,y=(8+u,25+v) if n=='Control' else (77-u,107+v)
            locations.append((r['ref'],r['pin'],x,y,float(r['drill']),float(r['depth']),r['plating']))
        if n=='Power':
            locations.extend(('Wing'+str(i),'',x,y,2.44,2.44,'NPTH')
                             for i,(x,y) in enumerate(a.mounts,1))
        assert len(profiles)==1+len(locations)
        for r,j,x,y,w,d,t in locations:
            assert not q.isInside(V(x,y,z),1e-6,True),(n,r,j)
            holes.append([n,r,j,round(x,5),round(y,5),w,d,t])
        for key,(face,x,y,w,d,h,quarter) in sorted(a.board_sites.items()):
            if not face.startswith(n[0]):
                continue
            # Each rectangle lies on laminate at both its corners and its
            # centre. Screen drill edges analytically, including slots.
            samples=[q.isInside(V(u,v,z),1e-6,True) for u in (x,x+w/2,x+w)
                     for v in (y,y+d/2,y+d)]
            assert all(samples),(key,x,y,w,d)
            nearest=min(((max(x-hx,0,hx-x-w)**2+
                          max(y-hy-(hd-hw)/2,0,hy-y-d-(hd-hw)/2)**2)**.5-hw/2,
                         ref+'.'+j) for ref,j,hx,hy,hw,hd,_ in locations)
            assert nearest[0]>=-1e-6,(key,nearest)
            screen.append([key,face,len(samples),round(nearest[0],5),nearest[1]])
    for board,why,x,y,u,v in GAPS:
        control=board=='Control'
        q=block(x,y,10.8 if control else 85,u,v,18.8 if control else 94)
        touched=[]
        for k,b in scene.bb.items():
            if k in ('DP2_Control','DP2_Power') or not k.startswith(('DP2_','Site_','Land_')):
                continue
            if positive(bounds(q),b) and scene.overlap(k,q)>1e-6:
                touched.append(k)
        expected={('Control','raw to P2'):['Site_U97320'],
                  ('Control','clock to P2'):['DP2_U1801']}.get((board,why),[])
        assert touched==expected,(board,why,touched)
        keep.append([board,why,x,y,u,v,round(min(u-x,v-y),3),' '.join(touched)])
    table('Outline','board Z edge kind x0 y0 xm ym x1 y1',perimeter,record)
    table('Holes','board ref pin x y width depth plating',holes,record)
    table('Support','ref deck inside_sites nearest_hole_gap_mm nearest_hole',screen,record)
    table('Barriers','board domains x0 y0 x1 y1 minimum_width bridge',keep,record)
