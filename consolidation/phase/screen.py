"""Review values only. HCS switching delays are a 2 V sizing proxy."""
from pathlib import Path
import csv
import math

D = Path(__file__).resolve().parent
rows = []
def add(item,v,unit,basis):
    rows.append([item,round(v,6),unit,basis,'HOLD'])

lo,hi=3.135,3.465
rmin=9500
add('External permissive output',hi/rmin*1e3+4e-3,'mA','10k -5% and four 1 uA HCS inputs')
add('External input loss sink',hi/rmin*1e3+1e-3,'mA','10k -5% and one 1 uA HCS input')
add('XO to FPGA high margin',0.9*lo-2,'V','15 pF maximum clock load')
add('XO to FPGA low margin',.85-.1*hi,'V','15 pF maximum clock load')
add('XO clock worst first year',100*(1+53e-6),'MHz','50 ppm and 3 ppm assumed additive')
add('TX high margin to SYNCIN',(lo-.4)/(1+33*(1/rmin+1/100000))-2,'V',
    '33 ohms and 10k -5% with typical 100k internal pull')
add('TX low margin to SYNCIN',1-.4,'V','LVCMOS33 at selected drive')
add('SYNCOUT high load',2.5/rmin*1e3+.005,'mA','R521 -5% plus 5 uA input leakage')
vt_plus=2+(3.1-2)*(hi-3)/(4.5-3)
add('SYNCOUT high margin proxy',2.5-vt_plus,'V','U1807 interpolated VT+ ceiling at high rail')
add('SYNCOUT low margin proxy',.8-.4,'V','U1807 VT- minimum at 3.0 V')
add('nFAULT connected high proxy',(4-30000*5e-6)/(1+30000/95000),'V',
    '4 V source and typical 30k with R8305 -5% before Q570 leakage')
add('nFAULT open level proxy',5e-6*105000,'V','input leakage and R8305 +5%')
add('nFAULT open decay proxy',1e6*105000*50e-12*math.log((5-.525)/(.8-.525)),'us',
    '50 pF line and 5 uA into 105k to 0.8 V')
add('UVLO drive test current',hi/rmin*1e3,'mA','R526 -5% excluding monitor and device currents')
add('UVLO drop allowance',lo-2.6,'V','includes ground displacement. Measure loaded output')
add('PWM drive test current',hi*(1/rmin+1/(47000*.95)+1/100000)*1e3,'mA',
    'R607 and R8309 -5% with typical 100k EN1 pull. Link absent')
add('Watchdog short estimate',18.2*.99*.95*.9,'us','K=0.9 scenario')
add('Watchdog long estimate',18.2*1.01*1.05*1.4,'us','K=1.4 scenario')
# 2 V HCS delay maxima used as a comparison proxy only. LVC delays at
# 3.3 V +/- 0.3 V and -40..85 C. Add no credit for parallel veto paths.
h11,h21,h74,h32,h08,inv,buff=40,52,42,36,36,4.1,5.4
q2=h11+h74+h11          # RUN_OK -> Q2 -> PWM_DRV
clock=h11+q2             # CLK_OK then RUN_OK
aux=h21+h74+q2           # PRE_OK then Q1
fast=3*h32+inv+h21+aux   # TRIP_BASE, TRIP_PRE, FAST_PLUS then SAFE_COMB
for name,t in [('CK_PHASE_OK or CK_WD_OK to PWM_DRV',clock),
               ('NFAULT_D to PWM_DRV',buff+q2),
               ('BIAS_OK or HARD_OK to PWM_DRV',h21+aux),
               ('ENROLLED to PWM_DRV',aux),
               ('FAST_TRIP or BRANCH_TRIP to PWM_DRV',fast),
               ('INPUT_LOSS to PWM_DRV',fast-2*h32),
               ('CLK_OK loss when held to UVLO_D',inv+h08+2*h32+inv+2*h21+h74)]:
    add(name,t,'ns','gate propagation proxy. Excludes wiring and thresholds')
add('XO stall to EN1 filtered estimate',27.1+clock/1000+2,'us',
    'modeled timeout and gate proxy plus typical 2 us enable filter. Link absent')
add('Fast trip to EN1 filtered estimate',fast/1000+2,'us',
    'gate proxy plus typical 2 us enable filter. Link absent')
with (D/'Limits.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['item','screen','unit','basis','release'])
    w.writerows(rows)
