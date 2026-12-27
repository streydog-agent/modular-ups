#!/usr/bin/env python3
"""Rebuild the #9 arithmetic or compare the checked-in evidence."""
import argparse
from collections import Counter
import csv
from io import StringIO
from pathlib import Path

import bank
import inventory
import protection
import selector
import sequence

HERE = Path(__file__).resolve().parent
ZERO = dict(authorized_J='0',status='HOLD')


def fmt(x):
    if x is None:
        return ''
    if isinstance(x,float):
        return f'{x:.9f}'.rstrip('0').rstrip('.') or '0'
    return str(x)


def render(values):
    assert values
    buf = StringIO()
    fields = list(values[0]) + list(ZERO)
    writer = csv.DictWriter(buf,fieldnames=fields,lineterminator='\n')
    writer.writeheader()
    for value in values:
        assert list(value)==fields[:-2]
        writer.writerow({k:fmt(v) for k,v in value.items()} | ZERO)
    return buf.getvalue().encode('utf8')


def snapshot(name):
    rows = inventory.rows(HERE/name)
    for row in rows:
        assert all(row.pop(k)==v for k,v in ZERO.items())
    return rows


def interfaces():
    for path in ('States.csv','Changes.csv','Sources.csv'):
        data = inventory.rows(HERE/path)
        assert len(data)>=8 and len({r['id'] for r in data})==len(data),path
        assert all(all(r.get(k)==v for k,v in ZERO.items()) for r in data),path
        assert all(all(r.values()) and None not in r for r in data),path
    # Preserve prior adverse evidence independently from the new proposal.
    prior = HERE.parent/'envelopes'
    assert any(r['step_W']=='450' and float(r['need_J'])>3.85 and
               float(r['usable_J'])<.97 for r in inventory.rows(prior/'Steps.csv'))
    assert any(r['case']=='all_sources_gone' and float(r['model_ceiling_us'])<799
               for r in inventory.rows(prior/'Loss.csv'))
    assert any(abs(float(r['gross_headroom_W'])-70.267229)<1e-5 and not r['recovery_margin_W'] and
               abs(float(r['head_floor_W'])-686.702327)<1e-5
               for r in inventory.rows(prior/'Delivery.csv'))


def review(tab):
    assert len(tab['Reach'])==512
    assert len([r for r in tab['Reach'] if r['result']=='all_links_only'])==1
    assert all(abs(r['head_J']+r['trapped_J']-bank.MAX*52.5**2/2)<1e-10
               for r in tab['Reach'])
    assert any(r['case']=='new_relaxed' and r['result']=='refuse' for r in tab['Brake'])
    assert any(r['island']=='primary_present_864' and 6.40<r['V60']<6.41
               for r in tab['Decay'])
    for name in ('can_NC','head_revised_main_only','primary_181','primary_221',
                 'C502_new','output','brake12_trial','brake5_trial'):
        row, = [r for r in tab['Decay'] if r['island']==name and not r['feed_uA']]
        assert row['V60']<.4, (name,row)
    for n,lower_stop,upper_stop,lower_dump,upper_dump in ((6,1071,1072,172,173),(5,791,792,42,43)):
        row, = [r for r in tab['Extinction'] if r['available_cans']==n
                and r['crest_V']==48.75 and r['trough_V']==47.45 and r['cable_uH']==10]
        assert lower_stop<row['stop_us']<upper_stop and lower_dump<row['dump_us']<upper_dump
    assert any(r['R91106_ohm']==12 and r['load_mA']==19 and r['post_V']==31.5
               and r['Cin_uF']==1000 and r['result']=='inside_model' for r in tab['Primary'])
    assert any(r['case']=='five_min_rated' and r['trial_total_mA']>15 for r in tab['Leakage'])
    assert len(tab['Pins'])>=600
    links = {(r['project'],r['ref']):r for r in tab['Topology']}
    for key in (('Brake','R5016'),('Control','JP401')):
        if key in links:
            assert links[key]['copies']=='0'
    for ref in ('Q90001','Q90002','Q90003','Q90004'):
        assert links['Collector',ref]['copies']=='0'
    assert links['Collector','R2401']['pins']=='1=INV_R 2=INV_PRE_MID'
    assert links['Collector','R2404']['pins']=='1=INV_PRE_MID 2=INV48_P'
    for number in range(98705,98713):
        assert links['Inverter','Q'+str(number)]['copies']=='1'
    assert links['Inverter','U98712']['pins'].endswith('3=INV48_N 4=DRAIN_A_R')
    assert links['Inverter','U98713']['pins'].endswith('3=INV48_N 4=DRAIN_B_R')
    assert links['Power','R580']['pins'].endswith('4=CAP_P')
    assert links['Power','R580']['copies']=='0'
    for r in ('R580','R581'):
        cur = links['SharedStation',r]
        assert cur['pins']=='1=HV_LOCAL 2=BridgeStores/CAP_P' and cur['copies']=='3'
    assert links['SharedStation','K90007']['pins'].endswith('3=BridgeStores/CAP_P 4=BridgeStores/CAN_BLEED')
    assert links['SharedStation','K90012']['pins'].endswith('3=HV_LOCAL 4=BridgeStores/LOCAL_BLEED')
    for j,side in enumerate('AB'):
        ef = links['SharedStation',f'U99{j}00']['pins'].split()
        assert {f'8=F_OVP5_{side}', f'9=F_OVP5_{side}', f'23=OVP5_{side}', f'24=OVP5_{side}',
                f'25=BridgeGuard{side}/RTN', '17=STN_RET_HIGH_CURRENT'} <= set(ef)
    singles = ('C502','C551','C552','C553','C554','C555','C8223','C516','C616',
               'C517','C520','L501','L502',*(f'C{i}' for i in range(504,510)))
    for ref in singles:
        part, = [r for r in tab['Pins'] if r['ref']==ref and int(r['copies'])]
        assert part['project']=='SharedStation' and part['copies']=='3'
    for net,items,volts in [('BridgeStores/CAP_P',{'C502'},52.5), ('BOOST_IN',{'C551','C552','C553'},31.5),
                            ('HV_LOCAL',{'C554','C555','C504','C509'},52.5)]:
        pair, = [r for r in tab['Islands'] if r['project']=='SharedStation' and
                 r['pin1']==net and r['pin2']=='STN_RET_HIGH_CURRENT']
        assert pair['trial_V']==volts and items<=set(pair['refs'].split()) and pair['copies']==3
    # M1 tail is fitted after R501. A direct L_IN bypass would change
    # the shunt's fault response, even with the bias permission open.
    tail, = [r for r in tab['Islands'] if r['project']=='SharedStation' and r['pin1']=='L_IN']
    assert tail['pin2']=='SensePeak/LOW5' and tail['trial_V']==52.5
    assert tail['copies']==3 and tail['elements_per_copy']==14
    assert links['SharedStation','Q98000']['pins']=='1=SensePeak/BIAS 2=STN_RET_HIGH_CURRENT 3=SensePeak/TAIL'
    for k,n in enumerate(('P1','P2','SUM')):
        link=links['SharedStation','C'+str(98010+20*k)]
        assert link['pins']==f'1=SensePeak/{n}_PF 2=SensePeak/{n}_NF' and link['copies']=='3'
    assert links['SharedStation','J9671']['pins']=='1=StartTap/TAP_OUT 2=StartTap/PRESS_N'
    assert links['SharedHead','R9682']['pins']=='1=START_P 2=START_N'
    assert links['SharedHead','Q91120']['pins']=='1=START_N 2=START_P 3=ColdSwitch/DEPL'
    assert links['SharedHead','R91121']['pins']=='1=ColdSwitch/DEPL 2=START_N'
    for ref,net,min_v in (('C91117','ColdSwitch/LINEAR_IN',31.5),
                          ('C91201','CarrierFeed/RUN_SW',52.5),
                          ('C91401','CarrierFeed/RP17',16.)):
        item, = [r for r in tab['Islands'] if r['project']=='SharedHead' and ref in r['refs'].split()]
        assert item['pin1']==net and item['trial_V'] >= min_v
    assert ('SharedStation','K9671') not in links
    for ref in ('R97700','R97701'):
        assert links['SharedStation',ref]['copies']=='0'
    for project,ref,pair,count in (
            ('SharedStation','C9678','PORT_P','3'),('SharedStation','C9679','POST_P','3'),
            ('SharedStation','C9686','StartTap/TAP_F','3'),
            ('SharedStation','C9687','StartTap/TAP_OUT','3'),
            ('SharedHead','C97307','TapWitness/VS_IN','1')):
        part, = [r for r in tab['Pins'] if r['project']==project and r['ref']==ref]
        assert part['pin1']==pair and part['copies']==count
        assert part['pin2']==('PORT_N' if count=='3' else 'START_N')
    assert links['SharedHead','R91002']['pins']=='1=VIN_PRI 2=PRI_RET'
    for k in ('R5010','R5011','R5012','U5011','U5012'):
        assert links['Brake',k]['copies']=='1'
    for ref in ('R2504','R91199','R91299'):
        assert links['SharedHead',ref]['copies']=='0'
    for ref in ('R2501','Q91109','Q91209','Q91120','T91390','T91391','U91011',
                'U91370','U91480','R91206','R91106','R91121','R91254'):
        assert links['SharedHead',ref]['copies']=='1'
    assert links['SharedHead','R91002']['value']=='7k5'
    assert links['SharedHead','U98613']['pins'].startswith('1=HeadIO/REF_EN 2=MON_5V ')
    assert links['SharedHead','R98649']['pins']=='1=HeadIO/REF3 2=HEAD_RET_SHARED'
    assert links['SharedHead','U98611']['pins'].endswith('7=HeadIO/REF3 8=LOAD_KP')
    assert links['SharedHead','D98800']['pins']=='1=LOAD_KP 2=LOAD_KN'
    for i,side in enumerate('AB'):
        n=98800+i*50
        assert '4=SAFE_ARM_'+side in links['SharedHead','U'+str(n+7)]['pins'].split()
        assert '7=HeadOV/TRIP_N_'+side in links['SharedHead','U'+str(n+6)]['pins'].split()
        for ref,node in ((n+6,'HeadOV/REF_'),(n+7,'CUT5_'),(n+103,'CUT12_')):
            assert links['SharedHead','R'+str(ref)]['pins']==f'1={node}{side} 2=HEAD_RET_SHARED'
        for ref,node in ((n+41,'HeadOV/REF_'),(n+40,'CUT5_'),(n+8,'CUT12_')):
            item,=[r for r in tab['Pins'] if r['project']=='SharedHead' and r['ref']=='C'+str(ref)]
            assert (item['copies'],item['pin1'],item['pin2'])==('1',node+side,'HEAD_RET_SHARED')
    for ref, count in [('C2150','0'),('C2121','1')]:
        row, = [r for r in tab['Pins'] if r['project']=='Supervisor' and r['ref']==ref]
        assert row['copies']==count
    hand = {r['case']:r['result'] for r in tab['T4']}
    assert hand['slow_H']==hand['nominal']==hand['low_C']=='inside_trial'
    assert hand['legacy_L']=='input window' and hand['cold_support']=='recovery reserve'
    assert any(r['result']=='refuse' and r['variant']=='UWE' for r in tab['T4Dark'])
    assert any(r['project']=='Raw' and r['result']=='unknown' for r in tab['Islands'])


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check',action='store_true')
    group.add_argument('--write',action='store_true')
    parser.add_argument('--native',action='store_true',help='re-export KiCad pins for comparison')
    parser.add_argument('--grid',action='store_true',help='run additional transfer corners')
    args = parser.parse_args()
    pins,links = (inventory.native() if args.native else
                  (snapshot('Pins.csv'),snapshot('Topology.csv')))
    interfaces()
    tables = ({'Pins':pins, 'Topology':links} | inventory.tables(pins) | bank.tables() | sequence.tables() |
              selector.tables() | protection.tables())
    result = {k:list(v) for k,v in tables.items()}
    review(result)
    for name,values in result.items():
        output = HERE/(name+'.csv')
        body = render(values)
        if args.write:
            output.write_bytes(body)
        elif output.read_bytes()!=body:
            raise SystemExit(f'{output.name} differs, review before regeneration')
    print(f'{len(result)} tables, {sum(map(len,result.values()))} rows, '
          f'{len(pins)} KiCad refs, {len(result["Islands"])} installed pairs. HOLD, zero J.')
    if args.grid:
        cases = list(selector.extended())
        assert len(cases)==192
        for v in (11.,24.,29.2):
            rows = [r for r in cases if r['first_V']==v]
            print(f'{v:g} V: {Counter(r["result"] for r in rows)}, '
                  f'min pins {min(r["min_input_V"] for r in rows):.6f} V, '
                  f'min bus {min(r["min_bus_V"] for r in rows):.6f} V')
            if v>=24:
                assert all(r['result']=='inside' for r in rows)


if __name__=='__main__':
    main()
