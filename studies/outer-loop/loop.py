"""Reduced sampled outer regulator. Independent AC and transient checks."""
from pathlib import Path
from itertools import product
import numpy as np
from scipy.linalg import expm
from run import save, read, LIMITS
import stability

D = Path(__file__).parent
T = .001
STEP = 66/4096
R = .85
C = np.cos(2*np.pi*120*T)
GAIN = (1-2*R*C+R**2)/(2-2*C)
B0,B1,B2 = GAIN, -2*C*GAIN, GAIN
A1,A2 = -2*R*C,R**2


def plant(ids, amp, resistance, cap, delay, uncertainty=0):
    """One sampled current state per source and one inverter input pole."""
    n = len(ids)
    size = n+2
    w = amp/amp.sum()
    i = np.arange(n)
    hv = 48.6+(.0004+.00035*np.minimum.outer(ids,ids)+np.diag(resistance))@amp
    y = amp/hv
    # Reduce the static ladder; column maps station commands to local source current.
    wires = .0004+.00035*np.minimum.outer(ids,ids)+np.diag(resistance)
    ladder = np.linalg.inv(np.eye(n)+y[:,None]*wires)
    g = ladder@y
    gain = (1+uncertainty*.13)*(1+.025*np.cos(ids))
    drive = ladder@(gain*w)
    tau = (1+ids%4)*.00009*(1+abs(uncertainty))
    tau_load = [.0007,.00012,.004][uncertainty]
    A = np.zeros((size+2,size+2))
    A[0,1:n+1] = 1/cap
    A[0,n+1] = -1/cap
    A[i+1,0], A[i+1,i+1], A[i+1,size] = -g/tau,-1/tau,drive/tau
    A[n+1,0], A[n+1,n+1] = -amp.sum()/48/tau_load,-1/tau_load
    A[n+1,size+1] = 1/tau_load
    E = expm(A*T)
    a,b,d = E[:size,:size], E[:size,size], E[:size,size+1]
    scale = cap/.032
    kp,ki = 2.5*scale,35*scale
    # State order: plant, PI memory, two DF-II transposed notch states, queue.
    system = np.zeros((size+3+delay,size+3+delay))
    system[:size,:size] = a
    system[:size,size+3] = b
    filtered = np.zeros(len(system))
    filtered[0],filtered[size+1]=B0,1
    system[size] = -ki*T*filtered
    system[size,size] += 1
    system[size+1,0],system[size+1,size+2]=B1,1
    system[size+1] -= A1*filtered
    system[size+2,0]=B2
    system[size+2] -= A2*filtered
    system[-1] = -kp*filtered
    system[-1,size] += 1
    for j in range(1,delay):
        system[size+2+j,size+3+j] = 1
    return a,b,d,system,kp,ki,hv


def dynamics(params, delay):
    a,b,d,system,kp,ki,hv = params
    frozen = max(abs(np.linalg.eigvals(a)))
    regulated = max(abs(np.linalg.eigvals(system)))
    # Evaluate discrete transfer using spectral decomposition with point checks.
    f = np.geomspace(.01,499,900)
    z = np.exp(2j*np.pi*f*T)
    eigen,v = np.linalg.eig(a)
    residues = v[0,:]*np.linalg.solve(v,b)
    response = (residues/(z[:,None]-eigen)).sum(axis=1)
    for j in [0,450,899]:
        exact = np.linalg.solve(z[j]*np.eye(len(a))-a,b)[0]
        assert abs(exact-response[j]) < 1e-6*max(1,abs(exact))
    notch=(B0+B1/z+B2/z**2)/(1+A1/z+A2/z**2)
    loop = response*notch*(kp+ki*T/(z-1))/z**delay
    crossings = np.where((abs(loop[:-1])>=1)&(abs(loop[1:])<1))[0]
    assert len(crossings)
    j = crossings[-1]
    phase = (180+np.angle(loop[j],deg=True)+180)%360-180
    return dict(frozen_pole=frozen,regulated_pole=regulated,cross_Hz=f[j],
                pm_deg=phase,min_return=min(abs(1+loop)),dc_local_V=hv.max(),
                adequate=bool(regulated < 1 and min(abs(1+loop))>.5 and phase>=45))


def step(params, amp, delay, fraction, frozen=False, steps=500):
    a,b,d,system,kp,ki,_ = params
    q = [0.]*delay
    x = np.zeros(len(a))
    f1 = f2 = memory = 0.
    applied = 0.
    saturated = 0
    volts = []
    for j in range(steps):
        # Center ADC on calibration; 1 kHz dispatch uses latest 2 kHz sample.
        raw = -round(x[0]/STEP)*STEP
        error=B0*raw+f1
        f1,f2=B1*raw+f2-A1*error,B2*raw-A2*error
        unclipped = kp*error+memory
        applied = np.clip(unclipped, -amp.sum(), .1*amp.sum())
        saturated += applied != unclipped
        if (applied-unclipped)*error>=0:
            memory += ki*T*error
        q.append(0 if frozen else applied)
        x = a@x + b*q.pop(0) + d*fraction*amp.sum()
        volts.append(x[0]+48)
        if volts[-1]<46 or volts[-1]>50:
            break
    return dict(min_V=min(volts), max_V=max(volts), end_V=volts[-1],
                clipped_ticks=int(saturated),duration_ms=len(volts),
                within_window=min(volts)>=46 and max(volts)<=50), volts


def study():
    old = read(LIMITS/'reservoir/Stability.csv')
    good = [r for r in old if r['slots_OR_positive']=='True']
    assert len(good)==374
    vals = [float(r['DC_CPL_ratio']) for r in good]
    assert abs(min(vals)-1.014)<.001 and abs(max(vals)-1.034)<.001
    nominal = stability.sweep('450W_AC',0,'reference',100,False,1024)
    assert abs(nominal['incremental_deficit_mS']-7.4)<.1
    data, transient, waves = [],[],[]
    for n, cap, delay, unc in product((1,3),(.032,.05),(1,2,4,12,25),(-1,0,1)):
        ids = np.arange(1,n+1)
        amp = (np.array([24.,18.,12.])*8*.88/48)[:n]
        params = plant(ids,amp,np.array([.025,.070,.1])[:n],cap,delay,unc)
        item = dict(N=n,cap_mF=cap*1e3,delay_ms=delay,probe=unc)
        data.append(item | dynamics(params,delay))
        for frozen,fraction in [(False,.03),(False,.20),(True,.03)]:
            outcome, volts = step(params,amp,delay,fraction,frozen)
            key = item | dict(frozen=frozen,step_pct=fraction*100)
            transient.append(key | outcome)
            if n==3 and delay in (1,25) and cap==.032 and not unc:
                waves.extend(key | dict(t_ms=j+1,head_V=v) for j,v in enumerate(volts))
    assert all(r['adequate'] for r in data if r['delay_ms']<=2)
    assert all(r['frozen_pole']>1 for r in data)
    assert any(r['regulated_pole']>1 for r in data)
    assert any(not r['within_window'] for r in transient)
    save(D/'Poles.csv',data)
    save(D/'Step.csv',transient)
    save(D/'Trace.csv',waves)
    nonlinear()



def line_cycle(n, narrow, delay, overload, notch=True, dt=50e-6):
    """Adverse coherent 120 Hz CPL, individually limited first-order source states."""
    ids=np.arange(1,n+1)
    base=np.resize(np.array([4.4,3.2,2.0]),n)
    Y=.0004+.00035*np.minimum.outer(ids,ids)+np.diag(.02+.015*(ids%4))
    nominal=48.6+Y@base
    weights=base/base.sum()
    room=base*(.08+.04*(ids%3))
    if narrow:
        room[0]=0
    # Limit examples are relative margins on this synthetic equilibrium.
    cap=.032 if n<=3 else .120
    tau=.0002+.00007*(ids%4)
    alpha=1-np.exp(-dt/tau)
    a=1-np.exp(-dt/.00012)
    P=base.sum()*48
    goal=base.copy()
    actual=base.copy()
    queue=[goal]*(delay*round(T/dt))
    interval=round(T/dt)
    load=base.sum()
    f1=f2=0.
    v,mem=48.,0.
    minimum=maximum=v
    hot=0
    clipped=0
    kp,ki=2.5*cap/.032,35*cap/.032
    waves=[]
    for j in range(round(.18/dt)):
        t=j*dt
        if j%interval==0:
            e=-round((v-48)/STEP)*STEP
            if notch:
                filtered=B0*e+f1
                f1,f2=B1*e+f2-A1*filtered,B2*e-A2*filtered
                e=filtered
            delta=kp*e+mem
            requested=base+weights*delta
            goal=np.clip(requested,0,base+room)
            clipped+=int(np.any(goal!=requested))
            if notch and requested.sum()>goal.sum():
                # Redistribute ONLY among present sources in a verified intact roster.
                remain=base+room-goal
                goal+=remain*min(1,(requested.sum()-goal.sum())/max(1e-9,remain.sum()))
            if np.sum(goal-requested)*e>=-1e-12:
                mem+=ki*T*e
            waves.append(dict(t_ms=j*dt*1000,head_V=v,sum_request_A=sum(goal),
                              delivered_A=sum(actual),load_A=load))
        queue.append(goal)
        command=queue.pop(0)
        local=v+.6+Y@actual
        target=command*nominal/local
        actual+=alpha*(np.maximum(0,target)-actual)
        draw=P*(1+(overload if t>=.04 else 0))+(P-103)*np.sin(2*np.pi*120*t)
        load+=a*(draw/v-load)
        v+=dt*(actual.sum()-load)/cap
        presented=v+.6+Y@actual
        terminal=v+.00553*(actual.sum()-load)
        minimum=min(minimum,terminal)
        maximum=max(maximum,terminal)
        hot=max(hot,max(presented))
        if minimum<46 or maximum>50:break
    return dict(low_V=minimum,high_V=maximum,local_without_carrier_V=hot,
                final_V=v,elapsed_ms=(j+1)*dt*1000,clipped=clipped,
                window=bool(minimum>=46 and maximum<=50)),waves


def nonlinear():
    trials=[]
    samples=[]
    for n,narrow,delay,step_size,notch in product((1,3,14,16),(False,True),(1,2),(.03,.2),(True,False)):
        key=dict(n=n,notch_and_share=notch,one_at_limit=narrow,delay_ms=delay,step_pct=step_size*100)
        signal,wave=line_cycle(n,narrow,delay,step_size,notch)
        trials.append(key|signal)
        if n in (3,16) and delay==1 and narrow:
            samples.extend(key|p for p in wave)
    assert all(r['window'] for r in trials if r['step_pct']==3)
    assert any(not r['window'] for r in trials if r['step_pct']==20)
    save(D/'Handoff.csv',trials)
    save(D/'Line.csv',samples)
