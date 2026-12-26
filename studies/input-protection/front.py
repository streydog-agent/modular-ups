"""Input path and short protection. Parametric prospective duty only."""
from math import sqrt,exp,log
from itertools import product
from pathlib import Path
from run import ROOT,read,save
D=Path(__file__).parent


def study():
    nets=read(ROOT/'l32/electrical/intended_nets.csv')
    pins=[dict(r) for r in nets if r['Sheet']=='M04' or r['Ref'] in
          ('X101','X121','F101','J101','K8101')]
    for r in pins:
        r['boundary']='intent'
        if r['Ref']=='K8101' and r['Pin']=='2':
            r['Net']='RAW_IN'
            r['boundary']='split for R8400'
    save(D/'Proposed.csv',pins)
    losses=[]
    for v,i,worn in product((10.4,12,18,24,28,31.5),(5,8,11.364,14),(False,True)):
        # Fixed-point sensitivity for constant bias after post-side losses.
        res=dict(clip=10 if worn else 2,wire=.9892*5.2*1.3144,
                 F101=6,port_pair=10 if worn else 2,K8101_pair=20 if worn else 4,
                 R8400=2.06)
        main=dict(front_FETs=12.8,R401=1.05,K402=10 if worn else 2)
        R=sum(res.values())*.001
        aux=8.732
        b=v-i*R
        batraw=(b+sqrt(b*b-4*R*aux))/2
        total=i+aux/batraw
        lv=batraw-i*sum(main.values())*.001
        split={k+'_W':r*.001*total**2 for k,r in res.items()}
        split.update({k+'_W':r*.001*i**2 for k,r in main.items()})
        assert abs(total*v-aux-i*lv-sum(split.values()))<1e-8
        losses.append(dict(post_V=v,main_A=i,worn=worn,aux_A=total-i,total_A=total,
                     BAT_RAW_V=batraw,LV_IN_V=lv,drop_V=v-lv,loss_W=sum(split.values()),**split))
    save(D/'Port.csv',losses)
    duty=[]
    for voltage,r,L,time in product([10.4,32],[5,25,100,250],[.1,1,5],[2,5,50,1000]):
        tau=L*1000/r
        steady=voltage*1000/r
        current=steady*(1-exp(-time/tau))
        i2t=steady**2*1e-6*(time-2*tau*(1-exp(-time/tau))+.5*tau*(1-exp(-2*time/tau)))
        # Independent clamp at switch. Supply continues until current extinguishes.
        clamp=55
        energy=.5*L*1e-6*current**2*clamp/(clamp-voltage)
        duty.append(dict(post_V=voltage,R_mohm=r,L_uH=L,delay_us=time,
                         asymptotic_A=steady,initial_A_us=voltage/L,duty_A=current,
                         pre_open_A2s=i2t,clamp_J=energy,clamp_W=current*clamp,
                         clamp_decay_us=L*current/(clamp-voltage),bounded_pack=False))
    assert max(r['duty_A'] for r in duty)>6000
    save(D/'Short.csv',duty)
    pre=[]
    for C,R in product([.00056664,.0534428,.1783616],[21.78,22.22]):
        for leak in [0,.001,.004]:
            d=leak*R
            pre.append(dict(C_mF=C*1000,R_ohm=R,leak_mA=leak*1000,
                ideal_loss_J=C*512,initial_A=32/R,stall_W=1024/R,
                stall_32s_J=32*1024/R,stall_to_200J_s=200*R/1024,
                time_s=.1+R*C*log((32-d)/(.07801-d)) if d<.07801 else 'unreachable'))
    save(D/'Precharge.csv',pre)
