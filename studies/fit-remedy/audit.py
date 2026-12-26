"""Read-only FM01 checker and deterministic comparison tables."""
from pack import *
def require(test,msg):
    if not test:raise ValueError(msg)
def key(p):return p['owner'],p['reference']
def stack():
    base=read(BASE+'CaseBudget.csv')
    tol=tuple(sum(float(q['subtotal_mm']) for q in base if q['axis']==k) for k in 'XYZ')
    gate=(314.6,282.6,224.6)
    out=[]
    for pose,nom in [('K01',(314,282,224)),('FM01',(313,281,222.6))]:
        for high,dt,u in [(0,0,0),(1,0,0),(1,0,.1),(1,10,.1),(1,20,.1),(1,30,.1),(1,40,.1)]:
            values=[(s+high*d)*(1+70e-6*dt)+u for s,d in zip(nom,tol)]
            volume=math.prod(values)/1e6
            margins=[lim-q for lim,q in zip(gate,values)]
            out.append([pose,high,dt,u,*[round(x,7) for x in values+margins],round(volume,9),round(1000*(20-volume),4),
                        'within' if min(margins)>=0 and volume<20 else 'reject','HOLD'])
    return out
def summarize():
    rawset=raw();data={}
    def add(name,header,rows):data[name+'.csv']=csv_bytes(header,rows)
    add('Exterior','pose high_build delta_K U_mm x y z gauge_X_mm gauge_Y_mm gauge_Z_mm litres remaining_mL screen status',stack())
    fields=read(HERE/'Cells.csv');transit=read(HERE/'Transit.csv');allocated=read(HERE/'Allocated.csv')
    require(len(fields)==len(transit)==len(rawset)==1964 and len(allocated)==336,'I1 quantity')
    require(set(map(key,transit))==set(rawset)==set(map(key,fields)),'I1 identity')
    require({key(p) for p in transit if p['fit'] in ('matched','key')}==set(map(key,allocated)),'deployment scope')
    require(all(p['status']=='HOLD' for p in fields+transit+allocated),'status')
    # Cross-check quantities and dimensions independently of the original Shelf layout.
    expected=collections.Counter()
    for p in envelopes:
        q=int(p['Compact_qty'])
        if q and p['Geometry'] in ('estimate','candidate'):
            expected[p['Ref'],order(vec(p,'L_mm W_mm H_mm'))]+=q
    require(expected==collections.Counter((q['reference'],order(vec(q,'body_x body_y body_z'))) for q in fields),'body sizes')
    require(all(q['key']!='M3501' or int(q['clashes'])==0 for q in read(HERE/'Geometry.csv')),'key clearance')
    metrics={r['Ref']:r for r in envelopes}
    fields={key(r):r for r in fields}
    totals=collections.defaultdict(list)
    work=[];packing=[]
    for p in transit:
        k=key(p);f=fields[k];name=k[1];fit=p['fit']
        body=vec(f,'body_x body_y body_z');guard=vec(f,'dx dy dz')
        actual=minus(bounds(p)[3:],bounds(p)[:3])
        if fit=='key':
            require(name in ('S90011','S90012') and order(actual)==(2.5,8.,11.),'switch envelope')
        else:require(order(actual)==order(body),'storage substitution '+name)
        totals[k[0],p['partition'],fit].append((math.prod(actual),math.prod(guard)))
        if fit in ('transit','local'):
            work.append([*k,p['partition'],p['pocket'],fit,*body,round(math.prod(body)/1000,6),metrics[name]['Role'],
                         'remove from unrelated host' if fit=='transit' else 'repackage within assigned unit','HOLD'])
        if fit!='key':
            spare=min(minus(guard,body))/2
            packing.append([*k,fit,p['pocket'],round(spare,5),round(math.prod(guard)/math.prod(body),5),'HOLD'])
    add('Handling','owner reference fit pocket min_half_margin_mm volume_ratio status',packing)
    add('Unallocated','owner reference partition transit_location fit dx dy dz cm3 scope required_change status',
        sorted(work,key=lambda r:(-r[8],r[0],r[1])))
    add('Breakdown','owner partition fit count FM01_bodies_cm3 comparison_cells_cm3 status',
        [[*k,len(v),round(sum(a for a,b in v)/1000,5),round(sum(b for a,b in v)/1000,5),'HOLD'] for k,v in sorted(totals.items())])
    add('Wrap','uniform_each_face_mm all_inadequate transit_inadequate status',
        [[g,sum(r[4]<g for r in packing),sum(r[4]<g and r[2]=='transit' for r in packing),'HOLD'] for g in (.05,.1,.25,.5,1)])
    geometry=[]
    for a,b in (('S90011','BLANK_A'),('S90012','BLANK_B')):
        for p in pins:
            if p['Ref']==a or (p['Ref']=='U90027' and p['Net']==b):
                geometry.append([p['Ref'],p['Pin'],p['Net'],'HOLD'])
    require(len(geometry)==6,'proof mapping')
    add('WitnessPins','reference pin net status',geometry)
    tests=[]
    for k in ('absent','reversed','off axis','open A','open B','both forged','single retainer','full seat','duplicate key','pod present'):
        for a,b in product((0,1),repeat=2):
            tests.append([k,a,b,int(a and b),'needs independent identity and custody' if a and b else 'missing proof',0,'HOLD'])
    add('Challenge','condition flag_A flag_B both_high challenge permit status',tests)
    return data
def audit():
    confirm()
    tables=summarize()
    for name,v in tables.items():require((HERE/name).read_bytes()==v,'table drift '+name)
    # Re-solve and independently check all cell bounds, identities and 1,927,666 pairs.
    missing,used=trial()
    require(not missing,'packing incomplete')
    validate(used,missing)
    require(csv_bytes('owner reference partition pocket fit x y z dx dy dz body_x body_y body_z status',used)==(HERE/'Cells.csv').read_bytes(),'solution changed')
    entries=read(HERE/'Entry.csv')
    require(len(entries)==30 and all(float(r['overlap_mm3'])==0 for r in entries if r['pose']=='normal'),'entry')
    require(all(float(r['overlap_mm3'])>0 for r in entries if r['pose']!='normal' and float(r['gap_mm'])<3),'challenge')
    require(len(read(HERE/'Geometry.csv'))==16 and all(int(e['clashes'])==0 for e in read(HERE/'Geometry.csv')),'case or key interference')
    require(all(r['permit']=='0' for r in read(HERE/'Challenge.csv')),'permission leak')
    from carrier import assess
    history,allocations,bays=assess()
    require(len(allocations)==1628,'carrier quantities')
    for path,rows in [('CarrierTrials',history),('CarrierCells',allocations),('Carrier',bays)]:
        f=HERE/(path+'.csv')
        cols=f.read_text().splitlines()[0].replace(',',' ')
        require(csv_bytes(cols,rows)==f.read_bytes(),'carrier change '+path)
    require(all(p['status']=='HOLD' and p['release_qty']=='0' for p in read(HERE/'Changes.csv')),'unreleased change set')
    require(all(p['status']=='HOLD' for p in read(HERE/'Unallocated.csv')),'unresolved part promoted')
    require(len(read(HERE/'Pockets.csv'))==111 and len(read(HERE/'OperatingPockets.csv'))==13,'occupancy')
    for source in ('KeyReopen','OverlayReopen','BaseReopen'):
        for p in read(HERE/(source+'.csv')):
            require(float(p['difference_mm3'])<=.01 and float(p['max_axis_delta_mm'])<=.001,'CAD drift')
    payload=read(HERE/'Payload.csv')
    files={p.relative_to(HERE).as_posix() for p in HERE.rglob('*') if p.is_file() and p.name!='Payload.csv' and '__pycache__' not in p.parts}
    require({p['file'] for p in payload}==files and all(digest(HERE/p['file'])==p['sha256'] for p in payload),'FM01 payload')
    print('FM01 · 1964 guarded comparison cells · 336 proposed envelopes · 1628 still unassigned · HOLD')
if __name__=='__main__':
    if sys.argv[1:]==['--derive']:
        for name,v in summarize().items():(HERE/name).write_bytes(v)
    elif not sys.argv[1:]:audit()
    else:raise SystemExit('audit.py [--derive]')
