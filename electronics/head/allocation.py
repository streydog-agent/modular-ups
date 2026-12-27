"""One compact head. Attribute each populated function once.

RFQ bodies are volume demands only. Selection and active alternatives take
precedence over obsolete Ledger entries. Physical site counts differ from
functional blocks, aliases, integrated mechanical portions and loose leads.
"""
from collections import Counter
from decimal import Decimal
from capture import read
from fit import HERE,REPORTS
from over import P
from budget import VERIFY
import rails,cost,cards

INTERFACES=HERE.parent/'interfaces'
LEDGER={r['key']:r for r in read(VERIFY/'cost/Ledger.csv')}
POP={(r['Project'],r['Ref']):int(r['Compact_new']) for r in read(P.parent/'Assembly/Population.csv')}
ENVS=read(INTERFACES/'Envelopes.csv')
AC1=read(HERE.parent/'dock/Hardware.csv')
PARTS=read(P/'Parts.csv')
VOLUME={r['key']:float(r['volume_mm3'])/1.e3 for r in read(REPORTS/'Deployed.csv') if r['unit']=='Head'}
BILLS=('Bank','Brake','Collector','HeadBias','HeadZero','Loops','Panel','Guardian','Meter')
H1={
 'J9106':'Harness.HeadFace','J93011':'Harness.HeadFace','J94009':'Harness.ACsignals',
 'U92002':'Brake.U5012','U92004':'Brake.U5010 + U5011','U92006':'Guardian + HeadZero A',
 'U92008':'Guardian + HeadZero B','U92010':'Supervisor+IO1',
 'U93002':'Supervisor+Panel+IO1','U93004':'ClockHead+HeadBias','U93006':'Supervisor.U2607',
 'U93008':'Supervisor.U2608','U93010':'Supervisor.U2201','U94002':'Loops A',
 'U94004':'Loops B','U94008':'AC1.Q98701..04'}
SOURCE={
 'F2101':'MECH_Distribution','R2101':'MECH_Distribution001','R2102':'MECH_Distribution002',
 'F2401':'MECH_Reserved001','K2101':'MECH_Reserved001','K2401':'MECH_Reserved001',
 'K2402':'MECH_Distribution003','K2403':'MECH_Distribution003',
 'R2401':'MECH_Distribution003','R2404':'MECH_Distribution003'}
ZERO='0'


def host(group,ref):
    if group=='Bank':
        if ref.startswith('C'):return 'can rack'
        if ref.startswith('F'):return 'MECH_Bank019'
        return 'MECH_Bank021'
    if group=='Brake':return 'MECH_Bank020'
    if group=='Collector':
        if ref in SOURCE:return SOURCE[ref]
        return 'MECH_Reserved006' if ref.startswith('F') else 'MECH_Reserved001'
    if group=='HeadZero':return 'MECH_Reserved006'
    if group=='Panel':return 'lid and panel'
    if group=='Loops':return 'dock or tail' if ref.startswith('S') else 'MECH_Reserved007'
    raise AssertionError((group,ref))


def inventory():
    # qty, price owner, envelope basis. Count all top-level H1 pin functions,
    # including those only realized by the existing circuit or boundary.
    active={k:v[0] for k,v in cards.layout()[1].items()}
    placement=rails.layouts()
    active.update({k:v[1] for k,v in placement.items()})
    sel={r['ref']:r['position'] for r in read(REPORTS/'SelectionMap.csv')}
    p2=read(P.parent/'Pins.csv')
    top={r['ref']:r['value'] for r in p2 if r['project']=='SharedHead'
                                               and r['sheet']=='SharedHead.kicad_sch'}
    assert len(top)==43
    for k,v in sorted(top.items()):
        if k in H1:
            yield 'H1',k,0,H1[k],v,'alias','delegated'
            continue
        refuge=active.get(k,{'J91005':'starter key','NT91001':'P2 stud',
            'T94010':'head LV receiver unresolved','U94006':'head stage veto unresolved'}.get(k,'MECH_Bank020'))
        price='AC_CUT' if k=='U94006' else 'EXT' if k in ('U95003','U95004') else 'SharedHead.'+k
        yield 'H1',k,1,refuge,v,price,'function RFQ'
    for r in PARTS:
        k,sku,section=r['Ref'],r['Candidate_MPN'],r['Sheet']
        qty=int(r['Units_per_head'])
        if section in ('HeadIO','HeadOV'):
            owner='IO1' if section=='HeadIO' else 'OV1'
            body=active.get(k,'Supervisor IO1' if k!='S98603' else 'head seat')
            if sku=='EXISTING':qty,body=0,'harness pin view'
        elif section in ('CarrierFeed','ColdSwitch'):
            owner='T4'
            body=sel[k]
            if k in ('F2101','R2101'):
                qty,body=0,'Collector.'+k
        elif section=='TapWitness':
            owner,body='S4',sel.get(k,'press insert')
            if k not in sel:assert k=='J97350'
        else:
            assert section.startswith('Rail')
            owner,body='SharedHead.'+k,active[k]
        yield section,k,qty,body,sku,owner if qty else 'alias or DNP','candidate' if qty else 'excluded'
    for r in ENVS:
        k,group,sku=r['Ref'],r['Assembly'],r['MPN']
        qty=POP.get((group,k),int(r['Compact_qty']))
        if group not in BILLS or not qty or not float(r['Unit_box_cm3']):continue
        if k in ('F2501','K2501','R2501'):
            yield group,k,0,'T4.'+k,sku,'alias','delegated'
            continue
        where=active[k] if k in active else host(group,k)
        price=group+'.'+k
        if k in ('F90003','F90004'):sku='0324.375MXP trial'
        if k in ('R2401','R2404'):price='PULSE'
        if k=='F2401':price='OfferNotes'
        if k=='R2103':sku='LTO100F150R0FTE3 trial'
        flag='gauge' if k in active else 'allocated only'
        yield group,k,qty,where,sku,price,flag
    for r in AC1:
        k=r['Ref']
        if not int(r['Install']):continue
        where=active.get(k,{'Head':'MECH_Reserved001','DC':'cartridge DC',
                            'AC':'cartridge AC'}[r['Location']])
        yield 'AC1',k,1,where,r['MPN'],'AC1','gauge' if k in active else 'allocated only'
    for r in read(HERE.parent/'Supervisor/Parts.csv'):
        ref=r['Reference']
        if r['Compact']!='FIT' or not int(r['Qty']) or not POP.get(('Supervisor',ref),1):continue
        label=LEDGER['Supervisor.'+ref]['mpn'] or r['MPN']
        yield 'Supervisor',ref,int(r['Qty']),'Supervisor',label,'Supervisor.'+ref,'reroute'
    for r in read(HERE.parent/'ClockHead/parts.csv'):
        ref=r['Reference']
        if ref.startswith('J'):continue
        yield 'ClockHead',ref,1,'S18',r['Candidate'],'ClockHead.'+ref,'verify launches'
    for k in ('WIT-A','WIT-B'):
        yield 'Access',k,0,'R2','RFQ','Harness.HeadProof','included in service ports'
    for k in ['Harness.HeadFace','Harness.Head','Harness.HeadProof','Harness.ACsignals',
              'Harness.ACpower','Harness.AClocal','Host.Head','Host.AC','Head.Bank','Head.Blank',
              'AC.Select','AC.Shock','Transfer.Mechanics']:
        yield 'Integration',k,1,'RFQ',LEDGER[k]['description'],k,'allowance'


def audit(items):
    refs={(g,r) for g,r,*_ in items}
    assert len(items)==len(refs)
    assert sum(n for g,k,n,*_ in items if g in ('ColdSwitch','CarrierFeed'))==392
    assert sum(n for g,k,n,*_ in items if g=='TapWitness')==53
    assert sum(n for g,k,n,*_ in items if g=='HeadOV')==259
    assert sum(n for g,k,n,*_ in items if g=='HeadIO')==67
    assert sum(n for g,k,n,*_ in items if g=='Guardian')==80
    assert sum(n for g,k,n,*_ in items if g=='Supervisor')==184
    assert sum(n for g,k,n,*_ in items if g=='ClockHead')==12
    assert sum(n for g,k,n,*_ in items if g=='AC1')==110
    assert sum(n for g,k,n,*_ in items if g.startswith('Rail'))==77
    assert sum(n for g,k,n,h,v,*_ in items if v=='CQB100W8-36S12N')==1
    assert not ({'U2501','U2121','R2504','Q90001','U3802','K90011'} &
                {k for g,k,n,*_ in items if n})
    for group in ('ColdSwitch','CarrierFeed','TapWitness','HeadOV','HeadIO','Rail5','Rail3V3','Rail10V5'):
        captured={r['ref'] for r in read(P.parent/'Pins.csv') if r['project']=='SharedHead'
                   and r['sheet']==group+'.kicad_sch'}
        assert captured=={k for g,k,*_ in items if g==group},group
    return items


def area(g,ref):
    if g=='T4':return 'Four supplies' if ref=='U91001' else 'Startup'
    if g=='TapWitness' or ref in ('J91005','Transfer.Mechanics'):return 'Startup'
    if g.startswith('Rail') or ref=='U91000':return 'Four supplies'
    if g=='AC1':
        if ref=='INV90001':return 'Factory AC'
        if ref.startswith(('Q9870','Q9871')) and int(ref[1:])>=98705:return 'Power interruption'
        return 'AC controls and proof'
    if g=='H1' and ref in ('U95004','T94010','U94006','U94007','U94005'):return 'AC controls and proof'
    if g=='Collector':
        if ref in ('R2101','R2102','F5201','F5202') or ref.startswith('F9000'):return 'Central protection'
        return 'Power interruption'
    if g=='Bank' or ref=='Head.Bank':return 'Bank'
    if g=='Brake' or ref.startswith(('R9200','C9200')):return 'Brake'
    if g in ('H1','Guardian','HeadZero','Loops','OV1','IO1','HeadOV','HeadIO','Access'):return 'Central protection'
    if g in ('ClockHead','HeadBias','Panel','Supervisor'):return 'Controller panel and clock'
    if g=='Integration':
        if 'AC' in ref:return 'AC integration'
        return 'Head integration'
    raise AssertionError((g,ref))


def mode(stock,n):
    if stock=='Counted' or (str(stock).isdecimal() and int(stock)>=n):return 'counted'
    if stock in ('InStock','Flag'):return 'flag'
    return 'short_or_unconfirmed'


def component_lines(items):
    # Historical fitted rates come from a larger combined basket, see #84.
    # Keep order lot premiums on T4 in separate columns, not on fitted sites.
    quoted={r['MPN']:r for r in read(HERE.parent/'dock/OfferNotes.csv')}
    gather={}
    for g,k,n,h,v,price,flag in items:
        if not n or price=='T4':continue
        where=area(g,k)
        if price in ('S4','AC1','IO1','OV1'):
            group={'S4':'TapWitness'}.get(price,price)
            gather.setdefault((group,where,v),[]).extend([k]*n)
            continue
        if price=='OfferNotes':
            row=quoted[v]
            grades=(Decimal(row['USD_each'])*n,)*3
            basis=mode(row['Stock'],n)
            src=price
        elif price in LEDGER:
            r=LEDGER[price]
            assert int(r['units'])==n,(price,r['units'],n)
            if r['catalog_fitted_USD']:
                grades=(Decimal(r['catalog_fitted_USD']),)*3
                basis=mode(r['availability'],n)
            else:
                grades=tuple(Decimal(r['open_'+x]) for x in ('low','plan','high'))
                basis='allowance'
            src='cost/Ledger '+price
        else:
            grades=tuple(n*i for i in cost.scale()[price][:3])
            src,basis='cost/Rates '+price,'allowance'
        yield where,g,k,n,v,src,basis,*grades,Decimal(0)
    for (g,where,v),keys in sorted(gather.items()):
        n=len(keys)
        if v in quoted:
            assert int(quoted[v]['Qty'])==n
            grades=(Decimal(quoted[v]['USD_each'])*n,)*3
            src,basis='OfferNotes',mode(quoted[v]['Stock'],n)
        else:
            lo,mid,hi,src,state,q=cost.unit(v,n)
            grades=tuple(n*p for p in (lo,mid,hi))
            basis=mode(state,n) if q else 'allowance'
        yield where,g,' '.join(sorted(set(keys))),n,v,src,basis,*grades,Decimal(0)
    for r in read(VERIFY/'transfer/Prices.csv'):
        n=int(r['units'])
        grades=tuple(Decimal(r[x+'_USD']) for x in ('low','plan','high'))
        extra=Decimal(0)
        if r['basis']=='observed tier':
            buy=int(r['order_qty'])
            basis=mode(r['stock'],buy)
            unit=Decimal(r['price_USD'])
            extra=grades[1]-n*unit
            assert extra>=0 and grades[0]==grades[1]==grades[2]
            grades=(n*unit,)*3
        else:
            basis='allowance'
        yield area('T4',r['refs']),'T4',r['refs'],n,r['mpn'],'transfer/Prices',basis,*grades,extra


def charges(lines,index):
    for g in sorted({r[index] for r in lines})+['total']:
        subset=[r for r in lines if g=='total' or g==r[index]]
        levels=[sum(r[i] for r in subset) for i in range(7,11)]
        parts=[sum(r[8] for r in subset if r[6]==scope) for scope in
               ('counted','flag','short_or_unconfirmed','allowance')]
        assert sum(parts)==levels[1]
        yield g,sum(r[3] for r in subset),*parts,*levels


def packing(items):
    # These are prior functional gauges, not simultaneous placements. Retain
    # failed totals as hard stops, and a mismatch in any one orthogonal axis.
    from itertools import permutations
    regions={r['key']:tuple(float(r[v+'1'])-float(r[v+'0']) for v in 'xyz')
             for r in read(REPORTS/'Deployed.csv') if r['unit']=='Head'}
    occupied=Counter()
    oversize={}
    count=Counter()
    for g,k,n,h,v,p,flag in items:
        if not n or not h.startswith('MECH_') or g not in BILLS+('AC1','HeadOV'):continue
        if g=='HeadOV':
            box=cards.layout()[1][k][-1]
            a,b,c=[box[i+3]-box[i] for i in range(3)]
        else:
            bucket=AC1 if g=='AC1' else ENVS
            r=next(r for r in bucket if r['Ref']==k and r.get('Assembly',g)==g)
            a,b,c=[float(r[i+'_mm']) for i in 'LWH']
        assert min(a,b,c)>0
        occupied[h]+=a*b*c*.001*n
        count[h]+=n
        if not any(all(m<=s+.00001 for m,s in zip(q,regions[h])) for q in permutations((a,b,c))):
            oversize.setdefault(h,[]).append(k)
    for h,cm3 in sorted(occupied.items()):
        left=VOLUME[h]
        if h=='MECH_Reserved006':
            changes=[r for r in read(REPORTS/'SelectionCutsOld.csv') if r['former']==h]
            left=float(changes[-1]['new_mm3'])*.001
        yield h,count[h],cm3,left,left-cm3,' '.join(oversize.get(h,[])) or '-',(
            'refuse' if left<cm3 or h in oversize else 'volume_only')


def alternate():
    # E4 omits the four K positions and retains A/B TOLL and drivers.
    # Evidence covers electronic additions separately from actuators and
    # forced proof which must be budgeted before claiming any reduction.
    for part,n,rate in [('IPT015N10N5ATMA1',8,None),('LTC7001IMSE#PBF',3,None),
            ('BSC035N10NS5ATMA1',2,None),('5.0SMDJ54CA',3,'TVS'),
            ('Small bypass',9,'CAP'),('Added BST',3,'BULK'),('Rgate and defaults',22,'RES'),
            ('Open/current challenge',5,'PROOF'),('Gap pilots',2,'CONTACT'),
            ('Retained service lock',1,'LOCK')]:
        if part=='IPT015N10N5ATMA1':
            q=next(r for r in read(HERE.parent/'dock/OfferNotes.csv') if r['MPN']==part)
            costs,source=(Decimal(q['USD_each']),)*3,'OfferNotes'
        elif rate:
            costs,source=cost.scale()[rate][:3],'cost/Rates '+rate
        else:
            u=cost.unit(part,n)
            costs,source=u[:3],u[3]
        yield part,n,source,*(n*z for z in costs)
    for ref in ('K2101','K2401','K2402','K2403'):
        q=LEDGER['Collector.'+ref]
        yield ref,-1,'old allowance only',*(-Decimal(q['open_'+k]) for k in ('low','plan','high'))


def retired(items):
    """Show displaced #84 line amounts. They are never savings to subtract."""
    owners={p for g,r,n,h,v,p,flag in items if n}
    groups={'AC','Bank','Brake','Carrier','ClockHead','Collector','Guardian','Head',
            'HeadBias','HeadZero','Inverter','Loops','Panel','SharedHead','Supervisor','Transfer'}
    for k,r in sorted(LEDGER.items()):
        group,ref=k.split('.',1)
        if k in owners or group not in groups:continue
        if group=='SharedHead' and ref=='U94008':
            note='AC1 switches Q98701..4 and coil protection'
        elif group=='SharedHead' and r['group']=='Transfer':
            note='T4 revised startup set, including renamed and re-used designators'
        elif k=='Carrier.U2501':note='One T4 U91001'
        elif group=='Supervisor':note='IO1 analog replacement'
        elif group=='Collector' and ref in ('F2501','R2501','K2501'):note='T4 '+ref
        elif group=='Collector' and ref in ('Q90001','Q90002','Q90003','Q90004'):
            note='AC1 Q98705..12 with individual gate resistors'
        elif k=='Collector.F2401':note='AC1 named F2401'
        elif k=='Collector.R2401':note='AC1 R2401 + R2404'
        elif group=='Inverter':note='Superseded by entire AC1 installation'
        else:raise AssertionError(k)
        yield k,int(r['units']),r['mpn'] or r['description'],r['catalog_fitted_USD'] or r['open_plan'],note


def tables():
    q=audit(list(inventory()))
    lines=list(component_lines(q))
    assert sum(r[3] for r in lines)==sum(r[2] for r in q)
    for g in ('IO1','OV1','T4'):
        v=next(r for r in charges(lines,1) if r[0]==g)
        if g=='T4':
            assert v[-3]+v[-1]==Decimal('588.04596')
        else: assert v[-3]==next(r[4] for r in cost.options() if r[0]==g)
    yield 'Hosts','Project Ref Units Host Candidate_or_function Basis Allocation',q
    yield 'HeadLines','Function Project Refs Units Part Source Evidence Low_USD Plan_USD High_USD T4_surplus_USD',lines
    cols='Scope Units Counted_USD Flag_USD Unconfirmed_USD Allowance_USD Low_USD Plan_USD High_USD T4_surplus_USD'
    yield 'HeadPlan',cols,charges(lines,1)
    yield 'HeadUses',cols,charges(lines,0)
    yield 'Bays','Region Count Need_cm3 Nominal_cm3 Left_cm3 Too_large Screen',packing(q)
    yield 'Variant','Item Qty Source Low_USD Plan_USD High_USD',alternate()
    yield 'Retired','Prior_key Prior_units Prior_basis Prior_plan_USD Replaced_by',retired(q)
