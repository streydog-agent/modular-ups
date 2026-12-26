"""Read-only output audit against the current KiCad exports and historical screens."""
import csv, json, math
from itertools import product
from pathlib import Path

D = Path(__file__).resolve().parent
C = D.parents[1]
L = C.parent/'l32'
def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))
def save(name, rows):
    with (D/(name+'.csv')).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k:round(v,7) if isinstance(v,float) else v for k,v in r.items()})

pins = {(r['PCB'],p):r['Signal'] for r in read(C/'review/Nets.csv') for p in r['Pins'].split()}
old = {(r['Sheet'],r['Ref']+'.'+r['Pin']):r['Net'] for r in read(L/'electrical/intended_nets.csv')}
parts={r['reference']:r['value'] for r in read(C/'review/Index.csv')}
rows=[]
def expect(board,text):
    here=board in ('Power','Control')
    for pair in text.split():
        pin,signal=pair.split('=')
        assert (pins if here else old)[board,pin]==signal,pair
        rows.append(dict(location=board,pin=pin,net=signal,
                         evidence='PCB export' if here else 'functional intent only'))
expect('Power','''Q503.3=SW1 Q503.2=LEG_H D503.1=LEG_H D503.3=LEG_H D503.2=HV_LOCAL
U501.6=HV_LOCAL D504.1=HV_LOCAL D504.3=HV_LOCAL D504.2=OUT_AN J553.1=OUT_AN J554.1=PGND''')
for n in [502,503,504,505,506,507,508,509,524]:
    expect('Power',f'C{n}.1=HV_LOCAL C{n}.2=PGND')
expect('M05','R502.1=OUT_AN R502.2=OUT_KP R502.3=OUT_K R502.4=OUT_KN K501.1=OUT_K K501.2=OUT_F F501.1=OUT_F F501.2=BUS_TAP')
expect('H02','''J104.1=BUS_TAP F1101.1=BUS_TAP F1101.2=TEE_P J104.2=PGND W1107.1=PGND W1107.2=TEE_N
W1101.1=SRC_SUM W1101.2=TEE_P W1103.1=TEE_P W1103.2=SRC_SUM_B W1102.1=BUS_RET W1102.2=TEE_N W1104.1=TEE_N W1104.2=BUS_RET_B
J1051.P1=SRC_SUM J1051.P2=BUS_RET J1052.P1=SRC_SUM_B J1052.P2=BUS_RET_B''')
assert not set(parts).intersection('R502 K501 F501 F1101 J104 U636 U1101'.split())
expect('Control','''TP1201.1=OUT_K TP1202.1=OUT_KN TP1203.1=OUT_KP
U505.1=BR_IN_N U505.8=BR_IN_P U505.5=BR_I U505.3=BR_BIAS U505.7=BR_BIAS
U530.3=BR_FAST_IN U530.4=BR_PK_REF U539.3=BR_REV_REF U539.4=BR_FAST_IN
U531.3=BR_VI_LP U531.4=BR_PWR_REF U535.2=BR_RMS_IN U535.3=BR_BIAS U535.5=BR_RMS
U536.3=BR_RMS U536.4=BR_RMS_REF U537.1=BR_PEAK U537.2=BR_REVERSE U537.4=BR_POWER U537.5=BR_HOT
U537.8=BR_SET U538.6=BR_SET U538.4=BR_PRE_N U534.4=BR_PRE_N U534.5=BR_LATCH U537.13=BR_LATCH
U537.11=BRANCH_TRIP U634.2=BRANCH_TRIP U634.8=FAST_PLUS U1805.3=FAST_PLUS U507.5=FAST_SAFE
U612.1=PRE_OK U612.5=UVLO_D U617.6=RUN_OK U612.13=RUN_OK JP602.1=PWM_DRV JP602.2=EN_PWM''')
for n,ratio in enumerate('9k00 1k00 5k00 10k0 24k0 1k00 240k 240k 10k0 1k56 10k0 12k0 4k00 85k0 10k0'.split(),533):
    assert parts[f'R{n}'].split()[0]==ratio
for n,connections in enumerate(['BR_REF BR_B_DIV','BR_B_DIV PGND','BR_REF BR_PK_REF','BR_PK_REF PGND',
'BR_REF BR_REV_REF','BR_REV_REF PGND','OUT_K BR_TAP_MID','BR_TAP_MID BR_VI_LP','BR_I BR_VI_LP',
'BR_REF BR_PWR_REF','BR_PWR_REF PGND','BR_I BR_RMS_IN','BR_RMS_IN BR_BIAS','BR_REF BR_RMS_REF','BR_RMS_REF PGND'],533):
    a,b=connections.split()
    expect('Control',f'R{n}.1={a} R{n}.2={b}')
save('Path',rows)

# First reproduce the historical M12 allocations. Then reserve separate
# allowance for residual DC error entering the RMS channel and divider ratio.
def pickups(signs,v):
    a,b,c,d,e,f,g,h,i = signs
    ref=2.5*(1+a*.001)
    bias=ref*.1*(1+b*.0005)
    gain=.2*(1+e*.0225)
    offset=.0035*f
    def detect(ratio):return ref/(1+ratio*(1+c*.0005))+.007*d
    peak=(detect(.5)-bias-offset)/gain
    rev=(detect(24)-bias-offset)/gain
    k=(1+g*.0005)/48
    q=detect(.156)*(1+k)-bias-offset
    vertex=max(46,min(50.5,q/(2*k)))
    rms=(detect(8.50)+i*.005)/(1+h*.055)
    legacy=rms/(.25*gain)
    # Triangle inequality on RMS(signal + offset). Sign sweeps include both bounds.
    revised=(rms*(1+3*(1+g*.0005))-offset)/gain
    return peak,rev,legacy,revised,v*(q-k*v)/gain,vertex*(q-k*vertex)/gain

bounds=[]
for v in [46,47,48,49,50,50.5]:
    nominal=pickups([0]*9,v)
    corners=[pickups(t,v) for t in product((-1,1),repeat=9)]
    for j,col in enumerate(zip(*corners)):
        if j<4 and v>46:continue
        if j==5 and v>46:continue
        bounds.append(dict(function=['peak_A','reverse_A','historical_RMS_A','reserved_RMS_A','power_W','peak_of_power_curve_W'][j],
                           OUT_K_V=v if j==4 else '',low=min(col),nominal=nominal[j],high=max(col)))
save('Pickups',bounds)
peak,rev,_,rms=[r['low'] for r in bounds[:4]]
rev=bounds[1]['high']
pmin=min(r['low'] for r in bounds if r['function']=='power_W')
pmax=bounds[5]['high']
print('earliest / latest RMS',rms,bounds[3]['high'],'peak',peak,'reverse',rev,'power',pmin,pmax)

# Explicit upper branch-power study. AC RMS is on top of the DC component.
# All energy bounds here are steady-state only, at the shunt voltage.
rows=[]
for v,ac in product((46,48,50.5),(0,.5,1,1.5,2)):
    p=next(r['low'] for r in bounds if r['function']=='power_W' and r['OUT_K_V']==v)
    for allowance in [0,.2]:
        a=math.sqrt((rms-allowance)**2-ac**2)
        rows.append(dict(OUT_K_V=v,AC_RMS_A=ac,reserve_A=allowance,DC_upper_A=a,
                         RMS_based_W=v*a,power_based_W=p-1.25,lesser_W=min(v*a,p-1.25),
                         release='HOLD'))
save('Envelope',rows)
rows=[]
for fold in ['0','1']:
    inputs=[r for r in read(C/'aux/Command.csv') if r['fold_high']==fold]
    src=max(inputs,key=lambda r:float(r['boost_power_W']))
    for v in [46,48,50.5]:
        p=float(src['boost_power_W'])
        dc=p/v
        rows.append(dict(fold=fold,input_W=p,OUT_K_V=v,DC_upper_A=dc,
                         margin_no_AC_A=rms-dc,AC_room_A=math.sqrt(rms**2-dc**2) if dc<rms else 'none',
                         release='HOLD'))
save('Command',rows)

# Re-test historical waveforms against new pickup bounds. Do not credit
# reverse-conducting OR rows from a linear approximation.
rows=[]
for study in ['Waves','Bench']:
    data=read(L/'protection'/(study+'.csv'))
    groups={}
    keys=['case','kHz','volts','bulk_mohm','branch_mohm','phases','correction']
    for r in data:
        k=tuple(r[f] for f in keys)
        groups.setdefault(k,[]).append(r)
    for k,group in sorted(groups.items()):
        valid=[r for r in group if r['OR_positive']=='True']
        o=dict(zip(keys,k))
        o.update(count=len(group),invalid=len(group)-len(valid))
        for col,bound in [('sense_RMS_bound_A',rms),('sense_peak_A',peak),('sense_min_A',rev)]:
            vals=[float(r[col]) for r in valid]
            x=(max(vals) if bound>0 else min(vals)) if vals else None
            o[col]=x if x is not None else ''
            o['margin_'+col]=(bound-x if bound>0 else x-bound) if x is not None else ''
        rows.append(o)
save('AC',rows)

# Screening resistance only. Extract the current pad/via/neck geometry.
power=next(b for b in json.loads((C/'review/geometry.json').read_text()) if b['id']=='Power')
neck,=[r for r in power['tracks'] if r[1]=='/OUT_AN']
assert neck==['B.Cu','/OUT_AN',11.5,24.35,11.5,19.0,2.0]
for ref,x,net in [('J553',11.5,'/OUT_AN'),('J554',19.5,'/PGND')]:
    pad,=[r for r in power['pads'] if r[0]==ref]
    assert pad[2:7]==[net,x,5.5,5,8]
    bank=[v for v in power['vias'] if v[0]==net and v[2]==10.5 and abs(v[1]-x)<3]
    assert len(bank)==5 and all(v[3:]==[.8,.4] for v in bank)
rhot=1.724e-8*(1+.00393*80)*1e6 # milliohms times mm
# Front/back zones approximated by full-width strips. Avoid neck/zone overlap.
strap=rhot/.070*((24.35-21)/2+(21-10.5)/6.4+2*(10.5-5.5)/6)
barrel=2*rhot*1.6/(5*math.pi*.40*.025)
links=sum(float(r['hot_dc_mohm']) for r in read(C/'mechanical/Links.csv') if r['reference'] in ('J553','J554'))
rows=[]
for m,ir in product([10,100],[4,4.5,rms]):
    rows.append(dict(current_Arms=ir,relay_mohm=m,strip_proxy_mohm=strap,vias_mohm=barrel,links_mohm=links,
                     local_partial_mW=(strap+barrel+links)*ir**2,relay_W=m*.001*ir**2,
                     shunt_W=.00205*ir**2,fuse_pair_W=.046*ir**2,
                     D504_forward_max_model_W=.475*ir+.006*ir**2,release='HOLD'))
save('Losses',rows)
for title in ['ideal_pair','screened','unsorted']:
    cases=[r for r in read(C/'power/Pairing.csv') if r['screen']==title]
    worst=max(float(r['max_ratio']) for r in cases)
    print(title,worst,'total ripple allowance at 100kHz',2.86/worst,'below',2.86*.94/worst)
