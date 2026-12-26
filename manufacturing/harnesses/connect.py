"""Expand the I1 compact spans. A scope label is never a splice instruction."""
from stock import *
from collections import defaultdict
bindings=rows(I/'Bindings.csv')
transition=rows(I/'Breakout.csv')
ports=rows(I/'Handoff.csv')
pins={r['Ref']+'.'+r['Pin']:r for r in rows(I/'Pins.csv')}
parts={r['Ref']:r for r in rows(I/'Parts.csv')}
pads={(r['board'],r['reference']+'.'+r['pin']):r for r in rows(R/'consolidation/source-integration/Pins.csv')}
stations=['S01','S02','S03']
segmented={'HEALTH_F_A':'HEALTH','DOCK_F_A':'DOCK'}
def role(net):
    if net in ('PGND','BUS_RET','AUX_R','TEE_N','PORT_N','INV48_N'):return 'force return'
    if net in ('POST_KP','POST_KN','OUT_KP','OUT_KN','CSA1','CSB1','SUM_KN','SUM_KP','AUX_KN','AUX_KP','LOAD_KN','LOAD_KP'):return 'Kelvin'
    if net in ('SRC_SUM','AUX12','TEE_P','OUT_AN','RAW_IN','BAT_RAW','OUT_F','OUT_K','BUS_TAP','TEE_F','BOOST_IN','L_IN','SW1','LOCAL_SW','PORT_P','INV48_P'):return 'force'
    if net.startswith('CLK'):return 'clock'
    if net.startswith('CAN'):return 'CAN'
    if net.startswith(('HEALTH','DOCK')):return 'loop'
    if net.startswith(('RUN_A','RUN_B','AC_','LIMIT_','MON_','VARIANT_','CONTACTOR_','DEAD_')):return 'isolated'
    if net.startswith('SEN_'):return 'jaw'
    if net in ('HEAD_RET','AGND','RUN_R_A','RUN_R_B'):return 'reference'
    return 'signal or bias'
def bare(s):return '.'.join(s.split('.')[-2:])
def work():
    lines=[];handled=defaultdict(set)
    def add(id,unit,net,u,v,kind='logical',cut='',note=''):
        qualify=lambda p:unit+'.'+p if unit in stations else p
        def canonical(e):
            if e.startswith('HeadBias.'):return e[len('HeadBias.'):]
            if e.startswith('J106.'):return 'Head.'+e
            if e.startswith(('R8400.','R502.')):return 'SH-LF-02.'+e
            if e.startswith('J554.'):return 'Power.'+e
            if e.startswith('TP840'):return 'Control.'+e
            return e
        a=qualify(canonical(u));b=qualify(canonical(v))
        path=role(net)
        if net in ('RUN_IN','RUN12','HEAD_F','CLOCK_5V'):path='force'
        if net in ('PORT_S_P','PORT_G_P','LOCSS','TAPSS'):path='force'
        if net in ('PORT_S_N','PORT_G_N'):path='force return'
        if net=='PGND' and cut not in ('M06','M07','M561'):path='bias return'
        if id.startswith(('HC','BK')) and net not in ('AUX_R','BUS_RET') and not net.startswith(('HEALTH','DOCK','RUN_A','RUN_B','CAN')):path='force'
        if id.startswith(('KS','KF')):path='Kelvin'
        if id.startswith('AC') and net in ('AC_RET','FG','CASE_FG','PE_LOCAL','LINE_RAW_L','LINE_RAW_N','K1_L','K1_N','OUT_L','OUT_N','SW_L','SW_N'):path='mains review'
        lines.append([id,unit,net,a,b,path,kind,cut,note])
        for p in [u,v]:
            if bare(p) in pins:handled[bare(p)].add(id)
    special={'B0021':'M03','B0023':'W01','B0024':'W02','B0025':'W03','B0026':'W04',
             'T09':'M01','T10':'M02','T12':'M04','T19':'M07'}
    for p in bindings+transition:
        scope=p['Scope'];k=p['ID'];net=p['Net'];a=p['From'];b=p['To'];msg=p['Constraint']
        if scope not in ('N3','station','head') or k=='B0022':continue
        if b.startswith('Control TP'):b=b.replace(' ','.')+'.1'
        if k=='T19':msg+=' / same K_R.in evidence as B0022'
        if k.startswith('T'):
            for term in (a,b):
                if term in pins:assert pins[term]['Net']==net,(k,term)
        if scope=='N3' and net in segmented:
            # Rename each physical leg. NEVER make an uninterrupted S7/S9.
            if 'J105A' in a and 'J105B' in b:
                add(k,'KIT',net,a,b,'series only','',msg+' / see T01-T04 and Loops.csv')
                continue
            if 'Tail.' in b:net=segmented[net]+'_F_B'
            elif a.startswith('S'):net=segmented[net]+'_after_'+a[:3]
        cut=special.get(k,'')
        if k.startswith('B') and int(k[1:])<=13:cut=bare(b).split('.')[0]
        kind=('wire' if cut else 'logical')
        if k in ('T09','T10','T12','T19'):kind='partial'
        if b=='insulated NC':kind='blind'
        elif scope=='N3' and 'contact alias' in msg:kind='mate'
        elif scope=='N3' and 'sidecar' in msg:kind='sidecar'
        elif scope=='N3' and 'terminal pair' in msg:kind='tail'
        elif scope=='N3' and 'J105A' in a and 'J105B' in b:kind='trunk'
        elif scope=='head' and 35<=int(k[1:])<=62:kind='mate'
        for unit in (stations if scope=='station' else ['KIT']):
            add(unit+'-'+k if unit in stations else k,unit,net,a,b,kind,cut,msg)
    for st in stations:
        def stadd(k,net,u,v,kind='logical',cut='',note=''):add(st+'-'+k,st,net,u,v,kind,cut,note)
        for k,net,u,v,m in [('L1','SW1','Power.J551.1','L501.SW','M05'),
                            ('L2','L_IN','Control.J562.1','L501.IN','M08'),
                            ('L3','PGND','Power.J552.1','Control.J563.1','M06'),
                            ('L4','BOOST_IN','Control.J560.1','JP401.2','M560'),
                            ('L5','PGND','Control.J561.1','K90008.4','M561')]:
            for endpoint in [u,v]:
                if endpoint.startswith(('Control.','Power.')):assert pads[endpoint.split('.')[0],bare(endpoint)]['net']==net
            stadd(k,net,u,v,'wire' if k=='L3' else 'partial',m,
                  'L501 termination RFQ' if k in ('L1','L2') else 'JP401 OPEN. Stop on isolated side.' if k=='L4' else 'force only')
        for n,(ref,net) in enumerate([(8403,'PACK_PWM'),(8404,'POST_AVG'),(8405,'PACK_SET')],3):
            assert pins[f'U90108.{n}']['Net']==net
            stadd('SA'+str(n),net,'Control.TP'+str(ref)+'.1','U90108.'+str(n),'partial','A0'+str(n-2),'U90108 unplaced')
        for n,net in enumerate(['POST_KP','POST_KN'],7):
            assert pins[f'U90108.{n}']['Net']==net
            stadd('SP'+str(n),net,'Control.TP840'+str(n-6)+'.1','U90108.'+str(n),note='independent buffered protected tee needed. No second wire on this land')
        for n,ref in enumerate(['U402.1','U403.1','R305.1','TP401.1']):
            assert pins[ref]['Net']=='BAT_RAW'
            stadd('RAW'+str(n),'BAT_RAW','R8400.3',ref,note='downstream only. protection at tap')
        for j,(a,b) in enumerate([('J90006.1','K90013.1'),('K90013.2','K90014.1'),('K90014.2','J90006.2'),
              ('J90006.3','S90015.1'),('S90015.2','J90006.4'),
              ('K8101.2','K90008.1'),('K8101.4','K90008.3'),
              ('U90096.2','K8101.1'),('U90097.2','K8101.3'),('Q90007.3','Q90008.3'),
              ('Q90009.3','Q90010.3'),('R502.3','D90008.1'),('R502.3','U90139.6')],1):
            assert pins[a]['Net']==pins[b]['Net'],(a,b)
            stadd('BB'+str(j),pins[a]['Net'],a,b,note='independent series legs. no bypass')
        for i,pol in enumerate('PN'):
            jaw='H01.'+pol
            stadd('CL'+pol+'0','PORT_'+pol,jaw+('.FUSE_OUT' if not i else '.FORCE'),'J101.'+str(i+1),'hybrid','LOOM-'+pol,
                  'fuse at jaw' if not i else 'isolated negative, no chassis tie')
            stadd('JF'+pol,'PORT_'+pol,'J101.'+str(i+1),'U9009'+str(6+i)+'.1',note='zero sensor input')
            for j,sig in enumerate(['K','J','V','TH','TL'],1):
                pin='J9000'+str(4+i)+'.'+str(j)
                sen='K900'+('09' if not i else '10')+'.'+str(j)
                net='SEN_'+sig+'_'+pol
                assert pins[pin]['Net']==pins[sen]['Net']==net
                stadd('CL'+pol+str(j),net,jaw+'.'+sig,pin,'hybrid','LOOM-'+pol,
                      'alias J'+str(102+i)+'.'+str(j)+' / protected output')
                stadd('JS'+pol+str(j),net,pin,sen,note='K_SEN before electronics')
    for n,net in enumerate(['RC1','RC2'],1):
        add('RC'+str(n),'KIT',net,f'J402.{n}',f'K90001.{n}',note='inverter local NC, open requests operation')
    # Complete the principal bus taps as separate legs on common nodes. All
    # active parts and both electrodes of any series component stay distinct.
    def head(id,x,y,note='protected local node, no stacked crimps',scope='H'):
        net=pins[x]['Net']
        assert pins[y]['Net']==net,(x,net,y,pins[y]['Net'])
        def ep(p):
            if p.startswith(('J401.','J405.','J404.')):
                return ('Inverter.' if scope=='I' else 'Head.')+p
            return next((q['Copper']+'.'+p for q in ports if q['Endpoint']==p and q['Copper']!='internal'),p)
        add(id,'KIT',net,ep(x),ep(y),note=note)
    for i,(a,b) in enumerate([
        ('J106.P1','F2101.1'),('F2101.2','R2101.1'),('R2101.3','R2102.1'),
        ('R2101.3','F2501.1'),('F2501.2','K2501.1'),('K2501.2','R2501.1'),('R2501.3','J2500.1'),
        ('J106.P2','J2500.2'),('J106.P4','J2500.3'),('J106.P3','F2502.1'),('J106.P2','K2101.3'),
        ('R2102.3','K2101.1'),('K2101.2','F2401.1'),('F2401.2','K2401.1'),
        ('K2401.2','Q90001.2'),('Q90001.3','Q90002.3'),('Q90002.2','Q90003.2'),
        ('Q90003.3','Q90004.3'),('Q90004.2','K2402.1'),('Q90004.2','K2403.1'),
        ('K2402.2','R2401.1'),('R2401.2','J401.1'),('K2403.2','J401.1'),
        ('K2101.4','W2401.1'),('W2401.2','J401.2'),
        ('J106.S1','J2209.2'),('J106.S2','J2209.3'),('J106.S3','J2607.3'),
        ('J106.S4','J2607.2'),('J106.S5','J2608.3'),('J106.S6','J2608.2'),
        ('S90004.2','J106.S7'),('S90002.2','J106.S9'),('S90003.2','S90004.1'),('S90001.2','S90002.1'),
        ('J106.S8','U90021.16'),('J106.S10','U90015.16')],1):
        head(f'HC{i:02}',a,b)
    for n,(a,b) in enumerate([('J2500.4','U2502.1'),('J2500.4','D90003.2'),('J106.P3','D90003.1'),
            ('J106.P3','U2502.3'),('J106.P4','U2502.4'),('J2500.2','U2502.13'),
            ('U3803.6','J3805.1'),('U3803.2','J3805.2')],1):
        head(f'HX{n:02}',a,b)
    for i in range(6):
        for leg,(a,b) in enumerate([('R2101.3',f'F{2111+i}.1'),(f'F{2111+i}.2',f'C{2101+i}.1'),
              (f'C{2101+i}.2','J106.P2'),(f'C{2101+i}.1',f'R{2111+i}.1'),
              (f'R{2111+i}.2','J106.P2'),(f'C{2101+i}.1',f'R{2131+i}.1'),
              (f'R{2131+i}.2',f'K{2111+i}.1'),(f'K{2111+i}.2','J106.P2')],1):
            head(f'BK{i+1}-{leg}',a,b)
        sh=['R2101','R2102','R2501'][i//2]
        head(f'KS{i+1}',sh+('.4' if i%2 else '.2'),f'F{90001+i}.1','protect at element finger')
        head(f'KF{i+1}',f'F{90001+i}.2',f'J{2120+i//2}.'+('1' if i%2 else '2'),'independent negative then positive at Supervisor')
    for i,(a,b) in enumerate([
        ('J401.1','INV90001.1'),('J401.2','INV90001.2'),('INV90001.3','J402.1'),('INV90001.4','J402.2'),
        ('INV90001.5','K90002.1'),('INV90001.6','K90002.3'),('K90002.2','K90004.1'),
        ('K90002.4','K90004.3'),('K90004.2','U90070.1'),('K90004.4','U90070.2'),
        ('U90070.3','J90002.1'),('U90070.4','R90111.3'),('R90111.1','J90002.2'),
        ('INV90001.7','U90072.1'),('J90002.3','U90072.1'),('J90001.1','U90072.2'),('J90001.2','U90072.3'),
        ('J405.1','U90069.25'),('J405.2','U90069.26')],1):
        head(f'AC{i:02}',a,b,'functional terminals only. safety and PE review open','I')
    for n in range(1,25):
        p=f'J404.{n}'
        for q in [key for key,row in pins.items() if row['Net']==pins[p]['Net'] and key!=p]:
            head(f'IF{n:02}-'+q,p,q,'separate complete pair','I' if q.startswith('U90069.') else 'H')
    # Every declared port also has a full list of same-zone compact peers.
    # Do not synthesize unapproved daisy chains by flattening shared nets.
    source=lambda p:p['Scope'] in ('jaw','station')
    portmap=[]
    for i,p in enumerate(ports):
        e=p['Endpoint'];ref=e.split('.')[0];net=p['Net'];board=p['Copper']
        assert pins[e]['Net']==net
        if board in ('Power','Control'):assert pads[board,e]['net']==net
        peers=[t for t,q in pins.items() if t!=e and q['Net']==net and net!='-' and source(q)==source(pins[e])
               and q['Kind']!='DNP' and (int(parts[q['Ref']]['Compact_qty'])>0 or q['Kind'] in ('PORT','BOUNDARY'))]
        ids=' '.join(sorted(handled[e]))
        work='in spans' if ids else 'unplaced bus' if len(peers)>1 else 'unallocated'
        if ref=='J403' or pins[e]['Scope']=='pod':work='exclude compact'
        elif net=='-':work='blind'
        elif net in ('CLR_A_N','CLR_B_N'):work='DNP isolation'
        elif ref=='J2501':work='fixture only'
        elif e.startswith('TP') and board=='internal':work='guarded access'
        elif ref=='J90003':work='ECO required'
        elif not ids and len(peers)==1:
            work='pin match'
            if not handled[peers[0]] or peers[0] not in {q['Endpoint'] for q in ports}:
                for st in (stations if source(pins[e]) else ['KIT']):
                    add(st+f'-P{i+1:03}',st,net,(board+'.' if board!='internal' else '')+e,peers[0],note=p['Details'])
                ids=' '.join(sorted(handled[e]))
        portmap.append([f'P{i+1:03}',e,p['Partition'],board,net,work,ids,len(peers),' '.join(peers),p['Details']])
    out('PortMap','ID Endpoint Partition Copper Net Disposition Spans Local_peer_count Local_peer_pins Note',portmap)
    out('Connections','Span Instance Circuit From To Class Evidence Cut_ID Detail',lines)
    assert len({p[0] for p in lines})==len(lines)
    # End identifiers and labels are deterministic even if fixture channels move.
    ends=[];tests=[]
    for k,unit,net,a,b,role_,kind,cut,note in lines:
        if kind=='series only':continue
        for suffix,where in [('A',a),('B',b)]:
            if where=='insulated NC':continue
            ends.append([k+'-'+suffix,k,where,net,k+'/'+suffix,cut,kind])
        mode='qualified review' if role_=='mains review' else 'no contact' if kind=='blind' else 'plug' if kind in ('mate','sidecar') else '4-wire' if role_ in ('force','force return') else 'continuity'
        limit='supplier and fault budget open' if mode in ('4-wire','plug','qualified review') else 'open' if mode=='no contact' else 'isolated wire <1 ohm'
        fixture=('H01' if 'H01.' in a or k.split('-')[-1].startswith(('JS','JF')) else
                 'H04' if 'Tail.' in a+b or kind=='blind' else
                 'H06' if 'Inverter.' in a+b or k.startswith(('AC','RC','IF')) else
                 'H02' if 'J10' in a+b or kind=='sidecar' or k.endswith(('BB1','BB2','BB3','BB4','BB5')) else
                 'H03' if unit=='KIT' else 'H05')
        tests.append([k,'FX-'+fixture,
                      a,b,mode,limit,'open to other circuits and case on isolated span',kind,'','','',''])
    out('Ends','ID Span Location Circuit Label Cut_ID Evidence',ends)
    out('Tests','Span Fixture From To Mode Expected Opposite Evidence Serial Reading Uncertainty Inspector',tests)
if __name__=='__main__':work()
