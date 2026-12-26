"""Offline K01 audit. Never overwrites evidence unless --record is specified."""
from pathlib import Path
from collections import Counter
import csv,hashlib,subprocess,sys,re,zipfile,xml.etree.ElementTree as ET
D=Path(__file__).resolve().parent;R=D.parent;T=R/'studies/kit-tolerances'
M=R/'manufacturing/kit-hardware';B=R/'manufacturing/mechanical'
sys.path.insert(0,str(B))
import bom
def read(p):
    with open(p) as f:
        data=list(csv.DictReader(f))
    for row in data:assert None not in row and None not in row.values(),(p,row)
    return data
def inputs():
    master=['housings/'+a+'/'+b for a in ('source','controller') for b in ('Assembly.FCStd','Inventory.csv','Parts.csv')]
    master+=['manufacturing/'+a+'/Instances.csv' for a in ('source','controller')]
    for prefix,members in [('l32/mechanical/source','base.py dock.py head.py case.py layout.py inverter.py bank.py harness.py packing_check.py'),
        ('consolidation/interfaces','Envelopes.csv Assemblies.csv Parts.csv Carrier/Installed.step Carrier/Installed.csv'),
        ('consolidation/source-integration','Index.csv Pins.csv Control/Control.kicad_pcb Power/Power.kicad_pcb'),
        ('studies/source-floorplan','models.py Added.csv Additions.FCStd KiCad3D.csv'),
        ('studies/dock-datums','prints.py core.py Stacks.csv parameters.json'),
        ('studies/source-wiring','loom.py'),('manufacturing/harnesses','Cuts.csv'),
        ('consolidation/tail','Tail.FCStd')]:
        master.extend(prefix+'/'+b for b in members.split())
    return sorted(master)
def digest(rel):
    p=R/rel
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return rel,str(p.stat().st_size),h.hexdigest()
def hashfile(record):
    rows=[digest(p) for p in inputs()]
    p=D/'Inputs.csv'
    if record:
        with open(p,'w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['path','bytes','sha256']);w.writerows(rows)
    assert rows==[tuple(r.values()) for r in read(p)],'upstream changed, identify and retest before recording'
    print(len(rows),'matching upstream inputs')
def pose(name):
    registry=read(D/(name+'.csv'))
    index={(r['unit'],r['key']):r for r in registry}
    assert len(index)==len(registry)==3459
    assert all(r['release']=='HOLD' and int(r['solids'])>0 for r in registry)
    with zipfile.ZipFile(D/(name+'.FCStd')) as z:
        assert z.testzip() is None
        groups=ET.fromstring(z.read('Document.xml')).find('Objects')
        assert sum(p.get('type')=='Part::Feature' for p in groups)==92
    audit=read(D/(name+'Audit.csv'))[0]
    assert int(audit['objects'])==len(registry)
    assert int(audit['pairs'])==len(registry)*(len(registry)-1)//2
    assert int(audit['narrow'])==sum(int(p['candidates']) for p in read(D/(name+'Pairs.csv')))
    assert audit['hits']=='0' and int(audit['boards'])==10 and audit['release']=='HOLD'
    assert not read(D/(name+'Clashes.csv'))
    saved=read(D/(name+'Reopen.csv'))[0]
    assert saved['FCStd_solids']==saved['STEP_solids']==str(sum(int(r['solids']) for r in registry))=='9801'
    assert saved['valid']=='PASS' and saved['release']=='HOLD'
    assert abs(float(saved['FCStd_mm3'])-float(saved['STEP_mm3']))<.01
    step=D/(name+'.step')
    assert 1e6<step.stat().st_size<90e6 and b'END-ISO-10303-21' in step.read_bytes()[-64:]
    if name=='Packed':
        assert [float(saved[k]) for k in ('x0','y0','z0','x1','y1','z1')]==[0,0,0,314,282,224]
        for key,x,y in [('K060',38,187),('K061',38,235),('Ledge2',304,176),('Ledge3',304,229)]:
            r=index['Chest',key];assert (float(r['x0']),float(r['y0']))==(x,y)
    source={p['object'] for p in read(R/'housings/source/Inventory.csv')}-{'MECH_Control115','MECH_Control294','MECH_Power062'}
    head={p['object'] for p in read(R/'housings/controller/Inventory.csv')}-{'MECH_Reserved003'}
    head.update('I1_'+p['Feature'] for p in read(R/'consolidation/interfaces/Carrier/Installed.csv'))
    assert {k for u,k in index if u=='Head'}==head
    source.update(['R1_R501','R1_Control_Lands','R1_Power_Lands'])
    source.update('R1_'+p['ref'] for p in read(R/'studies/source-floorplan/Added.csv'))
    boards=read(D/(name+'Boards.csv'))
    assert len(boards)==3*347 and all(r['rigid_copy']=='PASS' for r in boards)
    ref={(r['board'],r['ref']) for r in read(R/'studies/source-floorplan/KiCad3D.csv')}
    for j in range(3):
        u='Source'+str(j+1)
        assert {k for a,k in index if a==u and not k.startswith('W01_')}==source
        assert sum(1 for a,k in index if a==u and k.startswith('W01_'))==35
        assert {(p['board'],p['ref']) for p in boards if p['unit']==u}==ref
        block=index[u,'MECH_Boards003']
        t=(24,6,6) if name=='Packed' else (0,0,0)
        assert [round(float(block[k])-t[i],5) for i,k in enumerate(('x0','y0','z0'))]==[6+86*j,114.2,9]
        assert index[u,'MECH_Power']['title'].startswith('Laminate')
        assert index[u,'MECH_Control']['title'].startswith('Laminate')
    for unit,key in [('Tail','Item020'),('Head','MECH_Supervisor'),('Head','MECH_S021'),('Head','I1_Carrier')]:
        assert (unit,key) in index
    assert not any(r['key'].startswith('TOOL_') for r in registry)
    assert sum(k=='Item020' and v['deck']=='Board' for (u,k),v in index.items())==1
    print(name,len(registry),'occurrences,',saved['STEP_solids'],'solids,',audit['narrow'],'candidate pairs')
    return index
def pdf(path,n):
    text=subprocess.check_output(['pdftotext','-layout',str(path),'-']).decode()
    pages=text.rstrip().split('\f')
    assert len(pages)==n,(path,len(pages))
    assert all('K01' in q and 'HOLD' in q for q in pages),path
    return pages
def manufacturing():
    order=read(B/'Order.csv')
    bom.validate(order,bom.occurrences('Deployed'),bom.occurrences('Packed'))
    for p in order:
        assert (R/p['drawing']).is_file(),p
        assert int(p['spares'])>=0 and abs(float(p['spare_USD'])-int(p['spares'])*float(p['unit_USD']))<1e-4
        assert float(p['unit_USD'])>0 or p['id']=='H23',p
    for group in ('source','controller'):
        owners=read(R/('housings/'+group+'/Parts.csv'))
        per=Counter(p['item'] for p in read(R/('manufacturing/'+group+'/Instances.csv')))
        field='per_source' if group=='source' else 'head'
        for p in owners:
            k=p['item']
            assert per[k]==int(p['qty_per_assembly'])==int(next(r[field] for r in order if r['id']==k)),k
    parts={r['id']:r for r in read(M/'Parts.csv')}
    drawings=read(M/'DrawingIndex.csv')
    pages=pdf(M/'Drawings.pdf',len(drawings))
    count=Counter(r['id'] for r in read(M/'Instances.csv'))
    assert len(drawings)==len(parts)==71 and sum(count.values())==197
    for p in drawings:
        key=p['id'];card=parts[key]
        assert key in pages[int(p['sheet'])-1],key
        assert count[key]==int(p['qty'])==int(card['quantity'])==int(next(r['compact_qty'] for r in order if r['id']==key)),key
        if card['type']=='MAKE':
            for suffix in ('.FCStd','.step'):assert (M/'parts'/(key+suffix)).is_file()
    checks=read(M/'Reopen.csv')
    assert len(checks)==60 and all(r['result']=='PASS' for r in checks)
    assert len(read(M/'RFQ.csv'))==11
    for p in read(M/'Profiles.csv'):
        assert (M/'profiles'/(p['id']+'.dxf')).read_text().rstrip().endswith('EOF')
    assert all(r['result']=='REJECT' for r in read(B/'Faults.csv'))
    assert len({r['change'] for r in read(D/'ECN.csv')})==16
    for r in read(D/'ECN.csv'):
        assert (R/r['controlling_evidence']).is_file() and r['status']=='HOLD',r
    for r in read(B/'Ownership.csv'):assert (R/r['location']).is_file(),r
    for p in [B/'Inspection.csv',B/'Fasteners.csv']:read(p)
    pdf(D/'Assembly.pdf',9)
    print('Reconciled',len(order),'mechanical lines,',len(drawings),'drawing sheets and nine assembly pages')
def limits():
    for f in ('LiftClashes','PocketClashes','ExpansionClashes'):assert not read(T/(f+'.csv'))
    lifts=read(T/'Lift.csv')
    assert len(lifts)==110 and all(int(q['clashes'])==0 for q in lifts)
    assert len(read(T/'BlockedLift.csv'))==5 and len(read(T/'Regression.csv'))==5
    actual=read(T/'Corner.csv')
    assert len(actual)==25
    old={x['test'] for x in actual if x['screen']=='reject'}
    replay=read(T/'RedlineCorner.csv')
    assert len(old)==8 and {p['test'] for p in replay if p['screen']=='positive'}==old
    assert len(read(T/'RedlineThreads.csv'))==8 and all(float(r['clash_mm3'])<1e-5 for r in read(T/'RedlineThreads.csv'))
    failed={x['feature'] for x in read(T/'Stacks.csv') if x['screen']=='reject'}
    assert len(failed)==17 and failed<={x['feature'] for x in read(T/'Redline.csv') if float(x['arithmetic_margin'])>0}
    assert len(read(T/'JawApproach.csv'))==18
    assert all((float(p['approach_gap_mm'])>0 and float(p['retained_keeper_clash_mm3'])>0) for p in read(T/'JawApproach.csv') if p['half_angle_deg']=='19')
    pdf(T/'JawStudy.pdf',1)
    assert sum(int(q['narrow']) for q in lifts)==430
    assert all(float(x['margin'])<=0 for x in read(T/'Stacks.csv') if x['screen']=='reject')
    assert sum(int(p['compact_qty']) for p in read(T/'Coverage.csv') if p['evidence']=='alternate envelope only')==1964
    assert len(read(T/'PocketOCC.csv'))==len(read(T/'Pockets.csv'))==97
    assert len(read(T/'Transforms.csv'))==4*1964
    for v in read(T/'Overlays.csv'):
        assert v['status']=='HOLD' and v['intersections']=='0' and int(v['components'])==1964
        if v['option']!='Tight':
            for suffix in ('.FCStd','.step'):assert (T/(v['option']+suffix)).stat().st_size>1e5
    for x in read(T/'Case.csv'):
        litres=float(x['width'])*float(x['depth'])*float(x['height'])*1e-6
        assert abs(litres-float(x['litres']))<1e-8 and (x['screen']=='under')==(litres<20)
    print('Reviewed 110 lift samples and four alternative storage placements. HOLD remains mandatory.')
def main():
    assert __debug__,'enable assertions'
    assert sys.argv[1:] in ([],['--record'],['--inputs'])
    hashfile('--record' in sys.argv)
    if '--inputs' in sys.argv:return
    a=pose('Packed');b=pose('Deployed')
    assert set(a)==set(b)
    role=read(D/'Roles.csv')
    assert len(role)==len(a) and set(a)=={(r['unit'],r['key']) for r in role}
    assert Counter((r['order_id'],r['unit'],r['key']) for r in role if r['order_id'])==Counter(bom.occurrences('Packed'))
    assert sum(int(r['solids']) for r in read(D/'RoleTotals.csv'))==9801
    assert len(read(D/'BoardMap.csv'))==10
    manufacturing();limits()
if __name__=='__main__':main()
