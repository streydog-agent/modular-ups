"""Current injections for independent sheet studies on the inhibited assembly.

A port is one ideal wetted electrode. Groups use one potential for the
listed pins. A load matrix is positive *into* a sheet at the named port.
Each JP401 side is a different electrode on a different extracted net.
"""
from dataclasses import dataclass
from math import sqrt
import numpy as np
import demand


def source(ref):
    return ' '.join(f'Q{ref}.{i}' for i in (1,2,3))


CAPS=[f'C{i}' for i in [504,505,506,507,508,509,554,555]]
PORTS={
    'PORT_P':['J7840.1','R9670.1'],
    'BAT_F':['R9670.3','K402.3 K402.6','F9671.1','Q90007.5'],
    'LV_IN':['K402.4 K402.5','JP401.1','R414.2'],
    'L_IN':['JP401.2','R591.1','R592.1','C552.1','C553.1','R415.1','D501.2','D506.2'],
    'L1_IN':['R591.4','L501.1'],
    'L2_IN':['R592.4','L502.1'],
    'SW1':['L501.2','Q502.5',source(503),'D502.1'],
    'SW2':['L502.2','Q602.5',source(603),'D602.1'],
    'HV_LOCAL':['K501.1','Q503.5','Q603.5']+[c+'.1' for c in CAPS]+['Q90009.5','R580.1','R581.1'],
    'OUT_AN':['K501.2','R502.1','R504.2'],
    'OUT_F':['R502.3','J7842.1'],
    'P1':['J7843.1','J7844.1','F9673.1'],
    'PGND':['J7841.1','J554.1',source(502),source(602),'C552.2','C553.2']+
           [c+'.2' for c in CAPS]+['U9652.3','U9652.4','J7816.1','Q8101.2','Q8102.2',
           'U501.18','U415.4',source(415),'D501.1 D501.3','D506.1 D506.3','C502.2','D502.2','D602.2'],
    'AUX_B':['F9671.2','D9671.2'],
    'AUX_P':['F9673.2','D9673.2'],
    'BRICK_IN':['U9652.1','D9671.1','D9673.1'],
    'V12_LOCAL':['U9652.8','J7815.1','D8201.2','K402.1','K501.3','U415.1'],
    'V10_AUX':['U8201.1','U501.19'],
    'BG_IN':['D8201.1','U8201.6'],
    'BYP_K':['K402.8','Q8101.3'],
    'OUT_K_LOW':['K501.4','Q8102.3'],
    'V3V3':['J7809.1','U90137.3','U90138.3','U310.5','U311.5','U312.5','U313.5','R8206.1'],
    'SYS5':['J7801.1','U5801.6','U5802.6','U5803.3','U5804.5','U5805.1','U7803.5'],
    'TEST_D':['R415.2','Q415.5'],
    'PRE_R':['Q90008.5','R414.1'],
    'A_SRC':[source(90007),source(90008)],
    'B_SRC':[source(90009),source(90010)],
    'RES_MID':['R503.2','R504.1'],
    'RES_HI':['Q90010.5','R503.1'],
    'CAP_P':['C502.1','R580.2','R581.2'],
}


@dataclass(frozen=True)
class Triangle:
    """Non-negative interleaved phase current, independent of the control law."""
    mean: float
    slope: float
    q: float
    shift: float

    @property
    def on(self):
        return min(1.-self.q,sqrt(2*self.mean*(1.-self.q)/self.slope))

    @property
    def end(self):
        return self.on/(1.-self.q)

    @property
    def valley(self):
        return max(0.,self.mean-self.on*self.slope/2)

    @property
    def crest(self):
        return self.valley+self.on*self.slope

    def sample(self,x,mid):
        t=(mid-self.shift)%1.
        u=t+(x-mid)
        if t<self.on:
            return self.valley+self.slope*u,0.
        if t<self.end:
            return 0.,self.crest-self.slope*(1.-self.q)/self.q*(u-self.on)
        return 0.,0.


def integrate(phases):
    """Two Gauss points are exact for the quadratic losses on each ramp.
    Sample both limits at switching edges at zero weight for pulse peaks.
    """
    breaks={0.,1.}
    for phase in phases:
        for edge in (0.,phase.on,phase.end):
            breaks.add(round((phase.shift+edge)%1.,13))
    rows=[]
    points=sorted(breaks)
    for a,b in zip(points,points[1:]):
        mid=(a+b)/2.
        delta=(b-a)/2.
        for u,w in [(-1,0),(-1/sqrt(3),1),(1/sqrt(3),1),(1,0)]:
            lo,hi=zip(*(phase.sample(mid+delta*u,mid) for phase in phases))
            rows.append([delta*w,*lo,*hi])
    weights,lo1,lo2,hi1,hi2=np.asarray(rows,float).T
    assert abs(weights.sum()-1)<1e-10
    for j,(lo,hi) in enumerate([(lo1,hi1),(lo2,hi2)]):
        assert abs((lo+hi)@weights-phases[j].mean)<1e-8
        assert abs(hi@weights-phases[j].q*phases[j].mean)<1e-8
        assert abs(np.max(lo+hi)-phases[j].crest)<1e-8
    return weights,lo1,lo2,hi1,hi2


class Case:
    def __init__(self,name,scenario=None):
        self.name=name
        self.weights=np.ones(1)
        self.scenario=scenario
        self.loads={}

    def drive(self,net,*amp):
        assert net in PORTS and net not in self.loads,net
        assert len(amp)<=len(PORTS[net]),(net,amp)
        currents=np.zeros((len(self.weights),len(PORTS[net])))
        for j,v in enumerate(amp):
            currents[:,j]=v
        assert np.max(np.abs(currents.sum(axis=1)))<1e-8,net
        self.loads[net]=currents

    def line(self,net,amps):
        self.drive(net,amps,-amps)

    def branch(self,net,from_pin,to_pin,amps=1.):
        ports=PORTS[net]
        v=np.zeros(len(ports))
        v[ports.index(from_pin)]=amps
        v[ports.index(to_pin)]=-amps
        self.drive(net,*v)

    def mean(self,amps):
        return float(self.weights@amps)

    def rms(self,amps):
        return np.sqrt(self.weights@(amps*amps))


def operation(name,q,*,fraction=.5,inductance=10.,shift=.5,capacitors='chips'):
    """Illustrative current shapes. The ideal rise uses the loaded input.
    Effective fall slope is (Vbus/eta - Vin)/L, preserving the branch
    power balance. L in microhenry, 10 us nominal switching period.
    """
    case=Case(name,q)
    input_a=q['J7840_K402_A']
    out=q['K501_F501_F1101_A']
    export=q['J7844_J554_A']
    aux=q['P1_bias_A']
    ratio=out/input_a
    slope=10.*q['Loaded_V']/inductance
    m1,m2=input_a*fraction,input_a*(1.-fraction)
    phases=[Triangle(m1,slope,ratio,0.),Triangle(m2,slope,ratio,shift)]
    case.phases=phases
    case.weights,l1,l2,h1,h2=integrate(phases)
    a=l1+h1
    b=l2+h2
    term1,term2=a-m1,b-m2
    d1,d2=h1-m1*ratio,h2-m2*ratio
    tank=0.
    if capacitors=='chips':
        bypass=[d1/3]*3+[d2/3]*3+[0.,0.]
    elif capacitors=='hybrid':
        bypass=[0.]*6+[d1,d2]
    elif capacitors=='far':
        bypass=[0.,0.,d1,0.,0.,d2,0.,0.]
    elif capacitors=='storage':
        bypass=[0.]*8
        tank=d1+d2
        case.drive('CAP_P',-tank,tank/2,tank/2)
    else:
        raise ValueError(capacitors)
    case.line('PORT_P',input_a)
    case.line('BAT_F',input_a)
    case.line('LV_IN',input_a)
    case.drive('L_IN',input_a,-a,-b,term1,term2)
    case.line('L1_IN',a)
    case.line('L2_IN',b)
    case.drive('SW1',a,-l1,-h1)
    case.drive('SW2',b,-l2,-h2)
    case.drive('HV_LOCAL',-out,h1,h2,*[-v for v in bypass],0.,-tank/2,-tank/2)
    case.line('OUT_AN',out)
    case.line('OUT_F',out)
    case.drive('P1',out,-export,-aux)
    case.line('AUX_P',aux)
    case.drive('BRICK_IN',-aux,0.,aux)
    # C2 role budget. The remote part is routed to Control. The local
    # part goes to the actual coil, gate-bias and test-driver positions.
    power={r['Screen']:float(r['High']) for r in demand.source('Power/PowerLoads.csv')}
    coils=power['V12_LOCAL coils 23 C']/12.
    coil1=coils*120/(275+120)
    coil2=coils-coil1
    gate=.099
    bg=12.51*(gate+.001)/12.
    test=12.51*.005/12.
    brick=q['Brick12_A']
    remote=brick-bg-coils-test
    case.drive('V12_LOCAL',brick,-remote,-bg,-coil1,-coil2,-test)
    case.line('BG_IN',bg)
    case.line('V10_AUX',gate)
    case.line('BYP_K',coil1)
    case.line('OUT_K_LOW',coil2)
    case.drive('PGND',-input_a,export,l1,l2,-term1,-term2,*bypass,
               aux,-brick,remote,coil1,coil2,bg,test,0.,0.,0.,tank)
    return case


def other():
    """Independent, separate sensitivities with no simultaneous-state claim."""
    x=Case('rail_allowance')
    # Both enable domains at once is the fault-overlap sensitivity.
    power={r['Screen']:float(r['High'])*.001 for r in demand.source('Power/PowerLoads.csv')}
    v3=power['J7809 V3V3 tally']
    x.drive('V3V3',v3,-.026,-.026,*[-.0008]*4,-(v3-.0552))
    v5=power['J7801 SYS5 tally']
    x.drive('SYS5',v5,-.0032,-.0032,-.00014,-.00005,-.0012,-(v5-.00779))
    yield x
    for voltage in (12.,24.):
        # One 0.6 V steering diode trial. No bus source or switch current.
        x=Case(f'battery_bias_{int(voltage)}')
        w=next(float(r['Key_W']) for r in demand.source('Control/Reconcile.csv')
               if r['Stage']=='cold')
        draw=w/.8/(voltage-.6)
        x.line('PORT_P',draw)
        x.drive('BAT_F',draw,0.,-draw)
        x.line('AUX_B',draw)
        x.drive('BRICK_IN',-draw,draw,0.)
        x.drive('PGND',-draw,0.,*([0.]*12),draw)
        yield x
    x=Case('test_26V8')
    i=26.8/5.6
    for net in ('PORT_P','BAT_F','LV_IN','TEST_D'):
        x.line(net,i)
    x.drive('L_IN',i,0.,0.,0.,0.,-i)
    x.drive('PGND',-i,*([0.]*20),i)
    yield x
    x=Case('precharge_26V8')
    i=26.8/22.
    x.line('PORT_P',i)
    x.drive('BAT_F',i,0.,0.,-i)
    x.line('A_SRC',i)
    x.line('PRE_R',i)
    x.drive('LV_IN',0.,-i,i)
    x.drive('L_IN',i,0.,0.,-i/2,-i/2)
    x.drive('PGND',-i,0.,0.,0.,i/2,i/2)
    yield x
    x=Case('join_48')
    # Inward worst 48 V across both 82-ohm resistors. Constrain the
    # capacitive endpoint to the two dampers feeding C502.
    i=48./164.
    x.line('P1',-i)
    x.line('OUT_F',-i)
    x.drive('OUT_AN',0.,i,-i)
    for net in ('RES_MID','RES_HI','B_SRC'):
        x.line(net,-i)
    x.drive('HV_LOCAL',*([0.]*11),i,-i/2,-i/2)
    x.drive('CAP_P',-i,i/2,i/2)
    x.drive('PGND',0.,-i,*([0.]*22),i)
    yield x
    # Every unit loop closes locally. Dark-gate winding current uses
    # either the body diode into local HV bypass or a switch TVS.
    for j in (1,2):
        leg=j+4
        sw,clamp,chip=f'SW{j}',f'D{leg}02','C504' if j==1 else 'C507'
        for route in ('body','TVS'):
            x=Case(f'decay_{j}_{route}')
            x.branch('L_IN','D501.2',f'R59{j}.1')
            x.line(f'L{j}_IN',1.)
            if route=='body':
                x.branch(sw,f'L50{j}.2',source(100*leg+3))
                x.branch('HV_LOCAL',f'Q{leg}03.5',chip+'.1')
                x.branch('PGND',chip+'.2','D501.1 D501.3')
            else:
                x.branch(sw,f'L50{j}.2',clamp+'.1')
                x.branch('PGND',clamp+'.2','D501.1 D501.3')
            yield x
    x=Case('positive_506')
    for n in ('PORT_P','BAT_F','LV_IN'):
        x.line(n,1.)
    x.branch('L_IN','JP401.2','D506.2')
    x.branch('PGND','D506.1 D506.3','J7841.1')
    yield x


def cases():
    rows=list(demand.rows())
    def choose(stage,inv,bus,share,boost,voltage,role):
        return next(r for r in rows if (r['Aux'],r['NTS_eta'],r['P1_V'],r['Split'],
                        r['Boost_eta'],r['Loaded_V'],r['Station'])==
                    (stage,inv,bus,share,boost,voltage,role))
    for role in ('S01','S03'):
        for vin in (12.,24.):
            for code,stage,inv,bus,split,boost in [
                    ('E','run',.91,48.,'equal',.95),
                    ('T','run_trial',.80,48.,'equal',.90),
                    ('B','run_trial',.80,46.,'near240' if role=='S01' else 'far240',.90)]:
                q=choose(stage,inv,bus,split,boost,vin,role)
                yield operation(f'{code}{int(vin)}_{role}',q)
    q=choose('run_trial',.8,46.,'far240',.90,24.,'S03')
    for label,frac in [('ILLEGAL_leg1',1.),('ILLEGAL_leg2',0.)]:
        yield operation(label,q,fraction=frac,inductance=8.1)
    yield operation('mismatch',q,fraction=.525,inductance=8.1,shift=175./360)
    yield operation('hybrid_only',q,capacitors='hybrid')
    yield operation('far_chip',q,capacitors='far')
    yield operation('storage_only',q,capacitors='storage')
    yield from other()


if __name__=='__main__':
    for case in cases():
        print(case.name,len(case.loads),[round(p.crest,3) for p in getattr(case,'phases',[])])
