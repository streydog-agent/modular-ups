"""IE01 desk packet. Never reads completed records or edits stage decisions."""
from decimal import Decimal as D
from pathlib import Path
import csv, hashlib, io, itertools, math, sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
T = 'studies/kit-tolerances/'
M = 'manufacturing/'
S = 'studies/'
G = 'studies/dock-interface/'
GATE = 'studies/stage-permissions/'
LIMIT = tuple(map(D, ('314.6','282.6','224.6')))
UPSTREAM = [
    'BUILD_PACKAGE.md','reviews/architecture/README.md','engineering/Signoff.csv','engineering/GATES.md',
    'studies/requirements/Matrix.csv','studies/dock-datums/parameters.json','studies/dock-datums/Stacks.csv',
    'studies/source-wiring/Interfaces.csv','studies/source-wiring/Overlay.FCStd',
    'compact-kit/ECN.csv','compact-kit/Packed.csv','compact-kit/Deployed.csv','compact-kit/Roles.csv',
    'compact-kit/Packed.FCStd','compact-kit/Deployed.FCStd','consolidation/interfaces/Envelopes.csv',
    'housings/controller/Assembly.FCStd','housings/source/Assembly.FCStd',
    'l32/mechanical/source/harness.py',M+'mechanical/Inspection.csv', M+'mechanical/Order.csv',
    M+'harnesses/Tail.csv',M+'harnesses/Coils.csv',M+'harnesses/Harness.pdf',
    M+'kit-hardware/Instances.csv',M+'kit-hardware/Drawings.pdf', M+'purchasing/Gaps.csv',
    *[M+u+'/'+f for u in ('source','controller') for f in ('Inspection.csv','Assembly.pdf','Traveler.csv')],
    *[G+f for f in ('Coupon.FCStd','Fixture.pdf','ProofCases.csv','Continuity.csv','Inspection.csv')],
    *[T+f+'.csv' for f in ('Reach','JawApproach','Cable','Case','Redline','Corner','Lift','Coverage')],
    *[GATE+f+'.csv' for f in ('Decision','Sources','Segments','Witness','Evidence','Faults')]]
def read(path):
    with open(ROOT/path, encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def csv_bytes(header,rows):
    stream=io.StringIO()
    out=csv.writer(stream,lineterminator='\n')
    out.writerow(header.split())
    out.writerows(rows)
    return stream.getvalue().encode()
def pin():
    return csv_bytes('file sha256',[(f,digest(ROOT/f)) for f in sorted(UPSTREAM)])

def case(values,uncertainties):
    if len(values)!=3 or len(uncertainties)!=3: raise ValueError('three axes required')
    numbers=tuple(map(D,(*values,*uncertainties)))
    if not all(q.is_finite() and q>0 for q in numbers):raise ValueError('positive readings and uncertainties required')
    upper=tuple(numbers[i]+numbers[i+3] for i in range(3))
    volume=math.prod(upper)/D(1000000)
    return upper, volume, all(a<=b for a,b in zip(upper,LIMIT)) and volume<20

def reach():
    for r in read(T+'Reach.csv'):
        angle=math.radians(float(r['yaw_deg']))
        # Local X8 at Y0 is the POST centre. Jaw origin differs from both pivot and post.
        x=float(r['jaw_x'])+8*math.cos(angle)
        y=float(r['jaw_y'])+8*math.sin(angle)
        yield [r['loom'],r['pole'],r['delta_mm'],r['axis_mm'],r['yaw_deg'],r['jaw_x'],r['jaw_y'],
               round(x,5),round(y,5),11,r['radius_mm'],'HOLD']

def records():
    tables={}
    def sheet(title,heading,rows):
        tables[title+'.csv']=csv_bytes(heading,rows)
    sheet('ReachTargets','loom pole cut_delta_mm axis_mm yaw_deg jaw_x jaw_y post_x post_y post_mid_z radius_model_mm decision',reach())
    register=[]
    def add(gate,scope,trial,detail,rejection):
        register.append([f'IE{len(register)+1:04}',gate,scope,trial,detail,rejection,'HOLD'])
    for owner,count in [('source',3),('controller',1),('mechanical',1)]:
        for n in range(1,count+1):
            for p in read(M+owner+'/Inspection.csv'):
                add('G02',owner+str(n),p['id'],p.get('requirement',p.get('characteristic')),
                    p.get('proposed_limit','Trace dimensions and nonconductive proxy to signed print. No electrical credit.'))
    for seam in ('S1.B–S2.A','S2.B–J107'):
        for r in read(G+'Inspection.csv'):
            add('G02',seam,r['test'],r['acceptance'],'Optical or geometric proxy only. Defer continuity and wear.')
        for row in read(G+'ProofCases.csv'):
            spec=' '.join(k+'='+row[k] for k in ('tail','front_AB','rear_AB','face_seated','captive_lock'))
            add('G02',seam,'Truth table',spec,'No grant. Mechanical flags only. DM-02 '+row['screen'])
        for axis,other in itertools.product(('0','−0.62','+0.62'),repeat=2):
            add('G02',seam,'Float Y'+axis+' Z'+other,'Independent fixed and floating surrogates with signed rear reaction at both extremes',
                'No external load through contacts or rear bottoming. Record diagonal reach.')
        for site in ('F1','F2','R1','R2','SEAT','LOCK'):
            for fault in ('missing','stuck proved'):
                add('G02',seam,site+' '+fault,'Simulated optical proof. Exercise opening order.','Independent rejection before unload. Lock remains trapped.')
        for i in range(8):
            add('G02',seam,'D17.'+str(i+1),'Record free thickness and supported gap','Worst squeeze interval within 15 to 30 percent')
    for r in reach():
        add('G02',r[0]+'.'+r[1],f'Cut {r[2]} mm',f'Jaw yaw {r[4]} deg. Post X{r[7]} Y{r[8]} Z11',
            'No strain or lost travel. Compare actual corridor to approved post family.')
    for n in range(1,4):
        for r in read(T+'JawApproach.csv'):
            add('G02',f'H01-{n}.'+r['pole'],'Entry '+r['half_angle_deg']+' deg',
                'Diameter '+r['diameter_mm']+' at Y'+r['y_shift_mm'],
                'Stop before contact. CAD '+r['screen']+'. No force through a fouled sweep.')
        for pole in 'PN':
            for label in ('keeper trapped','closed freedom','approved smallest post','approved largest post',
                          'opposing post and wall','pivot insulation and slack','boot strain and pull','stowed and recovered'):
                add('G02',f'H01-{n}.'+pole,label,'Signed profile and load. Compare both arms through travel.',
                    'No touch between unmounted inserts, exposed ends, yielding or restraint loss.')
    for label in ('initial','conditioned low','conditioned high','after quarantine and reinspection'):
        add('G02','Entire kit',label,'Audit six full leads and clamps, all I1, all closures. No battery.',
            'Strict gauge on each span plus uncertainty and <20 L. Quarantine deviations.')
    sheet('Matrix','id gate interface trial request screen decision',register)
    # Keep meter requirements outside G01/G02 and preserve both families of clock and CAN termination.
    lines=read(G+'Continuity.csv')
    off=[('MAP',r['alias'],r['function'],r['through'],r['J107'],'HOLD') for r in lines]
    term={('S1','S2'):'R1301',('S7','S8'):'R1302',('S9','S10'):'R1303',('CLK.2','CLK.3'):'R1803'}
    for a,b in itertools.combinations([p['alias'] for p in lines],2):
        off.append(('TAIL',a,b,'isolated row',term.get((a,b),'open'),'HOLD'))
        off.append(('THROUGH',a,b,'no tail, head or local load','open','HOLD'))
    sheet('Deferred','article left right through_or_state required decision',off)
    # Leave the physical records absolutely empty, even if the model changes.
    for key,fields in {
        'Entry':'record decision_ref gate build_permission_ref parent_hashes article serial_set print_revision material_substitution fixture_serial instrument_ids calibration_expiry guard_record witness witness_independence operator site date_UTC approved_force_N approved_gravity_load_N approved_travel_mm approved_seat_mm approved_reach_mm energy_exclusion_ref electrical_J abort_matrix approval_expiry signature_ref',
        'Trace':'record entry_ref matrix_id repeat serials setup_UTC timebase calibration_id environment axes_and_datums measurement unit uncertainty limit_low limit_high observer raw_filename raw_sha256 images deviation_id quarantine_ref retest_ref independent_disposition signature_ref',
        'Dock':'record trace_ref seam gap_mm step_mm guide_capture_mm nose_mm first_contact_mm min_rear_mm float_Y_mm float_Z_mm rear_reaction_N front_N rear_N F1 F2 R1 R2 seat lock earliest_open_mm unload_mm travel_uncertainty_mm force_uncertainty_N stop_diagonals flags_video_sha256',
        'Clamp':'record trace_ref loom pole geometry_id stop_angle_deg first_touch_deg post_profile post_X_mm post_Y_mm post_Z_mm adjacent_clearance_mm keeper_state insulation_gap_mm flex_reserve_mm OD_mm stowed_R_mm open_R_mm exit_reaction_N anchor_slip_mm sense_isolation_observation',
        'Loaded':'record trace_ref manifest_sha256 total_mass_kg centre_of_mass strap_state conditioning soak_time humidity temp_C repeat X_mm Y_mm Z_mm UX_mm UY_mm UZ_mm X_upper Y_upper Z_upper litres_upper gauge_serial instrument_id all_contents_accounted deviations_ref',
        'Seal':'record trace_ref site free_mm free_U_mm gap_mm gap_U_mm squeeze_low_pct squeeze_high_pct discontinuity_ref',
        'Custody':'record trial_id severity description serial_set caught_UTC secured_by location retained_raw_sha256 design_owner change_id independent_disposition reentry_decision repeat_ids reviewer signature_ref',
        'Continuity':'record separate_gate_ref separate_article serial instrument calibration circuit_ref source_ledger_ref stimulus_limit uncertainty phase pair reading units expected raw_sha256 independent_disposition signature_ref'
    }.items():sheet('cards/'+key,fields,[])
    return tables

def check():
    if pin()!=(HERE/'Inputs.csv').read_bytes():raise SystemExit('Changed baseline. Re-review mandatory.')
    for path,data in records().items():
        if (HERE/path).read_bytes()!=data:raise SystemExit('Changed scope, challenge or template: '+path)
    if {p.name for p in (HERE/'cards').glob('*')}!={Path(k).name for k in records() if k.startswith('cards/')}:
        raise SystemExit('Keep evidence out of blank card directory.')
    files={p.relative_to(HERE).as_posix() for p in HERE.rglob('*') if p.is_file() and
           p.name!='Payload.csv' and '__pycache__' not in p.parts}
    signed=read(HERE/'Payload.csv')
    if files!={p['file'] for p in signed} or not all(digest(HERE/p['file'])==p['sha256'] for p in signed):
        raise SystemExit('Missing or changed IE01 payload')
    if len(list(reach()))!=18 or len(read(HERE/'Deferred.csv'))!=400:raise ValueError('mapping')
    for xyz,u,expected in [(('314.5','282.5','224.5'),'.1',True),
                           (('314.6','282.6','224.6'),'.01',False),
                           (('315','280','220'),'.1',False),
                           (('314.8','282.9','225.35'),'.1',False)]:
        if case(xyz,[u]*3)[2]!=expected:raise ValueError('gauge')
    for bad in ('NaN','Infinity','0','-0.01',''):
        try:case(LIMIT,[bad]*3)
        except (ValueError,ArithmeticError):continue
        raise ValueError('bad uncertainty accepted')
    print('IE01 ·',len(read(HERE/'Matrix.csv')),'planned trials · 0 observations · 0 signatures · HOLD')

if __name__=='__main__':
    if sys.argv[1:]==['--derive']:
        if pin()!=(HERE/'Inputs.csv').read_bytes():raise SystemExit('baseline drift')
        for path,data in records().items():
            f=HERE/path
            if path.startswith('cards/') and f.exists() and f.read_bytes()!=data:raise SystemExit('Refuse to overwrite '+path)
            f.write_bytes(data)
    elif len(sys.argv)==8 and sys.argv[1]=='--case':
        dims,litres,ok=case(sys.argv[2:5],sys.argv[5:8])
        print('Upper mm',*dims,'L',litres,'within dimensional screen' if ok else 'REJECT','/ HOLD')
    elif not sys.argv[1:]:check()
    else:raise SystemExit('usage: plan.py [--case X Y Z UX UY UZ | --derive]')
