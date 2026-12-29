"""Independent calculations for the #45, #50 and #51 handoffs.

Use explicit current ramps, nodal response and stored-energy identities.
This module deliberately imports none of the compared models.
"""
import csv
from functools import cache
from io import StringIO
from itertools import product
from math import atan, cos, pi, sqrt
from pathlib import Path
import subprocess

VERIFY=Path(__file__).resolve().parent.parent
M1='d6ce2fb3622350455bbe7709ee9eb83b5bb525a4'


@cache
def original(path):
    """Read a retired input, before the consolidation removed the M1/K1 pages."""
    return subprocess.check_output(['git', 'show', f'{M1}:electronics/{path}'], cwd=VERIFY.parent)


def original_rows(path):
    return list(csv.DictReader(StringIO(original(path).decode('utf-8'), newline='')))


def data(name):
    with (VERIFY/name).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))


def ramp(v,h,f,inductance,mean,angle):
    cycle=1e6/f
    rise,fall=v/inductance,(h-v)/inductance
    delta=cycle/(1/rise+1/fall)
    low=max(0.,mean-delta/2)
    high=low+delta if low else sqrt(2*mean*delta)
    on=(high-low)/rise
    off=(high-low)/fall
    times=[angle*cycle/360+t for t in (0,on,on+off)]
    def at(t):
        tau=(t-times[0])%cycle
        return max(low,min(low+rise*tau,high-fall*(tau-on)))
    return high,times,at


def envelope(min_L,current):
    """Piecewise-linear waveforms attain every extreme at an event or flat segment."""
    for v,h,f,l1,l2,s,a in product((21.6,24,24.8),(48,52.5),(99497,100508),
                                  (min_L,11),(min_L,11),(.475,.525),(175,185)):
        p,t,u=ramp(v,h,f,l1,s*current,0.)
        q,o,w=ramp(v,h,f,l2,(1-s)*current,a)
        yield (max(p,q),max(u(x)+w(x) for x in t+o))


def witness():
    report=data('magnetics/Envelope.csv')
    r518,=[r for r in data('../electronics/Parts.csv') if r['reference']=='R518']
    assert r518['value']=='76k8 0.1%' and r518['pins']=='1=/IPK 2=/AGND'
    surrogate=76.8*.999*.024375*38.5/5.1375
    for m in (8.1,9.):
        phase,total=zip(*envelope(m,11.585))
        count=sum(i>=surrogate for i in phase)
        row,=[r for r in report if r['point']=='A_repeated' and float(r['Lmin'])==m]
        for name,x in (('phase_crest_A',max(phase)),('boost_peak_A',max(total)),('early_hits',count)):
            assert abs(float(row[name])-x)<1e-6 and len(phase)==int(row['vectors'])==192
            yield 45,f'{m:g}uH',name,x,'surrogate_only' if count==0 else 'reject'
    force=14.2+31.5*.18/9
    for name,x in [('arrest_A',force),('blind_R501_A',2*force),('latest_SUM_pickup_A',17-2*31.5*.18/9)]:
        yield 45,'two_rising',name,x,'verify_all_delays'
    yield 45,'soft_start','per_phase_shunt_uV',.04/2*.005*1e6,'outside_10mV_gain_data'
    # IO1 CH0/2, finite input-impedance voltage divider plus buffered Sallen-Key.
    r=95300*2*10000/(95300*2+10000)
    lag=(r+9530)*5.6e-3
    b=r*9530*.0056*.012
    for phase,t in (('CH0',68),('CH2',43)):
        yield 50,phase,'dc_lag_including_aperture_us',lag+t,'one_ms_frame_add_age'
    alias=data('outer-loop/Alias.csv')
    for hz in (120,500,1000,8000,100000):
        w=2*pi*hz*1e-6
        mag=abs(1/(1+1j*lag*w-b*w*w))
        gain=mag*abs((cos(2*pi*hz*.001)-cos(2*pi*.12))/(1-cos(2*pi*.12)))
        if hz in (500,1000):
            row,=[r for r in alias if r['case']=='nom' and float(r['hz'])==hz]
            assert abs(float(row['predictor_per_W'])-gain)<1e-6
        yield 50,str(hz)+'Hz','predictor_per_W',gain,'coherent_or_inband'
    # Equal branches only. For five discharging neighbors the initial state is
    # one equivalent charged capacitor into the sum of source and failed leg R.
    links=data('loss-timing/Links.csv')
    for mpn,rf in [('0324010.MXP',.0105),('0324015.MXP',.00505),('0324020.MXP',.00355)]:
        cap=.0065
        esr=.35/(2*pi*119.8*cap)
        leg=1.7*rf+.002
        path=(esr+leg)/5+.0005+leg
        bank=.0005+(esr+leg)/6
        for name,v,x in [('full_bank_mohm',24.,1000*bank),
                         ('adjacent_into_short_A2s',24.,5*cap*24**2/(2*path)),
                         ('single_into_bus_fault_A2s',52.5,cap*52.5**2/(2*(esr+leg)))]:
            row,=[r for r in links if r['case']=='selected' and r['item']==mpn and float(r['start_V'])==v]
            assert abs(x-float(row[name]))<1e-6,(mpn,name,x,row[name])
            yield 51,mpn,name,x,'melt_is_not_interruption'
    head=48.81+1950760/100000*.02/15.95+21.9*.000035/.039
    yield 51,'no_ESR','head_after_35us_V',head,'detector_epoch_only'
    for l in (.50,.83):
        c=2*31.36+1
        a=(.033+.026/2)/2/l
        omega=sqrt(1/(l*c)-a*a)
        # Capacitor ESR imposes a step at unloading. Initial derivative
        # is -ESR*I/L, even though the DC cable drop was already present.
        zero=(pi/2+atan((a-.013/l)/omega))/omega
        yield 51,f'{l:g}uH','ideal_sudden_unload_zero_us',zero,'unload_epoch'
