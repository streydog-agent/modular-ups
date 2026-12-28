"""B7 split-flow pressure balance. Catalogue interpolation, no CFD or temperature credit."""
import csv
from math import exp, sqrt
from pathlib import Path
import sys
from scipy.optimize import brentq

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'thermal'))
from air import fan,CFM,RHO,CP,MU,K


def installed(endpoint=False,volts=12,area=1.,pressure=1.,bypass=1.,loss=1.):
    # A distributed fin bank, full-width upstream screen, baffled common exhaust.
    width,length,count,slot=(79,333,31,810) if endpoint else (102,118,40,1120)
    channels=count-1
    gap=(width-.60*count)/channels
    throat=channels*gap*15
    dh=.002*gap*15/(gap+15)
    aspect=gap/15
    po=96*(1-1.3553*aspect+1.9467*aspect**2-1.7012*aspect**3+
           .9564*aspect**4-.2537*aspect**5)
    def dyn(q,a):
        return RHO/2*(q*CFM/(a*1e-6))**2

    def branch(q):
        v=q*CFM/(throat*1e-6)
        re=RHO*v*dh/MU
        friction=(po/max(re,.01))*(length*.001)/dh
        return ((2.2*loss+friction)*dyn(q,throat)+2*dyn(q,slot*area),re)

    # Two fresh-air inlets, picking up heat in parallel. The common 16 x 13
    # notch passes into the 40 x 14 lower return toward the suction manifold.
    inlet=bypass*area*(165+52) if not endpoint else 0
    def other_dp(q):
        return (loss*(4*dyn(q,inlet)+5*dyn(q,208*bypass)+dyn(q,560)) if inlet else 0)

    def solve(q):
        dp,re=branch(q)
        side=sqrt(dp/other_dp(1)) if inlet else 0.
        total=q+side
        required=dp+loss*(1.5*dyn(total,910)+dyn(total,1030))
        return total,side,required,re
    def residual(q):
        total,_,required,_=solve(q)
        return pressure*fan(volts,total)-required

    q=brentq(residual,0,18)
    total,side,required,re=solve(q)
    assert 0<re<2300 and abs(residual(q))<1e-6
    # Isothermal metal wall, Nu=3.66 trial. Charge 20% area loss to transfer.
    ua=3.66*K/dh*(channels*length*(2*15+gap)*1e-6)*.8
    rate=RHO*CP*q*CFM
    return total,side,required,re,1/(rate*(1-exp(-ua/rate)))


def rows():
    data=list(csv.DictReader((HERE.parent/'protection'/'Trials.csv').open()))
    b2=next(r for r in data if r['role']=='leader' and r['profile']=='high' and r['ticks']=='600')
    assert abs(float(b2['body_max_C_trial'])-63.083617)<1e-5
    b6=next(r for r in csv.DictReader((HERE.parent/'stability'/'Power.csv').open())
            if r['case']=='candidate')
    assert int(b6['cap'])==540 and float(b6['shunt_mOhm'])==1
    rows=[]
    for name,opts in (
        ('clean',{}),('supply 10.2 V',dict(volts=10.2)),('inlet half',dict(area=.5)),
        ('combined',dict(volts=10.2,area=.5,pressure=.8,bypass=.8,loss=1.5)),
        ('bypass crushed',dict(bypass=.25)),('side sealed',dict(bypass=0))):
        for unit in ('B2','B6','DC B4','DC B6'):
            dc=unit.startswith('DC')
            if dc and name in ('side sealed','bypass crushed'):
                continue
            q,side,dp,re,r=installed(endpoint=dc,**opts)
            if dc:
                power=(27.923746+2.896+1.344+11.791 if unit=='DC B4' else
                       sum(float(b6[k]) for k in ('controls_W','bank_W','collector_W','load_wire_W')))
                local=0
            else:
                # Use the same high post and branch contact test on the B6 comparison
                # for conservatism. Allocate all raw guard heat to the local air.
                ip=float(b2['post_hi_A'])
                ib=float(b2['branch_RMS_hi_A'])
                seam=3*ib if unit=='B2' else float(b6['SUM_upper_A'])
                power=(float(b2['station_loss_max_W'])+(.110-.0970575)*ib**2 if unit=='B2'
                       else float(b6['leader_hot_loss_W']))+seam**2*.004+.084/.8
                p0=2*.020*(ip**2+.3**2)+29.2*.053+1
                pf=2*.031*ib**2+.25
                local=max(p0*217/165,pf*217/52,p0+pf)
            exhaust=power/(RHO*CP*q*CFM)
            rise=power*r
            # Independent 5 K recirculation and conductive pickup stress.
            dt=local/(RHO*CP*side*CFM)+5 if side>0 else float('inf')
            def temp(v):
                return '' if dc or not side else v
            rows.append([unit,name,power,q,side,dp,re,exhaust,rise,temp(dt),temp(60-dt),
                         temp(20+dt),temp(25+dt),temp(40+dt),
                         'hold' if dc or (dt+25<=60) else 'fail at 25'])
    for unit in ('station','endpoint'):
        rows.append([unit,'stall','','0','0']+['']*9+['no steady forced flow'])
    return rows
