"""Output audit against the current saved Control C and APL90 Power KiCad exports."""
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
                         evidence='PCB export' if here else 'functional intent only',release='HOLD'))
expect('Power','''Q503.3=SW1 Q503.2=LEG_H D503.1=LEG_H D503.3=LEG_H D503.2=HV_LOCAL
U501.6=HV_LOCAL D504.1=HV_LOCAL D504.3=HV_LOCAL D504.2=OUT_AN J553.1=OUT_AN J554.1=PGND''')
assert parts["C502"]=="APL90A821LH080" and "C503" not in parts
assert all(parts[f"C{n}"]=="2u2 100V" for n in range(504,510))
for n in [502,504,505,506,507,508,509,524]:
    expect('Power',f'C{n}.1=HV_LOCAL C{n}.2=PGND')
expect('M05','R502.1=OUT_AN R502.2=OUT_KP R502.3=OUT_K R502.4=OUT_KN K501.1=OUT_K K501.2=OUT_F F501.1=OUT_F F501.2=BUS_TAP')
expect('H02','''J104.1=BUS_TAP F1101.1=BUS_TAP F1101.2=TEE_P J104.2=PGND W1107.1=PGND W1107.2=TEE_N
W1101.1=SRC_SUM W1101.2=TEE_P W1103.1=TEE_P W1103.2=SRC_SUM_B W1102.1=BUS_RET W1102.2=TEE_N W1104.1=TEE_N W1104.2=BUS_RET_B
J1051.P1=SRC_SUM J1051.P2=BUS_RET J1052.P1=SRC_SUM_B J1052.P2=BUS_RET_B''')
assert not set(parts).intersection('R502 K501 F501 F1101 J104 U636 U1101'.split())
expect('Control','''TP1202.1=OUT_KN TP1203.1=OUT_KP
U505.1=BR_IN_N U505.8=BR_IN_P U505.5=BR_I U505.3=BR_BIAS U505.7=BR_BIAS
U530.3=BR_FAST_IN U530.4=BR_PK_REF U539.3=BR_REV_REF U539.4=BR_FAST_IN
U531.3=POST_AVG U531.4=PACK_SET U531.1=PACK_OC U535.2=BR_RMS_IN U535.3=BR_BIAS U535.5=BR_RMS
U536.3=BR_RMS U536.4=BR_RMS_REF U537.1=BR_PEAK U537.2=BR_REVERSE U537.4=SUPPLY_TRIP U634.12=PACK_OC U634.13=PATH_OC U634.11=SUPPLY_TRIP U537.5=BR_HOT
U537.8=BR_SET U538.6=BR_SET U538.4=BR_PRE_N U534.4=BR_PRE_N U534.5=BR_LATCH U537.13=BR_LATCH
U537.11=BRANCH_TRIP U634.2=BRANCH_TRIP U634.8=FAST_PLUS U1805.3=FAST_PLUS U507.5=FAST_SAFE
U612.1=PRE_OK U612.5=UVLO_D U617.6=RUN_OK U612.13=RUN_OK JP602.1=PWM_DRV JP602.2=EN_PWM''')
for r,ratio in {533:"9k00",534:"1k00",536:"10k0",537:"24k0",538:"1k00",541:"10k0",
                544:"12k0",545:"4k00",547:"10k0"}.items():
    assert parts[f'R{r}'].split()[0]==ratio
assert not set(parts).intersection("TP1201 R539 R540 R542 R543".split())
assert {r['reference'] for r in read(C/'review/Index.csv') if r['board']=='Control' and r['dnp']=='1'}=={
        'JP602','R535','R546','R8405','R8408'}
expect('Control',"""R533.1=BR_REF R533.2=BR_B_DIV R534.1=BR_B_DIV R534.2=PGND
R535.1=BR_REF R535.2=BR_PK_REF R536.1=BR_PK_REF R536.2=PGND
R537.1=BR_REF R537.2=BR_REV_REF R538.1=BR_REV_REF R538.2=PGND
R541.1=PACK_CHOP R541.2=PACK_SET R544.1=BR_I R544.2=BR_RMS_IN
R545.1=BR_RMS_IN R545.2=BR_BIAS R546.1=BR_REF R546.2=BR_RMS_REF
R547.1=BR_RMS_REF R547.2=PGND""")
save('Path',rows)

# U539 reverse trip remains fixed. Other operating thresholds are unpopulated.
def reverse(a,b,c,d,e,f):
    ref=2.5*(1+a*.001)
    bias=ref*.1*(1+b*.0005)
    return (bias+.0035*f-ref/(1+24*(1+c*.0005))-.007*d)/(.2*(1+e*.0225))
corners=[reverse(*t) for t in product((-1,1),repeat=6)]
bounds=[dict(function='U539 reverse magnitude',reference='R537',populated=True,low_A=min(corners),
             nominal_A=reverse(*[0]*6),high_A=max(corners),release='HOLD')]
for function,ref in [('U530 crest','R535'),('U536 true RMS','R546'),
                     ('U8211B post','R8405'),('U8403 boost','R8408')]:
    bounds.append(dict(function=function,reference=ref,populated=False,
                       low_A='',nominal_A='',high_A='',release='HOLD'))
save('Pickups',bounds)
print('Reverse magnitude',min(corners),max(corners),'A. Four thresholds remain unpopulated.')

# What RMS and positive crest would be required? No threshold inferred.
rows=[]
for v,ac in product((46,48,50.5),(0,.5,1,1.5,2)):
    dc=240/v
    rows.append(dict(OUT_K_V=v,AC_RMS_A=ac,mean_A=dc,required_total_RMS_A=math.hypot(dc,ac),
                     sinusoidal_crest_probe_A=dc+math.sqrt(2)*ac,release='HOLD'))
save('Envelope',rows)
rows=[]
for r in read(D.parent/'Goal.csv'):
    if r['assumed_efficiency']=='0.88' and r['temp_probe_C']=='105':
        rows.append({k:r[k] for k in ('kHz','loaded_V','goal_boost_A','command_nominal_headroom_A',
                                      'goal_winding_crest_A','U501_early_headroom_A','release')})
assert len(rows)==18
save('Command',rows)
rows=[]
for r in read(D.parent/'reservoir/Harmonics.csv'):
    if r['sources']=='goal':
        rows.append({k:r[k] for k in ('missing_tap','network','kHz','clock','branch_RMS_A','branch_peak_bound_A',
                                      'branch_min_bound_A','OR_positive','local_V_peak_bound','release')})
assert len(rows)==192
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
for m,ir in product([10,100],[4,4.5,240/48,240/46]):
    rows.append(dict(current_Arms=ir,relay_mohm=m,strip_proxy_mohm=strap,vias_mohm=barrel,links_mohm=links,
                     local_partial_mW=(strap+barrel+links)*ir**2,relay_W=m*.001*ir**2,
                     shunt_W=.00205*ir**2,fuse_pair_W=.046*ir**2,
                     D504_forward_max_model_W=.475*ir+.006*ir**2,release='HOLD'))
save('Losses',rows)
