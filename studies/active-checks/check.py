#!/usr/bin/env python3
"""Read-only preflight of the submitted tree. All generators run in a copy after preflight."""
from argparse import ArgumentParser
from collections import Counter
import csv
from decimal import Decimal
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
C = 'consolidation/'
REF = C+'review/'
R1 = C+'source-integration/'
PCB = 'manufacturing/pcba/'
WIRES = 'manufacturing/harnesses/Connections.csv'
KIT = 'compact-kit/'
FW = 'firmware/kit/'
MPN = 'APL90A821LH080'
LINKS = {
    'Control': set('JP602 R535 R546 R8405 R8408'.split()),
    'Supervisor': set('R2627 R2628 R3120 R3121 R3122 R3123 R3220 R3221 R3222 R3223'.split()),
    'Carrier': {'R2504'},
}
BOARDS = {'Control': ('R1',374,1037), 'Power': ('R1',137,324), 'Supervisor': ('R0',224,809),
          'ClockHead': ('S18-front',15,63), 'Carrier': ('I1',6,14), 'Tail': ('L3.2',9,18)}
LEADS = 'V10_AUX PGND UVLO_D EN_PWM NFAULT_D SYNCIN CMD_A AGND IOUT1 CSA1 CSB1 SYNCOUT FAST_TRIP'.split()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest_check(root):
    checked = {}
    def match(name, digest):
        path = root/name
        require(path.resolve().is_relative_to(root), name)
        if name not in checked:
            checked[name] = sha(path)
        require(checked[name] == digest, 'snapshot mismatch '+name)
    for manifest,count in ((HERE/'Reference.sha256',943),(root/'engineering/checksums.sha256',345)):
        lines = manifest.read_text().splitlines()
        require(len(lines)==count, str(manifest))
        for line in lines:
            digest, name = line.split('  ', 1)
            match(name, digest)
    for table in [PCB+'Inputs.csv',PCB+'Payload.csv','manufacturing/harnesses/Inputs.csv',
                  KIT+'Inputs.csv',FW+'Inputs.csv']:
        with (root/table).open() as stream:
            for row in csv.DictReader(stream):
                lower = {k.lower():v for k,v in row.items()}
                match(lower['path'], lower['sha256'])
    require(len(checked)==1468,'unexpected evidence coverage')
    return len(checked)


def native_index(path, raw):
    # Narrow reader of the emitted KiCad 9 syntax. Full verification uses KiCad.
    pins, sites, dnp = {}, {}, set()
    for section in raw.split('\n\t(footprint ')[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"',section)[1]
        require(ref not in sites, 'duplicate physical site '+ref)
        sites[ref] = re.search(r'\(property "Value" "([^"]*)"',section)[1]
        if '(attr smd dnp)' in section:
            dnp.add(ref)
        for pad in section.split('\n\t\t(pad "')[1:]:
            number = pad.split('"',1)[0]
            if not number:
                continue
            match = re.search(r'\(net \d+ "([^"]+)"\)',pad.split('\n\t\t)')[0])
            name = match[1].lstrip('/') if match else ''
            key = ref+'.'+number
            require(pins.setdefault(key,name)==name,'physical pad split '+key)
    require(dnp==(LINKS['Control'] if path.endswith('/Control.kicad_pcb') else set()), 'native DNP')
    if path.endswith('/Power.kicad_pcb'):
        require(sites.get('C502')==MPN and 'C503' not in sites,'native C502')
    return sites,pins


def preflight(root, edits=None):
    edits = edits or {}
    def rows(path):
        text = edits[path] if path in edits else (root/path).read_text()
        return list(csv.DictReader(io.StringIO(text)))

    def board_index(directory, sizes, top):
        data = rows(directory+'Index.csv')
        require(Counter(r['board'] for r in data) == {b:s[0] for b,s in sizes.items()}, 'footprint counts')
        require(len({(r['board'],r['reference']) for r in data})==len(data), 'duplicate footprint')
        require({(r['board'],r['reference']) for r in data if r['dnp']=='1'} ==
                {('Control',ref) for ref in LINKS['Control']}, 'open sites')
        require(all(r['release']=='HOLD' and r['reference']!='C503' for r in data), 'retired C503 or release')
        cap = [r for r in data if r['reference']=='C502' or r['value']==MPN]
        require(len(cap)==1 and (cap[0]['board'],cap[0]['reference'],cap[0]['value'],cap[0]['dnp'])==
                ('Power','C502',MPN,'0'), 'C502 part')
        pins = {}
        for row in data:
            for land in row['pins'].split():
                pin, net = land.split('=',1)
                if pin:
                    key = row['board'], row['reference']+'.'+pin
                    require(pins.setdefault(key,net.lstrip('/'))==net.lstrip('/'), 'split pad '+str(key))
        require(Counter(b for b,p in pins)=={b:s[1] for b,s in sizes.items()}, 'unique numbered pins')
        for r in rows(directory+'Nets.csv'):
            require(len(r['Pins'].split())==int(r['Count']) and
                    all(pins[r['PCB'],p]==r['Signal'].lstrip('/') for p in r['Pins'].split()), 'net '+r['Signal'])
        for ref in ['C502','C524']+['C'+str(i) for i in range(504,510)]:
            expect = top if ref=='C502' else 'HV_LOCAL'
            require((pins['Power',ref+'.1'],pins['Power',ref+'.2'])==(expect,'PGND'), ref+' polarity')
        for board,(count,_) in sizes.items():
            folder = (R1+board if directory==R1 else
                      C+{'Power':'power','Control':'limits/Control','Tail':'tail'}[board])
            name = folder+'/'+board+'.kicad_pcb'
            raw = edits[name] if name in edits else (root/name).read_text()
            sites,actual = native_index(name,raw)
            require(len(sites)==count and set(sites)=={r['reference'] for r in data if r['board']==board},
                    'physical references '+name)
            require(actual=={p:v for (b,p),v in pins.items() if b==board},'physical nets '+name)
        return pins

    old = board_index(REF, {'Control':(240,676),'Power':(82,195),'Tail':(9,18)}, 'HV_LOCAL')
    new = board_index(R1, {k:BOARDS[k][1:] for k in ('Control','Power')}, 'CAP_P')
    require((new['Power','R580.1'],new['Power','R580.4'])==('HV_LOCAL','CAP_P'), 'damping spine')
    for row in rows(REF+'Native.csv') + rows(R1+'Native.csv'):
        require(row['ERC']==row['DRC']==row['Unconnected']==row['Parity']=='0' and row['Release']=='HOLD','native')
    cap = [r for r in rows(REF+'Reservoir.csv') if r['reference']=='C502']
    require(len(cap)==5 and {r['configuration']:int(r['quantity']) for r in cap}==
            {'instrument only':0,'one source':1,'compact':3,'expanded example':14,'maximum chain study':16}
            and all(r['value']==MPN for r in cap), 'reference population')
    harness = rows(REF+'Harness.csv')
    require([r['Signal'] for r in harness]==LEADS,'lead list')
    spans = rows(WIRES)
    require(len(spans)==688 and len({r['Span'] for r in spans})==688 and
            all(r['Status']=='HOLD' for r in spans), '688 distinct spans')
    wired = {r['Span']:(r['Circuit'],r['From'],r['To']) for r in spans}
    for i,row in enumerate(harness):
        for board in ('Power','Control'):
            for pin in [row[board]+'.1'] + row[board+'Pins'].split():
                require(old[board,pin]==new[board,pin]==LEADS[i], 'lead '+LEADS[i])
        for s in ('S01','S02','S03'):
            require(wired[s+f'-B{i+1:04}']==(LEADS[i], s+'.Control.'+row['Control']+'.1',
                                              s+'.Power.'+row['Power']+'.1'), 'station lead '+s+' '+LEADS[i])
    for s in ('S01','S02','S03'):
        points = {
            'B0023':('POST_KP','SH-LF-02.R8400.2','Control.TP8401.1'),
            'B0024':('POST_KN','SH-LF-02.R8400.4','Control.TP8402.1'),
            'B0025':('OUT_KP','SH-LF-02.R502.2','Control.TP1203.1'),
            'B0026':('OUT_KN','SH-LF-02.R502.4','Control.TP1202.1'),
            'T09':('RAW_IN','K90008.2','SH-LF-02.R8400.1'),
            'T10':('BAT_RAW','SH-LF-02.R8400.3','Q401.2'),
            'T19':('PGND','Power.J554.1','K90011.1'),
            'T20':('TEE_N','K90011.2','J104.2'),
        }
        for tag,(signal,a,b) in points.items():
            require(wired[s+'-'+tag]==(signal,s+'.'+a,s+'.'+b), 'force or sense '+s+' '+tag)

    inv = rows(PCB+'Inventory.csv')
    require(len(inv)==6 and {r['board']:(r['rev'],int(r['footprints']),int(r['pins'])) for r in inv}==BOARDS,
            'six board revisions')
    for b,(rev,count,n) in BOARDS.items():
        base = PCB+'HOLD/'+b+'/'
        pads = rows(base+'Pads.csv')
        saved = {(p['ref']+'.'+p['pin'],p['net'].lstrip('/')) for p in pads if p['pin']}
        require(len(saved)==n, 'CAM pins '+b)
        if b in ('Power','Control'):
            require(saved=={(p,v) for (board,p),v in new.items() if board==b}, 'CAM net '+b)
        assy = rows(base+'Assembly.csv')
        require(len(assy)==count and all(r['revision']==rev and r['release']=='HOLD' for r in assy),'assembly '+b)
        require({r['reference'] for r in assy if r['status']=='DNP'}==LINKS.get(b,set()),'assembly links '+b)
        if b=='Power':
            require([(r['reference'],r['value'],r['status'],r['single_review'],r['compact_review'],
                      r['instrument_review'],r['expansion_active']) for r in assy if r['reference'] in ('C502','C503')]
                    ==[('C502',MPN,'FIT','1','3','0','0')], 'assembly capacitor')
    opens = rows(PCB+'OpenLinks.csv')
    require(len(opens)==32 and {(r['board'],r['ref'],r['pad'],r['held_paste']) for r in opens}==
            {(b,r,p,'0') for b,refs in LINKS.items() for r in refs for p in '12'}, 'paste omissions')

    poses = rows(REF+'Kit.csv')
    require(len(poses)==2 and {p['state'] for p in poses}=={'Packed','Deployed'}, 'reference poses')
    for p in poses:
        require((p['routed_boards'],p['overlaps'],p['reload'],p['release'])==('8','0','PASS','HOLD'), 'saved pose')
        trial = rows(KIT+p['state']+'Audit.csv')
        require(len(trial)==1 and (trial[0]['pose'],trial[0]['hits'],trial[0]['boards'],trial[0]['release'])==
                (p['state'],'0','10','HOLD'), 'K01 pose')
        if p['state']=='Packed':
            w,d,h = [Decimal(p[x+'_mm']) for x in ('width','depth','height')]
            require(w*d*h==Decimal('19834752') and [Decimal(trial[0][x]) for x in ('width','depth','height')]
                    ==[w,d,h], 'packed geometry')
            for r in rows(REF+'Case.csv'):
                x = Decimal(r['growth_per_dimension_mm'])
                v = (w+x)*(d+x)*(h+x)/1000000
                require(Decimal(r['liters'])==v and r['under_20L']==str(v<20),'stale case')
    for path,peak in ((REF+'ClockSweep.csv',4.975),(C+'head/Sweep.csv',5.0125)):
        sweep = rows(path)
        require(len(sweep)==216 and max(float(x['span_ns']) for x in sweep if x['stations']=='3')==peak, 'head '+path)
    devices = rows(FW+'Devices.csv')
    require(len(devices)==7 and {r['article']+':'+r['device']+':'+r['slot'] for r in devices} ==
            {'Head:U2202:-'}|{f'S{i+1}:{device}:{i}' for device in ('U701','U1802') for i in range(3)},'device slots')
    for r in devices:
        f = r['program_or_source']
        require(f.startswith(r['device']+'-HOLD-') if r['device']!='U1802' else f=='phase_hold.v','firmware role')
        require(r['approved_stage']=='NONE' and r['authorized_W']=='0' and sha(root/FW/f)==r['sha256'],'firmware ID')


def attacks(root):
    cases = [
        (C+'power/Power.kicad_pcb','"Value" "'+MPN+'"','"Value" "WRONG"','native C502'),
        (R1+'Control/Control.kicad_pcb','(attr smd dnp)','(attr smd)','native DNP'),
        (REF+'Index.csv',MPN,'WRONG','C502 part'),
        (REF+'Harness.csv','CSA1,J567,J579','CSA1,J566,J579','lead CSA1'),
        (REF+'Index.csv','1=PWM_DRV 2=EN_PWM,1,HOLD','1=PWM_DRV 2=EN_PWM,0,HOLD','open sites'),
        (REF+'Case.csv','19.834752','19.734752','stale case'),
        (REF+'Kit.csv',',0,8,PASS,HOLD',',1,8,PASS,HOLD','saved pose'),
        (KIT+'PackedAudit.csv',',0,314.0',',1,314.0','K01 pose'),
        (R1+'Index.csv','1=/CAP_P 2=/PGND','1=/HV_LOCAL 2=/PGND','net CAP_P'),
        (WIRES,'S02.Power.J579.1','S02.Power.J580.1','station lead S02 CSA1'),
        (WIRES,'S03.Control.TP1203.1','S03.Control.TP1202.1','force or sense S03 B0025'),
        (WIRES,'S01.K90011.2,S01.J104.2','S01.Power.J554.1,S01.J104.2','force or sense S01 T20'),
        (PCB+'OpenLinks.csv',',1,0,HOLD',',1,1,HOLD','paste omissions'),
        (FW+'Devices.csv','U701-HOLD','U2202-HOLD','firmware role'),
    ]
    for path,before,after,reason in cases:
        t = (root/path).read_text()
        require(before in t, 'missing challenge '+reason)
        try:
            preflight(root,{path:t.replace(before,after,1)})
        except ValueError as exc:
            require(str(exc)==reason, 'incorrect rejection '+str(exc))
            print('REJECT',path,reason)
        else:
            raise RuntimeError('missed '+reason)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--full',action='store_true',help='rebuild the reference design')
    parser.add_argument('--kit',action='store_true',help='replay the successor kit checks')
    parser.add_argument('--mismatches',type=Path,help='save unexpected rebuild outputs in a new external directory')
    args = parser.parse_args()
    if args.mismatches:
        args.mismatches=args.mismatches.resolve()
        if not args.full or args.mismatches.is_relative_to(ROOT) or args.mismatches.exists():
            parser.error('--mismatches needs --full and a new directory outside the checkout')
    require(__debug__,'disable Python optimization')
    preflight(ROOT)
    print('Matched',digest_check(ROOT),'input and evidence files')
    attacks(ROOT)
    print('PASS reference, R1 and K01 preflight. No authority.',flush=True)
    for target in (['rebuild'] if args.full else []) + (['kit'] if args.kit else []):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()/'tree'
            home = Path(tmp).resolve()/'home'
            home.mkdir(mode=0o700)
            for name in ['analysis','boards','chain','compact','consolidation','engineering','firmware',
                         'housings','l31','l32','compact-kit','compact-atlas','manufacturing','electrical','mechanical','tdr','tools','studies','references','verification']:
                shutil.copytree(ROOT/name,work/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.kicad_prl'))
            preflight(work)
            digest_check(work)
            env = dict(os.environ,HOME=str(home),ACTIVE_REBUILD=str(work),XDG_CACHE_HOME=str(home),
                       XDG_CONFIG_HOME=str(home),XDG_DATA_HOME=str(home),XDG_RUNTIME_DIR=str(home))
            subprocess.run(['bash',str(HERE/(target+'.sh'))],cwd=work,env=env,check=True)
            if target=='rebuild':
                from compare import compare
                compare(ROOT,work,args.mismatches)
            else:
                preflight(work)
                digest_check(work)
            digest_check(ROOT)
            print('PASS scratch',target,'and original snapshot retained. HOLD.')

if __name__=='__main__':
    main()
