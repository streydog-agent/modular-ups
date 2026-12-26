#!/usr/bin/env python3
"""Check the saved Power schematic against L3.2 intent and the revised circuit.

No import of the schematic or PCB builders. The controlled policy below also
guards changes to the machine-readable circuit design and original net table.
"""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CH2={1:'PGND',2:'PGND',13:'PGND',14:'V10_AUX',38:'AGND'}
# Map from physical pin index to the original conceptual symbol index.
ORDER={'D502':(2,1),'Q502':(2,1,3),'Q503':(2,1,3),
       'D503':(1,2,1),'D504':(1,2,1),'D511':(2,1)}
# Limiter and feedforward networks are new component-level implementations.
ADDED={
    'C518':'V10_AUX PGND','C519':'RAMP2_H AGND','C520':'COMP2_H AGND',
    'C521':'CSA_PROT CSB_PROT','C522':'CSA_PROT AGND','C523':'CSB_PROT AGND',
    'C524':'HV_LOCAL PGND','C525':'OVPA AGND','C526':'OVPB AGND','C527':'V10_AUX PGND',
    'D512':'CSA_PROT CSB_PROT','D513':'CSB_PROT CSA_PROT',
    'Q570':'TRIP_G AGND NFAULT_D','R529':'AGND PGND','R570':'VINX RAMP2_H',
    'R571':'CSA1 CSA_PROT','R572':'CSB1 CSB_PROT','R573':'FAST_TRIP TRIP_G',
    'R574':'TRIP_G AGND',
}
BOUNDARY={
    'J551':'SW1','J552':'PGND','J553':'OUT_AN','J554':'PGND',
    'J570':'V10_AUX','J571':'PGND','J572':'UVLO_D','J573':'EN_PWM',
    'J574':'NFAULT_D','J575':'SYNCIN','J576':'CMD_A','J577':'AGND',
    'J578':'IOUT1','J579':'CSA1','J580':'CSB1','J581':'SYNCOUT','J582':'FAST_TRIP',
}
def audit_map():
    with (ROOT/'l32/electrical/intended_nets.csv').open() as f:
        base={(r['Ref'],int(r['Pin'])):r for r in csv.DictReader(f)
              if r['Sheet'] in ('M05','M06','M11','M18')}
    audit={}
    refs=['U501','D502','D503','D504','D511','Q502','Q503','C601','R607','R610','R1802']
    refs+=[f'C{k}' for k in range(502,518) if k!=503]
    refs+=[f'R{k}' for k in range(510,529) if k!=523]
    for ref in refs:
        order=ORDER.get(ref,range(1,50) if ref=='U501' else (1,2))
        for pin,old in enumerate(order,1):
            r=base[ref,old];net=r['Net']
            action='single polymer reservoir' if ref=='C502' else 'match'
            if ref in ORDER:
                action='physical pin order'
            if ref=='U501' and pin in CH2:
                action='disabled channel';net=CH2[pin]
            if ref=='R526' and pin==2:
                action='reference changed';net='AGND'
            if net=='NC':
                assert ref=='U501' and pin in (3,5,7,15,16,17,21,32)
                net=f"unconnected-(U501-{r['Function']}-Pad{pin})"
                action='intentional NC'
            audit[ref,str(pin)]=(net,r['Sheet'],old,r['Function'],r['Net'],action)
    for items,action in [(ADDED,'local component'),(BOUNDARY,'interface')]:
        for ref,nets in items.items():
            for pin,net in enumerate(nets.split(),1):
                audit[ref,str(pin)]=(net,'','','','',action)
    return audit

def expected():
    return {key:data[0] for key,data in audit_map().items()}

def run():
    audit=audit_map()
    target={key:data[0] for key,data in audit.items()}
    assert len(target)==195
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        def check(*args):
            subprocess.run(['kicad-cli','sch',*args,'Power.kicad_sch'],cwd=HERE,
                           stdout=subprocess.DEVNULL,check=True)
        check('erc','--severity-all','--exit-code-violations','--format','json','-o',d/'erc.json')
        report=json.loads((d/'erc.json').read_text())
        assert all(not s['violations'] for s in report['sheets'])
        check('export','netlist','--format','kicadxml','-o',d/'power.xml')
        tree=ET.parse(d/'power.xml')
    data={}
    for net in tree.findall('nets/net'):
        for node in net.findall('node'):
            k=node.get('ref'),node.get('pin')
            assert k not in data,k
            data[k]=(net.get('name').lstrip('/'),node.get('pinfunction',''),node.get('pintype'))
    actual={k:t[0] for k,t in data.items()}
    assert target==actual,set(actual.items())^set(target.items())
    assert sum(k[0]=='U501' for k in audit)==49
    for k,(net,role,kind) in data.items():
        if k[0] in ('U501','Q502','Q503','D502','D503','D504','D511'):
            assert role==audit[k][3],(k,role,audit[k][3])
        if k[0] in ('D512','D513','Q570'):
            assert role==('GSD' if k[0]=='Q570' else 'KA')[int(k[1])-1],k
        assert ('no_connect' in kind)==net.startswith('unconnected-'),k
    # Grounding the unused current source is intentional per SNVSAQ6D figure 8-26.
    assert data['U501','38']==('AGND','IOUT2','passive')
    assert data['U501','49']==('PGND','EP','passive')
    assert data['U501','20'][0]=='LO1' and data['U501','22'][0]=='HO1'
    assert {k for k,v in actual.items() if v=='LO1'}=={('U501','20'),('R512','1')}
    assert {k for k,v in actual.items() if v=='HO1'}=={('U501','22'),('R513','1')}
    # A discrete 0-ohm star is the sole component joining the two return nets.
    parts={n.get('ref'):n for n in tree.findall('components/comp')}
    assert set(parts)=={k[0] for k in target}|{'H551','H552'}
    assert {r for r in parts if {'AGND','PGND'}<={n for (ref,p),n in actual.items() if r==ref}}=={'U501','R529'}
    assert 'C503' not in parts
    assert parts['C502'].findtext('value')=='APL90A821LH080'
    assert parts['C502'].findtext('footprint')=='PowerCard:CP_APL90_LH_Formed_P10'
    assert (actual['C502','1'],actual['C502','2'])==('HV_LOCAL','PGND')
    assert parts['R529'].findtext('value')=='0R'
    for ref in ('Q502','Q503','D503','D504'):
        assert parts[ref].findtext('footprint')=='PowerCard:TO-220-3_Horizontal_TabUp_D140',ref
    circuit=json.loads((HERE.parent/'boost/circuit.json').read_text())['parts']
    assert len(circuit)==60
    for part in circuit:
        ref=part['ref']
        assert parts[ref].findtext('value')==part['value'],ref
        assert parts[ref].findtext('footprint')==part['fp'],ref
        for i,net in enumerate(part['pins'],1):
            value=actual[ref,str(i)]
            if net is None:assert value.startswith('unconnected-')
            else:assert net==value,(ref,i,net,value)
    with (HERE/'CapturePins.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('ref pin function electrical_type net prior_sheet prior_pin prior_function prior_net treatment release'.split())
        for ref,pin in sorted(data,key=lambda k:(k[0]!='U501',k[0],int(k[1]))):
            net,role,kind=data[ref,pin]
            w.writerow([ref,pin,role,kind,net,*audit[ref,pin][1:],'HOLD'])
    print(f"Power schematic   /   {len(parts)} parts   /   {len(data)} pins   /   {len(circuit)} additions   /   ERC clear")

if __name__=='__main__':run()
