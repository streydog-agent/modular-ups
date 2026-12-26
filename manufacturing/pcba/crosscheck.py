"""Joint evidence from physical lands, purchasing records and I1 logical ports."""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from boards import ATLAS, BOARDS, HERE, SRC, OUT, table, write, copper


def stack(n):
    review = []
    text = (SRC/BOARDS[n][1]/(n+'.kicad_pcb')).read_text()
    if n=='Tail':
        layers = [('F.Mask','mask','0.01'),('F.Cu','copper','0.035'),('dielectric 1','FR4','1.510'),
                  ('B.Cu','copper','0.035'),('B.Mask','mask','0.01')]
        basis = 'KiCad 9.0.2 exporter default - no native layer thicknesses'
    elif n=='Carrier':
        layers = [('F.Cu','copper','0.070'),('dielectric 1','FR4','1.460'),('B.Cu','copper','0.070')]
        basis = 'interfaces/README nominal only - no native layer thicknesses'
    else:
        body = text.split('(stackup',1)[1].split('(copper_finish',1)[0]
        layers = re.findall(r'\(layer "([^"]+)"\s+\(type "([^"]+)"\)\s+\(thickness ([\d.]+)\)',body)
        basis = 'CAD nominal'
    assert [name for name,kind,d in layers if kind=='copper']==copper(n)
    height = 0
    for i,(layer,kind,value) in enumerate(layers,1):
        end = round(height+float(value),6)
        review.append((n,i,layer,kind,height,end,value,basis,'HOLD'))
        height = end
    assert height==(1.62 if n=='ClockHead' else 1.60),(n,height)
    return review


def remove_jobs():
    # The generated sidecar uses wrong layer numbers on inner copper (9.0.2).
    wrong = []
    for n in BOARDS:
        job = OUT/n/'cam'/f'{n}-job.gbrjob'
        if not job.exists():
            continue
        plotted = {v['file']:v['X2_function'] for v in table(OUT/n/'Plots.csv')}
        for sidecar in json.loads(job.read_text())['FilesAttributes']:
            file = sidecar['Path']
            if sidecar['FileFunction'].startswith('Copper,') and sidecar['FileFunction']!=plotted[file]:
                wrong.append([n,file,sidecar['FileFunction'],plotted[file],'exclude generated job','HOLD'])
        job.unlink()
    if wrong:
        assert len(wrong)==12
        write(HERE/'Sidecar.csv','board file discarded_job_function verified_X2_function action release',wrong)


def check_signals(data):
    key = {(n,r,p[0]):p[1].lstrip('/') for n,b in data.items() for r,v in b['items'].items() for p in v['pads'] if p[0]}
    off = {(p['Assembly'],p['Ref'],p['Pin']):p['Net'] for p in table(SRC/'interfaces/Pins.csv')}
    labels = defaultdict(list)
    for r in table(SRC/'interfaces/Terminals.csv'):
        loc = (r['Board'],r['Ref'],r['Pin'])
        assert key[loc]==r['PCB_net']
        if r['Net']!=r['PCB_net']:
            assert loc==('ClockHead','J3804','1') and r['Net']=='HEAD_3V3'
        labels[loc[:2]].append(r['Pin']+' · '+r['Partition']+' / '+r['Net'])
    assert sum(map(len,labels.values()))==188
    for (n,r),ports in labels.items():
        data[n]['items'][r]['ports'] = ports
    checks = []
    for r in table(SRC/'interfaces/Bindings.csv'):
        if r['Scope'] not in ('N3','station','head'):
            continue
        for end in ('From','To'):
            name = r[end]
            if name.startswith('Control TP'):
                name = name.replace(' ','.')+'.1'
            loc = tuple(name.split('.')[-3:])
            if loc not in key:
                continue
            result = 'OK' if key[loc]==r['Net'] else 'clock alias' if r['ID']=='B0014' else 'LABEL REVIEW'
            checks.append([r['ID'],end,name,key[loc],r['Net'],result,'HOLD'])
            if loc[0]=='Tail':
                data['Tail']['items'][loc[1]].setdefault('ports',[]).append(f"{loc[2]} · {r['ID']} / {r['Net']} · {result}")
    assert [c[0] for c in checks if c[5]!='OK']==['B0014','B0236','B0240']
    for n,r,pin,net in [('Power','J554',1,'PGND'),('Power','C502',1,'CAP_P'),('Power','C502',2,'PGND'),
                        ('Power','R580',1,'HV_LOCAL'),('Power','R580',4,'CAP_P'),('Control','Q561',5,'BOOST_IN'),
                        ('Control','Q562',5,'LV_FAST'),('Control','R501',2,'CSB1'),('Control','R501',3,'CSA1')]:
        assert key[n,r,str(pin)]==net
    for part,pin,net in [('J104','2','TEE_N'),('K90011','1','PGND'),('K90011','2','TEE_N')]:
        assert off['Disconnect',part,pin]==net
    for pin in range(1,9):
        actual = key['Carrier','U2501',str(pin)]
        assert ('-' if actual.startswith('unconnected-') else actual)==off['Carrier','U2501',str(pin)]
    chains = []
    for i,ch in enumerate('AB'):
        for j,(driver,out) in enumerate([('LOAD','CUT'),('AC','PERMIT')]):
            signal = out+'_'+ch
            gate,link,pull,port,logic = [f'{prefix}{base+step*i+j}' for prefix,base,step in
                                         [('U',3109,100),('R',3120,100),('R',3130,100),('J',3111-j,1),('U',90040,18)]]
            assert key['Supervisor',gate,'4']==key['Supervisor',link,'1']==driver+'_'+ch
            assert key['Supervisor',link,'2']==key['Supervisor',pull,'1']==key['Supervisor',port,str(2+j)]==signal
            assert key['Supervisor',pull,'2']=='HEAD_RET'
            assert off['Panel',port,str(2+j)]==off['Guardian',logic,'1']==signal
            assert data['Supervisor']['items'][link]['status']=='DNP'
            assert data['Supervisor']['items'][pull]['status']=='FIT'
            chains.append((ch,gate+'.4',driver+'_'+ch,link,'OPEN',signal,pull,'HEAD_RET',port+'.'+str(2+j),
                           logic+'.1',logic+'.4',off['Guardian',logic,'4'],'HOLD'))
    return checks,chains


def purchase(data):
    # Compare body families to common manufacturer order-code fields. Unmapped parts need manual review.
    fields = {'RC0603':'0603','RC1206':'1206','GRM188':'0603','GRM21B':'0805','TNPW0805':'0805',
              'BLM18':'0603','ASE-':'3.2x2.5mm','WSK2512':'WSK2512','STM32G474RE':'LQFP-64',
              '74HC390D':'SOIC-16','ISO1450DW':'SOIC-16W','AP63200WU':'TSOT-23-6','LM5170QPHP':'PHP0048',
              'SQJQ112E':'LFPAK88','BSC035N10':'TDSON-8','LCMXO2-1200HC-6SG32':'QFN-32',
              'STPS30100ST':'TO-220','CSD19536KCS':'TO-220','MCP3204-BI/SL':'SOIC-14',
              'APL90A821LH080':'CP_APL90','iQE48017A120V':'Quarter','TPS3700DDC':'SOT-23-6'}
    codes = {'DWVR':'SOIC-8','DWR':'SOIC-16W','DGKR':'DGK0008|VSSOP-8','DDFR':'DDF0008',
             'DCUR':'DCU0008|VSSOP-8','DBVR':'SOT-23','DCKR':'SOT-3','PWR':'TSSOP','PW':'TSSOP'}
    warnings = {'U505':'Missing I in captured order code - compare INA241A4IDDFR in guard study',
                'U633':'Missing package suffix - compare DBV pin map',
                'R501':'Fails 2 W requirement - package and thermal redesign',
                'C502':'Catalog pitch corners fail - form approval and yield unresolved',
                'R580':'Mounted impedance and hot rating unverified',
                'U8103':'Verify SHDN polarity against EN alias',
                'U1802':'Verify SG32 exposed pad and ring against manufacturer drawing'}
    rows = []
    for n,scene in data.items():
        for r,item in scene['items'].items():
            if item['status']!='FIT':
                continue
            code = item['mpn']
            package = next((v for k,v in fields.items() if code.startswith(k)),None)
            if not package:
                package = next((v for k,v in codes.items() if code.endswith(k)),None)
            if package:
                assert re.search(package,item['fp']),(r,code,package,item['fp'])
            err = warnings.get(r,'')
            if r in ('U2120','U2121','U2122'):
                err = 'Check INA241A3IDGKR suffix and grounded pin 4 despite NC label'
            if code=='TPS3700DDCR':
                err = 'Compare DDC drawing with generic SOT-23-6 land dimensions'
            if not code:
                err = 'No candidate order code'
            if not err:
                err = 'Verify exact order suffix, pinout and tolerances'
            rows.append([n,r,code,item['fp'],package or '',len({p[0] for p in item['pads'] if p[0]}),err,'HOLD'])
    return rows


def review(data):
    checks,chains = check_signals(data)
    write(HERE/'Bindings.csv','binding end location CAD I1 result release',checks)
    write(HERE/'Cut.csv','lane drive_pin before link state after pulldown return terminal guardian_in guardian_out output release',chains)
    write(HERE/'Packages.csv','board ref candidate footprint family_check numbered_pins task release',purchase(data))
    write(HERE/'Stack.csv','board index layer kind start_mm end_mm thick_mm basis release',[r for n in BOARDS for r in stack(n)])
    remove_jobs()
    for n in BOARDS:
        tmp = OUT/n/'tmp.csv'
        if tmp.exists():
            tmp.unlink()
    (ATLAS/'data.js').write_text('const boards='+json.dumps(data,separators=(',',':'))+';\n')
