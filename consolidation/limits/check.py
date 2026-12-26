"""Test the delivered KiCad board, pin paths, inhibit wiring, host and screening tables."""
import json,sys,subprocess,csv,itertools,tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from reservoir.parts import MPN
D=Path(__file__).resolve().parent
C=D/'Control'
if not __debug__:raise RuntimeError('Assertions must be on')
def run(*cmd,where=C):
    return subprocess.run(cmd,cwd=where,check=True,capture_output=True,text=True).stdout
def table(path):
    with (D/path).open() as stream:return list(csv.DictReader(stream))
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'report.json'
    def report(*args):
        run('kicad-cli',*args,'--severity-all','--format','json','-o',f)
        return json.loads(f.read_text())
    erc=report('sch','erc','Control.kicad_sch')
    drc=report('pcb','drc','Control.kicad_pcb','--schematic-parity','--all-track-errors')
    assert all(not s['violations'] for s in erc['sheets']),erc
    assert not any(drc[k] for k in ('violations','unconnected_items','schematic_parity')),drc
    assert not json.loads((C/'Control.kicad_pro').read_text())['board']['design_settings']['drc_exclusions']
    run('kicad-cli','sch','export','netlist','--format','kicadxml','-o',f,'Control.kicad_sch')
    xml=ET.parse(f)
    print('KiCad',erc['kicad_version'],'zero ERC, DRC, unconnected and parity findings')
nets={a.get('ref')+'.'+a.get('pin'):n.get('name') for n in xml.findall('./nets/net') for a in n.findall('node')}
expected={a['Ref']+'.'+a['Pin']:a['Net'] for a in table('Control/pads.csv')}
assert set(expected)==set(nets)
for k,v in expected.items():assert v==nets[k] or (v=='NC' and nets[k].startswith('unconnected-')),(k,v,nets[k])
refs={x.get('ref'):x for x in xml.findall('./components/comp')}
assert {r for r,x in refs.items() if x.find('property[@name="dnp"]') is not None}=={'R535','R546','JP602','R8405','R8408'}
assert not {'Q8220','R8223','R8215','R8216','R8217','R539','R540','TP1201'} & set(refs)
assert not {'FOLD_HIGH','BAT_SCALE','BR_POWER','BR_VI_LP'} & set(nets.values())
for r,pins in {
 'U8401':'POST_N PGND PGND PGND POST_I V3V3 PGND POST_P',
 'U8402':'BR_REF PGND PGND PACK_CHOP V3V3 PACK_PWM',
 'U8403':'BOOST_OC PGND BOOST_AVG BOOST_REF V3V3',
 'U8211':'FAST_TRIP TRIP_REF TRIP_I PGND POST_AVG POST_REF POST_OC V3V3',
 'U531':'PACK_OC PGND POST_AVG PACK_SET V3V3',
 'U530':'BR_PEAK PGND BR_FAST_IN BR_PK_REF V3V3',
 'U536':'BR_HOT PGND BR_RMS BR_RMS_REF V3V3',
 'U539':'BR_REVERSE PGND BR_REV_REF BR_FAST_IN V3V3',
 'R8401':'POST_KP POST_P','R8402':'POST_KN POST_N','R8403':'PACK_PWM PGND',
 'R8404':'POST_I POST_AVG','C8404':'POST_AVG PGND','R8405':'BR_REF POST_REF','R8406':'POST_REF PGND',
 'R8407':'TRIP_I BOOST_AVG','C8407':'BOOST_AVG PGND','R8408':'BR_REF BOOST_REF','R8409':'BOOST_REF PGND',
 'R541':'PACK_CHOP PACK_SET','C537':'PACK_SET PGND','R535':'BR_REF BR_PK_REF','R536':'BR_PK_REF PGND',
 'R546':'BR_REF BR_RMS_REF','R547':'BR_RMS_REF PGND','R8221':'CMD_CHOP CMD_F','C8223':'CMD_F AGND',
 'U618':'CMD_DRV AGND CMD_F CMD_FB V3V3','R8420':'CMD_DRV CMD_FB','R8222':'CMD_FB AGND',
 'R609':'CMD_BUF CMD_A','J676':'CMD_A','J682':'FAST_TRIP','TP1204':'BRANCH_TRIP',
 'TP8401':'POST_KP','TP8402':'POST_KN','TP8403':'PACK_PWM','TP8404':'POST_AVG','TP8405':'PACK_SET',
}.items():
    for i,n in enumerate(pins.split(),1):assert nets[f'{r}.{i}']==n,(r,i,n)
for r,v in {'R8222':'10k0','R8420':'1k80','R541':'10k0','R8404':'10k0','C8404':'100n','C537':'100n',
            'U8401':'INA241A3IDDFR','U8402':'SN74LVC1G3157DCKR','U8403':'TLV3201DBVR',
            'U538':'SN74HCS02PW','U537':'SN74HCS32PW','U634':'SN74HCS32PW'}.items():
    assert refs[r].findtext('value').split()[0]==v
print('PASS',len(refs),'references and',len(nets),'pin assignments including shunts, setpoints, DNP and bypass removal')
# Evaluate actual gate pin connections from the schematic, including asynchronous hold.
def evaluate(row):
    levels=dict(row)
    def gate(ref,inputs,out,nor=False):
        a,b=[levels[nets[ref+'.'+str(i)]] for i in inputs]
        levels[nets[ref+'.'+str(out)]]=not(a or b) if nor else (a or b)
    gate('U538',(8,9),10,True)
    gate('U538',(11,12),13,True)
    gate('U634',(12,13),11)
    gate('U537',(1,2),3)
    gate('U537',(4,5),6)
    gate('U537',(9,10),8)
    gate('U537',(12,13),11)
    gate('U538',(2,3),1,True)
    gate('U538',(5,6),4,True)
    gate('U634',(1,2),3)
    gate('U634',(4,5),6)
    gate('U634',(9,10),8)
    return levels
assert nets['U534.4']=='BR_PRE_N' and nets['U534.5']=='BR_LATCH' and nets['U534.3']=='BR_CLEAR'
args='POST_OC BOOST_OC PACK_OC BR_PEAK BR_REVERSE BR_HOT BR_LATCH FAST_TRIP INPUT_LOSS CK_LOST POWER_OK'.split()
for bits in itertools.product([0,1],repeat=len(args)):
    d=evaluate(zip(args,bits))
    assert d['BR_SET']==any(bits[:6])
    assert d['BRANCH_TRIP']==any(bits[:7])
    assert d['FAST_PLUS']==any(bits[:10])
    assert d['BR_PRE_N']==(bits[10] and not any(bits[:6]))
print('PASS 2048 gate combinations including pack, independent limits, fast inhibit and latch preset')
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'power.xml'
    run('kicad-cli','sch','export','netlist','--format','kicadxml','-o',f,'Power.kicad_sch',where=D.parent/'power')
    p=ET.parse(f)
    values={x.get('ref'):x.findtext('value') for x in p.findall('./components/comp')}
    paths={a.get('ref')+'.'+a.get('pin'):n.get('name').lstrip('/')
           for n in p.findall('./nets/net') for a in n.findall('node')}
    assert values['C502']==MPN and 'C503' not in values and list(values.values()).count(MPN)==1
    for c in ['C502','C524']+[f'C{n}' for n in range(504,510)]:
        assert (paths[c+'.1'],paths[c+'.2'])==('HV_LOCAL','PGND')
        if c not in ('C502','C524'):assert values[c]=='2u2 100V'
    assert values['C524']=='10n X7R 100V'
    print('PASS one APL90 on HV_LOCAL, six ceramic bypasses and C524 from KiCad netlist')
if '--native-only' not in sys.argv:
    files=[D/p for p in ['Goal.csv','Sensitivity.csv','pack/Examples.csv','pack/Steps.csv']]
    studies=('reservoir/Harmonics','reservoir/Impedance','reservoir/Convergence','reservoir/Stability',
             'reservoir/Rejection','reservoir/Removal','output/Path','output/AC','output/Command',
             'output/Envelope','output/Losses','output/Pickups','input/Envelope','input/Loss','input/Fault')
    files.extend(D/(p+'.csv') for p in studies)
    previous=[p.read_bytes() for p in files]
    for src in ('settings.py','pack/model.py','pack/test_model.py','input/screen.py',
                'reservoir/model.py','reservoir/stability.py','output/evaluate.py'):
        output=run(sys.executable,'-B',D/src,where=D).strip().splitlines()
        if output and src!='input/screen.py':print(output[-1])
    for p,b in zip(files,previous):
        assert p.read_bytes()==b,p
        assert all(r['release']=='HOLD' and not int(r.get('authorized_W','0')) for r in table(p))
    assert len(table('Goal.csv'))==108 and all(r['C502']==MPN for r in table('Goal.csv'))
    assert all(r['fitted']=='NO' for r in table('Sensitivity.csv'))
    ripple=table('reservoir/Harmonics.csv')
    valid=[r for r in ripple if r['OR_positive']=='True']
    assert 0<len(valid)<len(ripple)==576
    assert max(float(r['C502_100k_equiv_A']) for r in valid)>11.2
    assert len(table('reservoir/Stability.csv'))==432
    assert min(float(r['DC_CPL_ratio']) for r in table('reservoir/Stability.csv'))>1
    assert all(float(r['headroom_52V5_V'])<0 for r in table('reservoir/Rejection.csv') if float(r['trip_V'])==52.5)
    print('PASS saved APL90, current limits and five pack test groups. No release.')
# The separate drawing represents force and Kelvin endpoints, not another PCB.
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'wiring.json'
    run('kicad-cli','sch','erc','--severity-all','--format','json','-o',f,'Harness.kicad_sch',where=D/'Wiring')
    assert all(not s['violations'] for s in json.loads(f.read_text())['sheets'])
    run('kicad-cli','sch','export','netlist','--format','kicadxml','-o',f,'Harness.kicad_sch',where=D/'Wiring')
    drawing=ET.parse(f)
    ends={n.get('name').lstrip('/'):{(p.get('ref'),p.get('pin')) for p in n.findall('node')}
          for n in drawing.findall('./nets/net')}
    assert len(ends)==8
    for end in table('Wiring/Endpoints.csv'):
        assert ends[end['Net']]=={(end['Shunt'],end['Pin']),(end['Port'],'1')}
        if end['Endpoint'].startswith('Control '):
            assert nets[end['Endpoint'].split()[1]+'.1']==end['Net']
    for r,order in [('R8400','RAW_IN POST_KP BAT_RAW POST_KN'),('R502','OUT_AN OUT_KP OUT_K OUT_KN')]:
        for i,name in enumerate(order.split(),1):assert (r,str(i)) in ends[name]
    print('PASS wiring ERC, eight external endpoints and four Kelvin pins')
print(run(sys.executable,'-B',D/'fit/check.py',where=D).strip())
