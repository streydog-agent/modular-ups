"""C1 to C2 alignment, nominal timing and first-order stress sensitivities."""
from __future__ import annotations

import hashlib
from itertools import product
import math

from substrate import HERE, SOURCE, F, k, rows
from paths import Geometry, delay_factor, report
from stack import INSULATOR, COPPER

POWER=HERE.parent/'Power'
POWER_PATHS=(
    ('SYNCIN','J575.1','U501.40','R1802.1'),
    ('SYNCOUT','U501.41','J581.1','R521.1'),
    ('SNS_HI','R9670.2','J7819.1'),
    ('SNS_LO','R9670.4','J7820.1'),
    ('OUT_KP','R502.2','J7821.1'),
    ('OUT_KN','R502.4','J7822.1'),
)


def mates():
    pairs=rows(POWER/'Pairs.csv')
    assert len(pairs)==31
    for folder,field,net in [(POWER,'Power','Net_P'),(HERE,'Control','Net_C')]:
        pads={r['Ref']+'.'+r['Pin']:r for r in rows(folder/'Terminals.csv')}
        for i,pair in enumerate(pairs):
            p=pads[pair[field]]
            assert p['Side']=='F' and p['Net'].rsplit('/',1)[-1]==pair[net]
            assert int(pair['Index'])==i+1
            size=(1.8,3.4) if i in (18,19) else (1.,2.)
            dims=('X_mm','Y_mm','Width_mm','Height_mm')
            for data in (p,pair):
                assert tuple(float(data[d]) for d in dims)==(round(35+2.8*i,2),2.5,*size)
    print('All 31 paired lands match by pin, side, dimensions, position and local net.')


def load(folder):
    path=folder/(folder.name+'.kicad_pcb')
    print(path.name,hashlib.sha256(path.read_bytes()).hexdigest())
    return k.LoadBoard(str(path))


def route_review():
    pcb=load(HERE)
    path=HERE/'Review'/'Paths.csv'
    assert path.read_text()==report(pcb)
    # The first record on a repeated net represents the full bus.
    c={}
    for r in rows(path):
        c.setdefault(r['Net'],r)
    g=Geometry(load(POWER))
    p={}
    for case in POWER_PATHS:
        row=g.measure(*case)
        assert row[4]==2
        p[row[0]]=row
        print('C1',row)
    for a,b in [('CLK_A','CLK_B'),('TX_Y','TX_Z'),('CANH','CANL')]:
        delta=abs(float(c[a]['Total_mm'])-float(c[b]['Total_mm']))
        assert delta<=.001 and not any(int(c[n]['Changes']) for n in (a,b))
        print(a,b,'absolute mismatch mm',round(delta,6))
    for a,b,x,y in [('SNS_HI','SNS_LO','MAIN_P','MAIN_N'),
                    ('OUT_KP','OUT_KN','BR_IN_P','BR_IN_N')]:
        assert all(c[n]['Changes']=='0' for n in (a,b,x,y))
        advance=lambda field:sum(float(c[n][field]) for n in (b,y))-sum(
            float(c[n][field]) for n in (a,x))
        delta=advance('Total_mm')
        assert abs(delta)<.00001
        print(a,b,'C2 / total minus-lead excess mm',round(delta,6),
              round(p[b][-3]-p[a][-3]+delta,6),'total ps',
              round(p[b][-1]-p[a][-1]+advance('Nominal_ps'),3))
    flight=lambda *nets:sum(float(c[n]['Nominal_ps']) for n in nets)
    sync=flight('SYNC_GATE','SYNCIN','SYNCOUT','CLK_FB')
    full=sync+p['SYNCIN'][-1]+p['SYNCOUT'][-1]
    spi=[flight(n) for n in ('SCLK_P','STATUS_P','DIN_P','CS_N_P')]
    print('SYNC C2 / both boards, ps',round(sync,3),round(full,3))
    print('Passive path, three cards / two spans, ps',*[round(n*flight('CLK_A'),3) for n in (3,2)])
    print('SPI spread ps',round(max(spi)-min(spi),3))
    # Hypothetical wiring only. Each board-to-board connection is allocated 80 mm.
    for velocity in (.55,.75):
        print('SYNC two full 80 mm wires at',velocity,'c, total ps',
              round(full+160/(.299792458*velocity),3))


def impedance():
    # IPC-2141 first-order external microstrip expression. Hold 0.60 mm pitch.
    def estimate(w,h):
        z=87/math.sqrt(4.1+1.41)*math.log(5.98*h/(.8*w+COPPER[0]))
        return z,2*z*(1-.48*math.exp(-.96*(.60-w)/h))
    h=INSULATOR[0]
    z,zdiff=estimate(.16,h)
    limits=[estimate(.16*w,h*t)[1] for w,t in product((.8,1.2),(.9,1.1))]
    print('Trial single / differential / low / high, ohm',
          *[round(k,2) for k in (z,zdiff,min(limits),max(limits))])
    print('External 0.16 mm delay ps/mm',round(delay_factor(F,.16),4))


def stress():
    trial=next(r for r in rows(SOURCE/'Supply.csv')
               if (r['Role'],r['Stage'])==('key','run_trial'))
    pin=float(trial['Bucks_W'])
    heat=[5*float(trial['V5_A']),3.3*float(trial['V3V3_A'])]
    loss=pin-sum(heat)
    split=[loss*h/sum(heat) for h in heat]
    print('Converter input A at 12 V, loss W, assigned W and 55 K budgets K/W',
          round(pin/12,5),round(loss,5),[round(v,4) for v in split],[round(55/v,1) for v in split])
    print('Five ideal barrels to first return K/W',round(.15e-3/(5*390*math.pi*.30e-3*.018e-3),2))
    print('88.2 uF banks at 12 V, mJ and mean A over 1 ms',
          round(.5*88.2e-3*12**2,4),round(88.2e-3*12,4))
    # Sensitivity of an isolated 1 nF differential capacitor to charge injection.
    for volts in (3.3,12.):
        print(volts,'V step, 10 / 100 fF asymmetric pickup, ideal uV',
              *[round(volts*f/(1+f/1e6),3) for f in (10,100)])
    print('Nominal reverse post threshold at shunt, uV',round(.163*.002*1e6,3))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    mates()
    route_review()
    impedance()
    stress()
