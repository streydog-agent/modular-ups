"""Rebuild the offline review navigation and ordered desk file index."""
import csv, io, json, re
from pathlib import Path
from html import escape

ROOT=Path(__file__).resolve().parents[2]
PK='manufacturing/package/'
BT='manufacturing/build-test/'
PC='manufacturing/pcba/'
PO='manufacturing/purchasing/'
ME='manufacturing/'
def read(p):
    with (ROOT/p).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))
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
    routes=read(BT+'Route.csv')
    for row in read(BT+'Steps.csv')+read(BT+'Tests.csv'):
        uses=[v for v in routes if v['card']==row['id']]
        text=' · '.join(q['seq']+' '+q['gate']+' '+q['subject'] for q in uses)
        cards[row['id']]=[row['title'],row['page'],text or 'G15 · Expansion only. Excluded from compact.',row.get('criterion',row.get('inspect')),row['stop'],row.get('drawing',row.get('signed_bounds'))]
    boards=[]
    for row in read(PC+'Inventory.csv'):
        b=row['board']
        opts=[('Schematic','Schematic.pdf'),('Print','Drawing.pdf'),('BOM','Assembly.csv'),('Pads','Pads.csv'),('X2 and NC','cam/')]
        path=PC+'HOLD/'+b+'/'
        cells=links('PCB '+b,[(t,('*' if p=='cam/' else '')+path+p) for t,p in opts])
        boards.append('<tr><th scope="row">'+b+' <small>'+row['rev']+'</small></th><td>'+('3' if b in ('Power','Control') else '1')+'</td><td>'+row['fitted']+'</td><td class="links">'+cells+'</td></tr>')
    sections=[
        ('Scope','Identify the review population','Three independent batteries would each feed a two-board source at 86 mm pitch. The dry 450 W appliance and its dock join the 80 mm head. The six protected clamps travel in the case. Batteries travel separately.',[
            ('Illustrated guide','START-HERE.pdf'),('Applicability',PK+'Applicability.csv'),('Stage decisions','engineering/Signoff.csv'),('Builder guide','*BUILD_PACKAGE.md'),('Checklist','*verification/kit-deliverables.csv'),('Checks','*'+PK+'README.md')]),
        ('Purchasing','Reconcile the estimate','P01 includes 808 unquoted product lines. Find P.Power.C502 in Allocation and follow its line to Cat.APL90A821LH080. Count three across S01 to S03. Supplier packets partition the same list. No approved substitutions.',[
            ('Cost explorer','*'+PO+'index.html'),('Order model',PO+'Order.csv'),('Allocation',PO+'Allocation.csv'),('Totals',PO+'Totals.csv'),('Supplier packets','*'+PO+'Packets.md'),('Support',PO+'Bench.csv'),('Exclusions',PO+'Exclusions.csv'),('Gaps',PO+'Gaps.csv'),('Actions',PO+'Actions.csv')]),
        ('Electronics','Trace the six board designs','Ten board copies give 1,249 proposed placements including I1’s U2501. Keep the 16 distinct omitted sites open. The external JP401 is separate. In the atlas, search U501 for the Power R1 boost controller or CAP_P for the split reservoir.',[
            ('Electronics atlas','compact-atlas/index.html'),('Stack',PC+'Stack.csv'),('Inhibits',PC+'OpenLinks.csv'),('Stencil',PC+'Stencil.pdf'),('Native projects','*'+PC+'README.md'),('I1 interface map','*consolidation/interfaces/Interfaces.pdf'),('I1 net records','*consolidation/interfaces/Handoff.csv')]),
        ('Housing','Inspect the two poses','K01 reaches 20.069 L at its high dimensions before 1,964 electrical envelopes have been installed. The nominal 19.835 L case does not prove fit. Review K01 changes before using the individual M01 drawings.',[
            ('K01 book','*compact-kit/Assembly.pdf'),('Packed CAD','*compact-kit/Packed.FCStd'),('Deployed CAD','*compact-kit/Deployed.FCStd'),('Both STEP exports','*compact-kit/README.md'),('K01 changes','compact-kit/ECN.csv'),('Source book',ME+'source/Assembly.pdf'),('Head book',ME+'controller/Assembly.pdf'),('Shared prints','*'+ME+'kit-hardware/Drawings.pdf'),('Joint schedule',ME+'mechanical/Fasteners.csv'),('Case study','studies/kit-tolerances/Case.csv')]),
        ('Wiring','Check terminations and formed parts','The 688 harness entries include incomplete and logical paths. The six series-only rows forbid direct jumpers. Sheet 34 is a separate CAN variant. C01 covers the CP-L501 reactor, forming tools and thermal interfaces.',[
            ('Harness book',ME+'harnesses/Harness.pdf'),('Connections',ME+'harnesses/Connections.csv'),('Endpoints',ME+'harnesses/Ends.csv'),('I1 ports',ME+'harnesses/PortMap.csv'),('Process gaps',ME+'harnesses/Tooling.csv'),('C01 drawings',ME+'custom-parts/Drawings.pdf'),('C01 inspections',ME+'custom-parts/Inspection.csv')]),
        ('Controls','Check device identities','HOLD-1.1 is a synthetic diagnostic for U701 and U2202. U1802 has fixed-low logic only. No switching image, verified readback, physical programming or battery admission.',[
            ('Device roles','firmware/kit/Devices.csv'),('Calibration','firmware/kit/Calibration.csv'),('Build identities','firmware/kit/Artifacts.csv'),('Programming boundaries','*firmware/kit/Programming.md'),('Portable tools','*firmware/kit/Tools.csv')]),
        ('Evidence','Find the outstanding decisions','R580 can isolate a charged reservoir. R501 is underspecified. C501 and the M3501 key cover are missing. Safety power, timing, assembly process, cooling and loaded fit are unproved. No signed decision or measured operating setting is available.',[
            ('18 concerns','reviews/architecture/Concerns.csv'),('121 references','reviews/architecture/Trace.csv'),('Stage conditions','studies/stage-permissions/Evidence.csv'),('Inert fixtures','studies/inert-evidence/Fixtures.pdf'),('Witness plan','studies/inert-evidence/Matrix.csv'),('Replay exceptions','studies/active-checks/Replay.csv'),('Roadmap','*ROADMAP.md'),('Traceability','*TRACEABILITY.md')]),
        ('Variants','Keep comparisons separate','R2 exceeds the 52.5 V ceiling at the aged corner and clashes with J105B. FM01 explores a different case and loose storage. Q01 changes the shunt layout. The 1,500 W class appliance and extra bank are separate from compact. None is a substitution.',[
            ('R2 study','*studies/power-remedy/README.md'),('FM01 report','*studies/fit-remedy/Review.pdf'),('Q01 study','*studies/shunt-selection/README.md'),('Short CAN tap',ME+'harnesses/Tap.csv'),('Expansion study',PO+'ExpansionStudy.csv'),('Expansion model','*studies/kit-tolerances/Expansion.step')])]
    groups=[]
    for j,(key,title,intro,urls) in enumerate(sections):
        if j==6:
            group=links('Desk',[('BT01 manual',BT+'Bench.pdf'),('Route',BT+'Route.csv'),('Sheets',BT+'Steps.csv'),('Tests',BT+'Tests.csv'),('Fixtures',BT+'Fixtures.csv'),('Decision form','studies/stage-permissions/Decision.csv'),('BT01 instructions','*'+BT+'README.md')])
            groups.append('<section id="Desk"><span class="tag">07 &nbsp; DESK REHEARSAL</span><h2>Look up a step or test</h2><p>BT01 gives 138 simulated visits. Row numbers preserve the order across distinct populations. A proposal or blank form gives no test permission.</p><div class="links">'+group+'</div>'+'''
            <div class="inspect"><label for="pick">Select a manual card</label>
            <select id="pick"></select>
            <div id="summary" role="status"><b id="picked"></b> <a id="page" href="manufacturing/build-test/Bench.pdf">Open manual</a>
            <p><b>Route visits</b> <span id="rows"></span></p>
            <p><b id="basis"></b> <span id="needs"></span></p>
            <p><b>Proposed review</b> <span id="checks"></span></p>
            <p class="stop"><b>Stop</b> <span id="stop"></span></p></div></div>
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
    return {'index.html':page,PK+'Files.csv':out.getvalue()}
if __name__=='__main__':
    for name,data in render().items():
        (ROOT/name).write_text(data,encoding='utf-8',newline='')
