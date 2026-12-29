"""Station current demand for the Power copper review, never a control setting.

The NTS input, P1 tees and branch fuse links share one ideal DC voltage in
this zero-wire-drop sensitivity. Split *gross* branch watts, take local
Control/Power auxiliary from P1 once, then sum net exports to the inverter.
Boost efficiency spans Power battery terminals to gross P1 delivery.
Separate sheet-loss and harness studies must not add the same watts twice.
"""
import argparse
import csv
import io
from itertools import product
from math import isclose
from pathlib import Path

HERE=Path(__file__).resolve().parent
E=HERE.parents[1]/'electronics'
ROLES=('S01','S02','S03')
POSITION=('near','middle pilot','far key')
K402=16.0  # Omron G2R-1A-E carry. No interruption credit.
K501=15.0  # Omron G9EJH-1-P-E carry only.
BRICK=.80
AC=450.


def source(name):
    return list(csv.DictReader((E/name).read_text().splitlines()))


def rows():
    bias={r['Stage']:r for r in source('Control/Reconcile.csv')}
    c3=(E/'Interconnect/BOM.csv').read_text()
    assert 'F101,0314020.MXP,20 A' in c3
    for ref in ('F501','F1101'):
        assert ref+',0314010.MXP,10 A' in c3
    points=product(('run','run_trial'),(.91,.80),(50.,48.,46.),
                   ('equal','near240','far240'),(.95,.90),(12.,24.))
    for stage,inv,bus,split,boost,battery in points:
        r=bias[stage]
        aux=[float(r['Member_W'])]*2+[float(r['Key_W'])]
        assert isclose(sum(aux),float(r['Three_stations_W']),abs_tol=.0001)
        assert isclose(sum(aux)/BRICK,float(r['Before_80pct_brick_W']),abs_tol=.0001)
        load=AC/inv
        gross=load+sum(aux)/BRICK
        share=[gross/3]*3
        if split!='equal':
            share=[(gross-240.)/2]*3
            share[0 if split=='near240' else 2]=240.
        bias_a=[w/BRICK/bus for w in aux]
        branch=[w/bus for w in share]
        net=[a-b for a,b in zip(branch,bias_a)]
        assert isclose(sum(net),load/bus) and min(net)>0
        duty=1-boost*battery/bus
        assert 0<duty<1
        for i,station in enumerate(ROLES):
            pack_a=share[i]/(boost*battery)
            low_side=pack_a-branch[i]
            assert isclose(low_side,pack_a*duty)
            assert isclose(low_side+net[i]+bias_a[i],pack_a)
            exceeded=[]
            for label,amps,limit in (('K402 carry',pack_a,K402),('F101 mark',pack_a,20.),
                           ('K501 carry',branch[i],K501),('F501/F1101 mark',branch[i],10.),
                           ('F9673 mark',bias_a[i],2.)):
                if amps>=limit:
                    exceeded.append(label)
            yield dict(Aux=stage,NTS_eta=inv,P1_V=bus,Split=split,Boost_eta=boost,
                       Loaded_V=battery,Station=station,Position=POSITION[i],
                       NTS_AC_W=AC,NTS_DC_A=load/bus,Brick12_W=aux[i],Brick12_A=aux[i]/12.,
                       P1_bias_A=bias_a[i],Gross_branch_W=share[i],K501_F501_F1101_A=branch[i],
                       J7844_J554_A=net[i],Trunk_to_NTS_A=sum(net[i:]),
                       J7840_K402_A=pack_a,Leg_mean_A=pack_a/2,
                       LS_pair_mean_A=low_side,Min_loaded_V_at_K402_carry=share[i]/(K402*boost),
                       Mean_reaches=' + '.join(exceeded) or 'none',
                       NTS_basis='trial' if inv==.8 else ('typical linear' if bus==50 else 'extrapolated'),
                       State='HOLD')


def report():
    out=io.StringIO()
    data=list(rows())
    writer=csv.DictWriter(out,fieldnames=list(data[0]),lineterminator='\n')
    writer.writeheader()
    for row in data:
        writer.writerow({k:f'{v:.6f}' if isinstance(v,float) else v for k,v in row.items()})
    return out.getvalue()


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    target=HERE/'Demand.csv'
    if args.write:
        target.write_text(report())
    assert target.read_text()==report()
    for q in rows():
        if q['P1_V']==48 and q['Station']=='S03' and q['Split']=='equal' and q['Loaded_V']==12:
            print(q['Aux'],q['NTS_eta'],q['Boost_eta'],round(q['Gross_branch_W'],3),
                  round(q['J7840_K402_A'],3),round(q['Min_loaded_V_at_K402_carry'],3),q['Mean_reaches'])
