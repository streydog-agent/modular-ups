"""Fixed DP1 station positions. Phase 2 comes from the power controller."""
import csv
from fractions import Fraction
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def slot(n,i):
    """i is the zero-based physical index. Include every vacant position."""
    return (i*(5 if n==14 else 1)) % n


def launch(n,i):
    # R1 slot identity stays unchanged. Pick one of each antipodal pair.
    return ((1000 if n%2 else 500)*slot(n,i)+n//2)//n


def tables(launches):
    with (ROOT/'studies/clock-validation/Budget.csv').open() as f:
        line={int(r['stations']):float(r['relative_ns']) for r in csv.DictReader(f)}
    with (ROOT/'l32/clock/Profiles.csv').open() as f:
        prior=list(csv.DictReader(f))
    profiles=[]
    margins=[]
    for n in range(1,17):
        ordered=[]
        old_edges=set()
        for i in range(n):
            t=launch(n,i)
            # Bench broadcast rose 4 ns before first XO sample. Capture plus
            # core launch = 2 clocks + 6 clocks after this first sample.
            assert launches[n,i+1]==84+10*t
            old=prior[len(profiles)]
            assert [int(old[k]) for k in ('n','position','slot')]==[n,i+1,slot(n,i)]
            for leg in (1,2):
                ordered.append(((t+500*(leg-1))%1000,i,leg))
                old_edges.add((int(old['delay_ticks'])+500*(leg-1))%1000)
            profiles.append(dict(stations=n,position=i+1,slot=slot(n,i),CH1_ticks=t,
                CH2_ticks=(t+500)%1000,SYNCOUT_nominal_ticks=(t+250)%1000,
                RTL_rx_to_tx_ns=launches[n,i+1],clock_scope='fixture' if n in line and n<=3 else 'excluded',
                authorized_W=0))
        ordered.sort()
        ids=[t for t,_,_ in ordered]
        assert ids==[(1000*k+n)//(2*n) for k in range(2*n)]
        assert len(old_edges)==(n if n%2==0 else 2*n)
        # Pairwise R1 line screen includes 10 ns rounding, so subtract from
        # ideal spacing. Extra internal errors may have opposite signs.
        edges=[(i+1,j) for _,i,j in ordered]
        extra=max((int(a==2)+int(b==2))*10000/72 for (_,a),(_,b) in pairwise(edges+[edges[0]]))
        nominal=10000/(2*n)
        margin=''
        if n in line:
            margin=round(nominal-line[n]-extra,3)
        margins.append(dict(stations=n,ideal_gap_ns=round(nominal,3),
            min_rounded_gap_ns=10*min(b-a for a,b in pairwise(ids+[1000])),
            old_unique_slots=len(old_edges),DP1_unique_slots=len(ids),
            line_and_CH1_ns=line.get(n,''),extra_interleave_ns=round(extra,3),
            trial_min_gap_ns=margin,order=' '.join(f'{i}.{leg}' for i,leg in edges),
            status='screen only' if n in (1,3) else 'excluded'))
    assert len(profiles)==136
    return profiles,margins


def vacancies():
    for mask in range(8):
        chain=sorted(((launch(3,i)+500*(j-1))%1000,i+1,j)
                     for i in range(3) for j in (1,2) if mask&(1<<i))
        yield dict(active_positions=' '.join(str(i+1) for i in range(3) if mask&(1<<i)),
                   cyclic_order=' '.join(f'{i}.{j}' for _,i,j in chain),
                   rising_ticks=' '.join(str(t) for t,_,_ in chain),
                   cold_only=True,live_loss='all stop',authorized_W=0)


def comparison(lines):
    # Independent nominal divider, gain and code check across uint16_t.
    parallel=1/(Fraction(1,10000)+Fraction(1,170000))
    full=2500*(1+Fraction(1800,10000))*parallel/(100+9+9530+parallel)*8
    assert abs(float(full)-11679.6991)<0.0001
    selected={0,1,11,12,1000,4630,4762,10318,10828,11364,11400,11679,11680,12021,65535}
    assert len(lines)==65536
    for i,row in enumerate(lines):
        ma,ok,code=map(int,row.split(','))
        expected=(i*1000)//full
        valid=i==0 or (expected>0 and i<=full)
        assert i==ma and ok==valid and code==(expected if valid else 0)
        if i in selected:
            nominal=float(full*code/1000)
            yield dict(request_sum_mA=i,nominally_representable=valid,
                       comparison_per_mille=code,ISETA_mV=round(nominal/8,3),
                       per_leg_mA=round(nominal/2,3),sum_mA=round(nominal,3),authorized_W=0)
