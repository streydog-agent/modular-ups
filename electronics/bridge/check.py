"""Check both the B1 authoring source and independent points on the KiCad graph."""
from collections import Counter, defaultdict
import build
from sheets import EL, G, PROJ, PICKUPS, pages
from capture import read


def point(record, key, contract):
    sheet, net = contract[key]
    assert record['project']=='SharedStation' and record['sheet']==sheet+'.kicad_sch',key
    assert record['dnp']=='0'
    assert ('NC' if record['kind'].endswith('+no_connect') else record['net'])==net, key


def exported():
    regs = read(PROJ/'BridgePins.csv')
    refs = {row['Ref'] for row in regs}
    contract = {(r['Ref'],pin):(r['Sheet'],net) for r in regs
                for pin,net in (x.split('=') for x in r['Pin_order'].split())}
    pins, index = {}, defaultdict(dict)
    for r in read(PROJ.parent/'Pins.csv'):
        if r['project']!='SharedStation':
            continue
        ref, pin = r['ref'],r['pin']
        key = ref,pin
        if ref=='JP401':
            assert r['dnp']=='1'
        if ref in refs or r['sheet'].startswith('Bridge'):
            assert key not in pins
            pins[key] = r
            point(r,key,contract)
        index[ref][pin] = 'NC' if r['kind'].endswith('+no_connect') else r['net'].split('/')[-1]
    assert set(pins)==set(contract)
    challenged = 0
    for key,r in pins.items():
        # Break every exported pin, restoring real no-connects as false ties.
        bad = dict(r,net='/HV_LOCAL' if '+no_connect' in r['kind'] else 'OPEN',
                   kind=r['kind'].split('+')[0])
        try:
            point(bad,key,contract)
        except AssertionError:
            challenged += 1
        else:
            raise AssertionError(('accepted',key,bad))
    print(f'B1 child terminals checked and individually challenged: {challenged}')
    return index


def mechanical(index):
    fitted = {r['reference']:r for r in read(EL/'Parts.csv') if r['board'] in ('Power','Control')}
    assert 'JP401' in index and fitted['JP602']['dnp']=='1'
    patterns = {**{v:k for k,v in PICKUPS.items()},'BR_EN':'EN_PWM','BR_SS':'SS_D','BR_ISETA':'ISETA',G:'PGND',
                'BR_AGND':'AGND','BR_COMP1':'COMP1','BR_COMP2':'COMP2'}
    for ref in ('U501','L501','L502','R591','R592','C502','C504','C551','C8223',
                'R528','R628','C516','C616','C517','C520','C521','C621'):
        old = {k:('NC' if value.startswith('unconnected-') else value.lstrip('/'))
               for k,value in (x.split('=') for x in fitted[ref]['pins'].split())}
        assert old == {p:patterns.get(n,n) for p,n in index[ref].items()},ref
    for i in ('L501','L502'):
        assert fitted[i]['land']=='PowerCard:L_Coilcraft_AGP2923' and fitted[i]['dnp']=='0'
    assert fitted['R580']['pins'].endswith('4=/CAP_P')
    for j in ('R580','R581'):
        assert index[j]=={'1':'HV_LOCAL','2':'CAP_P'}
    for i,ref in enumerate(('C552','C553','C554','C555')):
        assert index[ref]=={'1':('BOOST_IN' if i<2 else 'HV_LOCAL'),'2':G}
    for h in ('A','B'):
        col = int(h=='B')
        a = 99000+100*col
        u = 7800+10*col
        d = 7820+10*col
        def want(pairs):
            for key, sequence in pairs.items():
                observed = index[key]
                assert observed=={str(j+1):v for j,v in enumerate(sequence.split())},(key,observed)
        want({
            f'F{90010+col}':'SYS5 F_OVP5_'+h,
            f'U{u+1}':f'FAST {G} TAP REF VKEEP',
            f'U{u+2}':f'{G} {G} VKEEP VKEEP NC REF',
            f'U{u+4}':f'SAFE VKEEP EDGE VKEEP BR_GO_{h} NC {G} NC FIRED VKEEP FAST VKEEP SELF_OK VKEEP',
            f'U{a+6}':f'FIRED {G} SET {G} VKEEP PULSE',
            f'U{a+7}':f'FAST FIRED {G} FRESH VKEEP',
            f'U{a+9}':f'BR_PK1 BR_PK2 PK_OK {G} BR_BREAK_{h} BR_BREAK_{h} BR_BREAK_{h} VKEEP',
            f'U{d+1}':f'VDR G_H G_L {G} {G} PULSE',
            f'R{d+1}':'G_H GATE',f'R{d+2}':'G_L GATE',
            f'D{a+2}':f'NC HV_LOCAL DUMP_D_{h}',f'J{d+3}':'HV_LOCAL',f'J{d+4}':'DUMP_D_'+h,
            f'Q{7801+col}':f'{G} {G} {G} GATE DUMP_D_{h}',f'RD{7801+col}':'HV_LOCAL DUMP_D_'+h,
            f'D{99310+10*col}':'BR_BREAK_A BR_BREAK_B BR_STOP_'+str(1+col),
            f'U{99210+10*col}':f'BR_LOW_{1+col} RISE{1+col} FALL{1+col} {G} BR_STOP_{1+col} LO{1+col}',
            f'X{a}':f'EDGE WITNESS FIRED SAFE VKEEP {G}',
        })
        ef = index['U'+str(a)]
        assert ef['8']==ef['9']=='F_OVP5_'+h and ef['23']==ef['24']=='OVP5_'+h
        assert ef['17']==G and ef['15']==ef['25']=='RTN'
    for j,(store,k) in enumerate(zip((502,504,551,552,553,554,555),
                                       (90007,90012,99420,99430,99440,99450,99460))):
        net=index['C'+str(store)]['1']
        mid=index['K'+str(k)]['4']
        assert mid in ('CAN_BLEED','LOCAL_BLEED','MID'+str(store))
        want({f'K{k}':f'AN{store} KA{store} {net} {mid}',
              f'X{99403+10*j}':f'P{store} N{store} M{store}'})
        for i,(node,sign) in enumerate(((net,'P'),(G,'N'),(mid,'M'))):
            want({f'R{99404+10*j+i}':f'{node} {sign}{store}'})
    want({'D507':'NC HV_LOCAL LEG_H','D503':'LEG_H HV_LOCAL',
          'D504':'HV_LOCAL OUT_AN'})
    assert fitted['D503']['pins']=='1=/LEG_H 2=/HV_LOCAL 3=/LEG_H'
    assert fitted['D504']['pins']=='1=/HV_LOCAL 2=/OUT_AN 3=/HV_LOCAL'


def package():
    data = {r['Ref']:r for r in read(build.ASSEMBLY/'BridgeDelta.csv')}
    bom = {r['Ref']:r for r in read(PROJ/'BridgeParts.csv')}
    for key,row in bom.items():
        assert data[key]['MPN']==row['Candidate_MPN']
        assert int(data[key]['Compact_qty'])==3*int(row['Units_per_station'])
    assert {r for r,x in data.items() if x['Action']=='DNP'}=={'R7804','R7814','R90161','R90168','R90184'}
    counts=Counter(x['Action'] for x in data.values())
    assert counts['RETUNE']==7 and counts['PORT']==18
    for d in (7820,7830):
        rise,fall = (bom['R'+str(d+k)] for k in (1,2))
        assert (rise['Value'],rise['Candidate_MPN'])==('2R2','RC0805FR-072R2L')
        assert (fall['Value'],fall['Candidate_MPN'])==('24R9','CRCW080524R9FKEA')
        assert rise['Package']==fall['Package']=='0805'
    seats = {r['ref'] for r in read(EL.parent/'mechanical/reports/StationCoverage.csv')}
    trial = {r['member'] for r in read(EL.parent/'mechanical/materials/reports/Damping.csv')
             if r['stock']=='GYC1K560MCW1GS'}
    assert trial=={'Boost1','Boost2','LocalC1','LocalC2'}
    add = {k for k,r in data.items() if r['Action']=='ADD'}
    assert add & seats=={'R581'}
    assert len(add - seats - {'C552','C553','C554','C555'})==214
    assert {k for k,r in data.items() if r['Action'] in ('RETUNE','SUPERSEDE')}-seats=={'K90012'}
    assert {k for k,r in data.items() if r['Action']=='PORT'}-seats=={'J7833','J7834'}
    print('Position actions',dict(counts))
    assert sum(r['Candidate_MPN']=='AQY410EHAX' for r in bom.values())==7
    assert sum(r['Candidate_MPN']=='AGP2923-103KL' for r in bom.values())==2


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    all_pages=pages()
    build.registers(all_pages,False)
    build.native(all_pages,False)
    package()
    mechanical(exported())
    print('Both mounted windings, U501, shutdown paths and discharge exits match. HOLD.')


if __name__=='__main__':
    main()
