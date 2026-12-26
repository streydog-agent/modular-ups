"""Rebuild the offline review navigation and ordered desk file index."""
import csv, io, json
from pathlib import Path
from html import escape

ROOT=Path(__file__).resolve().parents[2]
PK='manufacturing/package/'
BT='manufacturing/build-test/'
PC='manufacturing/pcba/'
PO='manufacturing/purchasing/'
REV='reviews/prototype/'
ME='manufacturing/'
def read(p):
    with (ROOT/p).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))
def omissions():
    """Expand mask declarations into independent evidence rows, never fitted quantities."""
    order=read(PO+'Exclusions.csv')
    declared={(q['owner'],q['assembly'],q['ref']) for q in order if q['disposition']=='DNP' and q['release_qty']==q['kit_qty']=='0' and q['status']=='HOLD'}
    links=read(PC+'OpenLinks.csv')
    pads={}
    for r in links:
        if r['held_paste']!='0' or r['release']!='HOLD':
            raise ValueError('check paste '+r['ref'])
        pads.setdefault((r['board'],r['ref']),[]).append(r['pad']+'='+r['net'])
    i1='consolidation/interfaces/'
    parts={(r['Assembly'],r['Ref']):r for r in read(i1+'Parts.csv') if r['Kind']=='DNP'}
    pins=read(i1+'Pins.csv')
    hosts={r['ID']:r['Population'] for r in read(i1+'Assemblies.csv')}
    if declared!=({('PCBA',*k) for k in pads}|{('I1',*k) for k in parts}):
        raise ValueError('P01 omission mismatch')
    if set(pads)&set(parts)!={('Carrier','R2504')}:
        raise ValueError('carrier ownership changed')
    expected={'JP401','R5016','R2504','R90001','R90006','R90086','R90087','R90100','R90101','U90067','R90170','R90177','R90179','R90181','R90182','R90188','R90190','R90198'}
    if {ref for _,ref in parts}!=expected:raise ValueError('I1 mask drift')
    base=[];extra=[]
    def record(group,category,instance,assembly,ref,terminals,action,source):
        group.append((category,instance,assembly,ref,' | '.join(terminals),action,source,'0','HOLD'))
    for (board,ref),nets in pads.items():
        if len(nets)!=2:raise ValueError('board link '+ref)
        for station in (['S01','S02','S03'] if board=='Control' else ['Head']):
            record(base,'PCBA',station,board,ref,nets,'DNP. No bridge or paste.',PC+'OpenLinks.csv')
    if len(base)!=26: raise ValueError('expected 26 routed board omissions')
    for (assembly,ref),r in parts.items():
        nodes=[q for q in pins if q['Ref']==ref and q['Assembly']==assembly]
        if not (len(nodes)==(3 if ref=='U90067' else 2) and all(q['Kind']=='DNP' and q['Status']=='HOLD' and q['Scope']==hosts[assembly] for q in nodes) and all(r[k+'_qty']=='0' for k in ['Single','Compact','Expansion','Instrument'])):
            raise ValueError('I1 exclusion '+ref)
        if ref=='R2504':continue  # one physical site already on Carrier
        for host in (['S01','S02','S03'] if hosts[assembly]=='station' else ['Head']):
            record(base if ref in ('JP401','R5016') else extra,'I1',host,assembly,ref,[q['Pin']+'='+q['Net'] for q in nodes],r['Description'],i1+'Pins.csv')
    if len(base)!=30 or len(extra)!=31 or len({r[1:4] for r in base+extra})!=61:
        raise ValueError('compact omission count')
    out={}
    blank='G03_lot G03_decision_ref serial mask_id G04_decision_ref dry_inspection_evidence dry_witness separate_isolated_decision_ref isolated_fixture_id isolated_evidence isolated_witness reviewer disposition review_UTC'.split()
    for group,name,code in [(base,'Omissions','C'),(extra,'AdditionalDNP','D')]:
        data=io.StringIO()
        w=csv.writer(data,lineterminator='\n')
        w.writerow('check_id scope owner position assembly reference terminals required_state evidence_source release_qty status'.split()+blank)
        for i,r in enumerate(group,1):
            w.writerow([f'{code}{i:02d}','Compact review',*r]+['']*len(blank))
        out[PK+name+'.csv']=data.getvalue()
    return out

def render(lite=False):
    # Full-only links point to native or secondary files absent from the highlights edition.
    labels=[]
    def links(key,items):
        chunks=[]
        for title,path in items:
            if path.startswith('*'):
                if lite: continue
                path=path[1:]
            labels.append((f'{len(labels)+1:03d}',key,title,path,'HOLD'))
            chunks.append('<a href="'+escape(path)+'">'+escape(title)+'</a>')
        return ''.join(chunks)
    cards = {}
    stops={r['card']:r['intervention'] for r in read(REV+'Stops.csv')}
    gate_stops={r['gate']:r['intervention'] for r in read(REV+'GateStops.csv')}
    routes=read(BT+'Route.csv')
    sites={r['id']:r for r in read(PO+'Allocation.csv')}
    cables={r['Span']:r for r in read(ME+'harnesses/Connections.csv')}
    bench={r['id']:r for r in read(PO+'Bench.csv')}
    gates={r['gate']:r for r in read(BT+'Fixtures.csv')}
    trials={r['test']:r for r in read(BT+'forms/Runs.csv')}
    for row in read(BT+'Steps.csv')+read(BT+'Tests.csv'):
        uses=[v for v in routes if v['card']==row['id']]
        text=' · '.join(q['seq']+' '+q['gate']+' '+q['subject'] for q in uses)
        lists={}
        if row['id'].startswith('A'):
            lists['Allocation examples · compact planning quantities']=[
                [key,site['line']+' · '+site['revision']+' · '+site['kit']+' '+site['unit']]
                for key in row['allocation_ids'].split() for site in [sites[key]]]
            lists['Cable examples · preserve the evidence type']=[
                [key,span['From']+' → '+span['To']+' · '+span['Evidence']]
                for key in row['span_examples'].split() for span in [cables[key]]]
            if row['id']=='A02':
                lists['Extra exclusion checks under #25']=[['Beyond PCB omissions','Check three JP401 barriers and one R5016. Review the 31 additional I1 obligations separately. No inspection credit for absent hosts.']]
            if row['id']=='A07':
                lists['Reading the A01 reference']=[['W01 A01','PACK_PWM from J8403. It can block inspection of J8401. Distinguish the A01 wire from the first BT01 sheet and the M.A01 part.']]
            tools=row['bench']
        else:
            gate=gates[row['gate']]
            trial=trials[row['id']]
            if trial['gate']!=row['gate']: raise ValueError('test form mismatch '+row['id'])
            lists['Fixture proposal · no energy permitted']=[
                [row['gate'],gate['name']+' · '+gate['article']],
                ['Observer',gate['observer']],['Prerequisite',gate['prerequisite']],['Record',row['record']]]
            tools=gate['bench']
        lists['Tool and service references']=[[key,bench[key]['description']] for key in tools.split()]
        action=stops[row['id']] if row['id'].startswith('A') else gate_stops[row['gate']]
        cards[row['id']]=[row['title'],row['page'],text or 'G15 · Expansion only. Excluded from compact.',row.get('criterion',row.get('inspect')),row['stop'],row.get('drawing',row.get('signed_bounds')),lists,row['status'],action]
    boards=[]
    for row in read(PC+'Inventory.csv'):
        b=row['board']
        opts=[('Schematic','Schematic.pdf'),('Print','Drawing.pdf'),('BOM','Assembly.csv'),('Pads','Pads.csv'),('X2 and NC','cam/')]
        path=PC+'HOLD/'+b+'/'
        cells=links('PCB '+b,[(t,('*' if p=='cam/' else '')+path+p) for t,p in opts])
        boards.append('<tr><th scope="row">'+b+' <small>'+row['rev']+'</small></th><td>'+('3' if b in ('Power','Control') else '1')+'</td><td>'+row['fitted']+'</td><td class="links">'+cells+'</td></tr>')
    sections=[
        ('Scope','Identify the review population','Three independent batteries would each feed a two-board source at 86 mm pitch. The dry 450 W appliance and its dock join the 80 mm head. The six protected clamps travel in the case. Batteries travel separately.',[
            ('Illustrated guide','START-HERE.pdf'),('Read first · corrections',PK+'Review-notes.pdf'),('Review source',REV+'Corrections.md'),('First ZIP review','*'+REV+'README.md'),('Applicability',PK+'Applicability.csv'),('Stage decisions','engineering/Signoff.csv'),('Builder guide','*BUILD_PACKAGE.md'),('Checklist','*verification/kit-deliverables.csv'),('Checks','*'+PK+'README.md')]),
        ('Purchasing','Reconcile the estimate','Read the corrections first. P01 includes 808 unquoted product lines. Receipt kit_plan is demand. Order kit_plan is modeled stock. Find P.Power.C502 in Allocation and follow its line to Cat.APL90A821LH080. Count three across S01 to S03. Supplier packets partition the same list. No approved substitutions.',[
            ('Review corrections',PK+'Review-notes.pdf'),('Supplier holds',REV+'PacketStops.csv'),('Reconciled packets',REV+'Packets.csv'),('Cost explorer','*'+PO+'index.html'),('Order model',PO+'Order.csv'),('Allocation',PO+'Allocation.csv'),('Totals',PO+'Totals.csv'),('Supplier packets','*'+PO+'Packets.md'),('Support',PO+'Bench.csv'),('Exclusions',PO+'Exclusions.csv'),('Gaps',PO+'Gaps.csv'),('Actions',PO+'Actions.csv')]),
        ('Electronics','Trace the six board designs','Ten board copies give 1,249 proposed placements including I1’s U2501. Verify 26 board omissions, JP401 on three fronts and one Brake R5016. Keep another 30 I1 links open and the U90067 serial option absent. Carrier R2504 counts once. Dry inspection gives no electrical evidence. In the atlas, search U501 for the Power R1 boost controller or CAP_P for the split reservoir.',[
            ('Electronics atlas','compact-atlas/index.html'),('Stack',PC+'Stack.csv'),('30 named omissions',PK+'Omissions.csv'),('31 more exclusions',PK+'AdditionalDNP.csv'),('Board links',PC+'OpenLinks.csv'),('I1 pins','consolidation/interfaces/Pins.csv'),('J7822 clearance','studies/library-transfer/L01/J7822.svg'),('R0 copper comparison','studies/library-transfer/L01/Copper.csv'),('L01 transfer review','*studies/library-transfer/README.md'),('Stencil',PC+'Stencil.pdf'),('Native projects','*'+PC+'README.md'),('I1 interface map','*consolidation/interfaces/Interfaces.pdf'),('I1 net records','*consolidation/interfaces/Handoff.csv')]),
        ('Housing','Inspect the two poses','K01 reaches 20.069 L at its high dimensions before 1,964 electrical envelopes have been installed. The nominal 19.835 L case does not prove fit. Review K01 changes before using the individual M01 drawings.',[
            ('Paired views',PK+'Poses.pdf'),('K01 book','*compact-kit/Assembly.pdf'),('Packed CAD','*compact-kit/Packed.FCStd'),('Deployed CAD','*compact-kit/Deployed.FCStd'),('Both STEP exports','*compact-kit/README.md'),('K01 changes','compact-kit/ECN.csv'),('Source book',ME+'source/Assembly.pdf'),('Head book',ME+'controller/Assembly.pdf'),('Shared prints','*'+ME+'kit-hardware/Drawings.pdf'),('Joint schedule',ME+'mechanical/Fasteners.csv'),('Case study','studies/kit-tolerances/Case.csv')]),
        ('Wiring','Check terminations and formed parts','The 688 harness entries include incomplete and logical paths. The six series-only rows forbid direct jumpers. Sheet 34 is a separate CAN variant. C01 covers the CP-L501 reactor, forming tools and thermal interfaces.',[
            ('Harness book',ME+'harnesses/Harness.pdf'),('Connections',ME+'harnesses/Connections.csv'),('Endpoints',ME+'harnesses/Ends.csv'),('I1 ports',ME+'harnesses/PortMap.csv'),('Process gaps',ME+'harnesses/Tooling.csv'),('C502 forming','studies/apl90-mount/AP90.svg'),('C01 drawings',ME+'custom-parts/Drawings.pdf'),('C01 inspections',ME+'custom-parts/Inspection.csv')]),
        ('Controls','Check device identities','HOLD-1.1 is a synthetic diagnostic for U701 and U2202. U1802 has fixed-low logic only. The seven device rows cover one head and three pairs. The repeated count of three is the roster size. No switching image, verified readback, physical programming or battery admission.',[
            ('Device roles','firmware/kit/Devices.csv'),('Calibration','firmware/kit/Calibration.csv'),('Build identities','firmware/kit/Artifacts.csv'),('Programming boundaries','*firmware/kit/Programming.md'),('Portable tools','*firmware/kit/Tools.csv')]),
        ('Evidence','Find the outstanding decisions','R580 can isolate a charged reservoir. R501 is underspecified. C501 and the M3501 key cover are missing. Safety power, timing, assembly process, cooling and loaded fit are unproved. The Power J7822 mask conflict and Supervisor R0 refill difference block board transfer. No signed decision or measured operating setting is available.',[
            ('18 concerns','reviews/architecture/Concerns.csv'),('121 references','reviews/architecture/Trace.csv'),('Stage conditions','studies/stage-permissions/Evidence.csv'),('Inert fixtures','studies/inert-evidence/Fixtures.pdf'),('Witness plan','studies/inert-evidence/Matrix.csv'),('Replay exceptions','studies/active-checks/Replay.csv'),('Roadmap','*ROADMAP.md'),('Traceability','*TRACEABILITY.md')]),
        ('Variants','Keep comparisons separate','R2 exceeds the 52.5 V ceiling at the aged corner and clashes with J105B. FM01’s revised 19.916 L case trial stores loose envelopes. It leaves 1,628 working positions unresolved. Q01 changes the shunt layout. The 1,500 W class appliance and extra bank are separate from compact. None is a substitution.',[
            ('R2 study','*studies/power-remedy/README.md'),('FM01 report','*studies/fit-remedy/Review.pdf'),('Q01 study','*studies/shunt-selection/README.md'),('Short CAN tap',ME+'harnesses/Tap.csv'),('Expansion study',PO+'ExpansionStudy.csv'),('Expansion model','*studies/kit-tolerances/Expansion.step')])]
    groups=[]
    for j,(key,title,intro,urls) in enumerate(sections):
        if j==6:
            group=links('Desk',[('Review corrections',PK+'Review-notes.pdf'),('BT01 manual',BT+'Bench.pdf'),('Assembly holds',REV+'Stops.csv'),('Gate holds',REV+'GateStops.csv'),('Visit index',REV+'Visits.csv'),('Route',BT+'Route.csv'),('Sheets',BT+'Steps.csv'),('Tests',BT+'Tests.csv'),('Fixtures',BT+'Fixtures.csv'),('Decision form','studies/stage-permissions/Decision.csv'),('BT01 instructions','*'+BT+'README.md')])
            groups.append('<section id="Desk"><span class="tag">07 &nbsp; DESK REHEARSAL</span><h2>Look up a step or test</h2><p>Read the corrections before BT01. The 138 simulated visits span distinct articles. Row numbers preserve the order across distinct populations. A proposal or blank form gives no test permission.</p><div class="links">'+group+'</div>'+'''
            <div class="inspect"><label for="pick">Select a manual card</label>
            <select id="pick"></select>
            <div id="summary" role="status"><b id="picked"></b> <a id="page" href="manufacturing/build-test/Bench.pdf">Open manual</a>
            <p><b>Route visits</b> <span id="rows"></span></p>
            <p><b id="basis"></b> <span id="needs"></span></p>
            <p class="stop"><b>Review correction</b> <span id="amendment"></span></p>
            <p><b>Proposed review</b> <span id="checks"></span></p>
            <p class="stop"><b>Stop</b> <span id="stop"></span></p></div>
            <div class="links" id="record"><a id="form" href="manufacturing/build-test/forms/Traveler.csv">Traveler rows</a><a href="manufacturing/build-test/forms/TraceIndex.csv">Trial index</a><a href="manufacturing/build-test/forms/Deviation.csv">Deviation form</a></div>
            <div id="items"></div></div>
            <details open><summary>Supplemental records</summary><div class="links">'''+links('Forms',[(p.stem,REV+'forms/'+p.name) for p in sorted((ROOT/REV/'forms').glob('*.csv'))])+'''</div></details>
            <details open><summary>Blank records</summary><div class="links">'''+links('Forms',[(p.stem,BT+'forms/'+p.name) for p in sorted((ROOT/BT/'forms').glob('*.csv'))])+'</div></details></section>')
        n=str(len(groups)+1).zfill(2)
        body='<section id="'+key+'"><span class="tag">'+n+' &nbsp; '+key.upper()+'</span><h2>'+title+'</h2><p>'+intro+'</p><div class="links">'+links(key,urls)+'</div>'
        if key=='Electronics':body+='<div class="table"><table><thead><tr><th>PCB</th><th>Copies</th><th>Fits each</th><th>Review files</th></tr></thead><tbody>'+''.join(boards)+'</tbody></table></div>'
        if key=='Housing':
            body+='<div class="poses">'+''.join('<figure><a href="compact-kit/views/'+f+'.png"><img loading="lazy" alt="'+t+'" src="compact-kit/views/'+f+'.png"></a><figcaption>'+t+'</figcaption></figure>' for f,t in [('Lower','Lower deck'),('Open','Packed tray'),('Deployed','Deployed leads'),('Station','One source')])+'</div>'
        groups.append(body+'</section>')
    raw=(ROOT/PK/'home.html.in').read_text(encoding='utf-8')
    type_='Highlights only · Native designs and complete audit require the full archive.' if lite else 'Full design review · Native sources, supplier drafts and offline checks'
    page=raw.replace('@EDITION@',type_).replace('@GROUPS@','\n'.join(groups)).replace('@CARDS@',json.dumps(cards,ensure_ascii=False).replace('</','<\\/'))
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(('sequence','topic','document','relative_path','permission'))
    labels.sort(key=lambda row:['Scope','Purchasing','PCB','Electronics','Housing','Wiring','Controls','Desk','Forms','Evidence','Variants'].index(row[1].split()[0]))
    for i,row in enumerate(labels,1):
        w.writerow([f'{i:03d}',*row[1:]])
    return {'index.html':page,PK+'Files.csv':out.getvalue(),**omissions()}
if __name__=='__main__':
    for name,data in render().items():
        (ROOT/name).write_text(data,encoding='utf-8',newline='')
