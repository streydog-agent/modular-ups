"""Independent PK01 desk reconstruction. No generator imports, equipment or authority."""
from collections import Counter, defaultdict
import csv
from decimal import Decimal as D, ROUND_CEILING, ROUND_HALF_UP
from hashlib import file_digest
from io import StringIO
from itertools import combinations, permutations
from pathlib import Path
import re
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PUR = 'manufacturing/purchasing/'
PC = 'manufacturing/pcba/'
BT = 'manufacturing/build-test/'
HA = 'manufacturing/harnesses/'
I1 = 'consolidation/interfaces/'
FW = 'firmware/kit/'
ST = ('S01','S02','S03')
BOARD = {'Power':'R1','Control':'R1','Supervisor':'R0','ClockHead':'S18-front','Carrier':'I1','Tail':'L3.2'}
SCENARIOS = {'instrument':(36,'260.15'),'prototype':(472,'7753.09'),'kit':(808,'32365.03'),'spares':(15,'123.56')}


def check(condition, reason):
    if not condition:
        raise ValueError('STOP: ' + reason)


def digest(p):
    with p.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def unique(rows, key):
    result = {row[key]: row for row in rows}
    check(len(rows) == len(result) and '' not in result, 'missing or duplicate ' + key)
    return result


def read(f):
    with f.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    check(all(None not in r and None not in r.values() for r in rows), 'CSV shape ' + str(f))
    return rows


def checked_csv(rel, header, data, output):
    buf = StringIO()
    w = csv.writer(buf, lineterminator='\n')
    fields = header.split()
    w.writerow(fields)
    for row in data:
        check(len(row) == len(fields), 'bad output columns ' + rel)
        w.writerow(row)
    if output:
        dest = output/rel
        dest.parent.mkdir(exist_ok=True, parents=True)
        with dest.open('xb') as f:
            f.write(buf.getvalue().encode())
    else:
        check(buf.getvalue().encode() == (HERE/rel).read_bytes(), 'review evidence changed ' + rel)


def blank(rel, head, rows, extra, output):
    checked_csv('forms/'+rel, head+' '+extra+' status',
                [list(row)+['']*len(extra.split())+['HOLD'] for row in rows], output)


def reconstruct(root, output):
    # Start with installed sites. Independently total each scenario, not the published summaries.
    allocations = unique(read(root/PUR/'Allocation.csv'), 'id')
    check({k for k,v in allocations.items() if v['scope']=='Gap'} ==
          {k for k,v in allocations.items() if v['ref'] in ('C501','M3501')} and len(allocations)==1799, 'gap ledger')
    sites = {k:v for k,v in allocations.items() if v['scope']=='Product'}
    lines = unique(read(root/PUR/'Order.csv'), 'line')
    check(len(lines)==808 and len(sites)==1797, 'kit scope')
    receipts = unique(read(root/BT/'forms/Receipt.csv'), 'allocation_id')
    check(receipts.keys()==sites.keys(), 'receipt scope')
    sources = [('I.',I1+'Parts.csv','Ref','Compact_qty','Single_qty'),
               ('W.',HA+'Parts.csv','Ref','Compact_qty','Single_qty'),
               ('M.','manufacturing/mechanical/Order.csv','id','compact_qty','per_source'),
               ('','manufacturing/custom-parts/Order.csv','id','compact_qty','per_source')]
    for prefix,src,ref,qty,per in sources:
        for r in read(root/src):
            if D(r[qty])>0:
                v=sites[prefix+r[ref]]
                check(D(v['kit'])==D(r[qty]) and D(v['prototype'])==D(r[per]), src+' '+r[ref])
    grouped=defaultdict(list)
    for key,r in sites.items():
        check(D(r['kit'])==D(r['prototype'])*3+D(r['common'])>0, key+' multiplier')
        check(r['release_qty']==r['expansion_active']=='0' and r['status']=='HOLD', key+' population')
        for k in ('source','drawing'):
            if r[k]:
                check((root/r[k]).is_file() and (root/r[k]).resolve().is_relative_to(root), key+' '+k)
        row=receipts[key]
        check((row['order_line'],row['review_rev'],row['ref'],row['unit'],D(row['kit_plan']))==
              (r['line'],r['revision'],r['ref'],r['unit'],D(r['kit'])) and row['status']=='HOLD'
              and not any(list(row.values())[7:-1]), key+' receipt')
        grouped[r['line']].append(r)
    check(grouped.keys()==lines.keys(), 'all order demands')
    suppliers=unique(read(HERE/'PacketStops.csv'),'packet')
    packets=[]
    for f in sorted((root/PUR/'Packets').glob('*.csv')):
        packet=unique(read(f),'line')
        check(packet.keys()=={k for k,v in lines.items() if v['packet']==f.stem}, f.name)
        for k,row in packet.items():
            check(all(row[key]==v for key,v in lines[k].items() if key in row and key not in ('availability','lead_days')) and
                  not any(list(row.values())[23:-2]), k+' response')
        packets.append(f.stem)
    check(set(packets)==suppliers.keys() and len(packets)==14,'packet scope')
    scenario_data=[]
    balances=[]
    equipment=unique(read(root/PUR/'Bench.csv'),'id')
    for variant,(count,price) in SCENARIOS.items():
        buckets=defaultdict(Counter)
        for key,line in lines.items():
            check(line['release_qty']==line['expansion_active']=='0' and line['status']=='HOLD'
                  and line['quote_status']=='NOT REQUESTED' and line['approved_substitute']=='NONE', key+' approval')
            check(sorted(line['sites'].split())==sorted(r['id'] for r in grouped[key]),key+' repeated site')
            members=[r for r in grouped[key] if D(r[variant])>0]
            demand=sum((D(r[variant]) for r in members),D(0))
            increment=D(1000 if line['unit']=='mm' else 1)
            stock=(demand/increment).to_integral_value(rounding=ROUND_CEILING)*increment
            rate=max((D(r['plan_USD']) for r in members),default=D(0))
            cost=(stock*rate).quantize(D('.01'),rounding=ROUND_HALF_UP)
            check([demand,stock,cost]==[D(line[variant+'_'+suffix]) for suffix in ('required','plan','USD')]
                  and (not demand or rate==D(line[variant+'_unit_USD'])),key+' '+variant+' price')
            if not demand:
                continue
            b=buckets[line['packet']]
            b['lines']+=1
            b[line['unit']]+=demand
            b['stock_'+line['unit']]+=stock
            b['cost']+=cost
            if stock>demand:
                balances.append([variant,key,line['unit'],demand,stock,stock-demand,0])
        check(sum(b['cost'] for b in buckets.values())==D(price) and
              sum(b['lines'] for b in buckets.values())==count,variant+' totals')
        for name in packets:
            b=buckets[name]
            scenario_data.append([variant,name,b['lines'],b['ea'],b['mm'],b['stock_mm'],b['cost'],
                                  suppliers[name]['owner'],'none','none',0,'HOLD'])
    checked_csv('Packets.csv','scenario packet lines design_units wire_mm stock_mm model_USD owner lot serials release_qty status',
                scenario_data,output)
    blank('Stock.csv','scenario line unit installed_demand modeled_stock modeled_residue release_qty',balances,
          'lot approval_ref trace received recorded_cut rejects returned left variance disposition witness',output)
    for k in ('H08-T','TEST-C','TEST-R','TEST-T'):
        check(D(equipment[k]['instrument'])==0,'reassess R0 support '+k)
    check(sum(D(r['instrument_USD'] or 0) for r in equipment.values())==D('6001.85') and
          sum(D(equipment[k]['model_USD']) for k in ('TEST-T','TEST-R'))==3600,'R0 sensitivity')
    for key in ('I.INV90001','P.Power.C502','P.Power.R580','P.Control.R501','M.SH-LF-02',
                'W.H01-P','W.H01-N','CP-L501','I.U2501','I.PCB2501'):
        check(key in sites, 'required '+key)
    check(lines[sites['I.INV90001']['line']]['candidate']=='NTS-450-148US' and
          not any(r['ref']=='C503' or 'NTS-1700' in r['candidate'] for r in sites.values()),'mixed study')
    print('Four P01 cases reconstructed. USD 260.15 / 7753.09 / 32365.03 / 123.56, 14 packets blocked.')
    return sites,equipment


def boards(root,sites,equipment):
    inventory=unique(read(root/PC/'Inventory.csv'),'board')
    check({k:v['rev'] for k,v in inventory.items()}==BOARD,'board revisions')
    required_dnp={'Control':'JP602 R535 R546 R8405 R8408','Supervisor':'R2627 R2628 R3120 R3121 R3122 R3123 R3220 R3221 R3222 R3223',
                  'Carrier':'R2504'}
    omissions={}
    fits=Counter()
    pads={}
    paste=0
    for board,revision in BOARD.items():
        folder=root/PC/'HOLD'/board
        asm=unique(read(folder/'Assembly.csv'),'reference')
        data=read(folder/'Pads.csv')
        pos=ST if board in ('Power','Control') else ('Head',)
        bare='I.PCB2501' if board=='Carrier' else 'Fab.'+board
        check(sites[bare]['revision']==revision and int(sites[bare]['kit'])==len(pos),'bare '+board)
        dnp={r for r,v in asm.items() if v['status']=='DNP'}
        check(dnp==set(required_dnp.get(board,'').split()), board+' DNP')
        check(sum(int(r['count']) for r in read(folder/'Drill.csv'))==int(inventory[board]['drill_hits']),board+' drills')
        for ref,v in asm.items():
            key='I.U2501' if board=='Carrier' and ref=='U2501' else 'P.'+board+'.'+ref
            if v['status']=='FIT':
                check(sites[key]['revision']==revision and int(sites[key]['kit'])==len(pos)
                      and int(sites[key]['instrument'])==(board=='Supervisor')
                      and sites[key]['candidate']==v['candidate'],key+' placement')
                fits[v['operation']]+=len(pos)
            else:
                check(key not in sites, key+' unwanted fit')
        for r in data:
            if r['pin']:
                pads[board,r['ref'],r['pin']]=r['net'].lstrip('/')
        # Check actual X2 paste flashes at each omitted land, in the raw Gerber coordinate frame.
        for side in ('F','B'):
            text=(folder/'cam'/f'{board}-{side}_Paste.gbr').read_text()
            flashes=re.findall(r'^X(-?\d+)Y(-?\d+)D03\*$',text,re.M)
            check('%FSLAX46Y46*%' in text and len(flashes)==text.count('D03*'),board+' paste format')
            paste+=len(flashes)
            for r in data:
                if r['ref'] in dnp and r['copper_face']==side:
                    xy=tuple(str(int(D(r[k])*1000000)) for k in ('PosX','PosY'))
                    check(xy not in flashes,board+' paste '+r['ref'])
                    for location in pos:
                        omissions.setdefault((location,board,r['ref']),{})[r['pin']]=r['net'].lstrip('/')
    check(paste==1986 and fits=={'SMT':1233,'HAND':16} and len(omissions)==26,'stencil or placement')
    check(int(equipment['ASSY-SMT']['kit'])==fits['SMT'] and int(equipment['ASSY-THT']['kit'])==fits['HAND'],'labor')
    for board,ref,pins in [('Power','C502','CAP_P PGND'),('Control','R501','LV_FAST CSB1 CSA1 L_IN'),
                           ('Control','R8210','LV_FAST TRIP_P'),('Control','R8211','L_IN TRIP_N'),
                           ('Power','D503','LEG_H HV_LOCAL LEG_H'),('Power','D504','HV_LOCAL OUT_AN HV_LOCAL'),
                           ('Control','JP602','PWM_DRV EN_PWM'),('Carrier','R2504','EN_Q_N BUS_RET')]:
        check(all(pads[board,ref,str(i)]==n for i,n in enumerate(pins.split(),1)),ref+' polarity')
    check(pads['Power','R580','1']=='HV_LOCAL' and pads['Power','R580','4']=='CAP_P','R580 split')
    for r in read(root/I1/'Pins.csv'):
        if r['Kind']=='DNP':
            for p in ST if r['Scope']=='station' else ('Head',):
                net=omissions.setdefault((p,r['Assembly'],r['Ref']),{})
                check(net.setdefault(r['Pin'],r['Net'])==r['Net'],'I1 pin collision')
    check(len(omissions)==61 and omissions['Head','Brake','R5016']=={'1':'BR_DRV','2':'BR_GATE'}
          and len(omissions['Head','Inverter','U90067'])==3,'missing DNP')
    check(all(omissions[s,'Front','JP401']=={'1':'LV_IN','2':'BOOST_IN'} for s in ST),'JP401')
    # The original 580ca4e candidate predates the two corrective ledgers.
    identity=root/'CANDIDATE.txt'
    ledgers=['manufacturing/package/Omissions.csv', 'manufacturing/package/AdditionalDNP.csv']
    successor = identity.exists() and identity.read_text().splitlines()[1]!='580ca4e58b621b1cb7c9e15e017828bc7f76909f'
    if successor or any((root/name).exists() for name in ledgers) or 'AdditionalDNP.csv' in (root/'BUILD_PACKAGE.md').read_text():
        rows=read(root/'manufacturing/package/Omissions.csv')+read(root/'manufacturing/package/AdditionalDNP.csv')
        check(len(rows)==61 and {(r['position'],r['assembly'],r['reference']) for r in rows}==omissions.keys(),'ledger identity')
        for r in rows:
            pins=omissions[r['position'],r['assembly'],r['reference']]
            check({k:v.lstrip('/') for k,v in (p.split('=') for p in r['terminals'].split(' | '))}==pins
                  and r['status']=='HOLD' and r['release_qty']=='0' and not any(list(r.values())[11:]),'ledger '+r['check_id'])
    devices=read(root/FW/'Devices.csv')
    check(len(devices)==7 and Counter(d['device'] for d in devices)=={'U701':3,'U1802':3,'U2202':1},'device count')
    for d in devices:
        name=d['device']
        file={'U701':'U701-HOLD-1.1.bin','U2202':'U2202-HOLD-1.1.bin','U1802':'phase_hold.v'}[name]
        check(d['program_or_source']==file and d['sha256']==digest(root/FW/file) and d['count']=='3'
              and d['approved_stage']=='NONE' and d['authorized_W']=='0' and d['readback']=='MISSING',file)
    print('Ten boards. 1233 SMT + 16 hand operations. 1986 unique-design paste flashes. 61 exclusions. Seven inhibited records.')
    return pads


TAIL = [
    ('B0228','J107.S1','J1301.1','CANH'),
    ('B0230','J107.S2','J1301.2','CANL'),
    ('B0236','J107.S7','J1302.1','HEALTH_F_B'),
    ('B0238','J107.S8','J1302.2','HEALTH_R'),
    ('B0240','J107.S9','J1303.1','DOCK_F_B'),
    ('B0242','J107.S10','J1303.2','DOCK_R'),
    ('B0244','J1803.2','J1806.1','CLK_A'),
    ('B0245','J1803.3','J1806.2','CLK_B'),
]
WITNESS='lot serial trial G05_decision fixture_rev signed_limit_ref meter_id reading unit expanded_U trace_sha256 witness deviation'


def tail(root, wires, pads, output):
    # This map is for a proposed separate loose coupon only. Never bridge an active seam.
    pins=[]
    term=unique(read(root/HA/'Tail.csv'),'Jack')
    for n,(span,entry,exit_,net) in enumerate(TAIL):
        r=wires[span]
        jack,pin=exit_.split('.')
        expect='Tail.'+entry if n<6 else 'S03.Control.J1802.'+entry[-1]
        check((r['From'],r['To'],r['Circuit'])==(expect,'Tail.'+exit_,net), span)
        check(term[jack]['Pin'+pin]==pads['Tail',jack,pin]==pads['Tail',term[jack]['Ref'],pin]==net,exit_)
        if n>=6:
            check(pads['Control','J1802',entry[-1]]==net,entry)
        pins.append([span,entry,exit_,net,term[jack]['Ref'],pin])
    blank('TailPins.csv','parent_span logical_entry free_end_id net later_code code_pin',pins,
          'lot serial supplier_drawing cavity_key rear_view mating_view preclose_photo_sha256 G04_decision witness deviation',output)
    entries=[p[1] for p in TAIL]
    exits=[p[2] for p in TAIL]
    target=dict(zip(entries,exits))
    matrix=[(a,b,'identity' if target.get(a)==b else 'isolated')
            for a,b in combinations(entries+exits+['case'],2)]
    blank('TailPairs.csv','end_A end_B expectation',matrix,WITNESS,output)
    # Permute the free ends while the key and the independent PCB pin map stay fixed.
    # Compare the complete four two-terminal code networks, including forbidden cross readings.
    resistance={frozenset((a,b)):(D(term[a.split('.')[0]]['Min_ohm']),D(term[a.split('.')[0]]['Max_ohm']))
                for a,b in zip(exits[::2],exits[1::2])}
    require_pairs={(a,b) for a,b,s in matrix if s=='identity'}
    indistinguishable=[]
    n_keyed=0
    for perm in permutations(exits):
        observed=set(zip(entries,perm))
        if observed==require_pairs:
            n_keyed+=1
            check(list(perm)==exits,'wrong map accepted')
        if all(resistance.get(frozenset(perm[i:i+2]))==resistance[frozenset(exits[i:i+2])] for i in range(0,8,2)):
            if observed!=require_pairs:
                indistinguishable.append((*perm,'REJECT','HOLD'))
    check(len(indistinguishable)==31 and n_keyed==1 and len(require_pairs)==8,'tail mapping sensitivity')
    checked_csv('TailChallenges.csv',' '.join(entries)+' keyed_result status',indistinguishable,output)
    print('Tail: 40320 permutations. 31 wrong maps preserve all four bands. Only one matches eight keyed loose ends.')


def jaws(root, wires, output):
    # Independent topology at 25 C, excluding fixture, contact and lead contributions.
    values={frozenset(pair.split()):tuple(D(x) for x in interval.split()) for pair,interval in [
        ('K SENSE','9880.2 10079.8'),('V SENSE','19800 20200'),('J FORCE','9880.2 10079.8'),
        ('K V','29680.2 30279.8'),('TH TL','19870.02 20089.98')]}
    records=read(root/HA/'PodTests.csv')
    pod=unique(read(root/HA/'Pod.csv'),'ID')
    extra=[]
    identity=[]
    for station in ST:
        for pole,connector in [('P','J90004'),('N','J90005')]:
            clip=station+'-'+pole
            available={frozenset((r['PointA'],r['PointB'])):(r['Min_ohm'],r['Max_ohm'])
                       for r in records if r['Clip']==clip}
            check(len(available)==10 and values.keys()<=available.keys(),clip+' checks')
            for a,b in combinations('FORCE SENSE J K V TH TL'.split(),2):
                p=frozenset([a,b])
                if p in values:
                    check(tuple(map(D,available[p]))==values[p],clip+' '+a+' '+b)
                elif p in available:
                    check(available[p]==('open','open'),clip+' expected open')
                else:
                    extra.append([clip,a,b,'isolated'])
            for n,leg in enumerate(('TH','TL'),4):
                part=pod[clip+'-'+leg]
                span=station+'-CL'+pole+str(n)
                check((part['Stock'],part['End1'],part['End2'])==('H01-RT','B_'+leg[1],leg) and
                      wires[span]['To']==station+'.'+connector+'.'+str(n),span+' temperature leg')
                identity.append([clip,span,part['ID'],part['End1'],leg,wires[span]['To'],'4.99k 0.1%'])
    check(len(extra)==66,'jaw coverage')
    blank('JawPairs.csv','clip end_A end_B expectation',extra,WITNESS,output)
    blank('JawIdentity.csv','clip span protector bead_lead core free_end_id nominal',identity,
          'lot serial independent_part_cert key_view before_photo_sha256 G04_decision G05_separate_lead_record witness deviation',output)
    print('Jaw: 60 existing + 66 missing pair fields for six seven-node networks. 12 separate lead witnesses.')


def harness(root,sites,pads,output):
    wires=unique(read(root/HA/'Connections.csv'),'Span')
    loom=unique(read(root/BT/'forms/Loom.csv'),'span')
    tests=unique(read(root/HA/'Tests.csv'),'Span')
    no_wire={'B0144','B0148','B0178','B0182','B0212','B0216'}
    check(wires.keys()==loom.keys() and len(wires)==688 and wires.keys()-no_wire==tests.keys(),'span coverage')
    cuts=unique(read(root/HA/'Cuts.csv'),'ID')
    ends=unique(read(root/HA/'Ends.csv'),'ID')
    for span,r in wires.items():
        a=loom[span]
        check((a['from_node'],a['to_node'],a['kind'],a['design_cut_id'])==
              (r['From'],r['To'],r['Evidence'],r['Cut_ID']), span+' loom')
        check(not r['Cut_ID'] or r['Cut_ID'] in cuts,span+' cut')
        if span in no_wire:
            check(r['Evidence']=='series only' and not r['Cut_ID'] and
                  all(span+s not in ends for s in ['-A','-B']),span+' bypass')
            continue
        check((tests[span]['From'],tests[span]['To'])==(r['From'],r['To']),span+' test')
        for suffix,node in [('-A','From'),('-B','To')]:
            if r[node]!='insulated NC':
                check(ends[span+suffix]['Location']==r[node],span+' end')
    for loc in ST:
        for span,a,b in [('B0010','Control.J567.1','Power.J579.1'),('B0011','Control.J566.1','Power.J580.1'),
                         ('B0025','SH-LF-02.R502.2','Control.TP1203.1'),('B0026','SH-LF-02.R502.4','Control.TP1202.1'),
                         ('B0023','SH-LF-02.R8400.2','Control.TP8401.1'),('B0024','SH-LF-02.R8400.4','Control.TP8402.1'),
                         ('T10','SH-LF-02.R8400.3','Q401.2'),('T19','Power.J554.1','K90011.1'),
                         ('T20','K90011.2','J104.2')]:
            link=wires[loc+'-'+span]
            check(link['From']==loc+'.'+a and link['To']==loc+'.'+b,span+' polarity')
    for k in ['H05-30','H03-26']:
        planned=sum(D(r['Target_mm'])*(3 if r['Repeat']=='source' else 1) for r in cuts.values() if r['Stock_ID']==k)
        check(planned==D(sites['W.'+k]['kit']),k+' wire extension')
    cases=defaultdict(dict)
    for row in read(root/HA/'FixtureMatrix.csv'):
        key=frozenset((row['Test_A'],row['Test_B']))
        mat=cases[row['Fixture']]
        check(len(key)==2 and key not in mat and row['Expected'] in ['open','identity'],'pair matrix')
        mat[key]=row['Expected']
    for fx,mat in cases.items():
        terminals=set().union(*mat)
        check(len(terminals)*(len(terminals)-1)==2*len(mat) and 'case' in terminals,fx+' pair coverage')
    check(len(cases)==15 and sum(len(mat) for mat in cases.values())==7566,'loose fixture count')
    tail(root,wires,pads,output)
    jaws(root,wires,output)
    return wires


def route(root,sites,equipment,wires,output):
    rows=read(root/BT/'Route.csv')
    traveler=read(root/BT/'forms/Traveler.csv')
    steps=unique(read(root/BT/'Steps.csv'),'id')
    tests=unique(read(root/BT/'Tests.csv'),'id')
    fixtures=unique(read(root/BT/'Fixtures.csv'),'gate')
    gates=unique(read(HERE/'GateStops.csv'),'gate')
    stops=unique(read(HERE/'Stops.csv'),'card')
    runs=unique(read(root/BT/'forms/Runs.csv'),'test')
    permissions=unique(read(root/'studies/stage-permissions/Evidence.csv'),'ID')
    check(len(rows)==len(traveler)==138 and len(fixtures)==len(gates)==17 and len(steps)==len(stops)==20 and
          len(tests)==len(runs)==45,'BT01 size')
    check(not read(root/'studies/stage-permissions/Decision.csv'),'unexpected decision')
    signoff=read(root/'engineering/Signoff.csv')
    check([s['decision'] for s in signoff]==['PENDING']+['HOLD']*5 and
          all(not s['reviewer'] and s['ceiling_now'].startswith('0 ') for s in signoff),'stage decision')
    for g,f in fixtures.items():
        check(f['status']=='HOLD' and f['permitted_J']=='0' and set(f['bench'].split())<=equipment.keys()
              and all(f[k]==v for k,v in permissions[g].items()),g+' fixture')
    for card,s in steps.items():
        check(set(s['bench'].split())<=equipment.keys() and set(s['allocation_ids'].split())<=sites.keys()
              and set(s['span_examples'].split())<=wires.keys() and int(s['page'])==int(card[1:])+7
              and (root/stops[card]['lookup']).is_file() and s['status']=='HOLD',card+' IDs')
    test_gates=[g for g,n in enumerate([8,6,5,4,1,6,4,1,1,3,2,2,2],5) for _ in range(n)]
    for i,num in enumerate(test_gates,1):
        t=f'T{i:02}'
        r=tests[t]
        g=f'G{num:02}'
        check(r['gate']==r['fixture']==runs[t]['gate']==g and r['status']==gates[g]['status'] and
              r['permitted_J']=='0' and r['prerequisite']==fixtures[g]['prerequisite'] and
              (root/r['basis']).is_file() and r['criterion'] and r['stop'] and
              runs[t]['status']=='HOLD' and not any(list(runs[t].values())[2:-1]),t+' record')
    # Reconstruct assembly visits independently of the supplied simulation.
    expected=['#58 scope','#58 evidence']+['A01']*2+['A02']*2+['A03']*2+['A01','A01','A04']
    test=lambda a,b: [f'T{i:02}' for i in range(a,b+1)]
    lot=['A01','A01','A02','A03']
    review=['reconcile #25 changes']
    expected+=test(1,8)+lot+review+test(9,14)+lot+['A04']+test(1,2)
    expected+=[f'A{i:02}' for i in range(5,12)]+review+test(15,19)+lot+review+test(20,24)
    expected+=['A01']*2+['A02']*10+['A03']*10+['A04']+test(1,3)
    expected+=[f'A{i:02}' for i in range(5,12) for _ in ST]+[f'A{i:02}' for i in range(12,21)]
    expected+=review+test(25,35)+['T36']*3+test(37,39)+test(42,45)
    check([r['card'] for r in rows]==expected,'unsafe order or mixed route')
    names=[s+'.'+b for s in ST for b in ('Power','Control')]+['Head.Supervisor','Head.ClockHead','Head.Carrier','Tail.Tail']
    check([r['subject'] for r in rows[62:82]]==names*2 and
          [r['subject'] for r in rows[86:107]]==list(ST)*7 and
          [r['subject'] for r in rows[128:131]]==list(ST),'missing or duplicated position')
    visits=[]
    for i,(r,v) in enumerate(zip(rows,traveler),1):
        card=r['card']
        g=r['gate']
        path=r['record']
        check(r['seq']==f'{i:03}' and all(r[k]==v[k] for k in ('seq','card','gate','population','subject','status'))
              and r['status']=='HOLD' and path==v['record_path'] and not any(list(v.values())[6:-1]),'BT row '+str(i))
        if card in tests:
            t=tests[card]
            check(t['gate']==g and t['record'].replace('seq-',f'{i:03}-')==path,card+' trial index')
            page=t['page']
            lookup=t['basis']
            record='Runs.csv '+card+' / TraceIndex.csv'
            issue=gates[g]['intervention']
        else:
            check(g==('G01' if i==1 else 'G02' if i==2 else 'G03' if i in (3,9,20,31,51,61) else 'G04'),'gate '+str(i))
            lookup=stops[card]['lookup'] if card in steps else 'studies/inert-evidence/Matrix.csv' if i<3 else 'engineering/Signoff.csv'
            record='Traveler.csv '+r['seq']
            page=steps[card]['page'] if card in steps else ''
            issue=stops[card]['intervention'] if card in steps else gates[g]['intervention']
        visits.append([r['seq'],r['population'],r['subject'],card,page,g,fixtures[g]['bench'],lookup,record,path,issue,'HOLD'])
    check(len({r['record'] for r in rows})==138,'record collision')
    checked_csv('Visits.csv','seq population subject card BT01_page gate fixture_bench_ids lookup blank_form index_pattern review_stop status',visits,output)
    boundary=[
        ('003','005 007 016 019','Supervisor R0 only','No source mask. T05 separate programming authority. T08 head channels only.'),
        ('006','006 008 015 017 018 019','Separate source metrology coupon','Missing mask. No M05 or attached bank. No R0 substitution.'),
        ('009','012 013 014','Loose instrument-support coupons','Repeat per loose article and test. No active electronics.'),
        ('020','025-030','Non-switching article','Fresh interlock coupon and G05 review. No conversion.'),
        ('031','038-050','Changed single','Fresh G06 proof. No use of the instrument serial.'),
        ('036','036 037','Separate loose single-source coupons','Require their own G03 and G04 before 036.'),
        ('051','056-059','Specialist fault article','G06 and G07 evidence plus separate fault-cell decisions.'),
        ('061','061-083 087-117','Distinct compact lot after G09','No replication by inheritance. Repeat G03 and G04 per serial.'),
        ('084','084 085 086','Separate loose compact coupons','Require their own G03 and G04 before 084.'),
        ('118','118-138','Replicated compact configuration','Repeat all applicable lower proofs before G10. Separate decisions through G17.')]
    blank('Articles.csv','stop_before related_steps proposed_scope evidence_needed',boundary,
          'archive_sha256 article_id serial lot mask_hash fixture_revision G03_ref G04_ref lower_gate_records independent_decision next_gate decision_ref witness discrepancy',output)
    print('138 blocked paper visits. 45 test records. T40/T41 excluded. Ten explicit article boundaries.')


def mechanical(root):
    roles=read(root/'compact-kit/Roles.csv')
    physical=Counter(r['order_id'] for r in roles if r['scope']=='order occurrence')
    nominal={r['id']:int(r['compact_qty']) for r in read(root/'manufacturing/mechanical/Order.csv')}
    check(physical==nominal,'mechanical occurrence rollup')
    for pose,base in [('Packed',(24,6,6)),('Deployed',(0,0,0))]:
        items=read(root/f'compact-kit/{pose}.csv')
        index={(i['unit'],i['key']):i for i in items}
        check(len(index)==len(items)==3459,pose+' occurrence')
        for n in range(3):
            for key,xyz in [('MECH_Boards003',(6,'114.2',9)),('MECH_Control',(8,25,14)),('MECH_Power',(9,107,'88.9'))]:
                row=index[f'Source{n+1}',key]
                check(all(D(row[k])==D(value)+origin+(n*86 if k=='x0' else 0)
                          for k,value,origin in zip(('x0','y0','z0'),xyz,base)),pose+' '+key)
        if pose=='Packed':
            spans=[max(D(i[k+'1']) for i in items)-min(D(i[k+'0']) for i in items) for k in 'xyz']
            check(spans==[314,282,224],'nominal packed span')
        with zipfile.ZipFile(root/f'compact-kit/{pose}.FCStd') as cad:
            check(cad.testzip() is None and 'Document.xml' in cad.namelist(),pose+' FCStd container')
        check((root/f'compact-kit/{pose}.step').stat().st_size>40_000_000,'missing STEP')
    corners=unique(read(root/'studies/kit-tolerances/Case.csv'),'configuration')
    c=corners['Independent outer stack']
    litres=D(c['width'])*D(c['depth'])*D(c['height'])/1_000_000
    check(litres==D('20.068976922') and sum(D(r['margin'])<=0 for r in read(root/'studies/kit-tolerances/Stacks.csv'))==17,'reassess case')
    ie=read(root/'studies/inert-evidence/Matrix.csv')
    check(len(ie)==491 and all(r['decision']=='HOLD' for r in ie),'inert witness scope')
    print('K01: 599 mechanical occurrences, both pose containers, S21 and 86 mm pitch. Adverse',litres,'L. No #58 witness.')


def audit(root=ROOT,output=None):
    for row in read(HERE/'Baseline.csv'):
        check(digest(root/row['path'])==row['sha256'],'change requires new review '+row['path'])
    sites,equipment=reconstruct(root,output)
    pads=boards(root,sites,equipment)
    wires=harness(root,sites,pads,output)
    route(root,sites,equipment,wires,output)
    mechanical(root)
    print('UNSIGNED HOLD. No approvals, no issue of files. 0 units, 0 J.')


if __name__=='__main__':
    audit()
