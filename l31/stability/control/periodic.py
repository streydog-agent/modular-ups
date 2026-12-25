"""Periodic 120 Hz sensitivity. Averaged power with digital control and optional saturation.
No hardware control functions. Conditional comparison with protection intentionally absent."""
from sampled import cases,banks,esrs,gains,filt,pi,T,out
import itertools,csv
import numpy as np
rows=[(case,c,v,d,mode) for case in cases[1:] for c,v,d,mode in
      itertools.product(banks[case[3]],[47.52,48.,48.48],[0,1,2],['mean','lp20','notch'])]
chosen=[i for i,(case,c,v,d,mode) in enumerate(rows)
        if case[0] in ('3H','12H2L') and c==banks[case[3]][0] and v==48.48 and d==1]
def solve(n=40):
    pw,limit,C,ref,d,r,kp,ki,ff,nch=np.array([
        [case[1]/.8,case[2],c,v,delay,esrs[case[-1]],*gains(case[-1]),mode!='mean',mode=='notch']
        for case,c,v,delay,mode in rows]).T
    dt=T/n
    a=np.exp(-dt*2*pi*3000)
    beta=(1-a)/(2*pi*3000*dt)
    h,b=filt(20)
    vc=ref.copy()
    p0=pw+100
    ps=p0.copy()
    pipe=np.array([p0,p0,p0])
    jf=np.zeros_like(p0)
    j=np.zeros_like(p0)
    rad=.94
    co=np.cos(2*pi*120*T)
    k=(1-2*rad*co+rad**2)/(2-2*co)
    t1=np.zeros((2,len(ref)))
    t2=t1.copy()
    vl,il,cmd=[],[],[]
    trace=[]
    def bus(x,dp):
        return (x+np.sqrt(x*x+4*r*dp))/2
    def demand(t):
        return p0+pw*np.cos(2*pi*120*t)
    for m in range(1000):
        load=demand(m*T)
        v=bus(vc,ps-load)
        diff=np.array([v-ref,load/v-p0/ref])
        y=k*diff+t1
        t1=-2*co*k*diff+2*rad*co*y+t2
        t2=k*diff-rad**2*y
        dv,di=np.where(nch,y,diff)
        f=b*di+jf
        jf=h*f+b*di
        raw=(ref+dv)*(p0/ref+ff*f-kp*dv+j)
        sat=np.clip(raw,0,limit)
        j+=-T*ki*dv+T/.025*(sat-raw)/ref
        pipe[2]=pipe[1]
        pipe[1]=pipe[0]
        pipe[0]=sat
        u=pipe[d.astype(int),np.arange(len(pw))]
        if m>=900: cmd.append(raw)
        for tick in range(n):
            t=(m*n+tick)*dt
            pavg=u+beta*(ps-u)
            dp=pavg-demand(t+.5*dt)
            mid=vc+dt/(2*C)*dp/bus(vc,dp)
            i=dp/bus(mid,dp)
            vc+=i*dt/C
            ps=u+a*(ps-u)
            if m>=900:
                vt=bus(vc,ps-demand(t+dt))
                vl.append(vt)
                il.append(i)
                if m>=975:
                    trace.append([(t+dt-.975)*1e3,*vt[chosen],*u[chosen]])
    vl,il,cmd=map(np.array,(vl,il,cmd))
    outrows=[]
    for ix,(case,c,v,delay,mode) in enumerate(rows):
        x=vl[:,ix]
        y=cmd[:,ix]
        outrows.append([case[0],case[1],c*1000,v,delay,mode,case[2],x.mean(),x.min(),x.max(),np.ptp(x),
            np.sqrt(np.mean(il[:,ix]**2)),y.max(),np.mean((y>limit[ix]) | (y<0))*100,
            np.max(abs(x[50*n:]-x[:50*n]))])
    return outrows,trace
if __name__=='__main__':
    result,trace=solve()
    r2,_=solve(80)
    with (out/'Periodic.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('roster AC_W mF set_V delay_ms mode cap_W mean_V min_V max_V Vpp Arms_cap peak_requested_W clipped_updates_pct repeat_error_V Vpp_change_12p5us_V'.split())
        for r,s in zip(result,r2):
            w.writerow(r+[abs(r[10]-s[10])])
    with (out/'Trace.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['ms']+[result[i][0]+'_'+result[i][5]+'_'+suffix for suffix in ('V','W') for i in chosen])
        w.writerows(trace)
