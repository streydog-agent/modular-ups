"""B1 overlay checks. Compare terminals rather than assuming unchanged net names."""
import csv
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CAD = ROOT/'electronics/distribution/SharedStation'


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def bridge_fixture(work):
    """Export the retired B1 overlay from the last pre-consolidation hierarchy."""
    revision = 'd6ce2fb3622350455bbe7709ee9eb83b5bb525a4'
    source = f'{revision}:{CAD.relative_to(ROOT)}'
    target = work/'SharedStation'
    target.mkdir()
    result = subprocess.run(['git','ls-tree','--name-only',source],cwd=ROOT,
                            capture_output=True,text=True)
    if result.returncode:
        raise SystemExit(f'B1 regression needs Git history through {revision}')
    for name in result.stdout.splitlines():
        if name.endswith(('.kicad_sch', '.kicad_sym', '.kicad_pro')) or name=='sym-lib-table':
            (target/name).write_bytes(subprocess.check_output(['git','show',source+'/'+name],cwd=ROOT))
    print('B1 fixture only at',revision[:10], '– no live BridgeCore.')
    return target/'SharedStation.kicad_sch'


def bindings(work=None):
    pads = {r['Ref']+'.'+p.split('=')[0]:p.split('=')[1]
            for r in read(CAD/'BridgePins.csv') if r['Sheet']=='BridgeCore'
            for p in r['Pin_order'].split()}
    mpn = {r['Ref']:r['Candidate_MPN'] for r in read(CAD/'BridgeParts.csv')}
    assert mpn['U501']=='LM5170QPHPRQ1' and mpn['C8223']=='C0603C104K5RACTU'
    if work is not None:
        out = work/'SharedStation.xml'
        subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',out,
                        bridge_fixture(work)],env=dict(os.environ, HOME=str(work)),check=True)
        native = {p.get('ref')+'.'+p.get('pin'):net.get('name')
                  for net in ET.parse(out).findall('./nets/net') for p in net}
        for key,net in pads.items():
            if net!='NC':
                assert native[key]==net,(key,net,native.get(key))
        assert native['R501.4']==pads['R591.1'] and native['R501.1']=='/LV_FAST'
    def group(terminals):
        nets = {pads[k] for k in terminals.split()}
        assert len(nets)==1 and 'NC' not in nets, (terminals,nets)
        return nets.pop()
    assert group('U501.39 U501.43 X99202.2')=='BR_EN'
    assert group('U501.45 X99202.4')=='BR_ISETA'
    group('U501.29 U501.31 X99201.3')
    group('U501.42 U501.44 U501.46 C8223.2')
    group('R8221.2 C8223.1 X99203.3')
    group('U501.40 X99201.6')
    group('U501.41 X99201.7')
    assert group('R591.1 R592.1')=='/L_IN'
    unique = set()
    for j, (lo,ho,sw,a,b) in enumerate(((20,22,24,36,35),(17,15,13,1,2)),1):
        r = 'R'+str(j+4)
        q = 'Q'+str(j+4)
        u = 'U992'+str(j)+'0'
        sh = 'R59'+str(j)
        sink = 'R992'+str(j)+'1'
        cap = 'C'+str(j+4)+'21'
        assert mpn[u]=='UCC27511ADBVR' and mpn[sh]=='CSS4J-4026K-5L00F'
        checks = {
            'LO':f'U501.{lo} {u}.6',
            'rise':f'{u}.2 {r}12.1',
            'fall':f'{u}.3 {sink}.1',
            'low gate':f'{r}12.2 {sink}.2 {q}02.4',
            'low veto':f'{u}.5',
            'HO':f'U501.{ho} {r}13.1',
            'high gate':f'{r}13.2 {q}03.4',
            'SW':f'U501.{sw} {q}02.5 {q}03.1 L50{j}.2',
            'winding':f'{sh}.4 L50{j}.1',
            # TI SNVSAQ6D Table 6-1. CSA is adjacent to the winding.
            # Boost uses a positive CSB minus CSA difference.
            'K+':f'{sh}.2 {r}72.1 X992{j}0.2',
            'K-':f'{sh}.3 {r}71.1 X992{j}0.1',
            'CSA':f'{r}71.2 {cap}.1 U501.{a}',
            'CSB':f'{r}72.2 {cap}.2 U501.{b}',
        }
        group(f'U501.18 {q}02.1 {u}.4')
        for role, terms in checks.items():
            net = group(terms)
            assert net not in unique
            unique.add(net)
            yield dict(channel=j,role=role,terminals=terms,source='BridgeCore',status='HOLD')


def timing():
    assert 'FREQUENCY PORT "XO_100M" 102 MHz;' in (HERE/'station.lpf').read_text()
    phase = read(ROOT/'verification/clock-interface/Counter.csv')
    assert [(r['head'],r['AB_swap'],int(r['high_10ns'])) for r in phase if r['accept']=='True']==[('P40','0',400)]
    # Trial inequalities use published device examples at their stated loads.
    # 0.4 ns uncertainty + 0.868 primary skew are separate from I/O numbers.
    tick = 1000/102
    checks = [
        ('XO high/low',.40*10/1.000053,.50,'ns'),
        ('internal maximum Q+route+setup',tick,.40+.868,'ns'),
        ('internal minimum Q+route needed above hold',0,.40+.868,'ns'),
        ('Schmitt high at 3.0 V test',2.50,2.00,'V'),
        ('Schmitt low at 3.0 V test',.80,.40,'V'),
        ('SYNCIN DC high',3.135-.4,2.,'V'),
        ('SYNCIN DC low',1.,.40,'V'),
        ('SYNCIN min before trace effects',25*10/1.000053-7.44,100,'ns'),
        ('SYNCIN max before trace effects',500,25*10/.999947+7.44,'ns'),
        ('FB min after logic and capture',240-(5.9-2.2)-20,200,'ns'),
        ('FB max after logic and capture',420,370+(5.9-2.2)+20,'ns'),
        ('programmable dead time high',200,39.2*1.01*4+16,'ns'),
        ('programmed gap less 70 ns error',39.2*.99*4+16,70+15,'ns'),
        ('programmed gap less 170 ns error',39.2*.99*4+16,170+15,'ns'),
        ('free oscillator low edge at 100 kHz',100/1.000053,.8*110,'kHz'),
        ('free oscillator high edge at 100 kHz',1.2*90,100/.999947,'kHz'),
        ('64 launch settling minimum',64*995*.01/1.000053,500,'us'),
    ]
    for case,available,cost,unit in checks:
        yield dict(quantity=case,available=round(available,6),allowance=cost,
                   residual=round(available-cost,6),unit=unit,status='HOLD')


def archived():
    """Check pad adjacency and distinguish clockwise numbering from polarity."""
    from math import dist
    pins = {(r['board'],r['reference'],r['pin']):r for r in read(ROOT/'electronics/Pins.csv')}
    for ref,board in (('R501','Control'),('R591','Power'),('R592','Power')):
        p = [pins[board,ref,str(i)] for i in range(1,5)]
        xy = [(float(r['u_mm']),float(r['v_mm'])) for r in p]
        d12,d13 = dist(xy[0],xy[1]),dist(xy[0],xy[2])
        assert d12<d13 and dist(xy[3],xy[2])<dist(xy[3],xy[1])
        assert p[0]['net'].lstrip('/')==('LV_FAST' if ref=='R501' else 'L_IN')
        downstream = 'L_IN' if ref=='R501' else f'L{ref[-1]}_IN'
        assert p[3]['net'].lstrip('/')==downstream
        plus,minus = (r['net'].lstrip('/') for r in p[1:3])
        assert (plus,minus)==(('CSB1','CSA1') if ref=='R501' else
                             (f'B{ref[-1]}_K',f'A{ref[-1]}_K'))
        yield dict(archive=board,shunt=ref,pin1_to_2_mm=round(d12,5),pin1_to_3_mm=round(d13,5),
                   physical_pair='1+2 4+3',boost_from=p[0]['net'].lstrip('/'),boost_to=downstream,
                   positive_difference=f'{plus} - {minus}',witness='V2 - V3',
                   prior_receiver='force 1 - 4, Kelvin required' if ref=='R501' else 'CSB - CSA',
                   reject='V3 - V2',status='HOLD')
