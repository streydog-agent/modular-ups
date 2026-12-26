"""Reachability quotient, adverse leakage and independent island bleeds."""
from pathlib import Path
from math import exp,log
from itertools import product
from run import ROOT,save,read
D=Path(__file__).parent


def study():
    # Terminal states collapse to supply, charging and low-bulk reachability.
    states=[]
    for relay,fp,ft,ret,guard,diode,iso,source in product(
             ('open','closed','weld'),(0,1),(0,1),(0,1),
             ('open','intact','short'),('open','intact','short'),(0,1),(0,1)):
        through=relay!='open' and fp and ft and ret
        export=bool(through and diode!='open')
        refill=bool(through and diode=='short')
        local_from_lv=bool(iso and guard!='open')
        # Upper FET or body diode is assumed conductive for charging, upper
        # short required for high-to-low refill through a shorted guard.
        states.append(dict(K501=relay,F501=fp,F1101=ft,return_ok=ret,
                   D503=guard,D504=diode,Q_ISO=iso,battery_feed=source,
                   can_export=export,head_to_local=refill,
                   battery_to_head=bool(local_from_lv and source and export),
                   head_to_LV_if_upper_short=bool(refill and guard=='short' and iso),
                   trap_C502=True,trap_C501=True,open_return_lock=not ret))
    save(D/'Topology.csv',states)
    old=read(ROOT/'consolidation/review/Banks.csv')
    for r in old:
        t=float(r['total_mF'])*.001
        drop=float(r['leak_mA'])*.02222
        if drop>=.07801:
            assert r['time_32V_s']=='unreachable'
        else:
            assert abs(.1+22.22*t*log((32-drop)/(.07801-drop))-float(r['time_32V_s']))<1e-6
    caps=[]
    for base,stations in ((50,3),(160,14),(160,16),(163.2,16),(110,16)):
        for n in range(stations+1):
            for inputs in range(n+1):
                mf=base+n*1.1476+inputs*.56664
                a=exp(-31.9/(.02222*mf))
                caps.append(dict(bank_mF=base,stations=stations,local=n,lv=inputs,
                       total_mF=mf,remaining_mF=180-mf,energy_50V_J=1.25*mf,
                       limit_32s_mA=(.07801-32*a)/(.02222*(1-a)),
                       initial_stall_W=32**2/21.78))
    for ref in (53.4428,178.3616,181.5616):
        assert any(abs(r['total_mF']-ref)<1e-8 for r in caps)
    save(D/'Islands.csv',caps)
    leaks=[]
    for n,known in [(3,.1792),(16,.6717)]:
        for scale,active,extra in product((1,40),(1,n),(0,.01,.05,.656)):
            ma=known+active*(2*32/200.7/scale+extra)
            leaks.append(dict(stations=n,loaded_dividers=active,old_proxy_mA=known,
                              ratio_scale=scale,per_can_probe_mA=extra,subtotal_mA=ma,
                              balance_mA=1-ma,stuck_bleed_mA=ma+32/9.9))
    save(D/'Leakage.csv',leaks)
    dis=[]
    for segment,C,v,R in [('local',.0011476,52.5,10000),('can',.00816,51,1000),
                         ('head',.05,51,220),('pod',.110,51,100),('LV',.00056664,32,10000)]:
        for ua in (0,50,500,5000):
            r=1.01*R
            residual=ua*1e-6*r
            time=r*C*log((v-residual)/(.5-residual)) if residual<.5 else 'replenished'
            dis.append(dict(zone=segment,bleed_ohm=R,feed_uA=ua,voltage_floor=residual,
                            endpoint_s=time,initial_W=v*v/(R*.99),energy_J=.5*C*v*v))
    save(D/'Discharge.csv',dis)
