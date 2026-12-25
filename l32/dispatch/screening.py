"""L3.2 study of §23, §38, §40, §42 and §49. Pure offline arithmetic.
These projections never issue a usable load permission. No hardware or CAN.
"""
import math
from dataclasses import dataclass, replace
from rating import Source, flow, useful

STEPS=(0,100,200,300,600,900,1200,1260,1380,1500)

@dataclass(frozen=True)
class Station:
    serial:str
    source:Source
    loop_mohm:float
    hardware_A:float=10.
    thermal_A:float=10.
    sag_A:float=10.
    lead_A:float=10.
    isolated:bool=False

    @property
    def bounds(self):
        s=self.source
        limits=(s.ceiling,self.hardware_A,self.thermal_A,self.sag_A,self.lead_A)
        if (not all(math.isfinite(x) for x in (*limits,s.lo,s.hi,s.error,s.other,s.margin,s.eff_low,s.eff_high))
                or min(limits)<=0 or type(self.isolated) is not bool):
            raise ValueError('Incomplete limits')
        s=replace(s,ceiling=min(limits))
        if s.cap<=0: raise ValueError('No valid source profile')
        return s

@dataclass(frozen=True)
class Study:
    nodes:tuple
    uncertainty_mV:float
    head_mohm:float=.4
    net_efficiency:bool=True

    def __post_init__(self):
        if type(self.nodes) is not tuple or not 1<=len(self.nodes)<=16:
            raise ValueError('Invalid ordered roster')
        if not all(isinstance(n.serial,str) and n.serial.strip() for n in self.nodes) or len(set(self.ids))!=len(self.nodes):
            raise ValueError('Missing or repeated serial')
        for n in self.nodes:
            n.bounds
        if (not all(math.isfinite(x) and x>0 for x in (self.head_mohm,*(n.loop_mohm for n in self.nodes)))
                or not 0<=self.uncertainty_mV<200 or type(self.net_efficiency) is not bool):
            raise ValueError('Invalid path')

    @property
    def ids(self):return tuple(n.serial for n in self.nodes)

    def omit(self,position):
        if not 1<=position<=len(self.nodes): raise ValueError('Slot outside roster')
        # Keep electrical length and pass-through unchanged, remove source credit.
        return replace(self,nodes=tuple(replace(n,isolated=True) if i==position else n
                                       for i,n in enumerate(self.nodes,1)))

@dataclass(frozen=True)
class Projection:
    commands_mA:tuple
    floor_W:float
    high_W:float
    current_A:float
    rise_mV:float
    path_loss_W:float
    useful_W:float
    feasible:bool

    def step(self,module):
        if not self.feasible or module not in (450,1500):return 0
        return max(n for n in STEPS if n<=min(self.useful_W,module))

def bounds(model,packs,commands):
    branch=[p.power(c/1000) for p,c in zip(packs,commands)]
    floor,upper=map(sum,zip(*branch))
    seg,delta,loss=flow([pair[1]/46 for pair in branch],
        [n.loop_mohm/1000 for n in model.nodes],model.head_mohm/1000)
    if not model.net_efficiency:floor=max(0.,floor-loss)
    mv=1000*max(delta)
    ok=(upper<=2944 and seg[0]<=64 and mv+model.uncertainty_mV<=200)
    return Projection(tuple(commands),floor,upper,seg[0],mv,loss,useful(floor)[2] if ok else 0.,ok)

def solve(model):
    packs=[n.bounds for n in model.nodes]
    caps=[0 if n.isolated else math.floor(1000*p.cap+1e-9) for p,n in zip(packs,model.nodes)]
    a,b=0,9000
    while a<b:
        m=(a+b+1)//2
        q=bounds(model,packs,[min(c,m) for c in caps])
        if q.feasible:a=m
        else:b=m-1
    return bounds(model,packs,[min(c,a) for c in caps])

def transfer(model,old_mA,new_mA):
    """Upper envelope of a mixed vector before acknowledged decay.
    model must retain each potentially conducting station and bound its old
    AND new voltages. A positive result proves only this upper-bound test.
    """
    if not (len(old_mA)==len(new_mA)==len(model.nodes)):
        raise ValueError('Mismatched transition')
    if any(type(x) is not int or x<0 for x in (*old_mA,*new_mA)):
        raise ValueError('Invalid command')
    peak=[max(a,b) for a,b in zip(old_mA,new_mA)]
    if any(n.isolated and x for n,x in zip(model.nodes,peak)):
        raise ValueError('Cannot credit zero while still conducting')
    return bounds(model,[n.bounds for n in model.nodes],peak)

@dataclass(frozen=True)
class Proof:
    enrolled:tuple=()
    age_ms:tuple=()  # one (command, status, diagnostic) triple per station
    all_taps_V:tuple=()
    profile:int=0
    installed:int=0
    echo:int=0
    session_ok:bool=False
    all_segment_proofs:tuple=()  # separate direct P1,P2,P3,P4 integrity per seam
    thermal_W:float=0
    transient_W:float=0
    approved_VA:float=0
    approved_line_A:float=0
    manual_reset:bool=False
    contacts_open:bool=False
    loss_latched:bool=True
    isolation_confirmed:bool=False
    protection_ok:bool=False
    service_ok:bool=False
    setting_fresh:bool=False
    decay_proved:bool=False
    cold_slot_readback:tuple=()
    station_evidence:tuple=()  # clock, guard, fan, flow, temperature, pack, component, calibration
    bus_mean_V:float=0
    # Measured upper delivery efficiency for each enrolled station at load.
    # Affects admissibility of the ripple study only. Keep unity for power bounds.
    measured_eta_upper:tuple=()

def trial(model,proof=Proof()):
    """Would a hypothetical cold command survive the input guards? Study only.
    A pass is never a RUN output. No hardware interfaces are implemented.
    """
    try:
        if proof.enrolled!=model.ids:return 'ROSTER'
        n=len(model.nodes)
        if (len(proof.all_segment_proofs)!=n or
                any(type(p) is not tuple or len(p)!=4 or any(v is not True for v in p)
                    for p in proof.all_segment_proofs)):return 'BREAK'
        if (len(proof.age_ms)!=n or any(len(row)!=3 or any(not 0<=age<limit
                for age,limit in zip(row,(3,60,300))) for row in proof.age_ms)):return 'STALE'
        if (len(proof.all_taps_V)!=n or any(not 46<=v<=50 for v in proof.all_taps_V)):return 'TAP'
        if type(proof.cold_slot_readback) is not tuple or len(proof.cold_slot_readback)!=n or any(
            type(v) is not int or v!=(i*(5 if n==14 else 1))%n
            for i,v in enumerate(proof.cold_slot_readback)):return 'SLOT'
        if len(proof.station_evidence)!=n or any(type(row) is not tuple or len(row)!=8 or
            any(ok is not True for ok in row) for row in proof.station_evidence):return 'HARD VETO'
        if type(proof.measured_eta_upper) is not tuple or len(proof.measured_eta_upper)!=n or any(
            type(v) not in (int,float) or not source.bounds.eff_low<=v<=.94
            for v,source in zip(proof.measured_eta_upper,model.nodes)):return 'EFFICIENCY ENVELOPE'
        if not 47.78<=proof.bus_mean_V<=48.02:return 'MEAN'
        if proof.loss_latched is not False: return 'LOSS'
        if not all(x is True for x in (proof.session_ok,proof.manual_reset,proof.contacts_open,
                proof.isolation_confirmed,proof.protection_ok,proof.service_ok,
                proof.setting_fresh,proof.decay_proved)):return 'INHIBIT'
        if proof.installed not in (450,1500) or proof.profile not in STEPS[1:] or proof.echo!=proof.profile:
            return 'PROFILE'
        ceilings=(proof.thermal_W,proof.transient_W,proof.approved_VA,proof.approved_line_A*120)
        if not all(math.isfinite(v) and v>=proof.profile for v in ceilings):return 'EXTERNAL LIMIT'
        return 'STUDY ONLY' if solve(model).step(proof.installed)>=proof.profile else 'CAPACITY'
    except (AttributeError,TypeError,ValueError,OverflowError):
        return 'INVALID'

class Replay:
    """Cold-start-only state for simulated checks. No positive permission API."""
    authorized_W=0
    def __init__(self):
        self.used=set()
        self.revoke()

    def revoke(self):
        self.session=None
        self.model=None
        self.seq=None
        return 'LOCKED'

    def commission(self,session,seq,model,proof):
        if (self.session is not None or type(session) is not int or
            not 1<=session<2**32 or session in self.used or
            type(seq) is not int or not 0<=seq<65536 or
            trial(model,proof)!='STUDY ONLY'):
            return self.revoke()
        self.used.add(session)
        self.session=session
        self.seq=seq
        self.model=model
        self.setting=(proof.installed,proof.profile)
        return 'STUDY ONLY'

    def next(self,session,seq,model,proof):
        if (self.session is None or type(session) is not int or self.session!=session or
            type(seq) is not int or seq!=(self.seq+1)%65536 or self.model!=model or
            trial(model,proof)!='STUDY ONLY' or (proof.installed,proof.profile)!=self.setting):
            return self.revoke()
        self.seq=seq
        return 'STUDY ONLY'
