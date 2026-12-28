"""B3 PWM ripple at heterogeneous station and trunk nodes. SI except RLC in junction.py."""
from dataclasses import replace
from math import pi, sqrt, hypot
from pathlib import Path
import os
import sys

from island import GAIN

os.environ['OPENBLAS_NUM_THREADS']='1'
V = Path(__file__).resolve().parents[2]
sys.path[:0]=[str(V/'ripple'),str(V/'magnetics')]
import numpy as np
from junction import (Layout, Stage, ac, trace, rms, watts, source, local, members,
                      mat, solve_diode, JF, VF)

BR=.005*1.0115+2*(.021+.010)+.010+.020
SUM=.0071+.000207+.002
MIX=Layout(characteristic='stress', pack=114., bank_C=26112.,bank_R=25.02)
LEGS=(0.,3.33,6.67)
TIMING=(0.,.054,-.054)


def scenarios():
    aged=MIX
    normal=replace(aged,gyc='fresh',bulk_C=820.,bulk_R=7.5,characteristic='room',
                   bank_C=40800.,bank_R=11.18)
    def stage(v, ticks=600, gain=GAIN, **kw):
        return Stage(vl=v,total=25*ticks/1600*gain, **kw)
    a,b,c=stage(23.),stage(25.6),stage(26.8)
    nominal=stage(23.,gain=1.,share=.5,skew=180.,l1=10.,l2=10.)
    yield 'nominal', [nominal]*3, normal
    yield 'high', [c]*3, aged
    yield 'trimmed gain', [stage(26.8,600,gain=1.+.1/9.375)]*3, aged
    yield '640', [stage(26.8,640)]*3, aged
    yield 'mixed', [stage(12.8,540),b,c],aged
    yield 'pilot', [stage(24.,160)],aged
    yield 'graded', [a,b,c],replace(aged,gyc='graded',ceramic='graded',links='unequal')
    yield 'one link', [a,b,c], replace(aged,links='single')
    yield 'no C502', [a,b,c], replace(aged,links='open')
    yield 'mixed ESR', [a,b,c], replace(aged,gyc='mismatch',output_L=25.,input_L=50.,ceramic='mismatch')
    yield 'cold ESR', [a,b,c], replace(aged,gyc='cold')
    yield 'one GYC', [a,b,c], replace(aged,gyc='single')
    yield 'no GYC', [a,b,c], replace(aged,gyc='none')
    yield 'no GYC or C502', [a,b,c],replace(aged,gyc='none',links='open')
    yield 'biased X7R', [a,b,c],replace(aged,ceramic='weak')
    yield 'lost phase', [replace(a,total=a.total*a.share,share=1.),b,c],aged
    yield 'forced survivor', [replace(c,share=1.),b,a],aged
    yield 'skew', [a,b,c],replace(aged,pitch=120.,lead=1170.,branch=520.,post=150.,bank=50.)
    yield 'collision', [c]*3, aged
    # Reverse gain order and timing together. Keep physical indices independent.
    from itertools import permutations
    for k,series in enumerate(permutations((a,b,c))):
        yield 'reversed '+str(k), [replace(p,skew=185.,share=.475) for p in series],aged
    yield 'fast edges' , [a,b,c],aged


def impedances(layout, slots, s):
    t = (.002+.001*layout.pitch*s[:,None,None])*np.minimum.outer(slots,slots)+.0004
    cans = .001*(layout.bank_R+layout.bank*s)+1./(s*layout.bank_C)
    # SUM loop inductance included in bank sensitivity. SUM copper is upstream of cans.
    wire=BR+.001*layout.branch*s
    z=t+(cans+SUM)[:,None,None]+wire[:,None,None]*np.eye(len(slots))
    return t,cans,wire,z


def network(stages, layout, hz, bins, edge, vbank, slots):
    """Like junction.solve with B2 export R, common feed and actual SUM sense plane."""
    inputs=[source(p,hz,bins,edge) for p in stages]
    s=inputs[0][0]
    winding=np.array([x[1][1] for x in inputs])
    rect=np.array([x[2][1] for x in inputs])
    mean=np.array([x[2][0] for x in inputs])
    lo,hi=[local(layout,s,k) for k in (False,True)]
    line=.001*(layout.pack+layout.lead*s)
    lv=-winding/(sum(lo[1].values())+1/line)
    post=-lv/line
    store=1/sum(hi[1].values())
    trunk,bank,wire,z=impedances(layout,slots,s)
    z+=store[:,None,None]*np.eye(len(slots))
    cj=.001*layout.junction_nF*s
    vf=VF[layout.characteristic]
    current,drop,_=solve_diode(z,rect*store,mean,cj,vf)
    out=ac(current)+cj*ac(drop)
    hv=(rect-out)*store
    feed=out.sum(axis=0)
    bus=feed*bank
    tee=bus+SUM*feed+mat(trunk,out)
    tap=tee+(.030+.001*layout.post*s)*out
    assert np.max(abs(trace(hv-tee-wire*out-ac(drop)))) < 6e-6
    assert np.max(abs(hv/store+out-rect))<1e-8
    assert np.max(abs(post-winding-lv*sum(lo[1].values())))<1e-8
    assert np.max(abs(current.mean(axis=1)-mean))<1e-8
    tr=.002*np.minimum.outer(slots,slots)+.0004
    vdc=vbank+SUM*sum(mean)+tr@mean+BR*mean+drop.mean(axis=1)
    crossing=mean[:,None]+trace(rect)
    # Numerical Gibbs tails around a fully zero DCM interval.
    assert crossing.min()>-.001 and crossing.max()<30.
    d503=np.mean(np.maximum(crossing,0)*np.interp(crossing,JF,vf),axis=1)
    d504=np.mean(current*drop,axis=1)
    input_w=vdc*mean+watts(hv,rect)+d503
    via_c=watts(hv,rect-out).sum()
    path=BR*sum(mean**2+rms(out)**2)+mean@tr@mean+watts(out,mat(trunk,out)).sum()
    path+=SUM*(sum(mean)**2+rms(feed)**2)+.001*layout.bank_R*rms(feed)**2
    assert abs(sum(input_w)-vbank*sum(mean)-path-via_c-sum(d503+d504))<1.e-6
    return dict(stage=stages,load=input_w,s=s,post=post,hv=hv,lv=lv,feed=feed,bus=bus,
                tap=tap,tee=tee,out=out,mean=mean,vdc=vdc,high=hi,low=lo,
                rect=crossing,d503=d503,d504=d504,
                tr=tr,real=via_c,path=path)


def close(stages,layout,hz,bins,edge,vbank,slots):
    """Iterate rectifier-plane slope so the same imposed windings fund the network."""
    target=np.array([p.vl*p.total for p in stages])
    v=np.full(len(stages), vbank+1.7)
    for _ in range(12):
        test=[replace(p,vh=h) for p,h in zip(stages,v)]
        q=network(test,layout,hz,bins,edge,vbank,slots)
        if max(abs(q['load']-target)) < 2.e-6:
            return q
        v*=q['load']/target
    raise ArithmeticError('winding power did not close')


def slow(layout, slots):
    """Small signal 120 Hz. Sum magnitudes for independent coherent worst angles."""
    s=np.array([2j*pi*.000120])
    responses={}
    for high in (False,True):
        parts,y,links=local(layout,s,high)
        res={}
        for k,p in parts.items():
            df=.16 if k in ('C552','C553','C554','C555') else .10
            res[k]=max(.001*p.esr,df/abs(s[0]*p.c))
            y[k]=1./(1./y[k]+res[k]-.001*p.esr)
        if high:
            n=len(slots)
            _,bank,_,z=impedances(layout,slots,s)
            a=z[0]+np.eye(n)*.018
            sources=np.column_stack((.30*np.eye(n),np.zeros(n)))
            load=np.array([0.]*n+[8.60])
            v=np.linalg.solve(np.eye(n)+a*sum(y.values())[0],a@sources-bank[0]*load)
            br=np.sum(abs(sources-sum(y.values())[0]*v),axis=1)
            mag=np.sum(abs(v),axis=1)
        else:
            cable=.001*(layout.pack+layout.lead*s[0])
            mag=np.full(len(slots),.30/abs(sum(y.values())[0]+1./cable))
        for k,z in y.items():
            responses[k]=(mag*abs(z[0]),res[k])
        for k,((r,_),fraction) in links.items():
            responses[k]=(abs(fraction[0])*responses['C502'][0],.001*r)
    return responses,br


def extrema(x):
    # Band-limited interpolation resolves fast crests between the solver points.
    return trace(np.pad(x,(0,len(x)*3)))


def report(q,layout,hz,name):
    s=q['s']
    members_store=[]
    rows=[]
    slots=[1,2,3] if len(q['stage'])==3 else [2]
    lf,br=slow(layout,slots)
    for j,stage in enumerate(q['stage']):
        slot=slots[j]
        parts=[*members(s,q['lv'][j],q['low']),*members(s,q['hv'][j],q['high'])]
        for p in parts:
            key=p.name
            gyc=key in ('C552','C553','C554','C555')
            low=key in ('C551','C552','C553')
            corrected=rms(p.i)
            if gyc and hz<1e5:
                corrected=hypot(rms(p.i[1:]),sqrt(2.)*abs(p.i[0])/.75)
            i120,esr=lf[key][0][j],lf[key][1]
            if len(slots)<3:   # no AC load yet on pilot
                i120=0.
            effective=hypot(corrected,i120/(.15 if gyc else .32 if key=='C502' else 1.))
            v=0. if key.startswith('R') else (stage.vl if low else q['vdc'][j])
            leakage=(224 if gyc else 656 if key=='C502' else 0)*1.e-6
            hot=p.watts+i120*i120*esr+v*leakage
            actual=extrema(p.i)
            members_store.append(dict(case=name,slot=slot,ref=key,cap_uF=p.part.c,
                         esr_mohm=p.part.esr,loop_nH=p.part.loop,AC_A=rms(p.i),min_A=min(actual),
                         max_A=max(actual),Vpp_hf_V=np.ptp(extrema(p.v)),HF_MHz_plus_A=rms(p.i[hz*np.arange(1,len(s)+1)>1.e6]),
                         line_upper_A=i120,equiv_A=effective,trial_W=hot,route_W=.001*p.part.route*rms(p.i)**2))
        mean=q['mean'][j]
        out=mean+trace(q['out'][j])
        lf_br=br[j] if len(slots)==3 else 0.
        rows.append(dict(case=name,slot=slot,hz=hz,vl_V=stage.vl,vh_V=stage.vh,total_A=stage.total,
                    pair_gap_deg=stage.skew,post_AC_A=rms(q['post'][j]),LV_pp_V=np.ptp(extrema(q['lv'][j])),
                    D503_pk_A=max(q['rect'][j]),D503_RMS_A=sqrt(np.mean(q['rect'][j]**2)),
                    D503_W=q['d503'][j],D504_W=q['d504'][j],
                    export_A=mean,export_AC_A=rms(q['out'][j]),export_line_A=lf_br,
                    branch_RMS_A=hypot(np.std(out),mean,lf_br),branch_pk_A=max(out)+sqrt(2)*lf_br,
                    HV_dc_V=q['vdc'][j],HV_pk_V=q['vdc'][j]+max(extrema(q['hv'][j])),
                    HV_pp_V=np.ptp(extrema(q['hv'][j])),tap_pp_V=np.ptp(extrema(q['tap'][j])),
                    feed_AC_A=rms(q['feed']),bank_pp_V=np.ptp(extrema(q['bus'])),
                    coil_W=sum(q['load']),case_path_W=q['path']))
    return rows,members_store


def run():
    rows=[]
    split=[]
    for name,stages,layout in scenarios():
        collision=name=='collision'
        shifts=LEGS if not collision else (0.,0.,0.)
        hz=100000. if name=='nominal' else 100508. if name.startswith('reversed') else 99497.
        slots=[2] if len(stages)==1 else [1,2,3]
        base=[replace(s,delay=(shifts[k-1]+(TIMING[k-1] if name=='skew' else -TIMING[k-1] if name.startswith('reversed') else 0.))*1.e5/hz)
              for s,k in zip(stages,slots)]
        edge=10. if name=='fast edges' else 50.
        bins=2048 if edge==10. else 512
        q=close(base,layout,hz,bins,edge,47.6,slots)
        case,parts=report(q,layout,hz,name)
        rows.extend(case)
        split.extend(parts)
        if name in ('nominal','fast edges','high','no C502'):
            finer=close(base,layout,hz,bins*2,edge,47.6,slots)
            assert max(abs(x['HV_pk_V']-y['HV_pk_V']) for x,y in zip(case,report(finer,layout,hz,name)[0])) < .012
        print(name,*(round(max(x[k] for x in case),3) for k in ('HV_pk_V','branch_RMS_A','branch_pk_A')),
              round(max((x['equiv_A'] for x in parts if x['ref']=='C554'),default=0.),3))
    return rows,split
