"""K01 single-count order reconciliation and fail-closed regression cases."""
from pathlib import Path
import csv,collections,hashlib,math,copy
D=Path(__file__).resolve().parent
R=D.parents[1];K=R/'compact-kit';M=D.parent/'kit-hardware'
def read(path):
    with open(path) as f:return list(csv.DictReader(f))
def write(name,header,data):
    with open(D/(name+'.csv'),'w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(header.split());w.writerows(data)
def demand(test,label):
    if not test:raise ValueError(label)
def base():
    specs={}
    for source in ('source','controller'):
        housing=R/'housings'/source
        for p in read(housing/'Parts.csv'):
            k=p['item'];cat=p['buy_make']
            if k in ('S19','H19'):cat='CONSUMABLE'
            dwg='manufacturing/'+source+('/drawings/'+k+'.pdf' if cat!='BUY' else '/README.md')
            entry=[p['rev'],cat,p['description'],p['material'],float(p['estimate_usd_each']),dwg]
            if k in specs:
                demand(specs[k][:5]==entry[:5],k+' mismatched M01 common drawing')
            else:specs[k]=entry
    for p in read(M/'Parts.csv'):
        k=p['id']
        demand(k not in specs,'duplicate K01 id')
        specs[k]=[p['rev'],p['type'],p['title'],p['material'],float(p['estimate_USD']),
                  'manufacturing/kit-hardware/Drawings.pdf' if p['type']=='MAKE' else 'manufacturing/kit-hardware/RFQ.csv']
    fan=next(p for p in read(R/'consolidation/interfaces/Parts.csv') if p['Ref']=='B1401')
    demand(fan['Kind']=='BOUNDARY' and fan['Compact_qty']=='0','fan counted by electrical owner')
    specs['B1401']=['K01','BUY','Sanyo Denki fan candidate',fan['MPN'],30.,'housings/source/README.md']
    specs['H23']=['K01','RFQ','C2101 through C2106 notched bank mounting carrier only',
                  '1.60 nominal placeholder, grade and routing unresolved',0.,'compact-kit/ECN.csv']
    return specs
def occurrences(name):
    out=[]
    for p in read(K/(name+'.csv')):
        k=p['item']
        if p['deck']=='Fan' and p['key']=='MECH_Fan':k='B1401'
        if p['unit']=='Head' and p['key']=='MECH_Bank018':
            demand('Notched vertical carrier' in p['title'] and not k,'bank carrier identity')
            k='H23'
        if k:out.append((k,p['unit'],p['key']))
    return out
def assemble():
    origin=collections.defaultdict(collections.Counter)
    for k,u,x in occurrences('Packed'):
        origin[k][u if u.startswith('Source') or u=='Head' else 'other']+=1
    spares={'F08':4,'F06':2,'A03':2,'A13':2,'M01V':1,'D17':1,'S20':2,'H20':2,'L01':1,
            'S26':4,'G06':3,'G07':1,'G08':1,'S19':2,'H19':1}
    orders=[]
    for k,(rev,cat,desc,mat,price,drawing) in base().items():
        counts=origin[k];qty=sum(counts.values())
        demand(qty and counts['Source1']==counts['Source2']==counts['Source3'],k+' count')
        spare=spares.get(k,0)
        provenance='M01 P01 housing estimate' if rev=='M01' else 'K01 engineering allowance'
        if k=='H23':provenance='UNPRICED RFQ, zero is a placeholder'
        orders.append([k,rev,cat,desc,'ea',counts['Source1'],counts['Head'],counts['other'],qty,spare,
                       price,round(qty*price,2),drawing,mat,provenance,round(spare*price,2),'HOLD'])
    return orders
def validate(order,actual,expected):
    demand(len(set(actual))==len(actual),'duplicate CAD occurrence')
    demand(len(set(p['id'] for p in order))==len(order),'duplicate purchase')
    specs=base();demand(set(p['id'] for p in order)==set(specs),'missing or unknown part')
    demand(collections.Counter(actual)==collections.Counter(expected),'wrong CAD occurrence set')
    count=collections.Counter(k for k,_,_ in actual)
    for p in order:
        k=p['id'];ref=specs[k]
        demand(p['rev']==ref[0] and p['drawing']==ref[-1],'stale drawing')
        demand(p['status']=='HOLD' and p['type']==ref[1],'bad stage or owner')
        demand(p['compact_qty']==str(count[k]) and count[k]==sum(int(p[q])*n for q,n in
               [('per_source',3),('head',1),('other',1)]),'quantity error')
        demand(abs(float(p['installed_USD'])-count[k]*float(p['unit_USD']))<.0001,'price error')
    demand([count[x] for x in ('F08','F06','SH-LF-02','D17','S20','H20','B1401','H23')]==[32,4,6,5,6,2,3,1],'control totals')
def main():
    records=assemble()
    write('Order','id rev type description unit per_source head other compact_qty spares unit_USD installed_USD drawing material_or_candidate estimate_basis spare_USD status',records)
    order=read(D/'Order.csv');expected=occurrences('Packed')
    validate(order,expected,expected)
    if (K/'Deployed.csv').is_file():validate(order,occurrences('Deployed'),expected)
    audit=[]
    for name,attack in [('missing seal',lambda items,cad:items.remove(next(x for x in items if x['id']=='D17'))),
        ('duplicate fastener',lambda items,cad:cad.append(next(x for x in cad if x[0]=='F08'))),
        ('wrong quantity',lambda items,cad:next(x for x in items if x['id']=='S06').update(compact_qty='4')),
        ('obsolete drawing',lambda items,cad:next(x for x in items if x['id']=='A04').update(rev='L32')),
        ('duplicate shunt',lambda items,cad:items.append(next(x for x in items if x['id']=='SH-LF-02')))]:
        a,c=copy.deepcopy(order),list(expected);attack(a,c)
        try:validate(a,c,expected)
        except ValueError as e:audit.append([name,str(e),'REJECT','HOLD'])
        else:raise RuntimeError(name+' not rejected')
    write('Faults','injection cause result status',audit)
    data=[]
    for typ in ['MAKE','BUY','CONSUMABLE','RFQ','ALL']:
        subset=[p for p in order if typ=='ALL' or p['type']==typ]
        agg=lambda v:round(sum(float(p[v]) for p in subset),2)
        data.append([typ,len(subset),int(agg('compact_qty')),int(agg('spares')),agg('installed_USD'),agg('spare_USD'),'HOLD'])
    write('Totals','scope unique_ids quantity spares installed_USD spare_USD status',data)
    print(data,flush=True)
if __name__=='__main__':main()
