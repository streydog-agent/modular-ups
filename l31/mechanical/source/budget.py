"""L3 dimensions and Rev D steady-state power screens. Python 3 only.

No firmware control. No measured component or assembly rating is inferred.
All battery intervals are the conditional examples in Rev D §40.
"""
from pathlib import Path
from csv import DictWriter
from math import prod, isclose

OUT = Path(__file__).resolve().parents[1] / 'review'
# Millimetres. Module depth and installed pitch do not include any bench access.
SMALL = (300,133,91)
LARGE = (520,282,109)
PACK = (314,282,224)
OLD_PACK = (314,266,224)
JACKERY = (335,292,264)  # axes sorted
PITCH = 86
HEAD = (80,284,112)
TAIL = 26
A_COVER = B_COVER = 12
BODY_DEPTH = 174
HARNESSES = (300,115,93)
S03 = (64,83,31)
ORION = (131,187,86)
BANK = (57,97,64)
# Bus-floor current limits, nominal hot resistance examples, no uncertainty allowance.
V_BUS_MIN = 46.
R_HEAD_MOHM = .40
STEP = .001
ERROR = .1
EFF_LO = .88   # Includes path loss at the BUS48 boundary per §40.
V = {'H':(24.,24.4), 'L':(12.,12.2)}
PROFILES = (0,100,200,300,600,900,1200,1260,1380,1500)


def emit(name, rows):
    OUT.mkdir(exist_ok=True)
    with (OUT/f'budget_{name}.csv').open('w',newline='',encoding='utf-8') as f:
        w=DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})


def volume(dim):
    return prod(dim)/1e6


def spans(n):
    assert 1<=n<=16
    w=HEAD[0]+n*PITCH+TAIL
    return dict(count=n,DC_mm=w,with_450_mm=w+SMALL[0],with_1500_mm=w+LARGE[0],
                chassis_depth_mm=max(HEAD[1],BODY_DEPTH,SMALL[1],LARGE[1]),
                chassis_height_mm=max(HEAD[2],SMALL[2],LARGE[2]),
                trunk_joints=n,end_cap_joints=1,AC_docks_if_fitted=1)


def useful(net):
    floor=min(2944.,64*V_BUS_MIN,net)
    reserve=max(45.,.1*floor)
    return reserve,min(1500.,max(0.,.8*(floor-reserve-100.)))


def setting(budget, limit, revised=False):
    """S03 remains disabled, leaving zero approved accessory draws."""
    remainder = min(limit,budget)
    options = PROFILES + ((450,) if revised and limit==450 else ())
    return max(p for p in options if p<=remainder)


def sample(order,ma,r):
    # All active nodes follow one uniform command. A dash represents a fully
    # isolated battery with its physical segment and pass-through still present.
    cmd=ma*STEP
    lo=hi=0.
    currents=[]
    for k in order:
        if k=='-' or ma==0:
            currents.append(0.)
            continue
        vlo,vhi=V[k]
        lower=EFF_LO*vlo*max(0.,cmd-ERROR)
        upper=vhi*(cmd+ERROR)  # §40 branch efficiency upper bound 1
        assert cmd+ERROR+.8<=10 and upper <= min(240.,5*V_BUS_MIN)-5
        lo+=lower
        hi+=upper
        currents.append(upper/V_BUS_MIN)
    seg=[sum(currents[i:]) for i in range(len(currents))]
    rise=R_HEAD_MOHM*seg[0]+r*sum(seg)
    loss=(R_HEAD_MOHM*seg[0]**2+r*sum(i*i for i in seg))/1000
    reserve,watts=useful(lo)
    return dict(command_A=cmd,net_floor_W=lo,branch_sum_hi_W=hi,first_A=seg[0],
                tail_rise_mV=rise,path_loss_W=loss,reserve_W=reserve,useful_W=watts)


def screen(order,r,check_rise=True):
    if not 1<=len(order)<=16 or set(order)-set('HL-') or r<0:
        raise ValueError('invalid order or segment')
    a,b=0,9000 if order.strip('-') else 0
    while a<b:
        m=(a+b+1)//2
        q=sample(order,m,r)
        if (q['branch_sum_hi_W']<=2944 and q['first_A']<=64
                and (not check_rise or q['tail_rise_mV']<=200)):
            a=m
        else:
            b=m-1
    return sample(order,a,r)


def scenario(order,r):
    base=screen(order,r,False)
    q=screen(order,r)
    budget=q['useful_W']
    lost,site=min((screen(order[:i]+'-'+order[i+1:],r)['useful_W'],i+1)
                  for i,k in enumerate(order) if k!='-')
    result = dict(order_from_head=order,n=len(order),loop_mohm=r,head_mohm=R_HEAD_MOHM,
                  rise_before_rescale_mV=base['tail_rise_mV'],**q,
                  worst_omission_position=site,worst_omission_useful_W=lost)
    for limit in (450,1500):
        result[f'AC{limit}_sockets_off_W']=setting(budget,limit)
        result[f'AC{limit}_worst_omission_W']=setting(lost,limit)
    result['proposed_450_step_W']=setting(budget,450,revised=True)
    result['proposed_450_step_after_omission_W']=setting(lost,450,revised=True)
    return result


def geometry():
    # The two covered groups have different widths after rotation. Keep both
    # outer boxes separate from the lower tray footprint and the enclosing box.
    group=(3*PITCH+TAIL+A_COVER,BODY_DEPTH,HEAD[2])
    supervisor=(HEAD[1],HEAD[0]+B_COVER,HEAD[2])
    lower=(max(group[0],supervisor[0]),group[1]+supervisor[1],HEAD[2])
    assert lower==(296,266,112)
    assert all(i<j for i,j in zip(sorted(PACK,reverse=True),JACKERY))
    assert volume(PACK)<20
    assert min(ORION)>min(HEAD)
    assert volume(ORION)>volume(S03)
    assert HEAD[0]+PITCH*3+TAIL==364
    rows=[]
    for name,dim in [('L3.1 small kit',PACK),('C3 comparison',OLD_PACK),
                     ('Explorer 2000 v2 axes sorted',JACKERY),
                     ('Covered source train',group),('Covered rotated head',supervisor),
                     ('Adjacent lower groups without gap',lower),('Harness allocation',HARNESSES),
                     ('Head body without transport cover',HEAD),
                     ('Head bank and notched carrier',BANK),('S03 former allowance, removed',S03),
                     ('Rev D Orion-Tr 48/12-30 incompatible with head',ORION),
                     ('Small inverter module',SMALL),('Large inverter module',LARGE),
                     ('Small case +2 mm height',(314,282,226)),
                     ('Small case +1 mm each axis',(315,283,225))]:
        rows.append(dict(item=name,x_mm=dim[0],y_mm=dim[1],z_mm=dim[2],box_L=volume(dim)))
    dc=volume(group)+volume(supervisor)+volume(HARNESSES)
    rows.append(dict(item='DC group box sum incl harnesses',x_mm='',y_mm='',z_mm='',box_L=dc))
    emit('fit',rows)
    print('Case %.4f L, DC group sum %.4f L. Head-only gross %.4f L.' % (volume(PACK),dc,volume(HEAD)))


def main():
    geometry()
    span=[spans(i) for i in range(1,17)]
    assert span[2]['DC_mm']==364 and span[2]['with_450_mm']==664 and span[2]['with_1500_mm']==884
    emit('span',span)
    orders=['H'*n for n in range(1,17)]+['L'*n for n in range(1,17)]
    orders+=['HHL','HLH','LHH','HLL','HLH-','H'*12+'LL','LL'+'H'*12,'H'*14+'LL','LL'+'H'*14]
    cases=[scenario(order,r) for r in (.35,.50,.60) for order in orders]
    by_order={(q['order_from_head'],q['loop_mohm']):q for q in cases}
    assert len(by_order)==len(cases)
    for row in cases:
        assert row['first_A']<=64 and row['branch_sum_hi_W']<=2944 and row['tail_rise_mV']<=200
        assert row['AC450_sockets_off_W']<=300
        assert row['AC1500_sockets_off_W']<=row['useful_W']<=1500
    assert isclose(by_order['HHL',.35]['useful_W'],258.3424)
    assert isclose(by_order['HHH',.35]['useful_W'],326.01088)
    assert isclose(useful(3*46*5)[1],416.8)
    assert setting(0,450)==0 and setting(450,450)==300
    assert setting(450,450,revised=True)==450
    assert isclose(by_order['H'*12+'LL',.35]['tail_rise_mV'],179.68345652)
    assert isclose(by_order['H'*12+'LL',.50]['useful_W'],1343.31904)
    assert by_order['H'*12+'LL',.35]['worst_omission_useful_W']==1500
    assert by_order['H'*16,.35]['worst_omission_useful_W']<1500
    for key,wanted in [('proposed_450_step_W',4),('proposed_450_step_after_omission_W',5),
                       ('AC1500_sockets_off_W',12),('AC1500_worst_omission_W',13)]:
        limit=450 if key.startswith('proposed') else 1500
        assert min(n for n in range(1,17) if by_order['H'*n,.35][key]==limit)==wanted
    emit('power',cases)
    print('Checked %d spans and %d steady scenarios including every single active battery omission.' %
          (len(span),len(cases)))


if __name__=='__main__':
    main()
