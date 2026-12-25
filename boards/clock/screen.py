"""Offline operating cap windows and differential transmission-line sensitivity. Standard library only."""
from pathlib import Path
from itertools import product
from math import exp, log, tanh, sqrt
import csv

HERE = Path(__file__).resolve().parent


def write(file, rows):
    with (HERE/file).open('w') as f:
        out = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def codes():
    parts = {r['Reference']:r['Candidate'] for r in csv.DictReader((HERE/'parts.csv').open())}
    assert (parts['R1301'],parts['R1302'],parts['R1303']) == ('120R 1% 0.5W','2k20 1%','3k32 1%')
    rows = []
    for name, current, value, low, high, wrong in [('HEALTH',.002,2200,4.1,4.7,3320),
                                                   ('DOCK',.001,3320,3.1,3.55,2200)]:
        for label, resistance in [('normal',value),('codes exchanged',wrong),
                                  ('short',0),('double termination',value/2)]:
            # Current tolerance 2%, resistor 1%, measurement gain 1%, offset 20 mV.
            # Series path 0..5 ohm includes contacts, closed switches and wiring.
            lo = current*.98*resistance*.99*.99-.020
            hi = current*1.02*(resistance*1.01+5)*1.01+.020
            inside = low<=lo and hi<=high
            outside = high<lo or low>hi
            assert inside if label=='normal' else outside
            rows.append(dict(loop=name,case=label,low_V=round(lo,5),high_V=round(hi,5),
                             expected='inside' if inside else 'outside',
                             window_low_V=low,window_high_V=high,status='HOLD'))
    write('codes.csv',rows)


def edge(n, link, z, c, rs, tail, dt=.025):
    """One rising edge. Voltage waves on n+1 lossless lines with capacitive shunts.
    Units ns, pF, mm. Nodes are source with near terminator, n receivers, end.
    """
    lengths=link if isinstance(link,tuple) else (link,)*(n+1)
    assert len(lengths)==n+1
    delays=[round(x/180/dt) for x in lengths]
    assert min(delays)>0
    g = [1/120+1/rs]+[1/96000]*n+[1/120 if tail else 0]
    caps = [8]+[c]*n+[3]
    y = [gj+(1 if j in (0,n+1) else 2)/z for j,gj in enumerate(g)]
    alpha = [1-exp(-dt*gj*1000/cj) for gj,cj in zip(y,caps)]
    dc = -5/rs/sum(g)
    volt = [dc]*(n+2)
    # Each line starts at its exact negative DC steady state.
    plus, minus = [], []
    for j in range(n+1):
        current = dc*sum(g[j+1:])
        plus.append((dc+current*z)/2)
        minus.append((dc-current*z)/2)
    pos = [[v]*d for v,d in zip(plus,delays)]
    neg = [[v]*d for v,d in zip(minus,delays)]
    early = [None]*n
    late = [None]*n
    peak = 0
    reentry = 0
    for k in range(round(120/dt)):
        t = k*dt
        drive = 5*tanh(log(9)*(t-15)/4.7)
        p = [vec[k%len(vec)] for vec in pos]
        m = [vec[k%len(vec)] for vec in neg]
        for j in range(n+2):
            inc = (p[j-1] if j else 0)+(m[j] if j<=n else 0)
            source = drive/rs if j==0 else 0
            volt[j] += alpha[j]*((2*inc/z+source)/y[j]-volt[j])
            if j==0 or j>n:
                continue
            val = volt[j]
            peak = max(peak,val)
            if val >= -.2 and early[j-1] is None:
                early[j-1] = t
            if val >= .2 and late[j-1] is None:
                late[j-1] = t
            if late[j-1] is not None and val < -.2:
                reentry = 1
        # Each outgoing wave equals its launch node voltage less the
        # incoming wave from the same line at the same node.
        for j in range(n+1):
            loc=k%delays[j]
            pos[j][loc],neg[j][loc] = volt[j]-m[j],volt[j+1]-p[j]
    assert None not in early and None not in late
    return dict(stations=n,segment_mm=link,Z_ohm=z,tap_pF=c,driver_ohm=rs,
                end_ohm=120 if tail else 'open',dc_V=round(-dc,4),
                peak_V=round(peak,4),first_ns=round(min(early)-15,4),
                last_ns=round(max(late)-15,4),span_ns=round(max(late)-min(early),4),
                recross_400mV=reentry,status='HOLD')


def line():
    rows = []
    for n, link, z, c, rs, load in product([3,16],[108,180,288],[108,120,132],
                                           [4,12,24],[19,74],[True,False]):
        rows.append(edge(n,link,z,c,rs,load))
    write('edges.csv',rows)
    for n, end in product([3,16],[120,'open']):
        cases = [r for r in rows if r['stations']==n and r['end_ohm']==end]
        worst = max(cases,key=lambda r:r['span_ns'])
        print(n,end,len(cases),'peak',max(r['peak_V'] for r in cases),'span',worst['span_ns'],
              'above 15 ns',sum(r['span_ns']>15 for r in cases),
              'recross',sum(r['recross_400mV'] for r in cases))
        print(worst)
    for args in [(3,180,120,12,19,True),(16,180,120,12,19,True),(16,288,132,24,74,True)]:
        a = edge(*args)
        b = edge(*args,dt=.0125)
        print(a,b['span_ns'])
        assert abs(a['span_ns']-b['span_ns'])<.5


def rails():
    # Screening basis from L3.2 timing.py. Only the receiver current traverses the chain.
    rows = []
    for n in range(1,17):
        for length in [108,180,288]:
            c_uF = 11.1+1.1*n
            load = 162+4.5*n
            excess = 300-load
            assert excess>0
            r = .05+.17*length/1000
            drop = 2*r*.0045*n*(n+1)/2
            rows.append(dict(stations=n,segment_mm=length,rail_uF=round(c_uF,1),
                             current_mA=load,excess_mA=excess,
                             ramp_ms=round(c_uF*5/excess,4),
                             drop_mV=round(drop*1000,3),minimum_V=round(4.75-drop,4),
                             status='HOLD'))
    write('rails.csv',rows)
    for h in (.20,.22,.24):
        z0 = 87/sqrt(4.2+1.41)*log(5.98*h/(.8*.25+.035))
        print('h',h,'Zdiff',round(2*z0*(1-.48*exp(-.96*.50/h)),2))


if __name__=='__main__':
    codes()
    rails()
    line()
