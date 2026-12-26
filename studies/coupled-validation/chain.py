"""Cross-check sampled regulation, the passive ladder and all single removals."""
from pathlib import Path
from itertools import product
from run import STUDIES,save,module
import numpy as np
import stability
import model

D=Path(__file__).parent
loops=module('loop',STUDIES/'outer-loop/loop.py')
timing=module('timing',STUDIES/'loss-timing/timing.py')
ripple=module('ripple',STUDIES/'reservoir-ripple/ripple.py')


def impedance(ids, mean, q, par, resistance, cap, khz):
    f=np.geomspace(1,khz*500,160)
    s=2j*np.pi*f
    hv=48.6+(.0004+.00035*np.minimum.outer(ids,ids)+np.diag(resistance))@(mean*q)
    z, *_=ripple.split(s,par,True)
    head,path=ripple.network(s,ids,par,cap,resistance)
    z0,H=stability.stage(s,khz,True)
    battery=.01+.015*(ids%6)+s[:,None]*(.5+ids%5)*1e-6
    filters=.005+1/(s[:,None]*(.000376+.000047*(ids%4)))
    source=1/(1/battery+1/filters)
    den=(z0+H)[:,None]+source
    conductance=q*(q+mean*H[:,None]/hv)/den
    eye=np.eye(len(ids))
    zpass=np.linalg.inv(np.linalg.inv(path+head[:,None,None])+eye/z[:,None,None])
    interaction=zpass*conductance[:,None,:]
    sigma=np.linalg.svd(eye+interaction,compute_uv=False)[:,-1]
    zpaths=path+eye/(1/z[:,None,None]+conductance[:,None,:])
    ys=np.linalg.inv(zpaths).sum(axis=(1,2))
    yload=-(q@mean)/48/(1+s*.00012)
    return dict(min_sigma=sigma.min(),worst_Hz=f[sigma.argmin()],
                max_CPL_ratio=max(abs(yload/(ys+1/head))),
                max_battery_ratio=abs(source/(z0+H)[:,None]).max())


def study():
    coupled, incident=[], []
    for n,reverse in product((1,3,14,16),(False,True)):
        pos=np.arange(1,n+1)
        volts=np.array(([24.,18.,12.] if n==3 else [24.]*(max(n-2,1))+[12.,12.])[:n])
        if reverse: volts=volts[::-1]
        cap=.032 if n<=3 else .120
        branch=.020+.005*(pos%5)+.001*volts
        q=.88*volts/48
        mean=7.5+.25*(pos%3)
        power=q*mean*48
        for loss in range(n+1):
            mask=pos!=loss
            ids=pos[mask]
            key=dict(n=n,ordering='reverse' if reverse else 'forward',lost=loss)
            if loss:
                incident.append(key|timing.removal(power,max(0,sum(power)-103),loss-1,
                                                    cap,.00553,47.52,1000))
            if not len(ids):
                continue
            for mode,khz,latency in [('slots',100,1),('skew',110,2),('missing_clock',67.5,12),
                                      ('free',90,4)]:
                angle=np.round((ids-1)/n,3)
                if mode=='free': angle=None
                if mode=='skew': angle=angle+.02*(-1.)**ids
                par=(656,4,20,12,4.7,3,1,70)
                ac,parts=ripple.solve(ids,q[mask],mean[mask],par,khz,angle,
                                      cap,branch[mask],n=256,mismatch=True)
                amp=(q*mean)[mask]
                params=loops.plant(ids,amp,branch[mask],cap,latency,1)
                margins=loops.dynamics(params,latency)
                transient,_=loops.step(params,amp,latency,.03,steps=180)
                sweep=impedance(ids,mean[mask],q[mask],par,branch[mask],cap,khz)
                load,_=timing.rejection(len(ids),cap,.00553,48.48,sum(power[mask]),100,20)
                flags=[]
                if ac['iterations']: flags.append('diode')
                if ac['local_peak_V']+.1>=49.96059: flags.append('nuisance')
                if not margins['adequate']: flags.append('loop')
                if not load['screen']: flags.append('rejection')
                if mode not in ('slots','skew'): flags.append('clock')
                if loss: flags.append('removed')
                if ac['equiv_A']>11.2: flags.append('ripple')
                coupled.append(key|dict(clock=mode,kHz=khz,age_ms=latency,probe_W=sum(power[mask]))|
                     ac|dict(max_ceramic_A=parts[1:7,0].max(),C524_A=parts[-1,0])|
                     margins|sweep|dict(min_step_V=transient['min_V'],
                         brake_J=load['dump_J'],peak_tap_V=load['tap_with_rise_V'],
                         reject=' '.join(flags) or 'unqualified'))
    assert len(incident)==68 and len(coupled)==296
    assert all(x['demand_ok'] for x in incident)
    assert all(x['regulated_pole']<1 for x in coupled if x['clock']=='slots')
    save(D/'Mixed.csv',coupled)
    save(D/'Removal.csv',incident)
    envelope()



def envelope():
    """Grid search for simultaneous conditional screens, never an admission calculation."""
    heat=module('heat',STUDIES/'thermal-design/heat.py')
    ovp=module('protection',STUDIES/'local-ovp/protection.py')
    limit=ovp.pickup(-1)-.100
    cases=[]
    for v,head,worn,cfm in product((10.4,12,18,24,28,31.5),(47.7,47.8,48.0),(False,True),(5,7)):
        candidates=[]
        for j in range(40,117):
            i=j/10
            post,out,w=heat.station(v,i,worn,head_V=head)
            q=out/i
            pk=i+q*(1-q)*52.5/10.88
            r=.16806 if worn else .07806
            ac,parts=ripple.solve(np.arange(1,4),np.full(3,q),np.full(3,i),
                (656,4,20,12,4.7,3,1,70),100,np.array([0,.333,.667]),
                branch=r,n=512,mismatch=True,head_V=head)
            # Preserve fixed loss assumptions as floors, include excess heat.
            extra=max(0,parts[0,1]-.214)+max(0,.01*parts[0,0]**2-.364)
            extra+=max(0,parts[1:,1].sum()-.060)
            extra+=r*max(0,ac['branch_RMS_A']**2-out**2-1.2**2)
            seam=2*64**2*(.001 if worn else .0002)
            body=35+heat.thermal_R(cfm,55 if cfm==5 else 70)*(sum(w.values())+extra+seam)
            temp=max(body+3-60,body+3+4*w['coil']-100,body+3+8*seam/2-80,
                     body+3+3*(w['K501']+1.33)-70,body+3+50*max(w['C502'],parts[0,1])-105,
                     body+3+15*w['clip_pair']/2-70,body+3+2*w['Q502_Q503']-125)
            room=limit-ac['local_peak_V']-.12-.020
            failures=[]
            if temp>0: failures.append('heat')
            if room<0: failures.append('early_OVP')
            if ac['iterations']: failures.append('blocking')
            if ac['equiv_A']>11.2: failures.append('C502')
            if pk+.1>11.172: failures.append('U8211')
            if pk+.1>12.604: failures.append('U501')
            if i+.1>11.665: failures.append('command')
            if w['R501']>.7: failures.append('shunt')
            candidates.append(dict(probe_boost_A=i,post_A=post,delivery_W=head*out-extra,
                        case_C=body,largest_hotspot_over_K=temp,
                        peak_local_V=ac['local_peak_V'],early_OVP_room_V=room,
                        branch_RMS_A=ac['branch_RMS_A'],branch_crest_A=ac['crest_A'],
                        can_equiv_A=ac['equiv_A'],reason=' '.join(failures)))
        valid=[i for i,c in enumerate(candidates) if not c['reason']]
        index=valid[-1] if valid else 0
        selected=candidates[index]
        first_goal=next((candidates[i] for i in valid if candidates[i]['delivery_W']>=240),{})
        cases.append(dict(post_V=v,head_V=head,worn=worn,cfm=cfm,
               passing_grid_points=len(valid),witness='highest sampled' if valid else 'failed low witness',
               **selected,next_reject=candidates[index+1]['reason'] if index+1<len(candidates) else 'end_grid',
               goal_in_screen=bool(first_goal),
               goal_boost_A=first_goal.get('probe_boost_A',''),
               goal_total_A=first_goal.get('post_A',''),
               goal_W=first_goal.get('delivery_W',''),
               goal_OVP_room_V=first_goal.get('early_OVP_room_V',''),
               goal_thermal_over_K=first_goal.get('largest_hotspot_over_K',''),
               pack_known=False,branch_qualified=False,setting_authorized=False))
    assert len(cases)==72
    assert all(not r['goal_in_screen'] for r in cases if r['post_V']<=24 or r['worn'])
    assert any(r['goal_in_screen'] for r in cases if r['post_V']==31.5 and r['head_V']==47.7)
    assert any(not r['passing_grid_points'] for r in cases)
    save(D/'Envelope.csv',cases)
