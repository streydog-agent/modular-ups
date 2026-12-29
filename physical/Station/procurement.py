"""Instance-by-instance takeoff with distinct installed, dock and buy columns.

The packed state contains every physical unit once. The deployed state only
moves them. Actuators are children of purchased switches, thread major forms
are idealised. Fittings.csv takes precedence over simplified drive recesses.
"""
from collections import Counter,defaultdict
from datums import HERE,read
from account import allocation,PACK
import csv,io,sys


DOCK=('INV','INVguard','INVlock','INVrear')
EXTRA={'Plate':'FEC_Plate','Panel':'Door_Panel','ST-Seat':'Doubler'}
MEASURE=('meter','pot','join')
HOLD='HOLD'


def save(name,table,write):
    f=io.StringIO()
    w=csv.writer(f,lineterminator='\n')
    for row in table:
        assert len(row)==len(table[0]),row
        w.writerow(row)
    out=HERE/(name+'.csv')
    if write:
        out.write_text(f.getvalue(),encoding='utf-8')
    else:
        assert out.read_text(encoding='utf-8')==f.getvalue(),out


def keyed(name,column):
    data=read(HERE/(name+'.csv'))
    assert all(r['State']==HOLD and None not in r for r in data)
    result={r[column]:r for r in data}
    assert len(result)==len(data)
    return result


def count(write=False):
    stock=keyed('Materials','Stock')
    fixing=keyed('Fittings','Part')
    laser=keyed('Sheets','Component')
    thin=keyed('SmallStock','Part')
    lengths=keyed('KeyHarness','Net')
    mapped=keyed('FitRegister','Item')
    sets=allocation()
    sets['Tools']=1
    dock=Counter(DOCK)
    index=[['Assembly','Instance','Part','QtyStationKit','QtyLoadDock','Unit','Source','Placed',
            'Process','Stock','Volume_mm3','OrderKey','Note','State']]
    master=[['Part','Description','Material','Process','QtyStationKit','QtyLoadDock','Unit',
             'Routing','Source','Specification','Stations','Plugs','End','Bridges','Guards',
             'Tools','VolumeStation_mm3','VolumeLoad_mm3','Instances','State']]
    summary=defaultdict(list)
    totals=Counter()
    def place(a):
        if a in ('Station','EndRole','VacantRole','Member','Pilot'):
            return 'Stations'
        if a in ('Cap','Keylock'):
            return 'End'
        if a=='stationlock':
            return 'Bridges'
        if a=='Plug':
            return 'Plugs'
        if a=='Tools':
            return 'Tools'
        return 'Guards'
    seen=set()
    ignored=[]
    for name in ('StationParts','Parts','Tools'):
        for row in read(PACK/(name+'.csv')):
            a,ref,part,raw,grade=(row[k] for k in ('Assembly','Instance','Part','Process','Material'))
            assert row['State']==HOLD and (a,ref) not in seen
            seen.add((a,ref))
            inc=part.startswith('Included')
            alias=(a=='Engaged')
            n=sets[a]
            d=dock[a]
            assert (bool(n)!=bool(d)) or alias,(a,n,d)
            source=row['Source'] or row['Group']
            process=raw
            unit='ea'
            amount=1
            if alias or inc:
                process='Alternate pose' if alias else 'Included'
                amount=0
            elif part in fixing:
                f=fixing[part]
                process=f['BuyOrMake']
                source=f['OriginalStock']
            elif part in ('Keyway-nib','Boot-nib'):
                process='meter'
            elif part in thin:
                process=thin[part]['Method']
            elif part=='C3-FLEX-24':
                amount=float(lengths[ref]['NominalCut_mm'])
                unit='mm'
                source='KeyHarness.csv'
            if process in MEASURE:
                unit='site'
            if n+d==0:
                assert alias
            entry=part if amount else ''
            index.append([a,ref,part,n*amount,d*amount,unit,source,n+d,process,grade,
                          row['Volume_mm3'],entry,row['Note'],HOLD])
            if not amount:
                ignored.append(a+'/'+ref)
                continue
            if raw!='supplier' or part in fixing:
                assert grade in stock,(part,grade)
            summary[part].append((row,process,source,n*amount,d*amount,unit,grade))
            totals[part]+=n
            if a in DOCK:
                assert d==1 and n==0
    assert len(index)==len(seen)+1
    assert totals['C3-PILOT']==1 and totals['ST-Pilot-blank']==2
    assert totals['F20A08005ACFA06E']==27
    assert totals['C3-CUP-A']==14 and totals['C3-CUP-B']==12
    assert totals['ST-D2F-stud-10.7']==12 and totals['SFE-M2-8-A2']==6
    assert set(fixing)<=summary.keys(),set(fixing)-summary.keys()
    # Unions in the 3-D model represent butt-ended keeper and overlapped
    # doubler together. Cut the additional backing pieces as separate parts.
    for key,r in thin.items():
        if key.startswith('Lap-'):
            n=int(r['QtyStationKit'])
            record={'Assembly':'Station','Description':'Strap bridge '+key[4:],
                    'Volume_mm3':'0','Instance':'See SmallStock.csv'}
            summary[key].append((record,'Slit','SmallStock.csv',n,0,'ea',
                                 '301 stainless quarter hard'))
            totals[key]+=n
            index.append(['Station','Related item',key,n,0,'ea','SmallStock.csv',n,
                          'Slit','301 stainless quarter hard','0',key,
                          'Volume contained in closed band model',HOLD])
    for part,lst in sorted(summary.items()):
        row,process,src,n,d,unit,grade=lst[0]
        assert all(p==process and u==unit and g==grade for r,p,s,q,h,u,g in lst),part
        n=sum(k[3] for k in lst)
        d=sum(k[4] for k in lst)
        source=src
        description=row['Description'].split(' • ')[-1]
        if len(lst)>1:
            alternatives={k[0]['Description'].split(' • ')[-1] for k in lst}
            if len(alternatives)>1:
                description=row['Description'].split(' • ')[-1]+' and variants'
        if part=='NTCLE100E3103JB0':
            # The retained exchange label predates the manufacturer's dip clarification.
            description='10 kΩ dipped NTC · non-insulated'
        source_grade='silicone V-0 50A' if grade=='silicone V-0' and process=='mould' else grade
        spec=stock.get(source_grade,{}).get('Specification','Manufacturer supplied')
        if part in fixing:
            routing='Fittings.csv'
            spec=fixing[part]['Profile']
        elif EXTRA.get(part,part) in laser:
            sheet=laser[EXTRA.get(part,part)]
            routing=sheet['ID']
            assert n==int(sheet['QtyKit']) and d==0
        elif part in thin:
            sub=thin[part]
            routing=sub['ID']
            assert n==int(sub['QtyStationKit']) and d==int(sub['QtyLoadDock']),part
        elif process=='supplier':
            routing='Purchased'
            spec=part
        elif process in MEASURE:
            routing='Dispense'
        elif part=='C3-FLEX-24':
            routing='KeyHarness.csv'
        else:
            routing='By instance'
        if part in mapped and mapped[part]['Mechanical_basis'] in ('geometry','split'):
            assert n==int(mapped[part]['Matched']),(part,n,mapped[part])
        distribution=Counter()
        v1=v2=0.
        for r,p,s,q,h,u,g in lst:
            a=r['Assembly']
            distribution[place(a)]+=q
            v1+=sets[a]*float(r['Volume_mm3'])
            v2+=dock[a]*float(r['Volume_mm3'])
        assert abs(sum(distribution.values())-n)<.00001
        # One row per purchase or fabrication family. Related slots in
        # Takeoff.csv identify right and left hands and final reliefs.
        master.append([part,description,grade,process,round(n,3),round(d,3),unit,
                       routing,source,spec,*[round(distribution[k],3) for k in master[0][10:16]],
                       round(v1,4),round(v2,4),
                       ' | '.join(k[0]['Assembly']+'/'+k[0]['Instance'] for k in lst),HOLD])
    for code,total in (('261G3-LPBK',2),('43031-0002',6),('P70-1000045R',4),('C3-CUP-B',4)):
        assert next(r[5] for r in master[1:] if r[0]==code)==total,code
    save('BOM',master,write)
    save('Takeoff',index,write)
    print(len(seen),'instance keys,',len(ignored),'included or alternate,',len(master)-1,
          'material and purchase rows including dock')
    print('Station quantities',sum(r[4] for r in master[1:] if r[6]=='ea'),
          'ea. Dock',sum(r[5] for r in master[1:] if r[6]=='ea'),'ea')


if __name__=='__main__':
    count('--write' in sys.argv)
