"""One open station. Native thresholds and current paths are conditional trials."""
from dataclasses import astuple, dataclass, replace
from pathlib import Path
from subprocess import run
import tempfile

HERE = Path(__file__).resolve().parent
GAIN = 31.88/31.25*20.3/20/.9725

@dataclass(frozen=True)
class Case:
    vin: float = 26.8
    initial: float = 49.0
    period: float = 10.05
    stagger: float = 175/360
    mean: float = 600*25/1600*GAIN+.60
    split: float = .525
    forced: float = 0.
    l1: float = 9.
    l2: float = 11.
    edge: float = .050
    neck: float = .001
    links: int = 0
    hybrids: int = 2
    ceramic: float = 6.
    diode: float = .475
    tau: float = 1.539697
    ov: float = 55.018292
    delay: float = 5.
    external: float = 3282.906
    monitor_tau: float = .31
    monitor: float = 51.10
    trip: float = 0.

NAMES = ('leg1_command_A leg2_command_A sustained_OV_us witness_us pwm_end_us '
         'last_current_us HV_LOCAL_max_V crest_us HV_end_V CAP_P_max_V LEG_H_demand_V '
         'SW_demand_V rectifier_pk_A rectifier_A2s GYC_pk_A each_MLCC_pk_A '
         'C502_pk_A SW_above60_us HV_above80_us HV_above85_us HV_above95_longest_ns SW_above95_longest_ns SW_above100_us '
         'initial_L_mJ source_mJ loss_mJ opening_output_mJ store_rise_mJ closure_uJ').split()


def cases():
    base = Case()
    nominal = replace(base, vin=25.6, period=10., stagger=.5, split=.5, mean=9.375,
                      initial=48.6, ov=53.388, tau=1.465, l1=10., l2=10.)
    old = replace(base, mean=640*25/1600*GAIN+.60, initial=50., stagger=185/360)
    # IPK extrapolation plus .75 us under 26.8 V at 11 uH.
    forced = replace(base, l1=11., forced=25.2196417+26.8*.75/11, initial=50., delay=10.)
    yield 'normal open export', replace(nominal, links=2)
    yield '600 open export', replace(base, links=2)
    yield '600 one link', replace(base, links=1)
    yield '600 no C502', base
    yield '600 early OV', replace(base, ov=51.760183, tau=1.390338)
    yield '600 D503 open', replace(base, diode=1.3)
    yield '600 weak chips', replace(base, ceramic=3., edge=.010)
    yield '600 one hybrid', replace(base, hybrids=1)
    yield '600 all cans open', replace(base, hybrids=0)
    yield '640 no C502', old
    yield '640 delayed OV', replace(old, delay=20.)
    yield '640 lost pair', replace(old, hybrids=0, edge=.010)
    yield '160 pilot', replace(base, mean=160*25/1600*GAIN, initial=47.6)
    yield '600 synchronous legs', replace(base, stagger=0., edge=.010)
    yield 'IPK no C502', forced
    yield 'IPK weak bank', replace(forced, hybrids=1, edge=.010)
    yield 'IPK all cans open', replace(forced, hybrids=0, edge=.010)
    yield 'IPK no bulk 20 us', replace(forced, hybrids=0, delay=20.)
    yield 'IPK no bulk 3 uF', replace(forced, hybrids=0, ceramic=3., edge=.010)
    yield '600 native pickup lost', replace(base, ov=1000., external=284.906)
    yield '600 break path only', replace(base, ov=1000., external=4000., monitor=51.10, trip=14.)
    yield '600 break both', replace(base, trip=14.)
    yield 'IPK no bulk break', replace(forced, hybrids=0, edge=.010, trip=14.)
    # Early crossing under otherwise live renewal and no discharge path.
    yield '600 standing fault', replace(base, ov=1000., external=3282.906)


def simulate(exe, c, samples, dt, trace=False):
    lines = []
    for ph in samples:
        lines.append(' '.join(map(str,(*astuple(c),ph,dt,int(trace)))))
    response = run([exe], input='\n'.join(lines)+'\n', capture_output=True, check=True, text=True)
    rows, plot = [], []
    for line in response.stdout.splitlines():
        m, *values = line.split()
        vals = [float(x) for x in values]
        if m=='R':
            r = dict(zip(NAMES,vals,strict=True))
            assert abs(r['closure_uJ']) < .0007*r['store_rise_mJ']*1000
            assert r['last_current_us'] >= r['pwm_end_us'] > 0
            rows.append(r)
        else:
            assert m=='T' and trace
            plot.append(vals)
    assert len(rows)==len(lines)
    return rows, plot


def run_cases():
    curves, result = {}, []
    with tempfile.TemporaryDirectory() as work:
        exe = Path(work)/'island'
        run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O3','-ffp-contract=off',
             HERE/'island.cpp','-o',exe],check=True)
        for name, c in cases():
            step = .001 if c.edge<.02 else .002
            # For long failed-detector cases protection is already lost.
            n = 8 if c.ov>100. and not c.trip else 32
            phases=[j*c.period/n for j in range(n)]
            coarse = simulate(exe,c,phases,step)[0]
            largest=lambda field: max(range(n),key=lambda j:coarse[j][field])
            ih, isw = map(largest, ('HV_LOCAL_max_V','SW_demand_V'))
            half = max(r['HV_LOCAL_max_V'] for r in coarse[::2])
            record=coarse[ih]
            detail = name in ('600 no C502','600 open export','IPK all cans open','600 early OV')
            refined,plot = simulate(exe,c,[phases[ih]],step/2,detail)
            if detail:
                curves[name]=plot
            result.append(dict(case=name, phases=n, step_ns=1000*step, C502_links=c.links,
                               hybrids=c.hybrids, chips_uF=c.ceramic, edge_ns=c.edge*1000, V0=c.initial,
                               OV_est_V=c.ov, deglitch_us=c.delay, break_lag_us=c.trip, phase_us=phases[ih], **record,
                               any_SW_V=coarse[isw]['SW_demand_V'],
                               any_SW_above95_ns=max(x['SW_above95_longest_ns'] for x in coarse), SW_phase_us=phases[isw],
                               any_GYC_A=max(x['GYC_pk_A'] for x in coarse),
                               any_MLCC_A=max(x['each_MLCC_pk_A'] for x in coarse),
                               any_C502_A=max(x['C502_pk_A'] for x in coarse),
                               last_zero_us=max(x['last_current_us'] for x in coarse),
                               n_half_delta_mV=(record['HV_LOCAL_max_V']-half)*1000,
                               dt_half_delta_mV=(record['HV_LOCAL_max_V']-refined[0]['HV_LOCAL_max_V'])*1000,
                               max_abs_error_uJ=max(abs(x['closure_uJ']) for x in coarse)))
            print(name,*(round(result[-1][k],3) for k in ('witness_us','sustained_OV_us','last_zero_us',
                  'HV_LOCAL_max_V','any_SW_V','dt_half_delta_mV')),flush=True)
    return result,curves
