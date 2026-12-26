"""Expected matrices for loose passive harness articles. No equipment or hardware access."""
from stock import rows, out, D
from collections import defaultdict
import math
def expected():
    spans=rows(D/'Connections.csv')
    groups=defaultdict(list)
    for p in spans:
        k=p['Span']
        if p['Evidence'] in ('sidecar','mate','blind'):
            n=int(k[1:])
            a='H06' if n<=62 else 'H02-A' if n<=154 else 'H02-B' if n<=188 else 'H02-C' if n<=222 else 'H04'
        elif p['Evidence']=='hybrid':a='H01-'+p['Instance']
        elif p['Evidence']=='wire' and p['Cut_ID'].startswith(('W','J5')):a='H05-'+p['Instance']
        elif p['Evidence']=='trunk':a='H02-T-'+p['From'][:3]
        elif k in ('B0017','B0018','B0019','B0020'):a='H03-S05'
        else:continue
        groups[a].append(p)
    matrix=[];summary=[]
    for k,group in sorted(groups.items()):
        a=[p['From'] for p in group]
        b=[p['To'] for p in group if p['Evidence']!='blind']
        nominal={(p['From'],p['To']) for p in group if p['Evidence']!='blind'}
        assert len(a)==len(set(a)) and len(nominal)==len(b)==len(set(b))
        if k=='H04':
            assert len(a)==18 and len(b)==8
            assert all('J107.S' in y or 'J1806.' in y for y in b)
        elif k.startswith('H02-T'):
            assert len(a)==len(b)==12
        elif k.startswith('H02-'):
            assert len(a)==len(b)==18
        elif k.startswith('H01-'):assert len(a)==len(b)==12
        elif k.startswith('H05-'):assert len(a)==len(b)==17
        elif k=='H06':assert len(a)==len(b)==28
        else:assert k=='H03-S05' and len(a)==len(b)==4
        # Compare all exposed ends, including both sides of blind wells,
        # with each other and case. No copper, loads or shunt elements present.
        from itertools import combinations
        points=a+b+['case']
        assert len(set(points))==len(points)
        for x,y in combinations(points,2):
            matrix.append(['FX-'+k,x,y,'identity' if (x,y) in nominal else 'open','','',''])
        order={x:i for i,x in enumerate(points)}
        def observed(g):
            # Derive closure of each connected component, including same-side
            # faults that cannot be seen through an insulated opposite well.
            adj=defaultdict(set)
            for x,y in g:
                adj[x].add(y);adj[y].add(x)
            seen=set();active=set()
            for x in points:
                if x in seen:continue
                pending=[x];cluster=set()
                while pending:
                    y=pending.pop()
                    if y in cluster:continue
                    cluster.add(y)
                    pending.extend(adj[y]-cluster)
                seen.update(cluster)
                active.update(combinations(sorted(cluster,key=order.get),2))
            return active
        assert observed(nominal)==nominal
        tests=0
        for edge in nominal:
            assert observed(nominal-{edge})!=nominal
            tests+=1
        for pair in combinations(a+['case'],2):
            assert observed(nominal|{pair})!=nominal
            tests+=1
        for (x,y),(u,v) in combinations(sorted(nominal),2):
            assert observed((nominal-{(x,y),(u,v)})|{(x,v),(u,y)})!=nominal
            tests+=1
        summary.append(['FX-'+k,len(a),len(b),len(nominal),math.comb(len(points),2)-len(nominal),tests])
    assert len(groups)==15
    out('FixtureMatrix','Fixture Test_A Test_B Expected Serial Result Inspector',matrix)
    out('FixtureIndex','Fixture A_count B_count Identity Open Digital_rejects',summary)
def power():
    screen=[]
    for current in [5,10,12,20,50,120,125]:
        for contact in [.05,.25,.5,1]:
            screen.append([current,contact,round(current*contact,4),round(current**2*contact/1000,5),
                           round(250/current**2,6),'illustrative 250 mW per contact. no rating credit'])
    out('Contact','Trial_A Trial_mOhm Drop_mV Heat_W R_at_250mW_mOhm Basis',screen)
if __name__=='__main__':expected();power()
