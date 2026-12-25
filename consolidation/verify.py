"""Reconcile saved schematic, PCB and original circuit boundaries. KiCad 9."""
from pathlib import Path
from xml.etree import ElementTree as ET
import csv,json,subprocess,tempfile,os,sys
D=Path(__file__).resolve().parent
os.chdir(D)
sys.path.insert(0,str(D/'power'))
from audit_capture import expected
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
                if rr:
                    assert physical.get((rr,pp))==net,(src['id'],r,pin,net,rr,pp,physical.get((rr,pp)))
                    oldpins[rr,pp]=net
                else:
                    assert net in ('HV_LOCAL','PGND')
                    assert all(physical[x,'1' if net=='HV_LOCAL' else '2']==net for x in ('C502','C503','C504','C509'))
                maps.append([src['id'],r,pin,net,name,rr,pp if rr else '',how])
    newrefs={p['ref'] for p in b['parts']}
    extra=set(physical)-set(oldpins)
    if name=='Power':
        assert physical=={k:norm(n) for k,n in expected().items()}
        assert {r for r,p in extra}==newrefs-before
    else:assert not extra,(name,extra)
    assert not before-newrefs-eliminated-set(probes),(name,before-newrefs)
    for ref in newrefs-before:parts.append(['','',name,ref,'controller circuit' if name=='Power' else 'mechanical'])
    for n in sorted(set(physical.values())-{'NC'}):
        pins=[r+'.'+p for (r,p),m in physical.items() if m==n]
        nets.append([name,n,len(pins),' '.join(sorted(pins))])
    audit.append([name,dr['kicad_version'],len(b['layers']),len(b['parts']),len(physical),len(b['tracks']),len(b['vias']),*nerr,'HOLD'])
    print('PASS',audit[-1],flush=True)
tsv('Native','PCB KiCad Layers Footprints NumberedPins Segments Vias ERC DRC Unconnected Parity Release',audit)
tsv('PinMigration','Previous Ref Pin Signal PCB NewRef NewPin Disposition',sorted(maps))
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
