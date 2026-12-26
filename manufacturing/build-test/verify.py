"""BT01 read-only desk checks. --write regenerates tables on a disposable copy only."""
import argparse
import csv
from decimal import Decimal
from hashlib import sha256
import io
import itertools
from pathlib import Path

from operations import steps
from protocols import fixtures, tests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STAGE = 'studies/stage-permissions/'
PUR = 'manufacturing/purchasing/'
HAR = 'manufacturing/harnesses/'
SLOTS = ['S01', 'S02', 'S03']
BOARDS = [s+'.'+b for s in SLOTS for b in ('Power','Control')] + ['Head.Supervisor','Head.ClockHead','Head.Carrier','Tail.Tail']
EXCLUDED = {'T40','T41'}
OUTPUT = {}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def rows(path):
    with (ROOT/path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def table(name, records, headers=None):
    buf = io.StringIO(newline='')
    writer = csv.DictWriter(buf, fieldnames=headers or list(records[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
    OUTPUT[name+'.csv'] = buf.getvalue().encode()


def blank(name, columns, seeds=()):
    keys = columns.split()
    table('forms/'+name, [dict(zip(keys,r),status='HOLD') for r in seeds], keys+['status'])


def links():
    files = set(t['basis'] for t in tests)
    sources = {
        'engineering': 'GATES.md Signoff.csv',
        'reviews/architecture': 'README.md Concerns.csv',
        'studies/requirements': 'README.md Matrix.csv',
        'studies/active-checks':'README.md',
        'studies/stage-permissions':'README.md Evidence.csv Faults.csv Decision.csv Witness.csv Sources.csv Segments.csv Energy.csv',
        'studies/source-wiring':'README.md Access.csv Interfaces.csv',
        'studies/kit-tolerances':'README.md Lift.csv Case.csv',
        'studies/controls-integration':'README.md',
        'studies/safety-rails':'README.md',
        'studies/coupled-validation':'README.md',
        'studies/dispatch':'README.md',
        'studies/housing-process':'README.md',
        'studies/clock-validation':'README.md',
        'studies/cold-session':'README.md',
        'compact-kit':'Assembly.pdf README.md ECN.csv BoardMap.csv',
        'compact-kit/views': 'Case.png Row.png Station.png Tail.png Control.png Layers.png Lower.png Open.png Deployed.png',
        'consolidation':'Release.md',
        'consolidation/source-integration':'Population.csv Pins.csv',
        'consolidation/interfaces':'Parts.csv',
        'manufacturing/pcba':'Process.md Stencil.pdf OpenLinks.csv Inventory.csv Traveler.csv Cut.csv',
        'manufacturing/purchasing':'Order.csv Allocation.csv Bench.csv Gaps.csv',
        'manufacturing/harnesses':'Harness.pdf Cuts.csv Ends.csv Tooling.csv Changes.csv Connections.csv FixtureIndex.csv Tests.csv Loops.csv Coils.csv',
        'manufacturing/mechanical':'Fasteners.csv Inspection.csv Order.csv',
        'manufacturing/kit-hardware':'DrawingIndex.csv Drawings.pdf README.md',
        'manufacturing/custom-parts':'Drawings.pdf Inspection.csv README.md',
        'firmware/kit':'Programming.md Devices.csv Access.csv Calibration.csv Traveler.csv Artifacts.csv',
    }
    for b in set(k.split('.')[1] for k in BOARDS):
        sources['manufacturing/pcba/HOLD/'+b] = 'Drawing.pdf Assembly.csv Pads.csv'
    for d in ('source','controller'):
        sources['manufacturing/'+d] = 'Assembly.pdf Instances.csv Inspection.csv Traveler.csv README.md'
    for base, paths in sources.items():
        files.update(str(Path(base)/f) for f in paths.split())
    table('Inputs',[dict(file=p,sha256=digest(ROOT/p)) for p in sorted(files)])


def validate():
    sign = rows('engineering/Signoff.csv')
    require([s['decision'] for s in sign] == ['PENDING']+['HOLD']*5, 'stage register changed')
    require(all(not r['reviewer'] and not r['date'] for r in sign), 'signed record not expected')
    for p in ('Decision','Sources','Segments','Witness'):
        require(not rows(STAGE+p+'.csv'), 'populated upstream blank')
    inventory = rows('manufacturing/pcba/Inventory.csv')
    require([(r['board'], r['rev'], int(r['fitted'])) for r in inventory] ==
            [('Power','R1',102),('Control','R1',245),('Supervisor','R0',191),
             ('ClockHead','S18-front',12),('Carrier','I1',1),('Tail','L3.2',4)],'board revision or population')
    dnp = rows('manufacturing/pcba/OpenLinks.csv')
    sites = {'Control':'JP602 R535 R546 R8405 R8408','Carrier':'R2504',
             'Supervisor':'R2627 R2628 R3120 R3121 R3122 R3123 R3220 R3221 R3222 R3223'}
    require(len(dnp)==32 and {(r['board'],r['ref'],r['pad'],r['held_paste']) for r in dnp} ==
        {(b,s,p,'0') for b,ss in sites.items() for s in ss.split() for p in '12'},'DNP drift')
    parts=rows(PUR+'Allocation.csv')
    ids={r['id']:r for r in parts}
    purchase=rows(PUR+'Order.csv')
    require(len(ids)==len(parts)==1799 and len(purchase)==808, 'purchasing baseline')
    require(all(r['release_qty']=='0' for r in parts+purchase+rows(PUR+'Bench.csv')), 'live quantity')
    require(ids['P.Power.C502']['candidate']=='APL90A821LH080' and
            ids['P.Power.C502']['kit']=='3' and 'P.Power.C503' not in ids and
            ids['M.SH-LF-02']['kit']=='6', 'reservoir or frame count')
    wire=rows(HAR+'Connections.csv')
    spans={r['Span'] for r in wire}
    require(len(spans)==len(wire)==688 and len(rows(HAR+'Ends.csv'))==1354,'wire baseline')
    nojump={r['Span'] for r in wire if r['Evidence']=='series only'}
    require(nojump==set('B0144 B0148 B0178 B0182 B0212 B0216'.split()), 'prohibited jumper')
    assets = {r['id'] for r in rows(PUR+'Bench.csv')}
    for s in steps:
        require(set(s['allocation_ids'].split()) <= ids.keys(),s['id']+' item')
        require(set(s['span_examples'].split())<=spans,s['id']+' span')
    for r in steps+fixtures:
        require(set(r['bench'].split())<=assets,'unknown asset')
    require(len(steps)==20 and len(tests)==45 and len(fixtures)==17,'BT01 index')
    require([r['gate'] for r in fixtures]==[r['ID'] for r in rows(STAGE+'Evidence.csv')],'gate index')
    require(set(' '.join(t['cases'] for t in tests).split())=={r['case'] for r in rows(STAGE+'Faults.csv')},'fault coverage')
    require({r['id'] for r in tests if r['gate']=='G15'}==EXCLUDED,'expansion segregation')
    require(all(r['approved_stage']=='NONE' and r['authorized_W']=='0' for r in rows('firmware/kit/Devices.csv')),'active firmware')
    return parts,wire


def build_route():
    route=[]
    def visit(pop,gate,card,subjects=('Review',)):
        for person in subjects:
            route.append(dict(seq='%03d'%(1+len(route)), population=pop, gate=gate,
                              card=card, subject=person))
    def group(pop,start,end):
        for t in tests[start-1:end]:
            visit(pop,t['gate'],t['id'],(pop,))
    def lot(pop,boards):
        visit(pop,'G03','A01')
        visit(pop,'G04','A01')
        for card in ('A02','A03'):
            visit(pop,'G04',card,boards)
    visit('Replica','G01','#58 scope')
    visit('Replica','G02','#58 evidence')
    lot('Instrument',['R0 only','separate coupon mask required'])
    visit('Loose coupons','G03','A01')
    visit('Loose coupons','G04','A01')
    visit('Loose coupons','G04','A04')
    group('Loose coupons',1,3)
    group('Metrology',4,8)
    for pop,start,end in [('Non-switching',9,14),('Single revised',15,19),('Fault cell',20,23)]:
        lot(pop,['new reviewed mask'])
        if pop=='Single revised':
            visit(pop,'G04','A04',['single only'])
            group('Single loose coupons',1,2)
            for k in range(5,12):
                visit(pop,'G04','A%02d'%k,['single only'])
        visit(pop,'G04','reconcile #25 changes')
        group(pop,start,end)
    group('Replication',24,24)
    lot('Compact',BOARDS)
    visit('Compact','G04','A04')
    group('Compact loose coupons',1,3)
    for k in range(5,21):
        r=steps[k-1]
        visit('Compact','G04',r['id'],SLOTS if r['scope']=='Station' else [r['scope']])
    visit('Compact','G04','reconcile #25 changes')
    group('Compact',25,35)
    visit('Compact','G13','T36',SLOTS)
    group('Compact',37,39)
    group('Compact',42,45)
    for r in route:
        r.update(record='lot/serial/'+r['seq']+'-'+r['card'].split()[0].replace('#','issue')+'/trial/index.csv',status='HOLD')
    return route


def forms(route,parts,wire):
    blank('Build','lot kit_serial package_sha256 source_tree design_sha256 population mask_hash supplier process_rev site operator competency independent_builder reviewer start_UTC end_UTC scope exclusions decision_ref')
    blank('Receipt','allocation_id order_line assembly ref review_rev kit_plan unit lot receipt_serial PO_ref allowed_qty received installed vendor_lot marking approved_MPN drawing_rev actual_substitute disposition_ref evidence_sha256 inspector',
          [(r['id'],r['line'],r['assembly'],r['ref'],r['revision'],r['kit'],r['unit'])
           for r in parts if r['owner']!='Gap'])
    blank('Identity','position phase_slot location kit_serial source_serial Power_R1 Control_R1 clamp_P clamp_N loom_serial R8400 R502 L501 fan_serial coil_lot board_rev firmware_hash phase_hash readback_hash UID calibration_id profile_id pack_serial session_floor witness',
          [(str(i+1),str(i),k) for i,k in enumerate(SLOTS)])
    blank('Common','item kit_serial installed_serial rev lot ID_proof controller_hash calibration_id evidence',
          [(k,) for k in BOARDS[6:]+['Head','J106','J107','J406 blank required','Appliance','Dock','Case','Tray','CoverA','CoverB']+['I.C210'+str(i) for i in range(1,7)]])
    blank('Traveler','seq card population subject gate record_path lot serial archive_hash mask_id decision_ref work_order procedure_rev gauge_and_calibration tool_ID operator witness started_UTC minutes reading unit U tolerance evidence_sha256 exception retest',
          [tuple(r[k] for k in ('seq','card','population','subject','gate','record')) for r in route])
    blank('Loom','span from_node to_node kind design_cut_id lot serial A_label B_label key_view tool_die crimp_spec cut_mm strip_mm proof_ref hidden_photo_sha256 test_ref witness',
          [(w['Span'],w['From'],w['To'],w['Evidence'],w['Cut_ID']) for w in wire])
    blank('Joint','joint site thread qty_kit engagement_nom_mm drawing serial actual_position depth_mm grip_mm lock_process cal_tool operator torque_source min_Nm max_Nm actual_Nm U_Nm preload_N evidence_sha256 inspector',
          [(r['id'],r['joint'],r['thread'],r['qty'],r['engagement_nom_mm']) for r in rows('manufacturing/mechanical/Fasteners.csv')])
    blank('Meter','fixture_id asset instrument_serial channel calibration_certificate expires_UTC traceability zero_before zero_after range signed_common_mode isolation_rating transfer_error bandwidth_Hz sample_Hz alignment_ns coverage_factor expanded_U units reviewer')
    blank('Limit','trial_id gate_id decision_ref fixture_rev port domain polarity source_ledger fault calibration_id V_min V_max A_avg A_RMS A_crest slew exposure_s bounded_J prospective_A backup_s containment_J accept_lo accept_hi unit U abort_value recovery_window stop_response safety_reviewer')
    blank('Runs','test gate trial serial roster_hash lead_ID condition phase_deg slot temperature_C trigger_UTC stimulus trace_path trace_sha256 witness_ref reading correction unit expanded_U low high onset cessation latency_us verdict custody_ref incident_id reviewer',
          [(r['id'],r['gate']) for r in tests])
    blank('Custody','boundary serial side pole return proof_A proof_B segments_row known_before I_before_A I_after_A duration_before_ms duration_after_ms U_A V_abs_max U_V rebound_period_s rebound_peak_V contact_A contact_B guard key_holder known_after record_hash witness',
          [(z,) for z in ['J101','K8101','K90008','LV_IN','BOOST_IN','LV_FAST','LEG_H','HV_LOCAL','CAP_P','D503','D504','F501','F1101','K501','K90011','J104','J105A','J105B','J106','J2501','Aux islands','J401','Inverter link','AC output','Case and PE']+['I.C210'+str(i) for i in range(1,7)]])
    blank('Settings','serials trial roster order slots profile_rev winding_limit post_limit branch_limit contact_limit source_lower_W line_loss_upper_W aux_upper_W reserve_W inverter_eff_lower limiter_echo_age_ms target_W actual_W U_W VA U_VA PF A crest_A Hz duration_s ambient_C surge_bounds derating supported_range excluded_range authority')
    blank('Packout','kit_serial pose group guard_ID seat_ID lift_record force_N travel_mm jaws lead_lengths bend_radius_mm count_before count_after displacement wear conditioning full_mass_kg X_mm U_X Y_mm U_Y Z_mm U_Z upper_L photos_sha256 witness')
    blank('Deviation','id discovered_UTC lot serial gate test affected_revisions discrepancy undocumented_help workaround_requested isolation_and_quarantine owner root_cause remedy ECN waiver_basis expiry_UTC impact_list repeated_trials repeated_decisions evidence_hash independent_review')
    blank('AsBuilt','kit_serial independent_builder authorization lot archive_before archive_after version_manifest_SHA256 order_record receipts shortages deviations labor wire_record step_records firmware_calibration fixtures test_index exclusions supported_limits packout cold_service hazards owners repeated_checks decision_ref reviewer')
    blank('TraceIndex','trial gate file_name media_type unmodified_SHA256 units channels time_reference acquisition_tool correction_script_sha256 calibration_ids witnesses stored_UTC derived_from evidence_owner')


def check_walk(plan, records):
    require(len(plan)==len(records),'route incomplete')
    for expected,actual in zip(plan,records):
        require(all(expected[k]==actual[k] for k in ('seq','population','gate','card','subject')),'wrong route or revision')
        require(actual['paper_token']=='SIM-'+actual['seq']+'-'+actual['gate'],'missing scope token')
        require(actual['part']=='APL90A821LH080','wrong C502')
        require(actual['evidence']=='SIM-ONLY' and actual['blocked']=='YES','wrong record class')
    require({r['card'] for r in plan}>={r['id'] for r in tests}-EXCLUDED,'coverage missing')
    require(not {r['card'] for r in plan}&EXCLUDED,'expansion in compact')
    return 'PAPER ONLY'


def walk(route):
    simulated=[{k:r[k] for k in ('seq','population','gate','card','subject')} |
               dict(paper_token='SIM-'+r['seq']+'-'+r['gate'],part='APL90A821LH080',
                    evidence='SIM-ONLY',blocked='YES') for r in route]
    check_walk(route,simulated)
    table('Desk',simulated)
    results=[]
    def reject(case,what,expected):
        try:
            what()
        except ValueError as e:
            require(str(e)==expected,'unexpected guard for '+case)
            results.append(dict(case=case,detected=str(e),result='REJECT',authority='NONE'))
            return
        raise ValueError('escaped fault '+case)
    for i,r in enumerate(simulated):
        fake=[x.copy() for x in simulated]
        fake[i]['paper_token']=''
        reject('missing simulated decision at '+r['seq'],lambda:check_walk(route,fake),'missing scope token')
    for card,key,bad,why in [('A09','part','APL90-other','wrong C502'),
                             ('T31','gate','G10','wrong route or revision'),
                             ('T36','subject','S02','wrong route or revision'),
                             ('T38','blocked','NO','wrong record class')]:
        fake=[x.copy() for x in simulated]
        next(x for x in fake if x['card']==card)[key]=bad
        reject(card+' '+key,lambda:check_walk(route,fake),why)
    reject('incomplete handoff',lambda:check_walk(route,simulated[:-1]),'route incomplete')
    def assess(x,y,z,source,load,local,time,temp,leak,release):
        require(all(v is not None and Decimal(str(v)).is_finite() and v>=0 for v in
                    (x,y,z,source,load,local,time,temp,leak,release)),'missing bound')
        require(x<=314.6 and y<=282.6 and z<=224.6 and x*y*z<20000000,'loaded envelope')
        require(source<=1000 and load<=100,'loss deadline')
        require(local<=52.5,'local peak')
        require(time>=180 and temp<1,'endurance')
        require(leak<=10 and release<0.5,'custody')
    edge=[314.6,282.6,224.6,1000,100,52.5,180,0.99,10,0.49]
    assess(*edge)
    for index,bad,why in [(0,314.61,'loaded envelope'),(2,224.75,'loaded envelope'),
                          (3,1001,'loss deadline'),(4,100.001,'loss deadline'),(5,52.51,'local peak'),
                          (6,179.99,'endurance'),(7,1,'endurance'),(8,10.01,'custody'),
                          (9,0.5,'custody'),(9,None,'missing bound')]:
        sample=edge[:]
        sample[index]=bad
        reject('guarded '+['X mm','Y mm','Z mm','source µs','load µs','peak V','minutes','drift K','mA','residual V'][index]+' '+str(bad),
               lambda:assess(*sample),why)
    table('Challenges',results)
    return len(results)


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--write',action='store_true')
    args.add_argument('--check-release',action='store_true')
    args.add_argument('--pdf',action='store_true',help='check PDF text with Poppler')
    options=args.parse_args()
    parts,wire=validate()
    links()
    route=build_route()
    ready=rows(STAGE+'Evidence.csv')
    join={r['ID']:r for r in ready}
    table('Fixtures',[r|join[r['gate']]|dict(permitted_J=0,status='HOLD') for r in fixtures])
    table('Steps',[r|dict(page=8+i,entry='G03 and G04 per serial. Repeated kit requires G09 first',status='HOLD') for i,r in enumerate(steps)])
    table('Tests',[r|dict(page=28+i//2,prerequisite=join[r['gate']]['prerequisite'],fixture=r['gate'],
                     permitted_J=0,signed_bounds=fixtures[int(r['gate'][1:])-1]['required_bounds'],
                     closeout='D1 every applicable island, R1 every change',
                     record='lot/serial/seq-'+r['id']+'/trial/index.csv',status='EXCLUDED' if r['id'] in EXCLUDED else 'HOLD') for i,r in enumerate(tests)])
    table('Route',route)
    forms(route,parts,wire)
    traveler=list(csv.DictReader(io.StringIO(OUTPUT['forms/Traveler.csv'].decode())))
    require(len(traveler)==len(route),'traveler count')
    for v,r in zip(traveler,route):
        require(all(v[k]==r[k] for k in ('seq','population','gate','card','subject','status'))
                and v['record_path']==r['record'],'traveler mapping')
    require(len({v['record_path'] for v in traveler})==len(route),'duplicate trial directory')
    scopes={(t['gate'],t['id']) for t in tests if t['id'] not in EXCLUDED}
    require(scopes=={(r['gate'],r['card']) for r in route if r['card'].startswith('T')},'gate registration')
    compact=[(x['card'],x['subject']) for x in route if x['population']=='Compact']
    for step in steps:
        if step['scope']=='Station':
            require([s for k,s in compact if k==step['id']]==SLOTS,'station traveler')
    for board_card in ('A02','A03'):
        require([s for k,s in compact if k==board_card]==BOARDS,'board traveler')

    failures=walk(route)
    # Planning combinations, never a released trial schedule.
    matrix=[]
    for order in itertools.permutations('HML'):
        for live in itertools.product('01',repeat=3):
            if '1' not in live:
                continue
            for test,subject in [('T31',str(i+1)) for i,bit in enumerate(live) if bit=='1']+[
                    ('T32','all'),('T33','reference'),('T33','pilot'),('T33','trunk'),('T33','segmented return')]:
                matrix.append(dict(synthetic_order=''.join(order),active_mask=''.join(live),test=test,
                                   target=subject,phase_bins=48,stale_and_fresh='both',status='HOLD'))
    table('LossCases',matrix)
    for name,content in OUTPUT.items():
        path=HERE/name
        if options.write:
            path.write_bytes(content)
        else:
            require(path.read_bytes()==content,'missing or stale '+name)
    if not options.write:
        pdf=HERE/'Bench.pdf'
        require(pdf.read_bytes().startswith(b'%PDF-') and digest(pdf)==(HERE/'Bench.sha256').read_text().split()[0],'Bench.pdf mismatch')
    if options.pdf:
        import subprocess
        pages=subprocess.check_output(['pdftotext','-layout',str(HERE/'Bench.pdf'),'-']).decode().split('\f')
        require(len(pages)==54 and not pages[-1].strip(),'page count')
        for page in pages[:-1]:
            require('HOLD' in page,'unmarked page')
        for name in ('Steps','Tests'):
            for entry in csv.DictReader(io.StringIO(OUTPUT[name+'.csv'].decode())):
                page=' '.join(pages[int(entry['page'])-1].split())
                require(entry['id'] in page and entry['title'] in page,'printed record '+entry['id'])
    print(f'BT01 | {len(steps)} sheets | {len(tests)} cards | {len(route)} simulated visits | {len(matrix)} loss groups | {failures} rejected desk cases')
    print('HOLD | 0 units | 0 J | no release | no actual measurements or signatures')
    if options.check_release:
        raise SystemExit('BLOCKED: no physical permissions, qualified settings or fixture bounds')


if __name__=='__main__':
    main()
