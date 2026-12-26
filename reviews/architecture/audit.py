"""Offline cross-revision checks for 242982e. No design changes, signatures or hardware."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
import hashlib
import io
from math import atan2, cos, hypot, isclose, sin, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
R1 = 'consolidation/source-integration/'
I1 = 'consolidation/interfaces/'
LIM = 'consolidation/limits/'
TOL = 'studies/kit-tolerances/'
records = {}


def rows(name):
    with (ROOT/name).open() as f:
        data = list(csv.DictReader(f))
    assert data and all(None not in r and None not in r.values() for r in data), name
    if isinstance(name, str):
        records[name] = len(data)
    return data


def output(file, fields, data):
    stream = io.StringIO()
    writer = csv.writer(stream,lineterminator='\n')
    writer.writerow(fields.split())
    writer.writerows(data)
    path = HERE/file
    if args.record:
        path.write_text(stream.getvalue())
    else:
        assert path.read_bytes()==stream.getvalue().encode(),file
    print(file,len(data),'rows')


def bridge():
    groups = rows(HERE/'Concerns.csv')
    trace = defaultdict(list)
    issues = set()
    for g in groups:
        assert g['status']=='HOLD' and all(g.values()) and (ROOT/g['input']).is_file()
        assert set(g['scope'].split()) <= set('ISCX')
        issues.update(int(k[1:]) for k in g['design_issues'].split())
        for code in g['historical_IDs'].split():
            trace[code].append(g)
    assert set([1,2,3,43,59,60,62,63,64,65]+list(range(5,19)))<=issues
    assert len(trace)==121
    out = []
    for name,key,subject in (
        ('verification/issues.csv','ID','Open condition'),
        ('tdr/decisions/Findings.csv','Finding','Issue'),
        ('l31/review/Actions.csv','ID','Hold point'),
        ('l31/review/Verification.csv','ID','Topic or lead'),
        ('l32/checks/Qualification.csv','ID','Owner'),
    ):
        for item in rows(name):
            code=item[key]
            assert code in trace,code
            for g in trace.pop(code):
                out.append([name,code,item[subject],g['ID'],g['scope'],g['input'],g['verify'],'HOLD'])
    assert not trace and len(out)==121
    output('Trace.csv','legacy_source ID subject concern scope candidate_input evidence_issue disposition',out)


def missing():
    parts = rows(R1+'Index.csv')
    board = {r['reference']:r for r in parts}
    assert board['C551']['pins']=='1=BOOST_IN 2=PGND'
    assert board['C551']['value']=='2u2 100V'
    assert '1=ISO_GATE' in board['Q561']['pins'] and '5=BOOST_IN' in board['Q561']['pins']
    assert '5=LV_FAST' in board['Q562']['pins']
    assert 'C501' not in board
    external = {r['Ref']:r for r in rows(I1+'Parts.csv')}
    assert 'C501' not in external and external['JP401']['Kind']=='DNP'
    assert external['M3501']['Kind']=='BOUNDARY' and external['M3501']['Compact_qty']=='0'
    assert not any(r['id']=='M3501' for r in rows('manufacturing/mechanical/Order.csv'))
    segments = {r['Endpoint']:r for r in rows(I1+'Handoff.csv')}
    assert len(segments)==444
    assert not any('C501.' in r[k] for r in rows('manufacturing/harnesses/Connections.csv') for k in ('From','To'))
    nets = {r['Signal']:r['Endpoints'].split() for r in rows(I1+'Signals.csv') if r['Signal'] in ('BLANK_A','BLANK_B','BOOST_IN')}
    assert nets=={'BLANK_A':['S90011.2','U90027.3'],'BLANK_B':['S90012.2','U90027.4'],
                  'BOOST_IN':['JP401.2','J560.1']}
    assert any(r['Ref']=='C501' for r in rows('l32/electrical/population.csv'))
    # Ideal triangular boost ripple and one explicit supply deficit.
    study=[]
    for c in (2.2,472.2):
        for v in (12,24,31.5):
            for f in (67500,90000,100000):
                ripple=v*(1-v/48)/(54.4e-6*f)
                vpp=ripple/(8*f*c*1e-6)
                study.append([c,v,f,round(ripple,7),round(vpp,7),round(1e-6*10/(c*1e-6),7),
                              round(.5*c*1.2e-6*32**2,9),'HOLD'])
    output('Input.csv','nominal_uF post_V clock_Hz triangular_pp_A cap_only_pp_V 10A_deficit_1us_V upper_32V_J release',study)


def split():
    pins = {(p['reference'],p['pin']):p['net'] for p in rows(R1+'Pins.csv') if p['board']=='Power'}
    assert pins['C502','1']==pins['R580','4']==pins['J7825','1']==pins['J7827','1']=='CAP_P'
    assert pins['D503','2']==pins['R580','1']==pins['J7823','1']=='HV_LOCAL'
    assert all(pins[cap,'1']=='HV_LOCAL' and pins[cap,'2']=='PGND'
               for cap in ['C524']+['C'+str(i) for i in range(504,510)])
    cut = next(r for r in rows(R1+'CutBudget.csv') if r['delay_us']=='2' and r['edge_V']=='0.65')
    pickup = float(cut['installed_late_V'])
    edge = float(cut['edge_V'])
    limit = 52.5-edge
    L = 81.6e-6
    result=[]
    for state,uF in [('intact study',557.6),('open nominal',13.21),('open 4.7 sensitivity',4.7)]:
        C=uF*1e-6
        for current in (5,12.6,18.1192,27):
            magnetic=.5*L*current**2
            room=.5*C*(limit**2-pickup**2)
            instant=hypot(pickup,current*sqrt(L/C))
            onset_us=1e6*C*(limit-pickup)/current
            if state=='intact study' and current==27:
                # Independently reproduce the charge-then-release R1 diagnostic bound.
                bound=sqrt((pickup+current*2e-6/C)**2+(L*current**2+1e-6*32**2)/C)+edge
                assert isclose(bound,float(cut['installed_peak_V']),abs_tol=1e-6)
            # A passive ideal boost commutation, with a 31.5 V source retained
            # until t and zero work after t. No applied energy from downstream Cx.
            vp=31.5
            for delay in (0,.25,.5,1,2,5):
                impedance=sqrt(L/C)
                theta=min(delay*1e-6/sqrt(L*C),atan2(current*impedance,pickup-vp))
                v=vp+(pickup-vp)*cos(theta)+current*impedance*sin(theta)
                i=current*cos(theta)-(pickup-vp)/impedance*sin(theta)
                peak=hypot(v,max(0,i)*impedance)
                work=vp*C*(v-pickup)
                assert isclose(.5*C*(peak**2-pickup**2),magnetic+work,abs_tol=1e-14)
                if delay==0:
                    assert isclose(peak,instant)
                if state=='open nominal' and current==27:
                    assert onset_us<.62 and magnetic/room>30 and peak>52.5
                result.append([state,uF,current,delay]+[round(x,7) for x in
                    (pickup,room*1000,magnetic*1000,work*1000,onset_us,v,max(0,i),peak,peak+edge,limit-peak)]+['HOLD'])
    output('Split.csv','state effective_uF initial_A delay_us pickup_V room_mJ winding_mJ post_work_mJ constant_current_edge_budget_us V_at_cut I_at_cut_A ideal_peak_V with_edge_V margin_V status',result)


def challenge():
    r=rows(LIM+'reservoir/Rejection.csv')
    case=next(x for x in r if tuple(x[k] for k in ('C502_uF','trip_V','post_V','crest_A','delay_us'))==
              ('557.6','51','31.5','27','10'))
    verify=31.5+sqrt((sqrt(51**2+2*31.5*27*10/557.6)-31.5)**2+81.6*27**2/557.6)
    assert isclose(float(case['energy_peak_V']),verify,abs_tol=1e-6) and verify>52.5
    eq=max(float(r['C502_100k_equiv_A']) for r in rows(LIM+'reservoir/Harmonics.csv') if r['OR_positive']=='True')
    assert round(eq,2)==11.30
    dc=[float(x['DC_CPL_ratio']) for x in rows(LIM+'reservoir/Stability.csv') if x['slots_OR_positive']=='True']
    assert len(dc)==374 and min(dc)>1
    assert sum(x['exceeds_user_on_step']=='True' for x in rows(LIM+'pack/Steps.csv'))==4
    normal=[x for x in rows(R1+'Window.csv') if 47.78<=float(x['command_V'])<=48.02]
    assert normal and all(float(x['width_V'])<0 for x in normal)
    assert sum(float(x['margin'])<=0 for x in rows(TOL+'Stacks.csv'))==17
    case=next(x for x in rows(TOL+'Case.csv') if x['configuration']=='Independent outer stack')
    high=float(case['width'])*float(case['depth'])*float(case['height'])/1e6
    assert isclose(high,float(case['litres'])) and high>20
    assert {int(r['stations']):int(r['over_15ns']) for r in rows('studies/clock-validation/Budget.csv')}=={1:0,3:0,14:52,16:60}
    mixed=rows('studies/coupled-validation/Mixed.csv')
    assert all(x['release']=='HOLD' for x in mixed)
    print(f'Baseline {verify:.5f} V, {eq:.5f} A, {min(dc):.5f}..{max(dc):.5f} DC ratio')
    print(len(normal),'empty R1 pickup intervals at proposed mean, high K01',high,'L')
    print('Mixed witnesses',len(mixed),'inadequate',sum(x['adequate']=='False' for x in mixed))


if __name__=='__main__':
    if not __debug__: raise RuntimeError('assertions required')
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--record',action='store_true',help='record analysis files here only')
    args=parser.parse_args()
    bridge()
    missing()
    split()
    challenge()
    output('Inputs.csv','file rows sha256',[[name,n,hashlib.sha256((ROOT/name).read_bytes()).hexdigest()]
                                           for name,n in sorted(records.items())])
    print('No approvals. HOLD.')
