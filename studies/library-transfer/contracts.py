"""Bindings are keyed by design and site, then station. Never short net names between scopes."""
from collections import Counter, defaultdict
from itertools import product
from native import BOARDS, SRC, PCBA, WIRE, I1, table

HEADERS={
 'Devices':'board rev ref block role value status symbol land p01_id candidate_only research_only maker data_id '
           'legacy_symbol legacy_fp delta side rotation u v pin1_u pin1_v operation instrument single compact expansion release',
 'Migration':'source ref pin prior_net board target pin_now disposition legacy_net retained_net change release',
 'Ports':'board ref pin side u v rear_u net i1_partition i1_net port_id review span_ids peers release',
 'I1':'partition symbols logical_pins ports omitted compact_units RFQ_units instrument implementation release',
 'Omissions':'scope location ref signal_map obligation release',
 'Cuts':'board link driver driver_net sink_net sink pull return_net inhibited_high_cases bridge_high_cases release',
 'Negative':'case check result release',
}


def register(out,dev,nets):
    idx={(r['board'],r['reference']):r for r in table(SRC/'source-integration/Index.csv')}
    changes={(r['board'],r['reference']):r for r in table(SRC/'source-integration/Delta.csv')}
    assert sum(r['action']=='add' for r in changes.values())==189
    for (b,ref),r in dev.items():
        item=r['item']
        block=idx.get((b,ref),{}).get('prior_card',r['revision'])
        out['Devices'].append([b,r['revision'],ref,block,r['role'],r['value'],r['status'],r['symbol'],r['land'],
            item.get('id',''),r['candidate'],item.get('study_code',''),item.get('manufacturer',''),item.get('doc',''),
            r['old'],r['footprint'],changes.get((b,ref),{}).get('action','retained' if (b,ref) in idx else ''),
            *[r[c] for c in 'side rotation u_mm v_mm pad1_u_mm pad1_v_mm operation instrument_review single_review compact_review expansion_active'.split()],
            'HOLD'])
        if r['status']=='DNP':
            assert all(r[key]=='0' for key in ['instrument_review','single_review','compact_review','expansion_active'])
            a,b2=[nets[b,ref,i] for i in ('1','2')]
            assert a!=b2
            out['Omissions'].append(['PCB',b,ref,'1='+a+' 2='+b2,r['role'],'HOLD'])
    for item in table(SRC/'review/PinMigration.csv'):
        block,ref,pin,net,b,target,num,action,old=item.values()
        current=nets[b,target,num] if target else ''
        change='retired endpoint' if not target else 'retained'
        if current.startswith('unconnected-'):
            assert old=='NC'
            change='explicit NC'
        elif target and current!=old:
            assert (b,target,num,current,old)==('Power','C502','1','CAP_P','HV_LOCAL')
            change='R1 behind R580'
        out['Migration'].append([block,ref,pin,net,b,target,num,action,old,current,change,'HOLD'])
    assert len(out['Migration'])==422


def interfaces(out,dev,nets):
    contacts={tuple(row[:3]):row for row in out['Pads'] if row[2] and dev[row[0],row[1]]['status']=='LAND'}
    ports={(r['Copper'],r['Endpoint']):r for r in table(WIRE/'PortMap.csv')}
    assert len(ports)==444
    terminals={}
    for t in table(I1/'Terminals.csv'):
        k=(t['Board'],t['Ref'],t['Pin'])
        assert k not in terminals and k in contacts and t['PCB_net']==nets[k]
        if t['PCB_net']!=t['Net']:
            assert k==('ClockHead','J3804','1') and (t['PCB_net'],t['Net'])==('CLK3_H','HEAD_3V3')
        p=ports[k[0],k[1]+'.'+k[2]]
        assert p['Net']==t['Net'] and p['Partition']==t['Partition']
        terminals[k]=p
    spans=defaultdict(list)
    schedule=table(WIRE/'Connections.csv')
    for row in schedule:
        for a,z in [('From','To'),('To','From')]:
            key=tuple(row[a].split('.')[-3:])
            if key not in nets: continue
            assert key in contacts
            if row['Circuit']!=nets[key]:
                assert key==('ClockHead','J3804','1') and row['Circuit']=='HEAD_3V3'
            spans[key].append((row['Span'],row[z]))
    assert len(terminals)==188 and len(spans)==126
    wires={r['Span']:r for r in schedule}
    for i in range(1,4):
        for h in range(1,14):
            stem=f'S0{i}'
            w=wires[f'{stem}-B{h:04}']
            src=['670','671','672','673','674','675','676','677','678','567','566','681','682'][h-1]
            assert w['From']==f'{stem}.Control.J{src}.1' and w['To']==f'{stem}.Power.J{569+h}.1'
        assert wires[f'{stem}-B0004']['Circuit']=='EN_PWM'
    assert wires['B0236']['Circuit']=='HEALTH_F_B' and wires['B0240']['Circuit']=='DOCK_F_B'
    for key,row in sorted(contacts.items()):
        b,ref,pin=key
        term=terminals.get(key,{})
        if not term and not spans[key]:
            assert ref.startswith('TP') or ref=='J2201'
        out['Ports'].append([*key,dev[b,ref]['side'],*row[6:9],nets[key],term.get('Partition',''),
            term.get('Net',''),term.get('ID',''),term.get('Disposition','span' if spans[key] else 'local access'),
            ' '.join(s[0] for s in spans[key]),' '.join(s[1] for s in spans[key]),'HOLD'])
    assert len(contacts)==274
    components=table(I1/'Parts.csv')
    pins=defaultdict(dict)
    for p in table(I1/'Pins.csv'):
        assert p['Status']=='HOLD'
        pins[p['Assembly'],p['Ref']][p['Pin']]=p['Net']
    for part in components:
        assert part['Instrument_qty']=='0' and part['Status']=='HOLD'
        a,ref=part['Assembly'],part['Ref']
        if a=='Carrier':
            for p,net in pins[a,ref].items():
                actual=nets[a,ref,p]
                assert actual==net or (ref,p,net)==('U2501','6','-') and actual.startswith('unconnected-')
        if part['Kind']=='DNP':
            assert all(part[k]=='0' for k in ['Compact_qty','Single_qty','Expansion_qty'])
            out['Omissions'].append(['I1 duplicate' if ref=='R2504' else 'I1',a,ref,
                                     ' '.join(p+'='+n for p,n in pins[a,ref].items()),part['Description'],'HOLD'])
    for row in table(I1/'Assemblies.csv'):
        a=row['ID']
        subset=[r for r in components if r['Assembly']==a]
        compact=sum(int(r['Compact_qty']) for r in subset)
        assert int(row['Compact_units'])==compact
        out['I1'].append([a,len(subset),sum(len(pins[a,r['Ref']]) for r in subset),
                          sum(r['Kind']=='PORT' for r in subset),sum(r['Kind']=='DNP' for r in subset),
                          compact,row['Compact_RFQ_units'],0,row['Implementation'],'HOLD'])
    assert len(out['I1'])==21 and sum(v[5] for v in out['I1'])==2012
    assert sum(v[2] for v in out['I1'])==4211 and len(out['Omissions'])==34


def inhibit(dev,nets):
    def net(b,contact):
        return nets[b,*contact.split('.')]
    def endpoints(b,signal):
        return {ref+'.'+pin for (board,ref,pin),value in nets.items() if b==board and value==signal}
    for (b,ref),r in dev.items():
        assert int(r['instrument_review'])==int(b=='Supervisor' and r['status']=='FIT')
        assert (r['status']=='DNP')==(ref in BOARDS[b][-1])
    for b,mc,boot,ground in [('Control','U701','R701','PGND'),('Supervisor','U2202','R2216','HEAD_RET')]:
        assert net(b,mc+'.7')=='NRST' and net(b,mc+'.61')==net(b,boot+'.1')=='BOOT0'
        assert net(b,boot+'.2')==ground
    assert all(net('Supervisor',r)=='CLK_RST' for r in ['U2207.4','J2205.3'])
    assert net('ClockHead','J3804.3')=='CLK_RST'
    assert endpoints('Control','PWM_DRV')=={'U617.8','JP602.1'}
    assert endpoints('Control','EN_PWM')=={'JP602.2','U619.6','R8309.1','J673.1'}
    assert endpoints('Power','EN_PWM')=={'J573.1','R607.1','U501.39'}
    assert net('Power','U501.43')=='AGND'
    assert net('Power','R607.2')==net('Control','R8309.2')=='PGND'
    assert dev['Power','R607']['value']=='10k' and dev['Control','R8309']['value']=='47k'
    assert net('Power','C502.1')==net('Power','R580.4')=='CAP_P'
    assert net('Power','C502.2')=='PGND' and net('Power','R580.1')=='HV_LOCAL'
    assert all((b,ref) not in dev for b in BOARDS for ref in ['C501','C503'])
    cuts=[]
    for lane,index in enumerate([31,32]):
        for i,(offset,suffix) in enumerate([(8,'DE'),(9,'2'),(10,'3'),(13,'5'),(14,'6')]):
            board='Supervisor'
            pin=f'U{index:02d}{offset:02d}.4'
            if not i:
                link,pull,sink=f'R262{7+lane}',f'R260{7+lane}',f'U260{7+lane}.5'
            else:
                link,pull,sink=f'R{index}2{i-1}',f'R{index}3{i-1}',f'J311{1+lane}.{suffix}'
            left=net(board,link+'.1')
            right=net(board,link+'.2')
            assert left!=right and left==net(board,pin)
            assert endpoints(board,right)=={link+'.2',pull+'.1',sink}
            assert net(board,pull+'.2')=='HEAD_RET' and dev[board,pull]['value']=='10k'
            cuts.append([board,link,pin,left,right,sink,pull,'HEAD_RET'])
    # All pre-link bits adversarial. An ideal link closure propagates the corresponding high.
    closed=[int(dev[b,r]['status']=='FIT') for b,r,*_ in cuts]
    cases=list(product((0,1),repeat=10))
    for idx,row in enumerate(cuts):
        off=sum(inputs[idx] and closed[idx] for inputs in cases)
        fault=sum(inputs[idx] for inputs in cases)
        assert off==0 and fault==512
        row.extend([off,fault,'HOLD'])
    cuts.append(['Control','JP602','U617.8','PWM_DRV','EN_PWM','Power.U501.39','R8309 + Power.R607','PGND',0,1,'HOLD'])
    return cuts


def exercise(out,dev,nets):
    out['Cuts']=inhibit(dev,nets)
    for i,(name,where,bad) in enumerate([
        ('restore JP602',('Control','JP602'),{'status':'FIT'}),
        ('instrument includes drive',('Power','U501'),{'instrument_review':'1'}),
        ('restore CUT A',('Supervisor','R3120'),{'status':'FIT'}),
        ('remove pulldown',('Supervisor','R3231'),{'value':'DNP'}),
        ('tie EN_PWM',('Control','JP602','2'),'PWM_DRV'),
        ('alternate drive',('Power','R580','2'),'EN_PWM'),
        ('isolation alias',('Supervisor','R2608','2'),'AUX_R'),
        ('strap boot',('Control','R701','2'),'V3V3'),
        ('reset collapse',('ClockHead','J3804','3'),'HEAD_RET'),
        ('remove reservoir split',('Power','C502','1'),'HV_LOCAL')]):
        a,b=dev.copy(),nets.copy()
        if len(where)==2: a[where]=a[where]|bad
        else: b[where]=bad
        try:
            inhibit(a,b)
        except AssertionError:
            out['Negative'].append([name,'.'.join(where),'REJECT','HOLD'])
        else:
            raise ValueError(name)
