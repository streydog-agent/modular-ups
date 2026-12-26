"""Two-ended capacitive fault currents, no protection credit."""
from pathlib import Path
from itertools import product
import numpy as np
from scipy.integrate import quad
from run import save
D=Path(__file__).parent


def pulse(v,c,r,l):
    alpha=r/(2*l)
    z=np.sqrt(complex(alpha**2-1/(l*c)))
    def i(t):
        return float((v*(np.exp((-alpha+z)*t)-np.exp((-alpha-z)*t))/(2*l*z)).real)
    if z.imag:
        end=np.pi/z.imag
        pk=np.arctan(z.imag/alpha)/z.imag
        dissipated=.5*c*v**2*(1-np.exp(-2*alpha*end))
    else:
        end=50/(alpha-z.real)
        pk=np.log((alpha+z.real)/(alpha-z.real))/(2*z.real)
        dissipated=.5*c*v**2
    assert abs(quad(lambda t:i(t)**2,0,end,points=[pk,min(10*pk,end)],limit=300,epsrel=1e-10)[0]*r-dissipated)<1e-6
    return i,pk,dissipated/r


def study():
    rows=[]
    for r,l in product((.025,.070,.100),(.1e-6,1e-6)):
        source,ts,s2=pulse(52.5,.0011476,r,l)
        for cap in (.05,.16):
            bank,tb,b2=pulse(50,cap,r,l)
            for delay in (2,5,20,100):
                # Simultaneous near-bolted short, initially independent feeds.
                # No credit for a shared path in series with the two branches.
                sec=delay*1e-6
                total=lambda t:source(t)+bank(t)
                let=quad(lambda t:total(t)**2,0,sec)[0]
                rows.append(dict(bank_mF=cap*1e3,mohm_each=r*1000,L_each_uH=l*1e6,
                    delay_us=delay,source_pk_A=source(ts),source_pk_us=ts*1e6,source_A2s=s2,
                    bank_pk_A=bank(tb),bank_pk_us=tb*1e6,bank_A2s=b2,combined_A_at_delay=total(sec),
                    total_initial_A_us=102.5/l*1e-6,combined_A2s_to_delay=let,
                    minimum_Cu_mm2_at_k115=np.sqrt(let)/115,
                    source_lead_J=.5*l*source(sec)**2,bank_lead_J=.5*l*bank(sec)**2))
    calc,pk,_=pulse(52.5,.001128,.070,.1e-6)
    assert abs(calc(pk)-708.113)<.01
    save(D/'Duty.csv',rows)
    faults=[]
    for amp,t in product((.6,.823,2,7,10,12.9,13,20),(5,100,30000)):
        faults.append(dict(current_A=amp,delay_us=t,below_min_break=amp<13,
                    guaranteed_reverse_screen=amp>.822625,post_pickup_J=amp*52.5*t*1e-6,
                    I2t_A2s=t*1e-6*amp**2,clearing_proven=False))
    save(D/'Persistent.csv',faults)
