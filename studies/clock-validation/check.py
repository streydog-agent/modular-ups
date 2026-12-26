"""U1802 review. Verilog regressions run only in a temporary copy."""
from pathlib import Path
from itertools import product
import argparse,csv,io,json,os,re,shutil,subprocess,sys,tempfile

D=Path(__file__).resolve().parent
ROOT=D.parents[1]
PHASE=ROOT/'consolidation/phase'
HEAD=ROOT/'consolidation/head'
sys.path.insert(0,str(ROOT/'boards/clock'))
from screen import edge
from observer import trial

def rows(p):
    with p.open() as f:
        return list(csv.DictReader(f))

def package():
    p=next(x for x in json.loads((PHASE/'parts.json').read_text()) if x['ref']=='U1802')
    assert p['value']=='LCMXO2-1200HC-6SG32I'
    pin=rows(D/'Package.csv')
    assert [x['site'] for x in pin]==[x.split('/')[0] for x in p['names']]
    text=(PHASE/'station.lpf').read_text()
    loc=dict(re.findall(r'LOCATE COMP "(\w+)" SITE "(\d+)";',text))
    assert len(loc)==7 and 'FREQUENCY PORT "XO_100M" 100.01 MHz;' in text
    rails={x['bank'] for x in pin if x['site'].startswith('VCCIO') and p['pins'][int(x['QFN32'])-1]=='V3V3'}
    assert rails==set('0123')
    assert pin[3]['dual']=='PCLKT3_0'
    for net,number in loc.items():
        i=int(number)-1
        assert pin[i]['bank'] in rails and p['pins'][i]==net
        assert f'IOBUF PORT "{net}" IO_TYPE=LVCMOS33' in text
    assert [x['dual'] for x in pin if x['dual'] in ('TDI','TMS','TCK','TDO')]==['TDO','TMS','TCK','TDI']

def sweep():
    # Fixed lengths from #53. Repeat the 216 front-entry cases and add n=1.
    paths=rows(HEAD/'TimingPaths.csv')
    known=rows(HEAD/'Sweep.csv')
    slot=rows(ROOT/'l32/clock/Timing.csv')
    out=[]
    for n in (1,3,14,16):
        probes=[]
        for route,scale,z,c,rs in product(('straight','loom'),(1.,1.25),(108,120,132),(4,12,24),(19,74)):
            a,b,t=[max(float(p[k]) for p in paths if p['route']==route) for k in ('first','between','last')]
            seg=(a,)+(b,)*(n-1)+(t,)
            r=edge(n,tuple(f*scale for f in seg),z,c,rs,True,dt=.0125)
            del r['segment_mm']
            probes.append(dict(route=route,scale=scale,**r))
        if n>1:
            assert [{k:str(v) for k,v in p.items()} for p in probes]==[x for x in known if int(x['stations'])==n]
        span=max(r['span_ns'] for r in probes)
        over=sum(r['span_ns']>15 for r in probes)
        assert (over==0)==(n<=3)
        receiver=span+60
        relative=receiver+20+10+2+10+20+120
        assert int(slot[n-1]['pair_allocation_ns'])==257
        out.append(dict(stations=n,probes=len(probes),recross=sum(p['recross_400mV'] for p in probes),
            worst_span_ns=span,over_15ns=over,margin_ns=round(15-span,4),
            receiver_ns=round(receiver,4),relative_ns=round(relative,4),over_257ns=over,
            min_gap_ns=round(10000/n-relative,4),scope='exclude' if over else 'screen only',release='HOLD'))
    return out

def bench(tmp):
    def run(*cmd):
        subprocess.run(cmd,check=True,cwd=tmp)
    for folder in ('consolidation/phase','l32/clock'):
        shutil.copytree(ROOT/folder,tmp/folder)
    review=tmp/'consolidation/review'
    review.mkdir()
    # Replay the inherited pin-based regression on the newly integrated R1
    # export. It must also reproduce the original 18 incident observations.
    shutil.copy(ROOT/'consolidation/source-integration/Nets.csv',review)
    run(sys.executable,'-B','consolidation/phase/verify.py','--board')
    for f in ('Incidents.csv','Synthesis.csv'):
        assert (tmp/'consolidation/phase'/f).read_bytes()==(PHASE/f).read_bytes(),f
    run('bash','l32/clock/simulate.sh')
    run(sys.executable,'-B',ROOT/'engineering/controls/profiles.py')
    iv=['-B'+os.environ['IVL_PATH']] if 'IVL_PATH' in os.environ else []
    top=ROOT/'firmware/kit/phase_hold.v'
    run('iverilog',*iv,'-Wall','-g2012','-s','false_return','-o','sim',
        'l32/clock/phase.v',top,D/'false_return.sv')
    run('vvp','sim')
    run('yosys','-q','-p',f'read_verilog "{top}"; synth_lattice -family xo2 -top phase_hold '
        '-json hold.json; check -assert')
    result=json.loads((tmp/'hold.json').read_text())['modules']['phase_hold']
    assert all(result['ports'][p]['bits']==['0'] for p in ('CLK_TX_S','CK_PHASE_OK'))
    assert not result['cells']

if __name__=='__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    ap=argparse.ArgumentParser()
    ap.add_argument('--check',action='store_true')
    ap.add_argument('--line-only',action='store_true')
    args=ap.parse_args()
    package()
    assert [{k:str(v) for k,v in row.items()} for row in trial()]==rows(D/'Witness.csv')
    out=sweep()
    s=io.StringIO()
    w=csv.DictWriter(s,fieldnames=list(out[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(out)
    if args.check:
        assert (D/'Budget.csv').read_bytes()==s.getvalue().encode()
    else:
        (D/'Budget.csv').write_bytes(s.getvalue().encode())
    if not args.line_only:
        with tempfile.TemporaryDirectory() as name:
            bench(Path(name))
    print('Package, front-entry line sweep and selected checks complete. No vendor route. HOLD')
