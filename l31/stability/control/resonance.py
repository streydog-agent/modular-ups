"""Independent ZOH cross-check for hypothetical inverter LC input filters."""
from sampled import pi,T,esrs,filt,gains,out
import numpy as np
from scipy.linalg import expm
import csv,itertools

def build(config,fi,d,ff,nch):
    # Continuous plant. Power command and inner-loop output expressed as dP / 48 V.
    idx,rl,r=config
    kp,ki=gains(idx)
    power=(375,1875)[idx]
    L=(150e-6,200e-6)[idx]
    C=(.032,.12)[idx]
    gs=(power+100)/48**2
    ga=100/48**2
    I0=power/48
    gi=I0/(48-rl*I0)
    def plant(x):
        vc,p,il,vf,ia,cmd=x
        v=(vc+r*(p-il))/(1+r*(gs-ga))
        vi=vf+.005*(il-ia)
        return v,np.array([(p-(gs-ga)*v-il)/C,2*pi*fi*(cmd-p),
                           (v-vi-rl*il)/L,(il-ia)/.0047,2*pi*200*(-gi*vi-ia),0.])
    A=np.stack([plant(e)[1] for e in np.eye(6)],axis=1)
    Ad=expm(T*A)[:5]
    Ao=A[2:5,2:5].copy()
    Ao[0,0]=-rl/L # stiff supply at filter input
    load=max(np.linalg.eigvals(Ao).real)
    keep=[0,1,5]
    As=expm(T*A[np.ix_(keep,keep)])[:2]
    rad=.94
    c=np.cos(2*pi*120*T)
    k=(1-2*rad*c+rad**2)/(2-2*c)
    h,b=filt(ff)
    def advance(x,solo):
        m=2 if solo else 5
        il=0 if solo else x[2]
        v=(x[0]+r*(x[1]-il))/(1+r*(gs-ga))
        j,g=x[m:m+2]
        t1,t2=x[m+2:m+4],x[m+4:m+6]
        raw=np.array([v,il])
        y=k*raw+t1
        vn,i=y if nch else raw
        f=b*i+g
        cmds=list(x[m+6:])+[(gs-kp)*vn+j+f]
        u=cmds.pop(0)
        return np.r_[(As if solo else Ad)@np.r_[x[:m],u],j-T*ki*vn,h*f+b*i,
                     -2*c*k*raw+2*rad*c*y+t2,k*raw-rad**2*y,cmds]
    def poles(solo):
        n=(2 if solo else 5)+6+d
        return np.linalg.eigvals(np.stack([advance(e,solo) for e in np.eye(n)],axis=1))
    source=max(abs(poles(True)))
    z=poles(False)
    mode=z[np.argmin(abs(np.angle(z)/(2*pi*T)-(161 if idx else 203)))]
    return [power*.8,rl*1000,r*1000,fi,d,ff,nch,load,source,max(abs(z)),np.log(abs(mode))/T,np.angle(mode)/(2*pi*T)]
if __name__=='__main__':
    with (out/'Resonance.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('AC_W lead_mohm ESR_mohm inner_Hz delay_ms ff_Hz notch load_max_real_per_s source_radius coupled_radius mode_real_per_s mode_Hz'.split())
        configs=[(0,.004,.002),(0,.004,esrs[0]),(1,.0165,esrs[1]),(1,.020,esrs[1]),(1,.030,esrs[1])]
        for args in itertools.product(configs,[3000,5000],[0,1,2,3],[20,120],[False,True]):
            w.writerow(build(*args))
