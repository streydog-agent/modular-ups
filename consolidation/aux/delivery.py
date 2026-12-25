"""Reconcile local window at Control with VCC at U501 including the interboard loom."""
from pathlib import Path
import csv,json,math
D=Path(__file__).resolve().parent
boards={b['id']:b for b in json.loads((D.parent/'review/geometry.json').read_text())}
def table(p):
    with (D/p).open() as file:return list(csv.DictReader(file))
wire={r['from']:r for r in table('../mechanical/WireStudy.csv')}
def hot(board):
    b=boards[board]
    # Sum every positive-rail segment and full via barrel at 100 C. Branches
    # in parallel or after VCC are intentionally included as series resistance.
    rho=1.724e-8*(1+.00393*80)
    copper=sum(math.hypot(x-X,y-Y)/(.070*w) for _,n,x,y,X,Y,w in b['tracks'] if n.lstrip('/')=='V10_AUX')
    holes=sum(1.6/(math.pi*drill*.025) for n,x,y,d,drill in b['vias'] if n.lstrip('/')=='V10_AUX')
    return rho*(copper+holes)*1e6
control,power=hot('Control'),hot('Power')
pair=sum(float(wire[j]['R100_mOhm']) for j in ('J570','J571'))
assert control>0 and power>0 and pair>0
window=table('Window.csv')
rows=[]
for tol in [.1,.35]:
    cases=[r for r in window if abs(float(r['total_R_percent'])-tol)<1e-7]
    assert len(cases)==32 and all(440<float(r['R8204_ohm'])<444 for r in cases)
    low=min(float(r['UV_fall_min']) for r in cases)
    high=max(float(r['OV_rise_max']) for r in cases)
    for ma in [43.66,50.,65.,80.]:
        # Additional PGND spreading, solder and other series loss sensitivity.
        for extra in [0,50,100,250]:
            mv=ma*(control+power+pair+extra)/1000
            lower_margin=1000*(low-9.975)-mv
            upper_margin=1000*(11.025-high)
            rows.append([tol,ma,round(control,4),round(power,4),round(pair,4),extra,
                round(mv,4),round(lower_margin,4),round(upper_margin,4),
                'INSIDE' if min(lower_margin,upper_margin)>=0 else 'OUTSIDE','HOLD'])
            if tol==.1 and ma==80. and extra==100:
                print(rows[-1])
                assert min(lower_margin,upper_margin)>0
with (D/'Delivery.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('R_error_pct mA Control_mOhm Power_mOhm Pair_mOhm Extra_mOhm Drop_mV Low_margin_mV High_margin_mV Static_window Release'.split())
    w.writerows(rows)
