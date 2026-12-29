"""Offline routing test. This checks connectivity, never in-circuit insulation or live return."""
from collections import defaultdict, Counter
from itertools import combinations, pairwise
import sys
from shop import record
from terminals import HERE, NETS, NET, PADS, ST, C3, read


def copper():
    # Use the delivered cut sheet, independent of path generation.
    for r in read(HERE/'Cuts.csv'):
        nodes=[r['A'],r['B']]
        if r['Window']:
            nodes.insert(1,r['Window'])
        for start,finish in pairwise(nodes):
            yield r['ID'],start,finish
    for n in range(1,8):
        yield 'H-WET','Wet.'+str(n),'WetBar'


def joined(links):
    graph=defaultdict(set)
    for _,a,b in links:
        graph[a].add(b)
        graph[b].add(a)
    groups={}
    for k in graph:
        if k in groups:
            continue
        stack=[k]
        seen=set()
        while stack:
            v=stack.pop()
            if v not in seen:
                seen.add(v)
                stack.extend(graph[v]-seen)
        groups.update(dict.fromkeys(seen,seen))
    return groups


def bare():
    expect={g:set(ends) for g,ends in NETS.items()}
    for n in ('3','4'):
        expect['PARK_'+n].add('FanSeal.'+n)
    links=list(copper())
    ends=set().union(*expect.values())
    assert len(ends)==227 and len(links)==145
    starts={g:min(p) for g,p in expect.items()}
    def matches(edges):
        net=joined(edges)
        return all(net.get(k,set()) & ends == expect[g] for g,k in starts.items())
    assert matches(links)
    records=read(HERE/'Continuity.csv')
    pairs={(r['Group'],r['From'],r['Probe']) for r in records}
    assert len(pairs)==len(records)==122
    for g,p in NETS.items():
        for other in sorted(p)[1:] or ['ISOLATE']:
            assert (g,min(p),other) in pairs
    yield ['Detached ends','Reference star',len(records),'match','Includes two individual park witnesses','HOLD']
    for i in range(len(links)):
        assert not matches(links[:i]+links[i+1:]), links[i]
    yield ['Detached ends','Single open',len(links),'reject','Each cut window split and seven WET spokes','HOLD']
    n=0
    for a,b in combinations(starts.values(),2):
        assert not matches(links+[('Bridge',a,b)]), (a,b)
        n+=1
    assert n==5460
    yield ['Detached ends','Unlike group short',n,'reject','Every pair of 105 conductor groups','HOLD']
    for a,b in (('JBAT2.1','JBAT2.2'),('JA9105.S1','JA9105.S2'),('JB9105.S7','JB9105.S8'),
                ('JB9105.S11','JB9105.S12'),('J1801.C2','J1801.C3'),('Power.J570.1','Power.J571.1'),
                ('J102.4','J103.9'),('S9400.11','S9400.21'),('Power.J7836.1','Power.J7835.1')):
        change={a:b,b:a}
        assert NET[a]!=NET[b]
        assert not matches([(k,change.get(x,x),change.get(y,y)) for k,x,y in links])
        yield ['Detached ends','Swap',1,'reject',a+' with '+b,'HOLD']


def return_check():
    # No device models. Only permanent metal between field pins and like
    # KiCad net names within a single board. Do not tie nets across cards
    # by spelling. Load and key are passive connector endpoints here.
    seams=[]
    for r in read(C3/'Mates.csv'):
        if r['Status']!='contact' or r['Interface']!='seam':
            continue
        seams.append(('Seam',r['Left']+'/'+r['Pin_L'],r['Right']+'/'+r['Pin_R']))
    fixed=[]
    for role in ('S01','S02','S03'):
        fixed += [(k,role+'/'+a,role+'/'+b) for k,a,b in copper()]
        for name,p in PADS.items():
            owner=name.split('.')[0]
            fixed.append(('PCB',role+'/'+name,role+'/'+owner+'::'+p['Net']))
    common='INV/J9106.P2'
    trace=joined(fixed+seams)
    for role in ('S01','S02','S03'):
        for k in ('Power.J554.1','JBAT2.2','Control.J1402.1','JB9105.P2'):
            assert role+'/'+k in trace[common]
        for k in ('JBAT2.1','JA9105.P1','J1801.C1','J1801.C4','J1802.C1','J1802.C4'):
            assert role+'/'+k not in trace[common]
    yield ['Three stations','P2 common copper',3,'match','No local C1 or C4 tie to P2','HOLD']
    opens=[e for e in seams if e[2].endswith('/JA9105.P2')]
    assert len(opens)==3
    for cut in opens:
        links=fixed+[e for e in seams if e!=cut]
        graph=joined(links)
        _,left,right=cut
        assert right not in graph.get(left,set())
        yield ['Three stations','Open P2',1,'separate',left+' to '+right,'HOLD']
        if not left.startswith('INV'):
            wrong=[('Foreign',x,x.split('/')[0]+'/'+clock) for x,clock in
                   ((left,'J1802.C4'),(right,'J1801.C4'))]
            bad=joined(links+wrong)
            assert right in bad[left]
            yield ['Three stations','False P2 proof',1,'reject',left+' to '+right+' via two C4 faults','HOLD']


def cap():
    n=0
    terms={r['Pad']:r['Net'] for r in read(C3/'Pins.csv') if r['Scope']=='Cap'}
    for r in read(ST/'KeyHarness.csv'):
        for endpoint in ('Crimp','To','Branch'):
            if r[endpoint]:
                assert terms[r[endpoint]]==r['Net']
                n+=1
    assert n==10
    yield ['Single key','Fitted endpoints',n,'match','Keep R1801 and R1802 separate','HOLD']


def checks():
    yield from bare()
    yield from return_check()
    yield from cap()


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--write'])
    record('Inspection','Fixture Check Cases Expect Coverage State',checks(),bool(sys.argv[1:]))
