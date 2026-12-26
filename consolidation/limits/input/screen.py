"""Conditional intercepts and heating probes. No dispatched current or release."""
from pathlib import Path
import csv, json, math, itertools
D=Path(__file__).resolve().parent
def rows(file):
    with (D/file).open() as f: return list(csv.DictReader(f))
def save(name,data):
    with (D/name).open('w') as f:
        w=csv.DictWriter(f,fieldnames=[*data[0],'release'],lineterminator='\n')
        w.writeheader()
        for row in data:
            w.writerow(dict({k:round(v,7) if type(v)==float else v for k,v in row.items()}, release='HOLD'))
copper=rows('Copper.csv')
def cu(board,net=None,last=None):
    return sum(float(r['hot_mohm']) for r in copper if r['grid_mm']=='0.15' and r['board']==board
               and (net is None or r['net']==net) and (last is None or r['last']==last))
split=json.loads((D/'../../power/checks.json').read_text())['sharing_screen']['pairing']
trip=rows('../../aux/Trip.csv')
fast=min(float(r['trip_early_A']) for r in trip)
tight=min(float(r['trip_early_A']) for r in trip if float(r['L_sense_nH'])<=5 and float(r['force_added_mohm'])<=.5)
latest=max(float(r['trip_late_A']) for r in trip)
def clip(k,i,r):return k*i*68100*r
lo=clip(.0385,24.375e-6,.999)/.005065
hi=clip(.06225,25.625e-6,1.001)/.004935
links=sum(float(r['hot_dc_mohm']) for r in rows('../../mechanical/Links.csv') if r['reference'] in ('J551','J552'))
length=sum(float(r['Length with boot mm']) for r in rows('../../../l32/mechanical/packing/Cable.csv') if r['Harness']=='H01-1')/1000
def root(x):return math.sqrt(max(0,x))
envelope=[]
loss=[]
for v,fs,(eff,bus) in itertools.product([10.4,12,18,22,24,26,28,31.5],[67.5,90,100,110],[(.88,50),(.94,46),(1,52.5)]):
    q=v*eff/bus
    pp=q*(1-q)*52.5e3/(54.4*fs)
    ac2=pp**2/12
    def can(s):return root(((2.86*(.94 if fs<100 else 1)/s)**2-q*ac2)/(q*(1-q)))
    key=dict(V_loaded=v,f_kHz=fs,eta_probe=eff,bus_V=bus,q=q,pp_A=pp)
    envelope.append(dict(**key,avg_at_U501_low_A=lo-pp/2,avg_at_U8211_early_A=fast-pp/2,
        avg_at_U8211_tighter_A=tight-pp/2,avg_at_L501_target_A=root(12**2-ac2),
        avg_at_R501_conditional_1W_A=root(1/.005065-ac2),avg_at_unsorted_can_A=can(split['unsorted']),
        avg_at_paired_can_A=can(split['screened']),avg_at_equal_can_A=can(.5)))
    if eff!=.88:continue
    for i in [6,8.5,10,12,14]:
        pk=i+pp/2
        m2=i*i+ac2
        f=fs*1000
        pair_cu=(1-q)*(cu('Power','SW1','Q502.2')+cu('Power','PGND'))+q*(cu('Power','SW1','Q503.3')+cu('Power','LEG_H'))
        loss.append(dict(**key,boost_avg_A=i,pk_A=pk,rms_A=root(m2),can_pair_rms_A=root(i*i*q*(1-q)+ac2*q),
            H01_boot_proxy_W=i*i*.0052*length*1.3144,H01_2m_W=i*i*.0052*2*1.3144,
            mW_per_mohm_DC=i*i,R401_DC_W=i*i*.001,links_W=links*m2/1000,Control_mesh_W=cu('Control')*m2/1000,
            R501_W=.005065*m2,Q561_562_1x_W=.00506*m2,Q561_562_2x_W=.01012*m2,
            Control_strip_2x_W=m2*(.0041148+.005065+.01012),
            Power_partial_mesh_W=pair_cu*m2/1000,L501_copper_W=.02431*m2,flux_probe_T=81.6*pk/(22*351),
            Q502_503_on_W=.0064*m2,Q502_503_dynamic_W=f*(.5*52.5*pk*60e-9+52.5*(2*335e-9+548e-9)+1.1*pk*345.6e-9),
            gate_in_aux_W=2*153e-9*10*f,D503_W=.475*q*i+.006*q*m2+1.4))
save('Envelope.csv',envelope)
save('Loss.csv',loss)
fault=[]
for pickup,delay,cap in itertools.product([latest,hi],[0,5,10,15],[1,10,470]):
    e=32**2*cap/54.4
    fault.append(dict(start_A=pickup,delay_us=delay,trapped_uF=cap,stored_mJ=cap*32**2/2000,energy_equiv_A=root(e),
        pk_A=root((pickup+32*delay/54.4)**2+e)))
save('Fault.csv',fault)
print('U501, U8211, links, length',lo,hi,fast,tight,latest,links,length)
for f in [67.5,90,100,110]:
    print(f,{k:round(min(r[k] for r in envelope if r['f_kHz']==f),3) for k in envelope[0] if k.startswith('avg_')})
print(next(r for r in loss if r['V_loaded']==24 and r['f_kHz']==100 and r['boost_avg_A']==10))
