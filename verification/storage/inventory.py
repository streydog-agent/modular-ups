"""Normalize KiCad XML storage pins and calculate design screens per net pair."""
import csv
from collections import defaultdict
from math import log
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EL = ROOT/'electronics'


def rows(path):
    with path.open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def export(out):
    jobs = sorted(p.with_suffix('.kicad_sch') for p in EL.rglob('*.kicad_pro')
                  if p.with_suffix('.kicad_sch').is_file())
    assert len(set(p.stem for p in jobs)) == len(jobs)
    for p in jobs:
        subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml',
                        '-o', str(out/(p.stem+'.xml')), str(p)], check=True,
                       stdout=subprocess.DEVNULL)


KEYS = {
    'Bank': r'(?:[FKR]21\d+|U90013|TP9001[1-6])',
    'Brake': r'[RUQF]50\d+',
    'Collector': r'(?:[FRK]2[145]\d+|Q9000[1-4]|TP9000[1-3]|D9000[12]|U9000[12]|R900(?:0[1-9]|10))',
    'Inverter': r'(?:INV90001|[FQDRUS]987\d+|K9000[24]|U9006[89]|J40[24]|J9000[12])',
    'Front': r'(?:K40[12]|R414|U40[578])',
    'Control': r'(?:R8221|R501|Q56[12]|JP401)',
    'Power': r'(?:R58[01]|[RCU]78\d+|J782[235678]|D50[34]|Q7801)',
    'Tee': r'(?:K90007|R90169|RD780[12])',
    'Disconnect': r'(?:K90012|R90203|F(?:H)?(?:501|1101)|K501|Q900(?:0[789]|10))',
    'SharedHead': r'(?:[RKQDUXT]91[01234]\d+|[RU]920\d+|J91005|K2501|F2501|R250[14]|R2101|F2101|R9682|R9730[0-3]|U97300|J97350|[RUSX]986\d+|[FRUQDX]98[89]\d+)',
    'SharedStation': r'(?:[RKUQJF]967\d|[RD]968\d|R969[01]|U9720[1-5]|U97320|R9770[01])',
}


def parse(location,links=False):
    parts = {(p['Assembly'],p['Ref']):int(p['Compact_qty'])
             for p in rows(EL/'interfaces/Parts.csv')}
    pop = {(p['Project'],p['Ref']):int(p['Compact_new'])
           for p in rows(EL/'distribution/Assembly/Population.csv')}
    # Count each physical station store once. Preserve the old Power/Control
    # and I1 pins at zero copies as an explicit counterexample to substitution.
    bridge = {}
    for row in (*rows(EL/'distribution/Assembly/BridgeDelta.csv'),
                *rows(EL/'distribution/Assembly/SenseDelta.csv')):
        if row['Input'] and row['Action'] in ('SUPERSEDE','RETUNE','DNP','PORT'):
            pop[row['Input'],row['Ref']] = 0
        if row['Action'] not in ('ALIAS','DNP'):
            count = 3 if row['Action']=='PORT' else int(row['Compact_qty'])
            bridge[row['Ref']] = count
            pop['SharedStation',row['Ref']] = count
    for xml in sorted(location.glob('*.xml')):
        sch = ET.parse(xml).getroot()
        nets = defaultdict(dict)
        for net in sch.findall('nets/net'):
            for node in net.findall('node'):
                nets[node.get('ref')][node.get('pin')] = net.get('name').lstrip('/')
        for comp in sorted(sch.findall('components/comp'), key=lambda p:p.get('ref')):
            ref = comp.get('ref')
            proj = xml.stem
            if links:
                if proj=='SharedStation' and ref in bridge:
                    pass
                elif proj not in KEYS or not re.fullmatch(KEYS[proj],ref):
                    continue
            elif not re.fullmatch(r'(C|L|FB)\d+',ref):
                continue
            qty = 3 if proj in {'Power','Control','SharedStation'} else 1
            qty = pop.get((proj,ref),parts.get((proj,ref),qty))
            if comp.find("property[@name='dnp']") is not None:
                qty = 0
            if links:
                connected = ' '.join(f'{k}={v}' for k,v in sorted(nets[ref].items()))
                yield dict(project=proj,ref=ref,copies=str(qty),value=comp.findtext('value'),
                           pins=connected)
                continue
            assert set(nets[ref]) == {'1','2'}, (proj,ref,nets[ref])
            yield dict(project=proj, ref=ref, copies=str(qty), value=comp.findtext('value'),
                       pin1=nets[ref]['1'], pin2=nets[ref]['2'])


def native():
    with TemporaryDirectory() as temp:
        export(Path(temp))
        return list(parse(Path(temp))), list(parse(Path(temp),links=True))


def decode(part):
    """Units in uF and uH. Leave unknowns visible. C91001/3 are grouped symbols."""
    p, ref, value = part['project'],part['ref'],part['value']
    if ref.startswith('FB'):
        return 'bead',1,None,None,None
    if ref.startswith('L'):
        nominal = {'L501':10.,'L502':10.,'L91701':4.7}.get(ref)
        upper = 11. if ref in ('L501','L502') else None
        return 'L',1,nominal,None,upper
    if p == 'SharedStation' and ref in ('C552','C553','C554','C555'):
        assert value=='56u 80V'
        return 'GYC',1,56.,56*.8*.70,56*1.2*1.30
    if p in ('Power','SharedStation') and ref=='C502':
        return 'APL90',1,820.,820*.8*.85,820*1.2*1.15
    if p == 'Bank':
        assert value == '6800u 80V'
        return 'LLS',1,6800.,6800*.8*.8,6800*1.2*1.2
    if p == 'SharedHead' and ref in ('C91001','C91003'):
        n,c = (4,180) if ref=='C91001' else (2,1200)
        assert value.startswith(f'{n} × {c}u')
        return 'FS',n,c,c*.8*.75,c*1.2*1.25
    m = re.match(r'(\d+)([unp])(\d*)',value)
    if m is None:
        return 'unresolved',1,None,None,None
    v = float(m[1]+'.'+m[3])*{'u':1.,'n':.001,'p':1e-6}[m[2]]
    if p in ('SharedHead','SharedStation') and ref in ('C9690','C9691','C97302'):
        assert 'C0G' in value
        return 'C0G_trial',1,v,v*.94,v*1.06
    if p=='SharedStation' and 'C0G' in value:
        return 'C0G_trial',1,v,v*.90,v*1.10
    if p in ('SharedHead','Inverter') and ref.startswith(('C91','C986','C987','C988')) and 'C0G' in value:
        return 'C0G_trial',1,v,v*.90,v*1.10
    return 'ceramic_trial',1,v,0.,v*1.20*1.15


def stress(pair):
    p,a,b = pair
    if p=='SharedStation':
        if b == 'SensePeak/LOW5' or a.startswith('SensePeak/'):
            # Open shunt, shorted tail or lost floating supply. No withstand credit.
            return 52.5
        if a in ('F_OVP5_A','F_OVP5_B','OVP5_A','OVP5_B','BridgeStores/CAP_P',
                 'BridgeCore/CSA_PROT','BridgeCore/CSA2_PROT'):
            return 52.5  # rail cross-feed or an open Kelvin/shunt leg, no withstand credit
        if a.startswith(('BR_LOW_','BR_COMP','BridgeCore/COMP_X')) or a.endswith('/VDR'):
            return 13.
    if p=='Inverter' and a not in ('FABST','FBBST'):
        return 13.0 if a=='MON_PLUS' else 5.5  # wrong legacy supply applied at J405, window not proved
    if p=='SharedHead' and (a.startswith('HeadIO/') or a in ('METER_3V3','MON_5V')):
        return 6.  # one failed-low reference, monitor or op amp. No overvoltage rating implied
    if p=='SharedHead' and a=='CarrierFeed/R_BYPASS':
        assert b=='VIN_PRI'
        return 18.
    if p=='SharedHead' and a in ('CarrierFeed/HS_V','CarrierFeed/HS_D',
            'ColdSwitch/HOT_TIME','CarrierFeed/OC_TIME'):
        return 6.
    if p=='Bank' or a in ('HV_LOCAL','CAP_P','VIN_PRI','OUT_K','CarrierFeed/RUN_SW'):
        return 52.5
    if p=='SharedStation' and a in ('PORT_P','StartTap/TAP_F','StartTap/TAP_OUT'):
        return 31.5 if a=='PORT_P' else 52.5
    if a=='START_P' or a in ('BOOST_IN','MID','VS','StartTap/DIR_P','StartTap/CATH',
                              'StartTap/BIAS_IN','ColdSwitch/LINEAR_IN'):
        return 31.5
    if a in ('HG','CSA_PROT','CSB_PROT','CSA2_PROT','CSB2_PROT','BR_IN_P','POST_P',
             'TRIP_P','StartTap/RAMP9670','StartTap/RAMP9671'):
        return 52.5
    if a in ('CAP','FABST','FBBST','LOCBST','HB1','HB2','StartTap/CAP9670',
             'StartTap/CAP9671',
             'ColdSwitch/CP17','ColdSwitch/CN17','ColdSwitch/CB17',
             'CarrierFeed/RP17','CarrierFeed/RN17','CarrierFeed/RB17'):
        return 16.
    if a in ('CUT12_A','CUT12_B','SYS12','RUN12','BR12','BR12_HOLD','COIL12',
             'FanBias/COIL_RAW','RET10','V10_AUX','Rail10V5/VRAW','VCCA_D','TMR',
             'COMP_X','COMP_X2','COMP1','COMP2','CLK_DC','CLK_RAW'):
        return 13.
    return 6.


def compiled(parts):
    # Source names are kept distinct across sheets and repeated stations.
    # The same pair may be split by a cracked trace. Re-evaluate half-islands.
    groups = defaultdict(list)
    for part in parts:
        kind, n, nominal, low, high = decode(part)
        if int(part['copies']):
            key = part['project'],part['pin1'],part['pin2']
            groups[key].append((part,kind,n,nominal,low,high))
    for key, stores in sorted(groups.items()):
        p,a,b = key
        assert len({s[0]['copies'] for s in stores}) == 1
        copies = int(stores[0][0]['copies'])
        v = stress(key)
        uncertain = any(s[5] is None for s in stores)
        is_l = any(s[1] in ('L','bead') for s in stores)
        assert not is_l or len(stores)==1
        def total(field):
            return sum(s[2]*s[field] for s in stores if s[field] is not None)
        j = r = q = None
        if not uncertain:
            if is_l:
                j = .5*total(5)*1e-6*15**2
            else:
                q = v*total(5)*1e-6
                j = q*v/2
                r = 60/(total(5)*1e-6*log(v/.4))
        yield dict(project=p,pin1=a,pin2=b,refs=' '.join(s[0]['ref'] for s in stores),
                   copies=copies, elements_per_copy=sum(s[2] for s in stores),
                   type=' '.join(sorted(set(s[1] for s in stores))),
                   known_uF_or_uH=total(3) or None, credit_uF=None if is_l or uncertain else total(4),
                   max_uF_or_uH=None if uncertain else total(5),
                   trial_V=None if is_l else v, mC=None if q is None else q*1000,
                   per_copy_mJ=None if j is None else j*1000,
                   compact_mJ=None if j is None else copies*j*1000,
                   Rmax_60s_kohm=None if r is None else r/1000,
                   result='unknown' if uncertain else 'witness_required')


def tables(parts):
    assert sum(int(r['copies']) for r in parts if r['project']=='Bank')==6
    assert sum(int(r['copies']) for r in parts if r['ref']=='C502')==3
    assert all(r['copies']=='0' for r in parts if r['ref'] in ('C741','C751','C8202'))
    return {'Islands':compiled(parts)}
