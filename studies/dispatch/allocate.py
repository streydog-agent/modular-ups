"""Conservative integer allocation for synthetic receiver receipts. Units mV, mA, uW."""
import csv, ast
from dataclasses import dataclass
from host import ROOT,Node,BoardSpec,Evidence,Rating,Ripple,Receiver,inspect
from network import command
from supervisor import schedule

STEPS=(0,100,200,300,600,900,1200,1260,1380,1500)
POST={'H':24000,'M':18000,'L':12000,'X':28000,'Y':31500}
UW_PER_W=1000000
LIMIT=2944*UW_PER_W
HEAD_MA=54400 # optional tighter screen, not a qualified trip
def up(n,d):
    return (n+d-1)//d

def fixture(lib,order,omit=0,user=None,session=9,auxiliary=800):
    """A discharge fixture, not an admission database. Reorder whole station identities."""
    n=len(order)
    assert 1<=n<=16
    nodes=(Node*n)()
    evidence=(Evidence*n)()
    receipts=[]
    for i,k in enumerate(order):
        v=POST[k]
        sid=1+16*list(POST).index(k)+order[:i].count(k)
        board=BoardSpec(11,Rating(14000,14500,16100),Rating(12000,12700,15000),
                        Rating(7000,7200,8400),1,0)
        policy=0 if omit==i+1 else user
        node=Node(sid,45+sid,12,10400,31500,15000,(i*(5 if n==14 else 1))%n,
                  200+sid,77+sid,board,1,2 if policy is not None else 1,policy or 0)
        e=Evidence(serial=sid,pack_id=node.pack_id,profile_id=node.profile_id,session=session,seq=1,
            board_id=board.id,policy_revision=1,verified=True,fresh=True,isolated=policy==0,
            age_us=100,valid_for_us=10000,characterized_ma=12000,bms_ma=14000,
            post_low_mv=v,loaded_high_mv=min(31500,v+v//60),current_low_ma=0,
            current_high_ma=0 if policy==0 else 850,floor_mv=10400,margin_mv=200,
            resistance_high_mohm=100,wiring_ma=13000,thermal_ma=12500,converter_ma=11500,
            reachable_command_ma=11000,auxiliary_high_ma=auxiliary,tracking_ma=100,
            branch_hot_ma=6500,efficiency_high_permille=1000,branch_floor_mv=46000,
            post=Ripple(210,400,True),boost=Ripple(600,1300,True),branch=Ripple(400,850,True))
        b=lib.budget(node,e)
        r=schedule(b.battery_ma,b.system_ma,e.auxiliary_high_ma,e.tracking_ma,b.command_ma,
                   node.policy,node.programmed_ma)
        assert b.isolated or r.study_word
        if not b.isolated:
            e.pickup_proven=True
            e.nontrip_ma=r.pickup_early_mA-1
            e.arrest_ma=r.arrest_ceiling_mA
        nodes[i],evidence[i]=node,e
        receipts.append(r)
    return nodes,evidence,receipts

@dataclass(frozen=True)
class Projection:
    vector:tuple
    high:int=0
    low:int=0
    loss:int=0
    rise:int=0
    reserve:int=0
    available:int=0
    reason:str='unknown'

    @property
    def ok(self):
        return self.reason=='fixture'

def project(lib,nodes,ev,ma,old=None,positive=200,negative=200,eta=880,head=HEAD_MA):
    ma=tuple(ma)
    n=len(nodes)
    def bad(reason):
        return Projection(ma,reason=reason)
    if (not 1<=n<=16 or len(ev)!=n or len(ma)!=n or
        any(type(x)!=int or x<0 or x>65535 for x in ma) or
        any(type(x)!=int or x<=0 for x in [positive,negative,eta,head]) or head>64000):
        return bad('missing')
    hi=lo=weighted=heat=0
    # Both poles per tee and head, include omitted positions.
    loop=positive+negative
    for i in range(n-1,-1,-1):
        x,e,a=nodes[i],ev[i],ma[i]
        b=lib.budget(x,e)
        held=old.old[i] if old else 0
        if b.isolated:
            if a or held or (old and old.old_upper[i]):
                return bad('isolation')
        else:
            if not b.command_ma or not e.pickup_proven or not 0<eta<=e.efficiency_high_permille:
                return bad('evidence')
            if not 0<e.nontrip_ma<=e.arrest_ma<=b.post_ma or e.current_high_ma>e.nontrip_ma:
                return bad('pack')
            if old:
                e=Evidence.from_buffer_copy(e)
                e.loaded_high_mv=max(e.loaded_high_mv,old.old_high_mv[i])
                e.efficiency_high_permille=max(e.efficiency_high_permille,old.old_efficiency[i])
                if old.old_floor_mv[i]:
                    e.branch_floor_mv=min(e.branch_floor_mv,old.old_floor_mv[i])
                b=lib.budget(x,e)
            crest=max(a,held)
            # Even a commanded zero on a connected branch reserves tracking
            # here until actual isolation. The C receiver is less restrictive.
            upper=max(crest+e.tracking_ma,old.old_upper[i] if old else 0)
            if not b.command_ma or crest>b.command_ma or upper>b.boost_ma:
                return bad('path')
            if upper+e.auxiliary_high_ma>e.nontrip_ma:
                return bad('pickup')
            hi+=up(upper*e.loaded_high_mv*e.efficiency_high_permille,1000)
            lo+=max(0,a-e.tracking_ma)*e.post_low_mv*eta//1000
        weighted+=hi*loop
        heat+=hi*hi*loop
    weighted+=hi*loop
    heat+=hi*hi*loop
    rise=up(weighted,46*UW_PER_W)+10000 # uV including measurement uncertainty
    loss=up(heat,(46*UW_PER_W)**2)
    floor=max(0,min(LIMIT,lo-loss))
    reserve=max(45*UW_PER_W,up(floor,10))
    avail=max(0,min(1500*UW_PER_W,4*(floor-reserve-103*UW_PER_W)//5))
    reason=('aggregate' if hi>LIMIT or hi>64000*46000 else 'rise' if rise>200000 else
            'head' if hi>head*46000 else 'fixture')
    return Projection(ma,hi,floor,loss,rise,reserve,avail if reason=='fixture' else 0,reason)

def solve(lib,nodes,ev,**kw):
    caps=[]
    for x,e in zip(nodes,ev):
        b=lib.budget(x,e)
        caps.append(max(0,min(b.command_ma,e.nontrip_ma-e.auxiliary_high_ma-e.tracking_ma)))
    def evaluate(ceiling):
        return project(lib,nodes,ev,[min(c,ceiling) for c in caps],**kw)
    a,b=0,max(caps)
    while a<b:
        mid=(a+b+1)//2
        if evaluate(mid).ok:
            a=mid
        else:
            b=mid-1
    res=evaluate(a)
    limit='path/pickup' if a==max(caps) else evaluate(a+1).reason
    return res,limit

@dataclass(frozen=True)
class Inverter:
    installed:int
    echo:int
    requested:int
    measured_w:int
    measured_va:int
    max_va:int
    measured_ma:int
    max_ma:int
    thermal:int
    transient:int
    taps:tuple
    mean_mv:int=47900
    readback_us:int=10
    lower_measured_w:int=0

def meter(n,w,measured,inverter):
    return Inverter(inverter,w,w,w,w,inverter,up(w*1000,120),inverter*1000//120,
                    inverter,inverter,(48000,)*n,lower_measured_w=measured)

def trial(p,m):
    if type(m)!=Inverter:
        return 'missing readback'
    if any(type(x)!=int or x<0 for k,x in vars(m).items() if k!='taps'):
        return 'invalid meter'
    if m.installed not in (450,1500) or m.echo!=m.requested or m.readback_us>=3000:
        return 'readback'
    if m.requested not in STEPS:
        return 'absent step'
    if not m.requested:
        return 'off'
    if not p.ok:
        return p.reason
    if m.requested>m.installed:
        return 'inverter'
    if type(m.taps)!=tuple or len(m.taps)!=len(p.vector) or not 47780<=m.mean_mv<=48020 or any(
            type(v)!=int or not 46000<=v<=50000 for v in m.taps):
        return 'tap'
    if m.measured_w>m.requested or m.measured_va<m.measured_w or m.measured_va>m.max_va:
        return 'W/VA'
    if m.measured_ma>m.max_ma or m.requested*1000>120*m.max_ma or m.requested>m.max_va:
        return 'line'
    if min(m.thermal,m.transient)<m.requested:
        return 'hardware'
    if m.requested*UW_PER_W>p.available:
        return 'reserve'
    if 4*(m.lower_measured_w*UW_PER_W-p.reserve-103*UW_PER_W)<5*m.requested*UW_PER_W:
        return 'measured'
    return 'fixture'

def receiver(lib,nodes,e,vector):
    r=Receiver()
    assert lib.cold(r,nodes,nodes,len(nodes),9,8,True,True)
    return inspect(lib,r,e,command(9,1,vector))

def rails(lib,save):
    """Joint conservative stress screen. The power-domain veto is independent."""
    from decimal import Decimal as D
    from math import ceil
    data=ROOT/'studies/safety-rails'
    with (data/'Trunk.csv').open() as f:
        trunk=list(csv.DictReader(f))
    with (data/'Battery.csv').open() as f:
        local=list(csv.DictReader(f))
    out=[]
    for order in ('H','HML','HXY','H'*12+'LL','HHML'*4):
        t=[x for x in trunk if int(x['Stations'])==len(order) and
           x['Mode']=='active' and D(x['Eff'])==D('0.8')]
        assert len(t)==4 and all(x['Targets_met']=='0' for x in t)
        bus=max(D(x['Bus_W']) for x in t)
        # Trunk includes the clock. Keep the higher of the earlier 103 W
        # and the 40 W residual plus trunk, including CSV roundoff.
        fixed=max(103*UW_PER_W,40*UW_PER_W+ceil((bus+D('.0005'))*UW_PER_W))
        for multiplier in (1,2,3):
            post=max(D(x['Post_A']) for x in local if int(x['Fan_multiplier'])==multiplier)
            aux=max(800,ceil((post+D('.00005'))*1000))
            nodes,e,records=fixture(lib,order,auxiliary=aux)
            p,_=solve(lib,nodes,e)
            assert p.ok and receiver(lib,nodes,e,p.vector)
            credit=max(0,min(p.available,4*(p.low-p.reserve-fixed)//5))
            out.append(dict(order=order,fan_multiplier=multiplier,post_max_A=post,
                held_aux_mA=aux,trunk_max_W=bus,fixed_W=fixed/UW_PER_W,
                boost_mA=' '.join(map(str,p.vector)),useful_W=credit/UW_PER_W,
                rail_targets_met=0,action='veto',authorized_W=lib.authorized_w()))
    save('dispatch/Auxiliary.csv',out)

def test(lib,save):
    rails(lib,save)
    tree=ast.parse((ROOT/'l32/dispatch/screening.py').read_text())
    assert ast.literal_eval(next(s.value for s in tree.body if isinstance(s,ast.Assign)
                           and s.targets[0].id=='STEPS'))==STEPS
    with (ROOT/'l32/dispatch/Dispatch.csv').open() as f:
        old={(r['order'],int(r['lost'])):r['after_cold_W'] for r in csv.DictReader(f)
             if (r['loop_mohm'],r['guard_mV'],r['eta'])==('0.4','10','0.88')}
    mixed=[]
    trials=[]
    for order in ('H','HML','LMH','HHH','HXY','YXH','H'*12+'LL','LL'+'H'*12,'HHML'*4,'LMHH'*4):
        n=len(order)
        inv=450 if n<=3 else 1500
        for vacancy in range(n+1):
            nodes,e,records=fixture(lib,order,vacancy)
            p,limit=solve(lib,nodes,e)
            assert p.ok and receiver(lib,nodes,e,p.vector)
            settings=[]
            for w in (*STEPS,450):
                m=meter(n,w,p.low//UW_PER_W,inv)
                reason=trial(p,m)
                if reason=='fixture':
                    settings.append(w)
                assert w!=450 or reason=='absent step'
                trials.append(dict(order=order,vacant=vacancy,installed=inv,setting=w,screen=reason,
                   available_minus_request_W=round(p.available/UW_PER_W-w,5),authorized_W=lib.authorized_w()))
            mixed.append(dict(order=order,cold_vacancy=vacancy,slots=' '.join(str(x.slot) for x in nodes),
                 bound=limit,words=' '.join(str(r.study_word) for r in records),
                 boost_mA=' '.join(map(str,p.vector)),upper_W=p.high/UW_PER_W,head_A=round(p.high/(46*UW_PER_W),6),
                 rise_with_guard_mV=p.rise/1000,loss_W=p.loss/UW_PER_W,lower_W=p.low/UW_PER_W,
                 reserve_W=p.reserve/UW_PER_W,useful_W=p.available/UW_PER_W,legacy_W=old.get((order,vacancy),''),
                 hypothetical_W=max(settings,default=0),c_receiver='accepted',loss_action='trip all',
                 authorized_W=lib.authorized_w()))
    save('dispatch/Mixed.csv',mixed)
    save('dispatch/Steps.csv',trials)
    negatives=[]
    for name in ('receipt unproved_post unproved_boost unproved_branch hot pack sag inverted_bounds recovery '
                 'aux disabled command_plus_one rise aggregate weak_return tight_head authority').split():
        order='H'*16 if name in ('rise','aggregate','weak_return','tight_head') else 'H'
        n,e,_=fixture(lib,order,1 if name=='disabled' else 0,7000)
        arg={}
        ma=[4762]*len(n)
        x=e[0]
        if name=='receipt': x.verified=False
        elif name.startswith('unproved_'): getattr(x,name[9:]).verified=False
        elif name=='hot': x.thermal_ma=6000
        elif name=='pack': x.characterized_ma=6000
        elif name=='sag': x.floor_mv=23800
        elif name=='inverted_bounds': x.current_low_ma=1000
        elif name=='recovery': x.loaded_high_mv=31501
        elif name=='aux': x.auxiliary_high_ma+=1
        elif name=='command_plus_one': ma[0]+=1
        elif name in ('rise','aggregate','tight_head'):
            n,e,_=fixture(lib,order)
            ma=[6100 if name=='rise' else 9000 if name=='aggregate' else 5000]*16
            if name=='tight_head': arg['head']=40000
        elif name=='weak_return': arg['negative']=600
        elif name=='authority': x.pickup_proven=False
        result=project(lib,n,e,ma,**arg)
        ok=receiver(lib,n,e,ma)
        assert not result.ok and (not ok or name in ('weak_return','tight_head','hot')), (name,result,ok)
        negatives.append(dict(incident=name,boost_mA=' '.join(map(str,ma)),upper_W=result.high/UW_PER_W,
              rise_mV=result.rise/1000,decision=result.reason,c_accepted=ok,authorized_W=lib.authorized_w()))
    save('dispatch/Reject.csv',negatives)
