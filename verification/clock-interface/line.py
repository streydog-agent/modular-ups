"""P40 sensitivity. Do not interpret the swept corners as installed limits."""
from itertools import product
from pathlib import Path
import subprocess

from route import read, ROOT

HERE = Path(__file__).resolve().parent
COUNTS = (1,3,4,6,14,16)


def heading(n):
    return 'fixture' if n==1 else 'compact' if n==3 else 'cold_study' if n in (4,6) else 'excluded'


def divider():
    """Ripple one event at a time. Check complete high/low widths after clear."""
    for wired, order in (('prior', (2,5,5,2)), ('P40', (2,5,2,5))):
        stage = [0]*4
        changes = []
        last = False
        for tick in range(1,1101):
            for i, radix in enumerate(order):
                # Negative-edge cascade. The last-count output drops at wrap.
                stage[i] = (stage[i]+1)%radix
                if stage[i]:
                    break
            q = bool(stage[-1] & (1 if wired=='prior' else 2))
            if last!=q:
                changes.append(tick)
                last = q
        rise, fall, nxt = changes[:3]
        assert nxt-rise==100 and len(changes)==22
        assert all(b-a==100 for a,b in zip(changes,changes[2:]))
        for swap in (False,True):
            high = ((nxt-fall) if swap else (fall-rise))*10
            expected = (wired=='P40' and not swap)
            for error in range(-20,21):
                assert (380<=high+error<=420)==expected
            yield [wired,int(swap),rise,fall,nxt,(fall if swap else rise)*100,high,expected]


def solve(exe, inputs):
    data = ''.join(' '.join(map(str,r))+'\n' for r in inputs)
    out = subprocess.check_output([exe],input=data,text=True)
    lines = [list(map(float,r.split())) for r in out.splitlines()]
    assert len(lines) == len(inputs)
    for (n,first,pitch,tail,stub,z,c,rs,rt,v,rise,dt), (dc,peak,t0,t1,slope,resid,recross) in zip(inputs,lines):
        assert abs(dc-5/(1+rs*(1/120 + (1/rt if rt else 0) + n/96000)))<1e-5
        assert t0<t1 and dc>1
        yield [n,z,c,rs,rt,v,rise,dt,dc,peak,t0,t1,round(t1-t0,5),slope,resid,int(recross)]


def waves(work, lengths):
    exe = work/'edge'
    subprocess.run(['gcc','-O3','-Wall','-Wextra','-Werror','-std=c11',HERE/'edge.c','-lm','-o',exe],check=True)
    (a,b) = lengths
    first,pitch,tail = [max(u,v) for u,v in zip(a[-3:],b[-3:])]
    stub = b[4]
    # Review 1x and 1.25x lengths. Additional cases expose mistuned contacts,
    # a faster edge, open cap and a duplicate far load.
    cases, labels = [], []
    for n in COUNTS:
        for scale,z,c,rs in product((1.,1.25),(108,120,132),(4,12,24),(19,74)):
            for family,load,velocity,rise,impedance in (
                ('target',120,180,4.7,z), ('slow',120,150,6,z),
                ('open',0,180,4.7,z), ('doubled',60,180,4.7,z),
                ('untuned',120,150,1,{108:75,120:170,132:220}[z])):
                cases.append([n,first*scale,pitch*scale,tail*scale,stub,impedance,c,rs,load,velocity,rise,.0125])
                labels.append((family,scale))
    responses = list(solve(exe,cases))
    summary, detail, fine, selections = [], [], [], []
    for n, family in product(COUNTS, ('target','slow','open','doubled','untuned')):
        group = [i for i,r in enumerate(responses) if r[0]==n and labels[i][0]==family]
        assert len(group)==36
        worst = max(group,key=lambda i:responses[i][12])
        corner = responses[worst]
        selected = {worst, max(group,key=lambda i:responses[i][9]),
                    min(group,key=lambda i:responses[i][13])}
        for i in sorted(selected):
            fine.append([*cases[i][:-1],.003125])
            selections.append(i)
        recross = sum(responses[i][-1] for i in group)
        over = sum(responses[i][12]>15 for i in group)
        # Add a separate rough bound on pair mismatch and discretization. The
        # exact per-link irregular stubs and imbalance still need measurement.
        imbalance = (abs(a[-3]-b[-3])+n*abs(a[-2]-b[-2])+abs(a[-1]-b[-1])+4.)*1.25/150
        quant = .0125*(n+4)
        adjusted = corner[12]+imbalance+quant
        pair = 60+20+10+2+10+20+120+adjusted
        margin = 10000/(2*n)-pair-(1 if n%2 else 2)*10000/72
        summary.append([n,heading(n),family,len(group),recross,over,corner[12],imbalance,quant,
                        adjusted,15-adjusted,pair,margin,min(responses[j][13] for j in group),
                        max(responses[j][9] for j in group)])
    refined = list(solve(exe,fine))
    for j,r in zip(selections,refined):
        s = responses[j]
        detail.append([*labels[j],*s,r[12],abs(s[12]-r[12]),r[-1]])
    assert max(r[-2] for r in detail)<1.
    assert all(r[10]>0 and not r[4] for r in summary if r[0]<=3 and r[2]=='target')
    assert all(r[10]<0 for r in summary if r[0]>=14 and r[2]=='target')
    return summary,detail


def bias(lengths):
    budget = next(r for r in read(ROOT/'verification/shared/Demand.csv') if r['load']=='CLK_RAW')
    assert float(budget['SYS5'])==1.23
    lo,hi=25230/101**1.016,22980/99**.94
    rho = .017241*(1+.00393*105)
    head = {r['net']:float(r['pad_to_boundary_mm']) for r in read(ROOT/'electronics/ClockHead/Leads.csv')}
    for n in COUNTS:
        # Per pole hot allowances include junctions and board launches.
        # Each supply and return segment sees all receivers downstream.
        r1 = (head['CLK5_ISO']+head['CLK_R_ISO']+lengths['J1801.1']+lengths['J1801.4']+20)*rho/.024/1000+.12
        rn = (sum(lengths[j+'.'+p] for j in ('J1801','J1802') for p in ('1','4'))+40)*rho/.024/1000+.12
        drop = .0045*(r1*n+rn*n*(n-1)/2)
        # C90029 1u at the limiter in addition to the TX 11.1u.
        c = (1+11.1+1.1*n)*1.25
        # Add 1 mA for limiter quiescent and status LED overhead.
        load = 162+4.5*n+1
        yield [n,heading(n),load,lo,hi,c,c*5.14/(lo-load) if lo>load else "insufficient",r1,rn,drop*1000,
               4.75-drop-load*.135/1000,load*5.14/1000,1.23-load*5.14/1000]


def returns():
    run = [r for r in read(ROOT/'verification/shared/Segments.csv')
           if r['case']=='run' and float(r['pole_mohm'])==1]
    for n in (3,4,6):
        for split in range(1,n+1):
            for head, faults in product((True,False),((),(n,), (1,n))):
                # Union-find over the metallic P2 and C4 line-return nets.
                # No capacitance, transistor leakage or induced current credit.
                sets = list(range(2*(n+1)))
                def bond(a,b):
                    prev,after = sets[b],sets[a]
                    sets[:] = [after if x==prev else x for x in sets]
                for k in range(1,n+1):
                    if k!=split:
                        bond(k-1,k)
                    bond(n+k,n+k+1)
                for j in ((0,) if head else ())+faults:
                    bond(j,n+1+j)
                bypass = sets[0]==sets[n]
                assert bypass == bool((head and faults) or (len(faults)==2 and split>1))
                for export in (0,2.603376,5):
                    signed = (n-split+1)*(2.603376-export)
                    if n==3 and export in (0,5):
                        original = next(r for r in run if int(r['segment'])==split and float(r['export_each_A'])==export)
                        assert abs(float(original['P2_to_head_A'])-signed)<2e-6
                    yield [n,split,int(head),'-'.join(map(str,faults)) or 'none',export,signed,
                           int(bypass),int(head or sets[0]==sets[n+1]),'latched_stop']


def limits():
    budget = next(r for r in read(ROOT/'verification/shared/Demand.csv') if r['load']=='CLK_RAW')
    led = (4.75-1.4)/11.11
    need = 2.8/9.9
    values = [
        ('SYS3V3 before counter and reset','mW',(7+5.2)*3.43,1000*float(budget['SYS3V3'])),
        ('status CTR at low IF versus 50 percent sensitivity','percent',100*need/led,50),
        ('one end across 5.5 V continuous','mW',5.5**2/118.8*1000,500),
        ('both end load at -1 percent, 6 taps','mS',2000/118.8+6000/96000,1000/54),
        ('duplicate end at -1 percent, 6 taps','mS',3000/118.8+6000/96000,1000/54),
    ]
    for ppm in (53,103):
        # Differential tolerance of the two independent clocks in local ticks.
        freq = 100*(1+ppm/1e6)
        err = (freq/100/(1-ppm/1e6)-1)
        values.extend([
            (f'XO +{ppm} ppm versus old LPF','MHz',freq,100.01),
            (f'P40 high at {ppm} ppm','ns',4000*err+6+6+15+35+20,200),
            (f'P40 period at {ppm} ppm','ns',10000*err+20+20,50),
        ])
    for name, unit, use, limit in values:
        yield [name,unit,use,limit,limit-use]
