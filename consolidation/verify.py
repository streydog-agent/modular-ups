"""Reconcile saved schematic, PCB and original circuit boundaries. KiCad 9."""
from pathlib import Path
from xml.etree import ElementTree as ET
import csv,json,subprocess,tempfile,os,sys
D=Path(__file__).resolve().parent
os.chdir(D)
sys.path.insert(0,str(D/'power'))
from audit_capture import expected
# Control C's populated circuit includes intentional changes to legacy trip logic.
# Check each altered legacy pin explicitly as well as checking the complete pin set.
with open("limits/Control/pads.csv") as f:
    control_pins={(p["Ref"],p["Pin"]):p["Net"] for p in csv.DictReader(f)}
retired={"TP1201","R539","R540","R542","R543"}
reassigned={
    "U634.11":"SUPPLY_TRIP","U634.12":"PACK_OC","U634.13":"PATH_OC",
    "C537.1":"PACK_SET","R541.1":"PACK_CHOP","R541.2":"PACK_SET",
    "TP1216.1":"PACK_OC","U531.1":"PACK_OC","U531.3":"POST_AVG",
    "U531.4":"PACK_SET","U537.4":"SUPPLY_TRIP","U538.8":"POST_OC",
    "U538.9":"BOOST_OC","U538.10":"PATH_OK","U538.11":"PATH_OK",
    "U538.12":"PATH_OK","U538.13":"PATH_OC"}
assert all(control_pins[tuple(k.split('.'))]==v for k,v in reassigned.items())
changed={key.split('.')[0] for key in reassigned}
subprocess.run(['/usr/bin/python3','-B','review/extract.py'],check=True)
old=json.loads(Path('../boards/review/geometry.json').read_text())
current=json.loads(Path('review/geometry.json').read_text())
origins={'Control':('InputCutoff','guard','Interlock','ClockTap'),'Power':('BoostLeg','BulkBank'),'Tail':('ClockTail','Service')}
def tsv(path,header,rows):
    with open('review/'+path+'.csv','w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(header.split());w.writerows(rows)
def native(*args):
    r=subprocess.run(['kicad-cli',*args],capture_output=True,text=True)
    if r.returncode:raise RuntimeError(r.stdout+r.stderr)
def norm(s):
    if s.startswith('unconnected-'):return 'NC'
    return s.lstrip('/')
# No blind net deletion. Indicate the exact on-board path or surviving test point.
eliminated={'J555','J558','J559','J556','J557'}
probes={'TP1302':'TP1205','TP1303':'TP1207','TP1310':'TP1204','TP1306':'TP1208','TP1307':'TP1206'}
maps=[]; audit=[]; nets=[]; parts=[]
assert {b['id'] for b in current}==origins.keys()
for b in current:
    name=b['id'];pcb=Path('review')/b['path'];sch=pcb.with_suffix('.kicad_sch')
    settings=json.loads(pcb.with_suffix('.kicad_pro').read_text())['board']['design_settings']
    assert not settings.get('drc_exclusions')
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        native('sch','erc','--format','json','--severity-all','-o',d/'e',sch)
        native('pcb','drc','--format','json','--severity-all','--all-track-errors','--schematic-parity','-o',d/'b',pcb)
        native('sch','export','netlist','--format','kicadxml','-o',d/'n',sch)
        er=json.loads((d/'e').read_text());dr=json.loads((d/'b').read_text())
        nerr=[sum(len(s['violations']) for s in er['sheets'])]+[len(dr[k]) for k in ('violations','unconnected_items','schematic_parity')]
        assert not any(nerr),(name,nerr)
        xml={(n.get('ref'),n.get('pin')):norm(net.get('name')) for net in ET.parse(d/'n').findall('nets/net') for n in net.findall('node')}
    physical={(r,p):norm(net) for r,p,net,*_ in b['pads'] if p}
    assert xml==physical,(name,set(xml.items())^set(physical.items()))
    assert all(physical[r,p]==norm(net) for r,p,net,*_ in b['pads'] if p)
    oldpins={}
    before=set()
    for src in old:
        if src['id'] not in origins[name]:continue
        for part in src['parts']:
            r=part['ref']
            newref={'TP1301':'TP1351','J1805':'TP1805'}.get(r,r) if name=='Control' else r
            before.add(newref)
            where='same'
            if r in eliminated:newref='';where='direct copper'
            elif name=='Power' and r in {'C502','C503'}:
                newref='C502';where='single 820 uF polymer'
            elif name=='Control' and r in retired:
                newref='';where='power estimator removed'
            elif name=='Control' and r in changed:where='current protection revision'
            elif r in probes:newref=probes[r];where='merged access'
            elif newref!=r:where='reassigned'
            parts.append([src['id'],r,name,newref,where])
            for pin,raw in part['pins']:
                if not pin:continue
                net=norm(raw)
                rr,pp=newref,pin
                how=where
                if r=='J1805':
                    if pin=='2':pp='1'
                    else:rr,pp=('TP1208' if net=='V3V3' else 'TP1206'),'1';how='shared supply'
                if r in ('J556','J557'):
                    rr,pp='U501',{'PGND':'18','SW1':'24','HO1':'22','LO1':'20'}[net]
                    how='direct gate drive'
                target=net if name!='Control' else reassigned.get(rr+'.'+pp,net)
                if rr:
                    assert physical.get((rr,pp))==target,(src['id'],r,pin,target,rr,pp,physical.get((rr,pp)))
                    oldpins[rr,pp]=target
                elif name=='Control' and r in retired:
                    assert not any(ref==r for ref,pin_id in physical)
                    target=''
                else:
                    assert net in ('HV_LOCAL','PGND')
                    assert all(physical[x,'1' if net=='HV_LOCAL' else '2']==net for x in ('C502','C504','C509'))
                maps.append([src['id'],r,pin,net,name,rr,pp if rr else '',how,target])
    newrefs={p['ref'] for p in b['parts']}
    extra=set(physical)-set(oldpins)
    if name=='Power':
        assert physical=={k:norm(n) for k,n in expected().items()}
        assert 'C503' not in newrefs
        assert next(r for r in b['parts'] if r['ref']=='C502')['value']=='APL90A821LH080'
        assert {r for r,p in extra}==newrefs-before
    elif name=="Control":
        assert physical==control_pins,physical.items() ^ control_pins.items()
        assert {r["ref"] for r in b["parts"] if r["dnp"]}=={"R535","R546","R8405","R8408","JP602"}
        assert {r for r,p in extra}==newrefs-before
    else:assert not extra,(name,extra)
    removed=before-newrefs-eliminated-set(probes)
    assert removed=={'Control':retired,'Power':{'C503'},'Tail':set()}[name],(name,removed)
    for r in b['parts']:
        if r['ref'] not in before:parts.append(['','',name,r['ref'],'controller circuit' if name=='Power' else r['prior']])
    for n in sorted(set(physical.values())-{'NC'}):
        pins=[r+'.'+p for (r,p),m in physical.items() if m==n]
        nets.append([name,n,len(pins),' '.join(sorted(pins))])
    audit.append([name,dr['kicad_version'],len(b['layers']),len(b['parts']),len(physical),len(b['tracks']),len(b['vias']),*nerr,'HOLD'])
    print('PASS',audit[-1],flush=True)
tsv('Native','PCB KiCad Layers Footprints NumberedPins Segments Vias ERC DRC Unconnected Parity Release',audit)
tsv('PinMigration','Previous Ref Pin Signal PCB NewRef NewPin Disposition CurrentSignal',sorted(maps))
tsv('PartMigration','Previous Ref PCB NewRef Disposition',sorted(parts))
tsv('Nets','PCB Signal Count Pins',nets)
print(len(maps),'old pin positions checked. Fabrication and operation held.')
subprocess.run([sys.executable, "-B", "power/paths.py"],check=True)

# The original R501 functional numbering differs from the physical WSK2512.
# Check both boards, harness and interface notes using actual numbered pads.
def numbered(board):
    data=next(c for c in current if c['id']==board)
    return {r+'.'+n:norm(net) for r,n,net,*_ in data['pads'] if n}
control,power=numbered('Control'),numbered('Power')
assert [control['R501.'+str(i)] for i in range(1,5)]==['LV_FAST','CSB1','CSA1','L_IN']
def contracts(path,key):
    with open(path) as f:return {r[key]:r for r in csv.DictReader(f)}
harness=contracts('mechanical/SignalPaths.csv','power_land')
ports=contracts('boost/Interfaces.csv','land')
# Follow the placed nets beyond the solder lands to independent device pins.
# This is a topology check. JP602 is deliberately open in the assembly.
ends={
    'V10_AUX':('D8200.1 C8201.1 R8203.1','U501.19 U501.14'),
    'PGND':('U8103.2','U501.18 R529.2'),
    'UVLO_D':('U612.5 U617.3 U1802.14','U501.10'),
    'EN_PWM':('JP602.2 U619.6 R8309.1','U501.39 R607.1'),
    'NFAULT_D':('U1807.3 R8305.1','U501.27 Q570.3'),
    'SYNCIN':('R1801.2 U1803.2','U501.40 R1802.1'),
    'CMD_A':('R609.2','U501.45 R610.1'),
    'AGND':('U618.2 U619.2 U8220.1','U501.29 R529.1'),
    'IOUT1':('R8224.1','U501.37'),
    'SYNCOUT':('U1807.1','U501.41 R521.1'),
    'FAST_TRIP':('U8211.1 TP1309.1 U634.1','R573.1'),
    'CSA1':('R501.3','R571.1'),
    'CSB1':('R501.2','R572.1')
}
assert set(ends)=={x['net'] for x in ports.values()}
for n,(left,right) in ends.items():
    for t,pins in [(control,left),(power,right)]:
        assert all(t[k]==n for k in pins.split()),(n,pins)
for n,pins in {'LV_FAST':'R501.1 R8210.1','L_IN':'R501.4 R8211.1',
        'CLK_TX_S':'U1802.12 R1801.1','CLK_FB':'U1802.11 U1807.6','CMD_BUF':'U619.4 R609.1',
        'POWER_OK':'R8310.1 U507.4','INPUT_LOSS':'R8311.2 U634.10','PGND':'R8310.2',
        'V3V3':'R8311.1','PWM_DRV':'U617.8 JP602.1'}.items():
    assert all(control[k]==n for k in pins.split()),(n,pins)
assert power['R573.2']==power['Q570.1']=='TRIP_G'
assert len(harness)==len(ports)==13 and harness.keys()==ports.keys()
for j,port in ports.items():
    assert power[j+'.1']==port['net']==harness[j]['net']
sheet=Path('power/Power.kicad_sch').read_text()
kelvin=[]
for net,sensor,c,p,r,leg,ic in [('CSA1','3','J567','J579','R571','CSA_PROT','36'),
                                 ('CSB1','2','J566','J580','R572','CSB_PROT','35')]:
    assert control[c+'.1']==control['R501.'+sensor]==power[p+'.1']==power[r+'.1']==net
    assert power[r+'.2']==power['U501.'+ic]==leg
    assert ports[p]['intended_other_end']==f'Control {c}, R501.{sensor}'
    assert f'Control {c}   /   R501.{sensor}' in sheet
    assert harness[p]['destination']==c
    kelvin.append([net,'R501.'+sensor,c,p,harness[p]['swept_length_mm'],r,leg,'U501.'+ic,'HOLD'])
tsv('Kelvin','Sense PhysicalPad Control Power Wire_mm FilterResistor Filtered Pin Release',kelvin)
print('PASS both physical Kelvin paths and all 13 interface names')
interboard=[]
for j,p in ports.items():
    partner={'J579':'J567','J580':'J566'}.get(j,'J'+str(int(j[1:])+100))
    assert harness[j]['destination']==partner,(j,partner,harness[j])
    assert control[partner+'.1']==p['net']==power[j+'.1']
    assert float(harness[j]['swept_length_mm'])>0
    interboard.append((p['net'],partner,j,harness[j]['swept_length_mm'],*ends[p['net']],p['condition'],'HOLD'))
tsv('Harness','Signal Control Power Wire_mm ControlPins PowerPins Constraint Release',interboard)
print('PASS all 13 physical Power to Control interconnects')
