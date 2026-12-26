"""Simultaneous winding, pickup, thermal and hot magnetic probes."""
from math import pi,sqrt
from itertools import product
from pathlib import Path
from run import ROOT,LIMITS,read,save
D=Path(__file__).parent


def study():
    trips=read(ROOT/'consolidation/aux/Trip.csv')
    low=min(float(r['trip_early_A']) for r in trips)
    tight=min(float(r['trip_early_A']) for r in trips
              if float(r['L_sense_nH'])<=5 and float(r['force_added_mohm'])<=.5)
    clip=.0385*24.375e-6*68100*.999/.005065
    rows=[]
    for v,f,eff,L,guard in product((10.4,12,18,24,28,31.5),(67.5,90,100,110),
                                   (.8,.88,.94),(54.4,68,81.6),('full','trimmed')):
        avg=240/(eff*v)
        q=eff*v/48
        delta=q*(1-q)*52500/(L*f)
        crest=avg+delta/2
        rms=sqrt(avg**2+delta**2/12)
        early=low if guard=='full' else tight
        limits={'U8211':early-delta/2,'U501':clip-delta/2,'command':11.665,
                'hot_R501':sqrt(.70/.005065-delta**2/12),'L501':sqrt(144-delta**2/12)}
        dcr=.01724*2.5/2.4*(1+.00393*90)
        winding=dcr*(avg**2+3*delta**2/12)
        temp=60+4*(winding+3.8)
        rows.append(dict(post_V=v,kHz=f,efficiency=eff,L_uH=L,guard=guard,q=q,
            avg_A=avg,pk_A=crest,rms_A=rms,U8211_room_A=early-crest,
            U501_room_A=clip-crest,IL_first_A=min(limits.values()),first=min(limits,key=limits.get),
            goal_room_A=min(limits.values())-avg,copper_W=winding,hotspot_C=temp,
            flux_mT=1000*L*crest/(22*351),normal_clock=f==100))
        if v==24 and eff==.88 and L==54.4 and f in (90,100):
            assert abs(crest-{90:12.685,100:12.553}[f])<.001
    save(D/'Operating.csv',rows)
    materials=[]
    for turns,l,i,f in product((22,24),(54.4,68,81.6),(12,18.1192,21.503,27),(90,110)):
        al=l*1000/turns**2
        gap=4*pi*1e-7*354e-6*(1/(al*1e-9)-1/(6400e-9))
        flux=l*i/(turns*351)
        skin=sqrt(1.724e-8*(1+.00393*90)/(pi*f*1000*4*pi*1e-7))
        materials.append(dict(N=turns,AL_nH=al,L_uH=l,I_A=i,kHz=f,skin_mm=skin*1000,
                           gap_no_fringe_mm=1000*gap,copper_fill_pct=100*turns*2.4/280,
                           flux_mT=flux*1000,room_to_320_mT=320-flux*1000,
                           stored_mJ=.0005*l*i**2))
    save(D/'Core.csv',materials)
