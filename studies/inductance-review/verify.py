"""Check the standalone HTML against the independent studies. Read-only."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
PORTABLE = (HERE / 'studies').is_dir()
ROOT = HERE if PORTABLE else HERE.parents[1]
RECHECK = ROOT / 'studies' / 'inductance-recheck'
OPTIONS = RECHECK.with_name('inductance-options')
HTML = HERE / 'L501-Review.html'


def read(name, directory=RECHECK):
    with (directory / (name + '.csv')).open(encoding='utf-8', newline='') as src:
        return list(csv.DictReader(src))


def same(x, y, tol=2e-7):
    if y == 'none':
        assert x is None, (x, y)
    else:
        assert math.isclose(x, float(y), rel_tol=tol, abs_tol=tol), (x, y)


def run_model(cases):
    # Run the actual embedded calculator, without the browser presentation layer.
    model = HTML.read_text(encoding='utf-8').split('<script id="model">')[1].split('</script>')[0]
    body = """const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    process.stdout.write(JSON.stringify(cases.map(x=>calculate({...base,...x}))));"""
    p = subprocess.run(['node', '-e', model + '\n' + body], input=json.dumps(cases),
                       capture_output=True, text=True, check=True)
    return json.loads(p.stdout)


def compare():
    scenarios, modes, bounds = [read(t) for t in ('Scenario', 'Mode', 'Bounds')]
    assert len(scenarios) >= 2592 and len(bounds) >= 360 and len(modes) >= 210
    cases = [dict(vin=float(r['Vboost_V']), power=float(r['P_W']), eta=float(r['eta'])*100,
                  ret=100*float(r['fraction']), freq=float(r['kHz'])) for r in scenarios]
    cases += [dict(vin=float(r['Vboost_V']), power=float(r['Vboost_V'])*float(r['mean_A']),
                   eta=100) for r in modes]
    for r in bounds:
        v = float(r['leg_V'])
        for reserve in (0, .1):
            cases.append(dict(vin=float(r['Vboost_V']), power=float(r['P_W']), eta=float(r['eta'])*100,
                              bus=min(v, 50), offset=max(0, v-50), reserve=reserve, freq=float(r['kHz'])))
    results = iter(run_model(cases))
    for row in scenarios + modes:
        s = next(results)
        a = next(r for r in s['rows'] if r['nom'] == int(row['nom_uH']))
        same(a['L'], row['effective_uH'])
        same(s['I'], row['mean_A'])
        same(a['peak'], row['peak_A'])
        same(a['rms'], row['rms_A'])
        if 'mode' in row:
            assert a['mode'] == row['mode']
            same(1-a['fraction'], row['idle'])
            same(s['D'] * a['fraction'], row['D'])
        else:
            same(s['D'], row['D'])
            for key, col in [('pp','ripple_pp_A'), ('valley','valley_A'), ('shunt','R501_W'),
                             ('u501','U501_room_A'), ('wroom','U8211_wide_room_A'),
                             ('troom','U8211_tight_room_A')]:
                same(a[key], row[col])
    for row in bounds:
        t = next(results)['targets']
        for key, col in [('ccm','CCM'), ('u501','U501'), ('wide','U8211_wide'),
                         ('tight','U8211_tight'), ('shunt','rms_shunt')]:
            same(t[key], row[col+'_min_uH'])
        same(next(results)['targets']['u501'], row['U501_plus_100mA_min_uH'])
    assert next(results, None) is None
    print(f"HTML matched {len(scenarios)} scenarios, {len(modes)} conduction cases and {len(bounds)} boundary rows.")


def independent():
    # Integrate the rising and falling slopes in time, including idle time at light load.
    tests = [dict(vin=v, power=p, freq=f) for v,p in ((24,240), (12,240), (28,15)) for f in (90,100)]
    for x,s in zip(tests, run_model(tests)):
        for a in s['rows']:
            period = 1e-3/x['freq']
            rise = a['fraction'] * period * s['D']
            duty_time = period*a['fraction']
            current = []
            for n in range(12000):
                t = (n+.5)*period/12000
                vs = x['vin']*min(t,duty_time) - s['high']*max(0,min(t,duty_time)-rise)
                current.append(a['valley'] + vs/(a['L']*1e-6))
            same(sum(current)/len(current), x['power']/(x['vin']*.88), 1e-6)
            same(math.sqrt(sum(i*i for i in current)/len(current)), a['rms'], 1e-6)
    slow = 100000 * (1 - .000053) / 1005
    s = run_model([dict(freq=slow)])[0]
    p = next(r for r in read('Protection', OPTIONS) if r['case']=='C01-floor')
    f = next(r for r in read('Fault') if r['nom_uH']=='68')
    a = next(r for r in s['rows'] if r['nom']==68)
    same(a['wide'], p['U8211_wide_A'])
    same(a['tight'], p['U8211_tight_A'])
    same(a['u501'] - a['esl'], f['residual_5nH_A'])
    same(float(f['crest_wide_A']), p['from_U8211_5us_A'])
    same((float(p['U501_low_A']) - s['I'])*s['targets']['span']/a['L']+s['I'],
         p['pk24_slow_53p25_A'])
    same(s['targets']['span']/.8, 67.371129)
    for r in read('Loaded'):
        if r['result'] != 'arithmetic':
            continue
        same(float(r['input_V'])*(float(r['mean_A'])+float(r['aux_A'])),
             float(r['power_W']) + float(r['total_loss_W']))
    d = next(r for r in read('Dispatch', OPTIONS) if r['case']=='C01-floor' and
             float(r['post_V'])==24 and float(r['AC_W'])==450 and float(r['fixed_W'])==116.9115)
    request = float(d['mean_request_A'])
    same(12.021, request)
    same(request+.100+.800, d['high_post_A'])
    def output_w(current):
        wire = math.ceil(23*400*((current+.1)*24.4/46)**2) * 1e-6
        return (3*(current-.1)*24*.88-wire)*.90*.80 - 116.9115*.80
    assert output_w(request) >= 450 > output_w(request-.001)
    for directory in (RECHECK, OPTIONS):
        for path in directory.glob('*.csv'):
            for r in read(path.stem, directory):
                if 'release' in r:
                    assert r['release'] == 'HOLD'
                if 'authorized_W' in r:
                    assert float(r['authorized_W']) == 0
    print('Verified time-domain integration, loaded power closure, cross-study pickup, fault and clock arithmetic.')


def browser():
    from playwright.sync_api import sync_playwright
    from shutil import which
    errors = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=which('chromium'), headless=True)
        page = b.new_page(offline=True)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.set_content(HTML.read_text(encoding='utf-8'))
        def text(selector):
            return page.locator(selector).inner_text()
        def choose(name):
            page.locator('[data-case="'+name+'"]').click()
        assert '12.505' in text('#summary') and '−1.333' in text('#summary')
        assert page.locator('#rows tr').count()==6
        for feed in ['clean', 'worn', 'boost']:
            r = next(r for r in read('Loaded') if r['input_V']=='24' and r['feed']==feed
                     and r['power_W']=='240' and r['effective_uH']=='54.4' and r['losses_at']=='HV')
            for key in ['ripple_pp_A', 'mean_A', 'peak_A']:
                assert format(float(r[key]), '.3f') in text('#examples')
        for name, number in [('ideal','10.882'), ('slow','12.632'), ('light','DCM')]:
            choose(name)
            assert number in text('#rows'), (name, text('#rows'))
        for name, watts in [('run',226.4705), ('reserve',251.63389)]:
            choose(name)
            same(float(page.input_value('#power')), watts)
        assert 'More inductance' in text('#loss')
        choose('base')
        page.fill('#reserve','.1')
        assert '54.424' in text('#bounds')
        page.fill('#vin','12')
        assert 'No finite L' in text('#bounds')
        page.fill('#vin','')
        assert page.is_hidden('#live') and page.is_visible('#error')
        choose('base')
        page.select_option('#freq','150')
        assert 'redesign' in text('#status')
        for width in (320,390,768,1024,1300):
            page.set_viewport_size(dict(width=width,height=840))
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'), width
        b.close()
    assert not errors, errors
    print('Verified presets, numerical controls, narrow and desktop layouts and fixed examples in Chromium.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', action='store_true', help='also run offline Playwright/Chromium tests')
    args = parser.parse_args()
    if PORTABLE:
        for row in (HERE/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
            expected, name = row.split('  ',1)
            assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==expected, name
        print('Archive file checksums match.')
    compare()
    independent()
    if args.browser:
        browser()
