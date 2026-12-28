"""B2 fault continuation. Current and voltage demands at the LM5170 Kelvin pairs."""
from math import exp, sqrt, hypot, pi
from itertools import product

from bank import C_LV, C_HV, C402, VPOST, read, HERE

# Unit conventions are A, microseconds, microfarads and microhenries.
CH=C_HV*1e6
CL=(C_LV+C402)*1e6


def demands(current,slope):
    # Include the absolute derivative bound at any time, even if peaks differ.
    # K alloy inductance <5 nH at the component, not an installed-loop bound.
    slew=.005*slope
    return dict(peak_A=current,slew_A_us=slope,
                shunt_5_V=current*.0051375,pin_5_with_L_V=current*.0051375+slew,
                pin_2_with_L_V=current*.002055+slew,pin_1_with_L_V=current*.0010275+.003*slope,
                max_installed_mohm=1000*(.3-slew)/current,
                bypass_mA_if_clipped_300mV=max(0.,current*.0051375-.30)*500)


def back(label,v0,vl,cl,ch,knee,rd,r=.040,dt=.02):
    # D503 or D507 and HO short, tank isolated at K402. D504 still reverse biased.
    h,l,i=v0,vl,0.
    high=l
    peak=clamp=slope=loss=heat=duration=over=0.
    for k in range(round(4000/dt)):
        di=(h-l-r*i)/8.1
        mid=i+.5*dt*di
        a=h-.5*dt*i/ch
        b=l+.5*dt*(i-max(0.,(l-knee)/rd))/cl
        shunt=max(0.,(b-knee)/rd)
        i+=dt*(a-b-r*mid)/8.1
        h-=dt*mid/ch
        l+=dt*(mid-shunt)/cl
        high,peak,clamp=max(high,l),max(peak,mid),max(clamp,shunt)
        slope=max(slope,abs(di))
        heat+=dt*b*shunt
        loss+=dt*r*mid*mid
        duration+=dt
        over+=dt*(mid*.0051375>.30)
        if i<.001 and peak>1: break
    assert i<.001
    residual=(ch*(v0*v0-h*h)+cl*(vl*vl-l*l)-8.1*i*i)/2.-heat-loss
    assert abs(residual)<.005*(loss+heat)
    heat+=.5*cl*max(0.,l*l-knee*knee)
    return dict(case=label,start_H_V=v0,start_L_V=vl,CL_uF=cl,CH_uF=ch,knee=knee,slope_ohm=rd,
                R_ohm=r,LV_max_V=high,to_zero_us=duration,clamp_A=clamp,clamp_J=heat*1.e-6,
                five_mohm_above300_us=over,closure_uJ=residual,**demands(peak,slope))


def reverse():
    row=back('B2 unprotected',52.5,26.8,114.2,945.21,100.,1.)
    assert abs(row['peak_A']-81.928688)<.002 and abs(row['LV_max_V']-68.068522)<.002
    yield row
    for label,vl,cl,ch in [('high full',26.8,CL,CH),('high no tank bulk',26.8,63.72,CH),
                           ('high C502 open',26.8,CL,68.73),('low stress',12.8,CL,CH),
                           ('empty tank',0.,CL,CH)]:
        for knee,rd in [(100.,1.),(36.7,.024),(44.55,.1419)]:
            yield back(label,55.1,vl,cl,ch,knee,rd)
    # Lower R when substituting 2 mOhm or 1 mOhm in the common series loop.
    for rl in (.037,.036):
        for vl in (0.,26.8):
            yield back('substitution',55.1,vl,CL,CH,44.55,.1419,rl)


def welded(cl=CL,rw=.016,dt=.02,lag=9.,leg=8.1):
    # Same source as B2 initially. After switch opening, line current is outside
    # this boundary. Integrate to the actual first winding zero, not the gap.
    rc=.08
    vs=VPOST-rc*1.28
    rs=rc+.015+.0128+.0010275+.005
    u=vs-10*rs
    i=j=10.
    pickup=opened=None
    source=diss=energy=diode=a2=over=sl=peak=0.
    energy=.5*(leg*j*j+cl*u*u)
    for k in range(round(4000/dt)):
        t=k*dt
        if pickup is None and i+1.28>=14.048325: pickup=t
        if pickup is not None and t>=pickup+lag:
            if opened is None: opened=t
            i=0.
        v=max(-.65,u+.020*(i-j))
        x=0. if opened is not None else i+.5*dt*(vs-v-rs*i)
        y=j+.5*dt*(v-rw*j)/leg
        z=u+.5*dt*(v-u)/(.020*cl)
        node=max(-.65,z+.020*(x-y))
        ic=(node-z)/.020
        clamp=max(0.,ic+y-x)
        diode=max(diode,clamp)
        sl=max(sl,abs(node-rw*y)/leg)
        source+=dt*node*x
        diss+=dt*(.020*ic*ic+rw*y*y+.65*clamp)
        a2+=dt*y*y
        peak=max(peak,y)
        over+=dt*(y*.0051375>.3)
        i+=dt*(vs-node-rs*x)
        u+=dt*ic/cl
        j+=dt*(node-rw*y)/leg
        if j<=0.: break
    assert j<=0. and opened
    err=energy+source-diss-.5*(leg*j*j+cl*u*u)
    assert abs(err)<.05,(cl,rw,err)
    return dict(C_uF=cl,loop_ohm=rw,leg_uH=leg,delay_us=lag,cross_us=pickup,cut_us=opened,
                end_us=t+dt,D501_pk_A=diode,winding_A2s=a2*1e-6,five_mohm_above300_us=over,
                initial_mJ=energy*.001,from_input_mJ=source*.001,closure_uJ=err,**demands(peak,sl))


def welds():
    b=welded(137.04,dt=.01)
    assert abs(b['peak_A']-100.745)<.01 and abs(b['D501_pk_A']-95.876)<.01
    yield b
    for rw,lag in product((.016,.013,.012),(9.,12.,272.906+9.)):
        yield welded(rw=rw,lag=lag)
    for l in (7.2,6.5):
        yield welded(rw=.013,lag=12.,leg=l)


def peer():
    # Preserve the two independent review comparisons at the old 22 W endpoint.
    hi=(25*600/1600)*(31.88/31.25)*(20.3/20)/.9725
    early=(2.5*.999*9990/(9990+70600*1.001)-.0075)/(.05*1.0115*1.00021*1.002*1.007)
    late=(2.5*1.001*10010/(10010+70600*.999)+.0075)/(.05*.9885*.99979*.998*.993)
    b2rows=read(HERE.parent/'protection/Trials.csv')
    a,b=[x for x in b2rows if x['profile']=='high' and x['ticks']=='600']
    for vb,ripple in [(46.,.5),(45.,.5),(46.,1.10)]:
        branch=hypot(hi*26.8/vb,ripple)
        if vb==46. and ripple==.5: assert abs(branch-float(a['branch_RMS_hi_A']))<1e-6
        available=float(a['output_min_W'])+2*float(b['output_min_W'])-22.-.0316*branch**2
        k=1.5*.02/45**2
        delivered=.85*2*available/(1+sqrt(1+4*k*available))
        yield dict(branch_V=vb,ripple_A=ripple,export_A=branch,early_A=early,late_A=late,
                   before_trip_A=early-branch,at_60C_A=sqrt(.90/.021),at_65C_A=sqrt(.5/.021),
                   legacy_450_wire_ac_W=.85*(available-k*(450/.85)**2),solved_ac_W=delivered)
