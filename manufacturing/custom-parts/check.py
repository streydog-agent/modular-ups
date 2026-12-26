"""Audit current material owners, installed K01 occurrences and open interfaces. No changes to inputs."""
from copy import deepcopy
import csv,hashlib,sys
from collections import Counter
from screen import D,ROOT,read,write
if not __debug__: raise SystemExit('Assertions are required')
paths={'Mechanical':'manufacturing/mechanical/Order.csv','PCBA':'manufacturing/pcba/Procurement.csv',
       'Harness':'manufacturing/harnesses/Parts.csv','I1':'consolidation/interfaces/Parts.csv',
       'C01':'manufacturing/custom-parts/Order.csv'}
raw={k:read(p) for k,p in paths.items()}
poses={n:read('compact-kit/'+n+'.csv') for n in ('Packed','Deployed')}
exceptions=read(D/'Exceptions.csv')
open_ids={r['id'] for r in exceptions}
def verify(mats):
    def lookup(ledger,ref):
        key={'PCBA':'reference','Mechanical':'id','C01':'id'}.get(ledger,'Ref')
        got=[r for r in mats[ledger] if r[key]==ref]
        assert len(got)==1,(ledger,ref,len(got))
        return got[0]
    assert len(mats['C01'])==1
    assert all(r['id'] not in ('L501','CP-L501') for r in mats['Mechanical'])
    assert all(r['reference'] not in {'C503','L501','B1401'} for r in mats['PCBA'] if r['board'] in ('Power','Control'))
    assert not any(r['Ref'] in ('RT1101','RT1102','RT1103','RT1104','L501') for r in mats['I1'])
    seen=set()
    report=[]
    def line(book,ref,count,follow,token='',part='',mode='item'):
        row=lookup(book,ref)
        key=(book,ref)
        assert key not in seen
        seen.add(key)
        if book in ('Mechanical','C01'):
            qty=int(row['compact_qty'])
            desc=row['description']
            target=row['material_or_candidate']
            draw=row['drawing']
            assert (ROOT/draw).is_file()
        elif book=='PCBA':
            assert row['revision']=='R1' and row['status']=='FIT'
            qty=int(row['compact_review'])
            desc=row['footprint']
            target=row['candidate']
            draw='R1 '+row['board']
        else:
            qty=int(row['Compact_qty'])
            target=row['MPN']
            desc=row['Description']
            draw=row['Assembly']
        assert row.get('release',row.get('Status',row.get('status')))=='HOLD'
        assert qty==count,(book,ref,count,qty)
        assert not part or part==target,(ref,part,target)
        assert set(follow.split())<=open_ids
        occ=[]
        for name,pose in poses.items():
            if token:
                rows=[r for r in pose if r[mode]==token]
                assert len(rows)==count,(name,book,ref,count,token,len(rows))
                if ref.startswith('H') and book=='Mechanical':
                    assert all(r['unit']=='Head' for r in rows)
                elif ref!='D21':
                    assert Counter(r['unit'] for r in rows)=={'Source'+str(i):count//3 for i in range(1,4)}
                occ.append(len(rows))
            else:occ.append('')
        report.append([book,ref,target,qty,draw,token,*occ,desc,follow])
    line('C01','CP-L501',3,'X01 X02 X03','MECH_Interfaces',mode='key')
    for refs,follow in [('S05 S10 S11 S12 S13 S14 S15','X07 X08 X09 X11'),('S23 S24 S25','X06'),('S26','X04'),
                        ('S27','X03'),('S28 S29 S30 SH-LF-02','X15'),('D21','X13'),('H02 H06 H08 H09','X07 X18 X19 X20'),
                        ('H17 H21 H22','X19 X21')]:
        overrides=dict(S10=45,S11=6,S14=9,S24=6,S25=6,S26=12,S28=12,D21=10,H02=1,H06=1,H08=10,H09=10,H17=2,H21=2,H22=2)
        overrides['SH-LF-02']=6
        for ref in refs.split():line('Mechanical',ref,overrides.get(ref,3),follow,ref)
    line('Mechanical','H23',1,'X21','MECH_Bank018',mode='key')
    line('Mechanical','B1401',3,'X08 X09','MECH_Fan','9GA0412P6G001','key')
    line('I1','B1401',0,'X08 X09',part='9GA0412P6G001')
    for ref in ['R502','R8400']:line('I1',ref,0,'X15',part='SH-LF-02')
    for ref,mark,part,follow in [('C502','MECH_Power079','APL90A821LH080','X05 X06'),
        ('R501','R1_R501','WSK25125L000DEA','X15'),('R580','R1_R580','WSK2512R0100DEA','X15'),
        ('Q561','MECH_Control105','SQJQ112E','X15'),('Q562','MECH_Control106','SQJQ112E','X15'),
        ('Q502','MECH_Power063','CSD19536KCS','X04 X05'),('Q503','MECH_Power067','CSD19536KCS','X04 X05'),
        ('D503','MECH_Power071','STPS30100ST','X04 X05'),('D504','MECH_Power075','STPS30100ST','X04 X05')]:
        assert all(r['title'].startswith(ref+' ') for pose in poses.values() for r in pose if r['key']==mark)
        line('PCBA',ref,3,follow,mark,part,'key')
    for n in range(1,5):line('Harness','H05-L55'+str(n),3,'X02','MECH_Power%03d'%(83+3*n),mode='key')
    for member in ('M05','M08'):line('Harness','H05-'+member,3,'X02','W01_'+member,mode='key')
    line('Harness','H05-F',3,'X02','W01_F562A',mode='key')
    line('Harness','H01-T',6,'X13',part='NTCLE413E2103F106A')
    for refs,count,x in [('H01-RT',12,'X13'),('H01-M',6,'X13'),('H01-P H01-N H01-JT',3,'X13'),
                         ('H02-104 H01-F H01-J',3,'X14'),('H02-AP H02-BP',12,'X12'),('H03-BP',4,'X14'),('H02-TH',12,'X12')]:
        for ref in refs.split():line('Harness',ref,count,x)
    for refs,count,follow in [
        ('U90146 U90147 INT9718',3,'X08 X10 X11'),('U90145 F1401 K90015',3,'X09'),
        ('RT1401 RT1402 RT1403 RT1404',3,'X10'),('RT1405',3,'X11'),
        ('INT9713 INT9714 U206 U906 K90009 K90010',3,'X13'),('INT9717 K501 K8101 K402',3,'X14'),
        ('INT9711 RD7801 RD7802',3,'X16'),('INT9712 Q401 Q402 R414 R401 U406',3,'X17'),
        ('INT9700 R2101 R2102 R2501',1,'X18'),('INT9703 R2103 R2131 R2132 R2133 R2134 R2135 R2136 U90013',1,'X19'),
        ('INT9704 Q5010 R5020 R5021 R5022 R5023',1,'X20'),('INT9708 INT9709',1,'X22')]:
        for ref in refs.split():line('I1',ref,count,follow)
    assert open_ids==set(' '.join(r[-1] for r in report).split())
    return report

def interface():
    owner={r['id']:r for r in read('manufacturing/mechanical/Ownership.csv')}
    assert owner['L501']['order_treatment']=='reference' and owner['L501']['quantity_compact']=='3'
    assert owner['K-AD2']['order_treatment']=='unpriced'
    assert owner['B1401']['quantity_compact']=='3'
    pins={(r['Ref'],int(r['Pin'])):r['Net'] for r in read('consolidation/interfaces/Pins.csv') if r['Assembly']=='Cooling'}
    for ref,nets in [('B1401','COIL12 PGND FAN_RPM FAN_PWM'),('U90146','SAFE5 PGND AIRFLOW FLOW_TEST'),
                     ('U90147','SAFE3 PGND LOCAL_PROFILE TAP_WINDOW RT_ROOF RT_COIL RT_K RT_CAN RT_AMB T_AMB COIL12 FAN_RPM FAN_PWM AIRFLOW FLOW_TEST')]:
        for j,net in enumerate(nets.split(),1):assert pins[(ref,j)]==net
    for j,net in enumerate('RT_ROOF RT_COIL RT_K RT_CAN RT_AMB'.split(),1):
        ref='RT140'+str(j)
        assert pins[ref,1]==net and pins[ref,2]=='PGND'
    for name,pose in poses.items():
        for n in range(1,4):
            labels=[r['title'] for r in pose if r['unit']=='Source'+str(n)]
            assert sum('formed lead' in v for v in labels)==14
            assert sum('RT110' in v and 'crimp sensor' in v for v in labels)==4
            assert sum('M14 | flow proof' in v for v in labels)==2
            assert sum('L501 | gapped E55' in v for v in labels)==1
            assert sum('9GA0412P6G001' in v for v in labels)==1
    base=read('consolidation/mechanical/Inventory.csv')
    matched=[]
    for row in base:
        t=row['reference']
        if any(k in t for k in ('insulated crimp sensor','formed lead','formed copper','flow proof zone','gapped E55')):
            same=[r for r in poses['Deployed'] if r['unit']=='Source1' and r['title'] in (t,t+'001')]
            shape=min(same,key=lambda r:abs(float(r['y0'])-float(row['y0'])))
            err=max(abs(float(row[k])-float(shape[k])) for k in 'x0 y0 z0 x1 y1 z1'.split())
            assert err<.00001
            matched.append([t,shape['key'],err])
    assert len(matched)==len({r[1] for r in matched})==25
    write('Legacy','reference K01_key max_bbox_error_mm',matched)
    seats=[float(r['x_mm']) for r in read('consolidation/mechanical/Clamps.csv')]
    assert seats==[(float(r['x0'])+float(r['x1']))/2 for r in poses['Deployed'] if r['unit']=='Source1' and r['item']=='S25']
    assert [(r['net'],float(r['u']),float(r['v'])) for r in read('compact-kit/Lands.csv')
            if r['ref']=='C502' and r['face']=='F.Cu']==[('/CAP_P',4,45.5),('/PGND',4,35.5)]
    assert all(float(r['authorized_W'])==0 for r in read('consolidation/limits/Goal.csv'))
    for f in D.glob('*.csv'):
        for r in read(f):
            assert None not in r and None not in r.values(),f
            assert r.get('status',r.get('release'))=='HOLD',f
    assert all(r['gap_mm']=='0.0' for r in read(D/'Neighbours.csv') if r['trial_residual_mm']=='joint')
    assert any(r['result']=='reject' and r['ref']=='RT1405' for r in read(D/'ProbeFit.csv'))
    assert len(read(D/'Inspection.csv'))==18 and len(read(D/'RFQ.csv'))==8

def controls():
    cases=[]
    for name in ['duplicate L501','second fan owner','missing S26','revive C503','lost inlet probe','wrong R501']:
        data=deepcopy(raw)
        if name=='duplicate L501':data['C01'].append(data['C01'][0])
        if name=='second fan owner':next(r for r in data['I1'] if r['Ref']=='B1401')['Compact_qty']='3'
        if name=='missing S26':data['Mechanical']=[r for r in data['Mechanical'] if r['id']!='S26']
        if name=='revive C503':data['PCBA'].append(dict(board='Power',reference='C503'))
        if name=='lost inlet probe':data['I1']=[r for r in data['I1'] if r['Ref']!='RT1405']
        if name=='wrong R501':next(r for r in data['PCBA'] if r['reference']=='R501')['candidate']='CSS4J-4026K-5L00F'
        try:verify(data)
        except AssertionError:cases.append([name,'rejected'])
        else:raise ValueError(name)
    write('Controls','mutation expected_and_observed',cases)

def sources():
    items=list(paths.values())+['compact-kit/'+f for f in ('ECN.csv','Deployed.csv','Packed.csv','Deployed.FCStd','Lands.csv')]
    items+=['consolidation/mechanical/'+f+'.csv' for f in ('Inventory','Clamps','Formed','Links')]
    items+=['manufacturing/mechanical/Ownership.csv','consolidation/interfaces/Pins.csv','consolidation/limits/Goal.csv',
            'consolidation/limits/input/README.md','l32/thermal/Sources.csv','studies/winding/README.md','studies/thermal-design/README.md',
            'studies/thermal-design/Heat_W.csv','studies/apl90-mount/README.md','studies/apl90-mount/AP90.step','studies/source-wiring/loom.py']
    rows=[[name,hashlib.sha256((ROOT/name).read_bytes()).hexdigest()] for name in sorted(items)]
    if '--record' in sys.argv:write('Inputs','path sha256',rows)
    assert rows==[[r['path'],r['sha256']] for r in read(D/'Inputs.csv')],'External files changed. Review before re-recording revisions.'
if __name__=='__main__':
    report=verify(raw)
    write('Inventory','ledger ref MPN_or_material compact_reference_qty drawing_or_scope K01_token Packed Deployed description follow_up',report)
    interface()
    controls()
    sources()
    print(f'{len(report)} owner rows. {len(exceptions)} open follow-ups. HOLD.')
