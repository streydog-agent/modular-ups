#!/usr/bin/python3
"""Read the exported design independently. Fail closed on an omitted inhibit or foreign return."""
from pathlib import Path
import csv,os,json,subprocess,tempfile,re,itertools,collections,xml.etree.ElementTree as ET
import pcbnew as k
D=Path(__file__).resolve().parent;os.chdir(D)
ROOT=D.parents[1];A=ROOT/'studies/controller-architecture'
def rows(path):return list(csv.DictReader(Path(path).open()))
def write(path,head,data):
    with Path(path).open('w') as f:
        out=csv.writer(f,lineterminator='\n');out.writerow(head.split());out.writerows(data)
def normalize(n):return '-' if n.startswith('unconnected-') else n.lstrip('/')
def run(*args):subprocess.run(args,check=True)
def audit():
    tests=[]
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)/'report.json'
        for typ,cmd,native,args in [('sch','erc','Supervisor.kicad_sch',[]),('pcb','drc','Supervisor.kicad_pcb',['--all-track-errors','--schematic-parity'])]:
            run('kicad-cli',typ,cmd,'--severity-all','--format','json','-o',str(out),*args,native)
            report=json.loads(out.read_text())
            findings=report['violations']+report['schematic_parity']+report['unconnected_items'] if typ=='pcb' else [v for s in report['sheets'] for v in s['violations']]
            assert not findings,findings
            tests.append([cmd+' all severities'+(' and parity' if typ=='pcb' else ''),report['kicad_version'],'0 issues'])
        run('kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(out),'Supervisor.kicad_sch')
        xml=ET.parse(out)
    nodes={(node.get('ref'),int(node.get('pin'))):(normalize(net.get('name')),node.get('pinfunction')) for net in xml.findall('./nets/net') for node in net.findall('node')}
    expected={(p['reference'],int(p['pin'])):(p['net'],p['function']) for p in rows('Pins.csv')}
    assert nodes==expected
    bom={p['Reference']:p for p in rows('Parts.csv')}
    b=k.LoadBoard(str(D/'Supervisor.kicad_pcb'))
    pcb={f.GetReference():f for f in b.GetFootprints()}
    assert set(pcb)==set(bom)=={x.get('ref') for x in xml.findall('./components/comp')}
    inhibits={'R2627','R2628',*[f'R{m+i}' for m in [3120,3220] for i in range(4)]}
    assert {r for r,f in pcb.items() if f.IsDNP()}==inhibits
    assert {x.get('ref') for x in xml.findall('./components/comp') if x.find('./property[@name="dnp"]') is not None}==inhibits
    assert all({r for r,p in bom.items() if p[v]=='DNP'}==inhibits for v in ['Compact','Expansion','Instrument'])
    with tempfile.TemporaryDirectory() as td:
        pos=Path(td)/'review.csv'
        run('kicad-cli','pcb','export','pos','--format','csv','--units','mm','--exclude-dnp','--smd-only','-o',str(pos),'Supervisor.kicad_pcb')
        positions=rows(pos)
    assert {r['Ref'] for r in positions}=={r for r,p in bom.items() if p['Compact']=='FIT'}
    for r in positions:
        p=bom[r['Ref']]
        assert r['Side']=='top' and abs(float(r['PosX'])-100-float(p['KiCad_u']))<.0001
        assert abs(-float(r['PosY'])-50-float(p['KiCad_v']))<.0001
        assert (float(r['Rot'])-float(p['KiCad_deg']))%360==0
    tests.append(['Selected SMD positions',len(positions),'package origins and rotations agree with review population'])
    tests.append(['Physical inhibit sites',len(inhibits),'open in all three review populations'])
    pins={}
    domains=collections.defaultdict(set)
    def domain(x,y):
        if y<11:return 'RUN_R_A' if x<20 else 'RUN_R_B' if x>40 else 'AUX_R'
        if 16<y<80.5:return 'HEAD_RET'
        if y>85.5:return 'BUS_RET'
        raise ValueError((x,y))
    def point(p):return tuple(round(s-z,5) for s,z in zip(k.ToMM(p),(100,50)))
    ports={(r['reference'],int(r['pin'])):r for r in rows(A/'Ports.csv')}
    assert set(ports)=={q for q in nodes if q[0].startswith('J')}
    mounts=set()
    for ref,f in pcb.items():
        row=bom[ref]; assert f.GetValue()==row['Value'] and f.GetFPIDAsString()==row['Footprint']
        x,y=point(f.GetPosition())
        assert (x,y)==(float(row['KiCad_u']),float(row['KiCad_v']))
        for pad in f.Pads():
            if not pad.GetNumber():
                assert k.ToMM(pad.GetDrillSize().x)==2.4
                mounts.add((x,y));continue
            key=(ref,int(pad.GetNumber()))
            net=normalize(pad.GetNetname())
            pins[key]=(net,pad.GetPinFunction())
            u,v=point(pad.GetPosition());d=domain(u,v)
            if net!='-':domains[net].add(d)
            if key in ports:
                port=ports[key]
                assert (net,d,round(60-u,4),v)==(port['signal'],port['domain'],float(port['X_mm']),float(port['Y_mm'])),key
                assert k.F_Paste not in pad.GetLayerSet().Seq()
    assert mounts==set(itertools.product([3.,57.],[3.,109.]))
    assert pins==nodes
    tests.append(['XML and PCB pin bijection',len(nodes),'all labels, pin names and numbers agree'])
    tests.append(['Wiring land and fixture probes',len(ports),'all nets, XY and domains agree'])
    assert {n for n in domains if len(domains[n])>1}==set()
    lens=collections.Counter();vias=collections.Counter();layers=collections.defaultdict(set)
    for t in b.GetTracks():
        n=normalize(t.GetNetname())
        for xy in (t.GetStart(),t.GetEnd()):assert domain(*point(xy)) in domains[n],n
        if isinstance(t,k.PCB_VIA):vias[n]+=1
        else:
            assert k.ToMM(t.GetWidth())>=.125
            lens[n]+=k.ToMM(t.GetLength());layers[n].add(t.GetLayerName())
    assert len([z for z in b.Zones() if z.GetIsRuleArea()])==24
    assert len([z for z in b.Zones() if not z.GetIsRuleArea()])==10
    assert b.GetCopperLayerCount()==6
    tests.append(['Copper islands',len(set.union(*domains.values())),'24 all-layer split barriers and 10 planes'])
    write('Lengths.csv','Net Domain Track_mm Vias Signal_layers',((n,next(iter(d)),round(lens[n],4),vias[n],' '.join(sorted(layers[n])))for n,d in sorted(domains.items())))
    # Compare independent library data to the actual exported symbol.
    src=Path('/usr/share/kicad/symbols/MCU_ST_STM32G4.kicad_sym').read_text().split('(symbol "STM32G474R_B-C-E_Tx_1_1"')[1].split('(symbol "')[0]
    names={int(n):f for f,n in re.findall(r'\(name "(.+?)"\s.*?\(number "(\d+)"',src,re.S)}
    assert names=={i:pins['U2202',i][1] for i in range(1,65)}
    tests.append(['STM32G474RETx stock symbol',len(names),'all LQFP64 functions agree'])
    vectors={'ISO1042DWR':'VCC1 GND1 TXD NC RXD NC NC GND1 GND2 GND2 VCC2 CANL CANH NC GND2 VCC2',
             'ISO1410DWR':'VCC1 GND1 R RE_N DE D NC GND1 GND2 NC NC A B NC GND2 VCC2',
             'ISO7741DWR':'VCC1 GND1 INA INB INC OUTD EN1 GND1 GND2 EN2 IND OUTC OUTB OUTA GND2 VCC2',
             'ISO7720FDWVR':'VCC1 INA INB GND1 GND2 OUTB OUTA VCC2',
             'MCP3204-BI/SL':'CH0 CH1 CH2 CH3 NC NC DGND CS_N DIN DOUT CLK AGND VREF VDD',
             'INA241A3DGKR':'IN- GND REF2 NC OUT VS REF1 IN+',
             'TPS3808G33DBVR':'RESET_N GND MR_N CT SENSE VDD',
             'TPS7A2033PDBVR':'IN GND EN NC OUT',
             'TLV3202AIDGKR':'OUT1 IN1- IN1+ GND IN2+ IN2- OUT2 VCC',
             'SN74LVC1G123DCUR':'A B CLR_N GND Q CEXT RC VCC',
             'SN74LVC2G74DCUR':'CLK D Q_N GND Q CLR_N PRE_N VCC',
             'SN74LVC1G11DBVR':'A GND B Y VCC C',
             'SN74LVC1G97DBVR':'B GND A Y VCC C',
             'SN74LVC1G04DBVR':'NC A GND Y VCC'}
    for part,vec in vectors.items():
        for r in [ref for ref,q in bom.items() if q['MPN']==part]:
            assert [p for (t,i),(n,p) in sorted(pins.items()) if t==r]==vec.split(),r
    tests.append(['Package pin vectors',len(vectors),'matches independent pin transcriptions, supplier review pending'])
    def net(r,i):return pins[r,i][0]
    clock={int(p['pin']):normalize(p['net']) for p in rows('../head/FrontPads.csv') if p['ref']=='J3804'}
    assert clock=={1:'CLK3_H',2:'HEAD_RET',3:'CLK_RST'}
    assert [net('J2205',i) for i in [1,2,3]]==['HEAD_3V3',clock[2],clock[3]]
    assert net('U2207',2)=='NRST' and net('U2207',4)=='CLK_RST'
    tests.append(['ClockHead J3804',len(clock),'3.3 V alias, HEAD_RET and positive reset'])
    assert [net('U2103',i) for i in range(1,5)]==['V_BUS','I_SRC','I_LOAD','I_AUX']
    for i,name in enumerate(['SUM','LOAD','AUX']):
        r='U'+str(2120+i)
        assert [net(r,p) for p in [1,8]]==[name+'_KN',name+'_KP']
        assert [net(r,p) for p in [2,3,4,6,7]]==['BUS_RET']*3+['BUS_3V3']*2
    tests.append(['Current shunts and sense',3,'IN polarity, half-bias and ADC channel contract'])
    for variant in ['Instrument','Compact','Expansion']:
        path=Path('variants');path.mkdir(exist_ok=True)
        write(path/(variant+'.csv'),'Ref MPN Fit Qty',((ref,q['MPN'],q[variant],q['Qty']) for ref,q in sorted(bom.items())))
        write(path/(variant+'-nodes.csv'),'Ref Pin Function Net Population',
              ((r,i,f,n,bom[r][variant])for (r,i),(n,f) in sorted(pins.items())))
    # Netlist export with build-machine paths and wall clock removed.
    for q in xml.iter():
        if q.text and str(D) in q.text:q.text=q.text.replace(str(D)+'/','')
        if q.tag=='date':q.text=''
    xml.write('Supervisor.xml',encoding='utf-8',xml_declaration=True)
    simulate(bom,pins,tests)
    write('Checks.csv','Check Count_or_version Result',tests)
    for line in tests:print(*line)
def simulate(bom,pins,tests):
    def n(r,i):return pins[r,i][0]
    gates=[r for r,q in bom.items() if q['MPN']=='SN74LVC1G11DBVR']
    flip=[r for r,q in bom.items() if q['MPN']=='SN74LVC2G74DCUR']
    links={n(r,2):n(r,1) for r,q in bom.items() if q['Compact']=='DNP'}
    lows={n(r,1) for r,q in bom.items() if r.startswith('R') and q['Compact']=='FIT' and n(r,2)=='HEAD_RET'}
    assert set(links)<=lows
    assert {n(f'U{m}',5) for m in (2607,2608)}=={'RUN_EN_A','RUN_EN_B'}
    assert set(links)==set('RUN_EN_A RUN_EN_B CUT_A CUT_B PERMIT_A PERMIT_B DUMP_OFF FEED_EN INV_PRE INV_MAIN'.split())
    for m in [3101,3201]:
        u='U'+str(m)
        assert n(u,1)=='HEAD_RET' and n(u,3)=='NRST' and n(u,2) in lows
        assert n(u,6)==n('C'+str(m+11),1) and n(u,7)==n('R'+str(m+1),1)==n('C'+str(m+11),2)
    holds='STOP_A STOP_B FIELD_A FIELD_B DOCK_OK HEALTH_OK PROFILE_OK BANK_OK WD_A WD_B V_OK I_OK HOT_OK KEY_OK LOCK_OK SEAT_OK FEED_OK INV_OK'.split()
    for key in set(holds)-{'WD_A','WD_B'}:assert key in lows,key
    mux=[r for r,q in bom.items() if q['MPN']=='SN74LVC1G97DBVR']
    # Bit i represents the ith combination of simultaneous open proofs. The zero
    # combination is the healthy control in bit 0. Combinational logic is iterated
    # to a fixed point before and after each ideal simultaneous DFF clock edge.
    count=2**len(holds);on=(1<<count)-1
    prior={};q={n(r,5):0 for r in flip}
    healthy={key:on for key in holds+'HEAD_3V3 EDM_A EDM_B INV_REQ FEED_REQ MAIN_REQ PRE_REQ DUMP_REQ'.split()}
    def tick(rst=0,start=0,load=0,*,low=(),vector=None,bypass=()):
        a=healthy|q|{'RESET_REQ':on*rst,'START_REQ':on*start,'LOAD_REQ':on*load}|{x:0 for x in low}|(vector or {})
        def settle():
            for _ in range(32):
                old=a.copy()
                for r in flip:
                    if n(r,3)!='-':a[n(r,3)]=on^a[n(r,5)]
                for r in mux:
                    c=a[n(r,6)]
                    a[n(r,4)]=(a[n(r,3)]&c)|(a[n(r,1)]&(on^c))
                for forced in bypass:a[forced]=on
                for r in gates:
                    # Unknown nodes are assigned after all upstream gates settle.
                    if all(n(r,i) in a for i in (1,3,6)):
                        a[n(r,4)]=a[n(r,1)]&a[n(r,3)]&a[n(r,6)]
                for r in flip:
                    if n(r,6) in a:a[n(r,5)]&=a[n(r,6)]
                if old==a:return
            raise AssertionError('no fixed point')
        settle()
        clocks={}
        for r in flip:
            pin=n(r,1);edge=a[pin]&(on^prior.get(pin,0))
            clocks[n(r,5)]=(a[n(r,5)]&(on^edge))|(edge&a[n(r,2)]&a[n(r,6)])
        a.update(clocks);settle();prior.update(a)
        q.update({k:a[k] for k in q})
        return {z:a[s] for z,s in links.items()}
    records=[]
    def off(v):return not any(v.values())
    def arm():
        tick(low=holds);tick();assert off(tick(1));tick();pending=tick(0,1)
        assert pending['RUN_EN_A']==pending['RUN_EN_B']==on
        assert pending['CUT_A']==pending['CUT_B']==0
        assert all(t==on for t in tick(load=1).values())
    assert off(tick(1,1,1,low=holds)) and off(tick(1,1,1))
    records.append(['Cold / keys held at rail recovery','all async clears asserted then released','no request resumes'])
    arm()
    vectors={}
    for idx,nm in enumerate(holds):
        run=1<<idx
        vectors[nm]=(on//((1<<(2*run))-1))*((1<<run)-1)
    tripped=tick(1,1,1,vector=vectors);restored=tick(1,1,1)
    for state in (tripped,restored):
        for sig,v in state.items():
            assert v==1,(sig,(v^1).bit_length())
    for sig in holds:
        records.append([sig,'single low during pickup / all other proofs high / recovery with keys held','all pre-link requests low'])
    for edm in ['EDM_A','EDM_B']:
        tick(low=holds);tick();tick(1,low=[edm]);assert off(tick(0,1))
        records.append([edm,'absent contact proof at reset','no cross-gated permission'])
    arm();assert off(tick()) and off(tick(load=1))
    records.append(['LOAD_REQ','withdrawn after pickup and reasserted','fresh reset and start required'])
    tick(low=holds);tick(load=1);tick(1,0,1);early=tick(0,1,1)
    assert not any(early[n] for n in ['CUT_A','CUT_B','PERMIT_A','PERMIT_B','INV_PRE','INV_MAIN'])
    records.append(['LOAD_REQ','held through startup','no pre-link load or AC request before fresh edge'])
    for missing in ['FEED_OK','INV_OK']:
        direct='HOLD_A' if missing=='FEED_OK' else 'HOLD_B'
        for forced in [[direct],['HOLD_A','HOLD_B']]:
            arm();a=tick(load=1,low=[missing],bypass=forced)
            assert any(a.values()) and all(tick(load=1,bypass=forced).values())
            assert off(tick(load=1,low=[missing,'FIELD_A','FIELD_B'],bypass=forced))
            assert off(tick(load=1,bypass=forced))
            records.append([missing,'negative control / '+'+'.join(forced)+' stuck high',
                'unsafe pre-link behavior detected / separate FIELD loss still clears and locks out'])
    tests.append(['Proof monitor negative controls',4,'unsafe if local mux is bypassed while external FIELD also fails to drop'])
    tests.append(['Unhealthy subsets from parsed gates',count-1,'drop all requests and require fresh edges'])
    tests.append(['Physical output defaults',len(links),'every omitted link has a downstream pull-down'])
    write('Faults.csv','Pin_or_condition Injection Ideal_result',records)
if __name__=='__main__':audit()
