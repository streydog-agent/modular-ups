"""Switched dump sensitivity with explicit load, ESL and moving freewheel voltage.
Not an electrothermal, dead-driver or avalanche model.
"""
from itertools import product
import numpy as np
from records import row
from local import ELEMENTS,CIRCUITS


def stimuli(fine):
    families=('open_plus_G','R581_open_G') if fine else (
        'open_plus_G','R581_open_G','one_link','R580_open','open_plus_one_G')
    for topology in families:
        for trial,ohm,n,hot,wire in [('stock',3.,2,1.05,.030),('open',3.,1,1.05,.030),
                                     ('low_R',3.,2,.95,.012),('one_1R5',1.5,1,1.05,.030),
                                     ('both_1R5',1.5,2,.95,.012)]:
            for amps,delay in product((30.,) if fine else (17.,30.),
                                      (1.,) if fine else (.5,1.,2.,3.)):
                yield topology,trial,ohm,n,hot,wire,amps,delay,5.,.100,.20
        if not fine:
            for gate,ind,edge in [(2.,.05,.10),(5.,.5,.20),(5.,.10,.50),
                                  (8.,.100,.20),(10.,.100,.20)]:
                yield topology,'timing',3.,2,1.05,.030,30.,1.,gate,ind,edge


def replay(h,fine):
    cases=list(stimuli(fine))
    k=len(cases)
    nominal,count,scale,path,amps,start,gate,wire,edge=np.array([t[2:] for t in cases]).T
    load=nominal*scale/count
    parts=[]
    for top,*_ in cases:
        m=[ELEMENTS[q] for q in ('ceramic',*CIRCUITS[top])]
        parts.append(m+[(1.e-18,10.,1.)]*(4-len(m)))
    c,r,l=np.moveaxis(np.array(parts),-1,0)
    hc=h/c
    l=l/h
    g=1./(r+l+hc)
    gc=g.sum(axis=1)
    vc=np.full((k,4),50.81)
    ic=np.zeros_like(vc)
    peak=vc[:,0].copy()
    peak_i,peak_w,peak_fet,joules,j_fet,last,reverse,tmax,v_err=(np.zeros(k) for _ in range(9))
    minimum=peak.copy()
    fw=np.zeros((k,2))
    prev_i=np.zeros(k)
    tlimit=25.
    tails=np.column_stack((np.full(k,15.),amps-15.))
    for t in h*np.arange(1,round(tlimit/h)+1):
        x=np.clip((t-start)/edge,0.,1.)
        act=x*x*(3.-2.*x)
        # G grows smoothly from 0 to 1/(Rbank+Rfet). Above launch this
        # corresponds to a series pass device ending at the trial path R.
        d=act/(load+path+act*wire/h)
        offset=d*wire*prev_i/h
        slope=min(1.,t/.05)
        imposed=slope*slope*(3.-2.*slope)*tails
        after=(t>gate)[:,None]
        vcap=np.sum(g*(vc-l*ic),axis=1)
        force=np.where(after,fw+31.5*h/11.,imposed)
        active=after & (fw>0.)
        # Two unilateral windings. A direction change inside a cell
        # re-solves the scalar bus with that winding at zero current.
        for _ in range(3):
            a=active*h/11.
            b=np.where(active|~after,force,0.)
            node=(vcap+np.sum(b,axis=1)-offset)/(gc+d+np.sum(a,axis=1))
            current=b-a*node[:,None]
            mask=current < -1.e-12
            if not np.any(mask):
                break
            active &= ~mask
        fw=np.maximum(current,0.)
        idump=d*node+offset
        vds=np.maximum(0.,node-load*idump-wire*(idump-prev_i)/h)
        prev_i=idump
        ic=g*(node[:,None]+l*ic-vc)
        vc+=hc*ic
        v_err=np.maximum(v_err,np.abs(ic.sum(axis=1)+idump-fw.sum(axis=1)))
        tmax=np.where(node>peak,t,tmax)
        peak=np.maximum(peak,node)
        peak_i=np.maximum(peak_i,idump)
        power=load*idump**2/count
        peak_w=np.maximum(peak_w,power)
        peak_fet=np.maximum(peak_fet,idump*vds)
        joules+=power*h*.001
        j_fet+=vds*idump*h*.001
        flowing=fw.sum(axis=1)>.010
        last=np.where(flowing,t,last)
        minimum=np.where(flowing,np.minimum(minimum,node),minimum)
        reverse=np.where((reverse==0.)&(node<31.5),t,reverse)
    assert np.max(v_err)<1.e-6
    out=[]
    for j,stim in enumerate(cases):
        top,name=stim[:2]
        okay=(peak[j]<=52.40 and minimum[j]>=46. and last[j]<24.99 and
              (not reverse[j] or reverse[j]>last[j]))
        out.append(row(topology=top,trial=name,each_ohm=nominal[j],count=int(count[j]),
          trial_spread=scale[j],on_mohm=path[j]*1e3,dump_nH=wire[j]*1e3,crest_A=amps[j],
          step_ns=h*1e3,onset_us=start[j],slew_us=edge[j],gate_off_us=gate[j],
          peak_V=peak[j],at_us=tmax[j],min_while_freewheel_V=minimum[j],
          last_over_10mA_us=last[j],below_31p5_us=reverse[j] or '',
          max_dump_A=peak_i[j],each_peak_W=peak_w[j],each_mJ_to_25us=joules[j],
          pass_peak_W=peak_fet[j],pass_mJ_to_25us=j_fet[j],max_KCL_uA=v_err[j]*1.e6,
          residual_25us_mJ=.0005*sum(c[j]*vc[j]**2),
          screen='waveform_only' if okay else 'refuse'))
    return out


def reports():
    return {'Absorber.csv':replay(.002,False)+replay(.001,True)}
