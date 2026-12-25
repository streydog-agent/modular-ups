"""Independently inspect KiCad XML, ERC output, DNP properties and critical terminals."""
from pathlib import Path
from xml.etree import ElementTree as ET
import csv,os,collections
os.chdir(Path(__file__).resolve().parents[1])
def rows(p):
    with open(p,newline='') as f:return list(csv.DictReader(f))
def check(flag,*msg):
    if not flag: raise ValueError(msg)
pop={r['Ref']:r for r in rows('electrical/population.csv')}
intended={(p['Ref'],p['Pin']):p for p in rows('electrical/intended_nets.csv')}
report=['# Connectivity audit • Rev D','','Reproduced with KiCad XML netlists from both project roots. These checks cover schematic topology and population fields. They cannot verify analog behavior, contact opening or safe isolation.','']
jacks=rows('electrical/fixtures/connector_schedule.csv')
for project,column in [('Battery_D','Schematic'),('Instrument_D','Instrument')]:
    doc=ET.parse('verification/net_'+project+'.xml')
    parts={c.get('ref'):c for c in doc.findall('components/comp')}
    check(set(parts)==set(pop),'component population',set(parts)^set(pop))
    bom=rows('electrical/'+project+'-review.csv')
    dnp={k for k,c in parts.items() if c.find("property[@name='dnp']") is not None}
    check(dnp=={k for k,r in pop.items() if r[column]=='omit'}=={r['Ref'] for r in bom if r['DNP']=='DNP'},'DNP conflict')
    check(all(c.find("property[@name='exclude_from_board']") is not None for c in parts.values()),'fab hold')
    check({'JP401','JP601','JP602'}<=dnp,'link closed')
    if column=='Instrument':
        check(all(r in dnp for r,v in pop.items() if v['Sheet'] in ('H01','M05','H02','H03','H04','S01','S02','S03','S04','S05','S06')),'stage active')
        check(not dnp.intersection({'R8925','R8926','R8924'}),'fixture lockout missing')
        check({'K8101','K8104','Q401','Q402','K401','K402','U8107','U8105'}<=dnp,'battery or starter path')
    actual={};full={};hist=collections.defaultdict(set);ncs=0
    for net in doc.findall('nets/net'):
        name=net.get('name');leaf=name.split('/')[-1];nodes=net.findall('node')
        nc=name.startswith('unconnected-')
        if nc:
            check(len(nodes)==1 and 'no_connect' in nodes[0].get('pintype'),'implicit NC',name)
            ncs+=1
        else:check(len(nodes)>=2,'single-ended',name)
        for node in nodes:
            k=(node.get('ref'),node.get('pin'))
            check(k not in actual and k in intended,'unexpected or duplicated pin',k)
            actual[k]='NC' if nc else leaf;full[k]=name
            want=intended[k]
            alias=leaf
            if name.startswith('/M02') and not nc:alias=want['Sheet']+'_'+leaf
            check((nc and want['Net']=='NC') or (not nc and alias==want['Net']),'terminal mismatch',k,want['Net'],alias)
            if not nc:hist[want['Net']].add(name)
    check(set(actual)==set(intended),'missing terminals',set(intended)-set(actual))
    check(all(len(a)==1 for a in hist.values()),'fragmented net')
    check(len(hist)==len({next(iter(v)) for v in hist.values()}),'unexpected cross-connection')
    def pin(ref,num):return actual[ref,str(num)]
    def require(ref,d):
        for p,n in d.items():check(pin(ref,p)==n,'critical pin',ref,p,n,pin(ref,p))
    require('U203',{11:'K_P',10:'J_P',4:'ISO_GND',5:'ISO_GND',3:'ISO_GND',8:'NC',9:'NC'})
    require('U903',{11:'J_N',10:'K_N',4:'ISO_GND',5:'ISO_GND',3:'ISO_GND',8:'NC',9:'NC'})
    islands={full[ref,str(p)] for ref,p in [('U203',4),('U903',4),('U401',13),('J1051','P4'),('J1051','P2')]}
    check(len(islands)==5,'domain collision')
    require('U401',{1:'DG',2:'MID',3:'NC',4:'UV',5:'OV',6:'EN_FRONT',12:'FLT_N',13:'PGND',14:'HG_DRV',15:'MID',16:'PGND',18:'SH_C',19:'SNS_LO',20:'CS_P',22:'VS',24:'SH_C',25:'NC'})
    require('R402',{1:'SNS_HI',2:'CS_P'})
    require('U307',{8:'SNS_HI',1:'SNS_LO',4:'AGND',2:'AGND',3:'REF025',7:'REF025'})
    require('JP401',{1:'LV_IN',2:'BOOST_IN'})
    require('JP601',{1:'FRONT_DRV',2:'EN_FRONT'})
    require('JP602',{1:'PWM_DRV',2:'EN_PWM'})
    require('R8925',{1:'EN_PWM',2:'PGND'})
    require('R8926',{1:'EN_FRONT',2:'PGND'})
    require('D501',{1:'PGND',2:'LV_FAST'})
    require('D503',{1:'LEG_H',2:'HV_LOCAL'})
    require('D504',{1:'HV_LOCAL',2:'OUT_AN'})
    check(all(n!='LEG_H' for (r,p),n in actual.items() if r.startswith('C')),'storage on LEG_H')
    require('J107',{**{'P'+str(n):'NC' for n in range(1,5)},**{'S'+str(n):'NC' for n in (3,4,5,6,11,12)}})
    ends={r for (r,p),n in actual.items() if r.startswith('R') and n=='CANH'}
    check(ends=={'R1201','R1301'} and all(pin(r,2)=='CANL' and parts[r].findtext('value')=='120R' for r in ends),'CAN termination')
    for a in jacks:require(a['Reference'],{a['Logical_pin']:a['KiCad_net']})
    check(len(jacks)==115,'connector scope')
    check('Errors 0  Warnings 0' in Path('verification/kicad_'+project+'.rpt').read_text(),'ERC failed')
    report.extend(['## '+project,'',f'- {len(parts)} design references, {len(dnp)} omitted, {len(actual)} checked pin identities, {ncs} explicit no-connects and {len(hist)} connected nets.','- ERC returned zero errors and zero warnings. Every symbol is excluded from board transfer. No ordering authorization.','- Net identities and DNP flags agree with the source declarations and exported BOM. All 115 field connector contacts agree with the schedule.','- Checked both ADC polarities, five distinct return nodes, U401 RTN and SW, breaker sense pads, missing links, hard inhibits, diode polarity, absence of direct capacitors on LEG_H, end-only CAN resistors and empty cap contacts.',''])
report.extend(['## Interpretation','','The default project includes the design interfaces. The instrument project crosses out omitted symbols and keeps the two grounding straps. Both XML files retain DNP nodes because DNP is a population flag. They do not represent a conductive link. W1107 and the trunk links represent intended copper bonds, while NT301 represents the sole AGND star. Distinct node names on opposite sides of a link do not establish galvanic isolation.','','Most functional ports are passive logical pins. ERC does not prove driver strengths, timing, internal paths, logic truth tables, sourcing, package numbering, creepage or safe interruption. This comparison also cannot catch errors shared by the specification and generated topology. Independent checks remain open under V01–V38.'])
Path('verification/net_audit.md').write_text('\n'.join(report)+'\n')
print('\n'.join(report[:8]))

