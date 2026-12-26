"""Memory-only U531 observer. No timer writes, GPIO or contact operations."""
from dataclasses import dataclass, replace
from functools import lru_cache
from math import ceil, exp, log
import sys
from host import ROOT

sys.path.insert(0,str(ROOT/'consolidation/limits/pack'))
import model as pickup

@dataclass(frozen=True)
class Identity:
    station:int=1
    pack:int=201
    profile:int=77
    board:int=11
    cal:int=45
    policy_revision:int=1
    session:int=9
    user:int|None=7000
    limit:int=7000

@dataclass(frozen=True)
class Proof:
    identity:Identity
    age_us:int=0
    isolated:bool=True
    post_zero:bool=True
    ref_uv:int=2500000
    independent:bool=True
    power:bool=True
    reset:bool=False
    armed_contact:bool=False
    both_kelvin:bool=True
    shunt_intact:bool=True
    separate_disconnect:bool=True
    bounded_slew:bool=True
    calibrated:bool=True

@lru_cache(None)
def schedule(battery,system,aux,tracking,cmd,policy,user):
    return pickup.study(battery_mA=battery,system_mA=system,aux_high_mA=aux,tracking_mA=tracking,
        command_limit_mA=cmd,policy={1:'USE_QUALIFIED',2:'USER_LIMIT'}[policy],
        programmed_mA=user,proof_current=True)

class Observer:
    """One-shot cold receipt, refreshed only by a new, matching observation."""
    def __init__(self,expected,receipt,proof,last=8,manual=True):
        self.expected,self.r=expected,receipt
        self.state='SETTLE'
        self.start_ns=0
        self.t_ns=0
        self.reason=''
        self.count=0
        if (manual is not True or not 0<=last<expected.session<=0xffffffff or
            min(expected.station,expected.pack,expected.profile,expected.board,
                expected.cal,expected.policy_revision)<=0 or
            receipt.cap_mA!=expected.limit or not receipt.study_word or
            (expected.user is not None and receipt.cap_mA>expected.user) or
            receipt.arrest_ceiling_mA>expected.limit):
            self.trip('cold identity or ceiling')
        if self.state!='LATCHED':
            bounds=pickup.envelope(receipt.study_word)
            if (not bounds['linear'] or bounds['arrest_mA']!=receipt.arrest_ceiling_mA or
                    bounds['early_mA']!=receipt.pickup_early_mA or
                    bounds['low_set_mV']!=receipt.set_low_mV or bounds['high_set_mV']!=receipt.set_high_mV):
                self.trip('word and bounds disagree')
        self.check(proof)

    def trip(self,reason):
        self.reason=self.reason or reason
        self.state='LATCHED'
        return False

    def check(self,p):
        if self.state=='LATCHED':
            return False
        if not p or p.identity!=self.expected or not 0<=p.age_us<3000:
            return self.trip('stale or mismatched receipt')
        if p.reset is not False or p.armed_contact is not False:
            return self.trip('reset or off contact')
        required=(p.isolated,p.post_zero,p.power,p.independent,p.both_kelvin,p.shunt_intact,
                  p.separate_disconnect,p.bounded_slew,p.calibrated)
        if any(x is not True for x in required):
            return self.trip('isolation, continuity or protection')
        # Independent reference measurement ±250 uV included inside ±0.1%.
        if not 2497750<=p.ref_uv<=2502250:
            return self.trip('reference')
        return True

    def pulse(self,t_ns,period_ns,high_ns,set_uv,post_uv,p):
        # Each complete cycle has an independent capture and new external
        # proof sample. The synthetic 2 ns/2 ns capture errors are worst signs.
        if not self.check(p):
            return False
        if t_ns!=self.t_ns+period_ns or any(type(x)!=int for x in
                (t_ns,period_ns,high_ns,set_uv,post_uv)):
            return self.trip('sequence')
        if not (0<high_ns<period_ns and 99000*(period_ns+2)<=10**9<=101000*(period_ns-2)):
            return self.trip('edge or period')
        word=self.r.study_word
        if not ((word-2)*(period_ns+2)<=(high_ns-2)*1000 and
                (high_ns+2)*1000<=(word+2)*(period_ns-2)):
            return self.trip('wrong high time')
        self.t_ns=t_ns
        self.count+=1
        if not -500<=post_uv<=19500:
            return self.trip('TP8404 off state')
        if self.t_ns-self.start_ns>=12000000:
            # 500 uV independent readback allowance must fit *inside* envelope.
            if not round(self.r.set_low_mV*1000)<=set_uv-500<=set_uv+500<=round(self.r.set_high_mV*1000):
                return self.trip('TP8405 voltage')
            self.state='OBSERVED'
        return self.state=='OBSERVED'

    def observed(self,now_ns,p):
        if not self.check(p):
            return False
        if not 0<=now_ns-self.t_ns<=10101:
            return self.trip('missing edge or stale capture')
        return self.state=='OBSERVED'

    def evidence(self,now_ns,p,e):
        # Invalidate any receipt already held in the caller's evidence.
        e.pickup_proven=False
        e.nontrip_ma=e.arrest_ma=0
        if not self.observed(now_ns,p):
            return False
        x=self.expected
        if (e.serial,e.pack_id,e.profile_id,e.board_id,e.policy_revision,e.session)!=(
                x.station,x.pack,x.profile,x.board,x.policy_revision,x.session):
            return self.trip('evidence mismatch')
        e.nontrip_ma=self.r.pickup_early_mA-1
        e.arrest_ma=self.r.arrest_ceiling_mA
        e.pickup_proven=True  # Synthetic evidence for the C receiver only.
        return True

def replay(ident,receipt,trace=None,prior=8):
    p=Proof(ident)
    obs=Observer(ident,receipt,p,prior)
    # Start at a full-scale residual. Replay each 100 kHz cycle through
    # R541/C537 at the slow corner with ideal 2.500 V switching.
    v=2.51
    for i in range(1,1201):
        hi=receipt.study_word*10
        v=2.5+(v-2.5)*exp(-hi*1e-9/pickup.TAU_SET)
        v*=exp(-(10000-hi)*1e-9/pickup.TAU_SET)
        ok=obs.pulse(10000*i,10000,hi,round(v*1e6),2500,p)
        assert ok==(i==1200),(i,obs.reason)
        if trace is not None and (i%100==0 or i in (1,1199)):
            trace.append(dict(us=i*10,TP8403_ns=hi,TP8404_uV=2500,TP8405_uV=round(v*1e6),
                state=obs.state,proof_synthetic=ok,HARD_OK=receipt.HARD_OK,authorized_W=receipt.authorized_W))
    return obs,p

def test(lib,save):
    from copy import deepcopy
    r=schedule(12000,11295,800,100,6100,2,7000)
    assert (r.study_word,r.estimated_boost_mA,r.arrest_ceiling_mA)==(247,4762,6981)
    assert pickup.envelope(248)['arrest_mA']==7007
    trace=[]
    ident=Identity()
    trained,p=replay(ident,r,trace)
    save('pack-supervisor/Settling.csv',trace)
    tests=[]
    for name,changes in [
        ('cold reset',dict(reset=True)),('stale',dict(age_us=3000)),
        ('user decrease',dict(identity=replace(ident,user=6999))),
        ('pack swap',dict(identity=replace(ident,pack=202))),
        ('calibration',dict(calibrated=False)),('contacts',dict(armed_contact=True)),
        ('residual',dict(post_zero=False)),('isolation',dict(isolated=False)),
        ('shared reference',dict(independent=False)),('reference drift',dict(ref_uv=2502251)),
        ('rail',dict(power=False)),('open Kelvin',dict(both_kelvin=False)),
        ('shorted shunt',dict(shunt_intact=False)),('aux stuck',dict(separate_disconnect=False)),
        ('unbounded step',dict(bounded_slew=False)),('absent supervisor',None),
        ('stuck low',[10000,0,0,2500]),('stuck high',[10000,10000,2500000,2500]),
        ('wrong PWM',[10000,2500,617500,2500]),('period',[10200,2500,617500,2500]),
        ('wrong setpoint',[10000,2470,650000,2500]),('off voltage',[10000,2470,617500,20000]),
        ('missing PWM',False),('rollback',True),('word 248','248')]:
        o=deepcopy(trained)
        if isinstance(changes,dict):
            ok=o.observed(o.t_ns,replace(p,**changes))
        elif isinstance(changes,list):
            ok=o.pulse(o.t_ns+changes[0],*changes,p)
        elif changes is None:
            ok=o.observed(o.t_ns,None)
        elif changes is False:
            ok=o.observed(o.t_ns+10102,p)
        else:
            o=Observer(ident,r,p,last=9) if changes is True else Observer(
                ident,replace(r,study_word=248,arrest_ceiling_mA=7007),p)
            ok=o.observed(0,p)
        assert not ok and o.state=='LATCHED' and not o.observed(o.t_ns,p),name
        from host import Evidence
        residue=Evidence(pickup_proven=True,nontrip_ma=5662,arrest_ma=6981)
        assert not o.evidence(o.t_ns,p,residue)
        assert not (residue.pickup_proven or residue.nontrip_ma or residue.arrest_ma)
        tests.append(dict(incident=name,reason=o.reason,restored=o.state,HARD_OK=0,authorized_W=lib.authorized_w()))
    save('pack-supervisor/Faults.csv',tests)
    latest=r.pickup_late_mA/1000+pickup.OVERDRIVE/pickup.KMIN
    crossing=pickup.TAU_POST*log((10-5.662)/(10-latest))
    assert ceil(1e6*(crossing+pickup.LATENCY))==514
    assert not Observer(ident,r,p,manual=False).check(p)
    assert not Observer(ident,r,p,last=9).check(p)
    assert not Observer(ident,replace(r,study_word=248),p).check(p)
    assert not Observer(ident,replace(r,pickup_early_mA=7000),p).check(p)
