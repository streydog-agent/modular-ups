"""Export the live Control design. Compare against legacy copper only as a delta."""
import argparse
import csv
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOGIC = ROOT / 'firmware/consolidated'


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def record(path, header, rows, write):
    out = io.StringIO()
    table = csv.writer(out, lineterminator='\n')
    table.writerow(header.split())
    table.writerows(rows)
    if write:
        path.write_text(out.getvalue())
    elif path.read_text() != out.getvalue():
        raise SystemExit(f'Check {path.name} against native and layout registers')


def export(path, work):
    name = path.name
    out = work / name
    shutil.copytree(path, out, ignore=shutil.ignore_patterns('*.kicad_pcb', '*-backups', '*.kicad_prl', 'Shapes'))
    xml = out / 'live.xml'
    for args, report in [(('erc', '--severity-all', '--exit-code-violations'), out/'erc.txt'),
                         (('export', 'netlist', '--format', 'kicadxml'), xml)]:
        subprocess.run(['kicad-cli', 'sch', *args, '-o', report, out/f'{name}.kicad_sch'],
                       check=True, env=dict(os.environ, HOME=str(work)), stdout=subprocess.DEVNULL)
    doc = ET.parse(xml)
    comps = {c.get('ref'):c for c in doc.findall('components/comp')}
    pins = {r:{} for r in comps}
    for net in doc.findall('nets/net'):
        for node in net.findall('node'):
            n = node.get('pin')
            r = node.get('ref')
            assert n not in pins[r], (r,n)
            pins[r][n] = net.get('name').lstrip('/')
    return comps, pins, xml


def reports(comps, pins, write):
    old = {r['reference']:r for r in read(HERE.parent/'Parts.csv') if r['board']=='Control'}
    bom, nets, diff = [], [], []
    for r in sorted(set(comps) | set(old)):
        prev = old.get(r, {})
        if r not in comps:
            diff.append([r,'removed',prev['value'],'','HOLD'])
            continue
        c = comps[r]
        val = c.findtext('value')
        fp = c.findtext('footprint','')
        dnp = c.find("property[@name='dnp']") is not None
        fit = not dnp and c.find("property[@name='exclude_from_bom']") is None
        p = ' '.join(f'{k}={v}' for k,v in sorted(pins[r].items(), key=lambda e:int(e[0])))
        state = 'DNP' if dnp else 'FIT' if fit else 'FEATURE'
        nets.append([r,state,val,fp,p,'HOLD'])
        if fit:
            mpn = c.findtext("fields/field[@name='MPN']") or (val if re.fullmatch(r'(?:SN74|STM32|TPS|TLV|OPA|REF50|ISO14|LTC19|BLM18|ASE-)[\w.#-]+',val) else 'OPEN')
            bom.append([r,val,mpn,fp or 'CARRIER OPEN',1,3,'HOLD'])
        if not prev:
            diff.append([r,'added','',val,'HOLD'])
        else:
            for what,legacy,current in [('value',prev['value'],val),('land',prev['land'],fp),('DNP',prev['dnp'],str(int(dnp))),('pins',prev['pins'],p)]:
                if legacy!=current:
                    diff.append([r,what,legacy,current,'HOLD'])
    record(HERE/'BOM.csv','Ref Value Candidate_MPN Footprint Per_station Kit State',bom,write)
    record(HERE/'Netlist.csv','Ref Population Value Footprint Pin_nets State',nets,write)
    record(HERE/'LayoutGap.csv','Ref Change DP2 Control State',diff,write)
    print(len(comps),'symbols,',sum(map(len,pins.values())),'pins,',len(bom),'fitted positions including two carriers,',len(diff),'layout differences.')


def endpoints(pins, all_pins, write):
    mates = {}
    for row in read(HERE.parent/'interfaces/Terminals.csv'):
        if row['Board'] == 'Control' and row['Mapping'] != 'RETIRED':
            key = row['Ref'] + '.' + row['Pin']
            mates[key] = row['Partition']+'.'+key, row['Net'], 'interface'
    for row in read(HERE.parent/'Power/Endpoints.csv'):
        if row['Mate'].startswith('Control.'):
            key = row['Mate'][8:]
            assert key not in mates
            mates[key] = 'Power.'+row['Power'], row['Net'], row['Link']
    for ref, remote, name in [('J7451','X9604.3','V5'),('J7453','X9605.3','V3V3'),
                              ('J7452','X9604.2','STN_RET_HIGH_CURRENT'),
                              ('J7454','X9605.2','STN_RET_HIGH_CURRENT'),
                              ('J7620','U97320.14','POST_OK'),('J7621','U97320.13','COLD_CLEAR')]:
        mates[ref+'.1'] = 'SharedStation.'+remote, name, 'shared'
    mates['TP1220.1'] = 'Station.TP1220.1','TAP_OK','new proof'
    contacts = {r+'.'+i for r in pins if re.fullmatch(r'J\d+',r) for i in pins[r]}
    assert contacts == {k for k in mates if not k.startswith('TP')}, contacts ^ mates.keys()
    assert not {'TP1312.1','TP1216.1'} & mates.keys()
    out = []
    for pad,(mate,expected,route) in sorted(mates.items()):
        sheet,ref,index = mate.split('.')
        actual = all_pins[sheet][ref][index]
        local = pins[pad.split('.')[0]][pad.split('.')[1]]
        assert actual == expected, (mate,actual,expected)
        assert local == {'EN_REQ_IN':'EN_PWM','STN_RET_HIGH_CURRENT':'PGND'}.get(expected,expected), (pad,local,expected)
        out.append([pad,local,mate,expected,route,'HOLD'])
    record(HERE/'Endpoints.csv','Control Net Mate Remote_net Link State',out,write)
    print(len(out),'boundary pairs verified including',len(contacts),'wire contacts.')


def verify(p):
    c = p['Control']
    for name, circuit in p.items():
        assert not (circuit.keys() & set('U98300 U97200 U90108 R501 R8400 Q561 Q562'.split())), name
    assert not (c.keys() & set('U507 U534 U537 U538 U604 U605 U611 U612 U618 U619 U631 U632 U633 U634 U702 U703 U8103 U8210 U8211 U8220 U8221 U8402 U8403 J564 J565 J566 J567 J678'.split()))
    assert len([r for r in c if r.startswith('TP')]) == 54
    for r, sequence in {
        'R541':'PACK_DAC PACK_SET','R8403':'PACK_DAC PGND','C537':'PACK_SET PGND',
        'R721':'POST_AVG POST_ADC','R722':'PACK_SET SET_ADC','R8401':'SNS_HI POST_P',
        'R8402':'SNS_LO POST_N','R8404':'POST_I POST_AVG',
        'U8401':'POST_N PGND PGND PGND POST_I V3V3 PGND POST_P',
        'U531':'FAST_TRIP PGND POST_AVG PACK_SET V3V3','J682':'FAST_TRIP',
        'R8223':'CMD_PWM CMD_DIG','R8220':'CMD_PWM PGND','J676':'CMD_DIG',
        'U1803':'PGND SYNCIN CLK_RST_N PGND CK_WD_OK WD_C WD_RC V3V3',
        'U1807':'SYNCOUT PGND NFAULT_D DRIVE_OK V3V3 CLK_FB',
        'U1808':'POST_OK PGND COLD_CLEAR TAP_PARK V3V3 TAP_OK',
        'U617':'PWM_GATE CK_WD_OK TAP_OK EXT_OK RET_OK PORT_READY PGND PWM_DRV PORT_READY RAILS_OK DRIVE_ENABLE DRIVE_ENABLE DRIVE_OK V3V3',
        'U707':'FDCAN_TX PGND V5 FDCAN_RX V3V3 CANL CANH PGND',
        'R8322':'UVLO_D PGND','R8323':'PWM_GATE PGND','R8309':'EN_PWM PGND',
        'JP602':'PWM_DRV EN_PWM','TP1312':'PWM_GATE','TP1216':'FAST_TRIP',
        'J560':'L_IN','J562':'L_IN','J568':'L_IN',**{r:'L_IN PGND' for r in ('D501','C551','C552','C553')}
    }.items():
        assert c[r] == {str(i):v for i,v in enumerate(sequence.split(),1)},r
    mcu = {row['pin']:row['net'] for row in read(HERE/'MCU.csv')}
    assert mcu == {k:('NC' if v.startswith('unconnected-') else v) for k,v in c['U701'].items()}
    assert p['Front']['R401'] == dict(zip('1234','SH_C SNS_HI SNS_LO PROT'.split()))
    assert p['Power']['J582']['1']=='FAST_TRIP' and p['Power']['J576']['1']=='CMD_DIG'
    s = p['Station']
    assert not s.keys() & {'TP1312','TP1216','U90103','U90106'}
    for r,i,n in [('TP1805','1','CLK_RX'),('U90117','3','CLK_RX'),('U90123','3','CLK_RX'),
                  ('U90110','3','TAP_OK'),('U90109','6','TAP_OK'),('U90111','1','FAST_TRIP_N'),
                  ('U90102','2','FAST_TRIP'),('U90102','4','FAST_TRIP_N'),
                  ('U90113','6','POWER_OK'),('U90119','6','POWER_OK')]:
        assert s[r][i]==n,(r,i,n)
    assert p['SharedStation']['U97320']['14']=='POST_OK'
    assert p['SharedStation']['U97320']['13']=='COLD_CLEAR'


def challenges(pins):
    verify(pins)
    cases = [('Control',x,'1') for x in 'U617 R541 R8401 R8402 R722 R8223 U531 U1807 U1808 U707 JP602 R8309 D501'.split()]
    cases += [('Control','U701','18'),('Control','U701','43'),('Control','U617','13'),
              ('Front','R401','3'),('Power','J582','1'),('Station','U90110','3'),
              ('Station','U90117','3'),('Station','U90123','3'),('SharedStation','U97320','14')]
    for name,ref,pin in cases:
        table = pins[name][ref]
        old,table[pin] = table[pin],'broken'
        try:
            verify(pins)
        except AssertionError:
            pass
        else:
            raise AssertionError((name,ref,pin))
        finally:
            table[pin] = old
    print(len(cases),'deliberate wiring errors rejected.')


def main():
    if not __debug__:
        raise SystemExit('Enable Python assertions')
    ap=argparse.ArgumentParser(description=__doc__)
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--write',action='store_true')
    ap.add_argument('--full',action='store_true',help='also run dry FPGA simulation and synthesis')
    args=ap.parse_args()
    with tempfile.TemporaryDirectory() as scratch:
        all_pins, processors = {}, {}
        for sub in ['Control','Power','distribution/SharedStation','interfaces/Station','interfaces/Front']:
            path = HERE.parent/sub
            comps,pins,xml=export(path,Path(scratch))
            all_pins[path.name]=pins
            if sub=='Control':
                control=comps
                assert control['U707'].findtext('value')=='TCAN1042HGVDRQ1'  # 5 Mbit/s G grade
                subprocess.run([sys.executable,'-B',LOGIC/'check.py','--xml',xml]+(['--full'] if args.full else []),check=True)
            for r,c in comps.items():
                value=c.findtext('value')
                if re.search(r'(ATtiny|ATmega|STM32|LCMXO|PIC[0-9]|MSP430|iCE40)',value,re.I):
                    processors[path.name+'.'+r]=value
        assert processors=={'Control.U701':'STM32G474RET6','Control.U1802':'LCMXO2-1200HC-6TG100I'},processors
        assert {r for r,c in control.items() if c.find("property[@name='dnp']") is not None} == {'JP602','R535','R546'}
        for r in read(HERE.parent/'interfaces/Pins.csv'):
            if r['Net']!='-' and r['Assembly'] not in ('Station','Front'):
                all_pins.setdefault(r['Assembly'],{}).setdefault(r['Ref'],{})[r['Pin']]=r['Net']
        challenges(all_pins)
        reports(control,all_pins['Control'],args.write)
        endpoints(all_pins['Control'],all_pins,args.write)
        print('Control schematic candidate, one U701 and one U1802. HOLD.')


if __name__ == '__main__':
    main()
