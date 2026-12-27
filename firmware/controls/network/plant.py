"""Replay the actual #50 sustained pilot trial at scheduled receiver times."""
import ctypes as ct
from importlib.util import spec_from_file_location, module_from_spec
from itertools import product
from pathlib import Path
import subprocess

from hardware import read,ROOT
from schedule_fd import APPLY,UNCERTAINTY

P = ROOT/'verification/outer-loop'
spec = spec_from_file_location('declared_cases',P/'inputs.py')
inputs = module_from_spec(spec)
spec.loader.exec_module(inputs)


def campaign(work,skew=False):
    observed = read('verification/outer-loop/Sustained.csv')
    baseline = [x for x in observed if x['group']=='appointment']
    assert len(baseline)==72 and {x['screen'] for x in baseline}=={'averaged_only'}
    assert {x['transit_us'] for x in baseline}=={'500.0000000','650.0000000'}
    assert sum('appointment' in x['screen'] for x in observed if x['group']=='missed')==18
    assert len(read('verification/loss-timing/Appointed.csv'))==50
    settings = (P/'plant.h').read_text().split('enum Setting {')[1].split('};')[0]
    names = [x.strip() for x in settings.split(',')][:-1]
    metrics = ('arm_low_V','arm_high_V','max_sample_delta_V','sustained_D503_us',
        'sustained_BUS_us','min_D503_2_20ms_W','min_BUS_2_20ms_W','min_bus_V',
        'series_J','active_J','proof_us','confirm_us','selector_code')
    binary = work/('aperture.so' if skew else 'replay.so')
    source = P/'plant.c'
    if skew:
        # Two constant substitutions in a disposable copy. Expose signed
        # aperture error without perturbing frame or sampling frequency.
        body = source.read_text()
        original = 'next_adc=p[sense_us]-68., next_i=p[sense_us]-43.'
        assert body.count(original)==1
        source = work/'aperture.c'
        source.write_text('double ch0_jitter, ch2_jitter;\n'+body.replace(original,
            'next_adc=p[sense_us]-68.+ch0_jitter, next_i=p[sense_us]-43.+ch2_jitter'))
    subprocess.run(['gcc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic',
                    '-fPIC','-ffp-contract=off','-shared','-I',P,source,P/'pulse.c',
                    Path(__file__).with_name('replay.c'),'-lm','-o',binary],check=True)
    lib = ct.CDLL(str(binary))
    solve = lib.replay
    D = ct.c_double
    vec = ct.POINTER(D)
    solve.argtypes = [vec,vec,ct.c_int,vec]
    solve.restype = ct.c_int
    for i,kind,phase,cap,lag,jitter in product(range(3),('slow','fast'),(200,350,500),
            (39000,58752),(APPLY-UNCERTAINTY,APPLY,APPLY+UNCERTAINTY),
            ((-1,-1),(1,1)) if skew else ((0,0),)):
        if skew:
            D.in_dll(lib,'ch0_jitter').value,D.in_dll(lib,'ch2_jitter').value = jitter
        hot = kind=='fast'
        event = 120000+phase
        p = inputs.bank(inputs.handoff(mask=1<<i,pri_bulk=470. if hot else 1000.,
             run_limit=11. if hot else 9.,ctrl_supply=4.94 if hot else 5.06,
             precharge=3.135 if hot else 3.465,receiver_tau=140.,
             receiver_error=-.075 if hot else .075,detect=53.,event_us=event,
             duration_us=event+22000.,ff_lead=2100.,transit_us=lag,pilot_raise_us=6000.),c=cap)
        p,d = inputs.corner(p,kind)
        p['meter_error'] *= .50
        assert set(names)==set(p) and (p['frame_us'],p['sense_us'],p['pilot_rise_w'])==(1000,125,110)
        out = (D*len(metrics))()
        assert solve((D*len(names))(*(p[k] for k in names)),(D*30)(*(v for r in d for v in r)),i,out)
        v = dict(zip(metrics,out))
        ok = (v['arm_low_V']>=48.260 and v['arm_high_V']<=48.340 and v['max_sample_delta_V']<=.040
              and max(v['sustained_D503_us'],v['sustained_BUS_us'])<=2000
              and v['confirm_us']>=v['proof_us']>0 and v['selector_code']==0)
        assert ok or skew
        yield dict(pilot=i+1,corner=kind,offset_us=phase,cap_uF=cap,transit_us=lag,
                   CH0_jitter_us=jitter[0],CH2_jitter_us=jitter[1],in_window=int(ok),
                   command_RC_us=round(p['command_rc'],4),
                   **{k:round(x,7) for k,x in v.items()},authorized_J=0,status='HOLD')
