#!/usr/bin/python3
"""Bind I1 to physical copper and publish variant-specific installed quantities."""
from hardware import *
from collections import Counter
import subprocess,tempfile,json
def architecture():
    uses=defaultdict(set)
    endpoints=defaultdict(list)
    for ref,q in P.items():
        for num,fun,sig in q['pins']:
            if sig=='-':continue
            uses[sig].add('source' if q['scope'] in ('jaw','station') else 'head')
            endpoints[sig].append(ref+'.'+num)
    assert all(len(q)>=2 for q in endpoints.values())
    assert {n for n,x in uses.items() if len(x)>1}==set('AUX12 AUX_R CANH CANL RUN_A_P RUN_A_N RUN_B_P RUN_B_N CLK_R_ISO CLK5_ISO CLK_A CLK_B'.split())
    for sense in ('LOAD','SUM','AUX'):
        for pol in 'PN':
            assert len(endpoints[sense+'_E'+pol])==2
            assert len(endpoints[sense+'_K'+pol])==2
    write('Signals.csv','Signal Local_scope Pin_count Endpoints Connection',[
        [sig,'+'.join(sorted(uses[sig])),len(dest),' '.join(dest),'DETAILED_BY_BINDINGS' if len(uses[sig])>1 else 'LOCAL_NET']
        for sig,dest in sorted(endpoints.items())])
def emit():
    architecture()
    mechanical=[
        ('PCB2501','Carrier','I1-60x42','Bare 2-layer quarter-brick carrier',1,1,0,0,9,'Carrier/Carrier.kicad_pcb','HOLD','MAKE'),
        ('M2501','Carrier','I1-BRIDGE','PEEK crosspiece. Two bonded end walls',1,1,0,0,14,'Carrier/Bridge.step','HOLD','MAKE'),
        ('M2502','Carrier','RFQ-FILM','Insulating 8 x 16 x 0.25 film plus two qualified end bonds',1,1,0,0,'','Carrier/Installed.step','HOLD','RFQ'),
        ('M2503','Carrier','RFQ-RESTRAINT','Two separated rear lead grips plus vent guard. Placement pending',1,1,0,0,'','','HOLD','RFQ'),
        ('M3501','Panel','RFQ-BLANK','Physical pod-key insulating cover by mechanical owner',0,0,0,0,'','','HOLD','BOUNDARY')]
    rows=[];pins=[]
    for r,p in P.items():
        rows.append((r,p['page'],p['mpn'],p['value']+' / '+p['role'],*p['qty'],p['cost'],p['url'],'HOLD',p['kind']))
        for num,pin,net in p['pins']:
            pins.append([p['page'],r,num,pin,net,p['scope'],p['kind'],'HOLD'])
    # Include unpriced physical integration and assembly obligations. A partition does not prescribe PCB count.
    for i,(page,(title,scope)) in enumerate(assemblies.items()):
        if page=='Carrier':continue
        qty={'head':(1,1,0,0),'station':(3,14,0,1),'jaw':(3,14,0,1),'pod':(0,1,0,0)}[scope]
        mechanical.append(('INT'+str(9700+i),page,'RFQ-INTEGRATION-'+page,
            title+' / carrier, assembly, strain relief, isolation and cooling. Separate listed components excluded.',*qty,'','','HOLD','RFQ'))
    rows+=mechanical
    assert len({r[0] for r in rows})==len(rows)
    for i in [4,5]:
        assert sum(r[i] for r in rows if r[2]=='LLS1K682MELB')==(6 if i==4 else 20)
        assert sum(r[i] for r in rows if r[2].startswith('NTS-'))==1
        assert sum(r[i] for r in rows if r[2]=='SH-LF-02')==0
        assert sum(r[i] for r in rows if r[11]=='DNP')==0
        assert all(r[i]==0 for r in rows if r[11] in ('PORT','BOUNDARY'))
    assert not any(p['qty'][0] for p in P.values() if p['scope']=='pod')
    write('Parts.csv','Ref Assembly MPN Description Compact_qty Expansion_qty Instrument_qty Single_qty Estimate_USD URL Status Kind',rows)
    write('Pins.csv','Assembly Ref Pin Function Net Scope Kind Status',pins)
    summary=[]
    for page,(title,scope) in assemblies.items():
        q=[p for p in rows if p[1]==page]
        qty=[sum(r[i] for r in q) for i in range(4,8)]
        summary.append([page,title,scope,*qty,sum(r[4] for r in q if r[-1]=='RFQ'),sum(r[4] for r in q if r[8]==''),
                        'routed' if page=='Carrier' else 'electrical partition / package unresolved','HOLD'])
    write('Assemblies.csv','ID Description Population Compact_units Expansion_units Instrument_units Single_units Compact_RFQ_units Compact_unpriced Implementation Status',summary)
    write('Exclusions.csv','Item Compact_qty Expansion_qty Reason',[
        ['Field.csv / Components.csv / Nodes.csv',0,0,'Reference only. I1 supersedes logical endpoints, no second procurement.'],
        ['SH-LF-02',0,0,'Count via housings/source/Parts.csv only, two per station including mounted R502 and R8400.'],
        ['B1401',0,0,'Cooling owner supplies one per station. See M14.'],
        ['ClockHead rear, Service, ClockTail',0,0,'Replaced by one front ClockHead and one combined Tail.'],
        ['J403 status interface',0,0,'No compact serial. Expansion adapter still disabled.'],
        ['JP602 R535 R546 R8405 R8408 JP401 R5016 R2504',0,0,'Open in all review variants. Also omit ten Supervisor links.'],
        ['Black start / battery starter / accessories',0,0,'Absent. No alternate power path.'],
        ['14 extra cans',0,14,'Only in Pod. Already counted in Parts.csv.'],
        ['Controller, clock, tail and two source PCBs',0,0,'Separate PCBA owner. Carrier is the only extra routed board in this allocation.'],
        ['Wire, lugs, cavity inserts, bend restraints',0,0,'Harness owner except M2503. Integral lands J9001..4 in substrate.']])
    print('I1',len(rows),'rows',len(pins),'pins',sum(r[4] for r in rows),'compact units',sum(r[4] for r in rows if r[-1]=='RFQ'),'RFQ')
def copper():
    import pcbnew as k
    files={'Supervisor':'controller/Supervisor','ClockHead':'head/ClockHead','Tail':'tail/Tail',
           'Carrier':'interfaces/Carrier/Carrier','Power':'source-integration/Power/Power','Control':'source-integration/Control/Control'}
    data={};audit=[];term=[]
    for name,path in files.items():
        f=D.parent/(path+'.kicad_pcb')
        b=k.LoadBoard(str(f));pads={}
        for fp in b.GetFootprints():
            for q in fp.Pads():
                ref=fp.GetReference()
                if ref.startswith(('J','TP')):
                    pads[ref,q.GetNumber()]=q.GetNetname().lstrip('/')
        data[name]=pads
        for (r,i),n in sorted(pads.items()):
            if r not in P or P[r]['kind']!='PORT':continue
            matches=[a for j,_,a in P[r]['pins'] if j==i]
            if not matches:continue
            target=matches[0];valid=target==n or (name,r,i,n,target)==('ClockHead','J3804','1','CLK3_H',V)
            assert valid,(name,r,i,n,target)
            term.append([name,r,i,n,P[r]['page'],target,'MATCH' if n==target else 'alias','HOLD'])
        # The source owner reruns full board checks once placement is frozen.
        if name in ('Power','Control'):continue
        with tempfile.TemporaryDirectory() as t:
            issues=[]
            for mode,check,opt in [('sch','erc',[]),('pcb','drc',['--schematic-parity','--all-track-errors'])]:
                out=Path(t)/'audit.json'
                subprocess.run(['kicad-cli',mode,check,'--format','json',*opt,'-o',str(out),str(f.with_suffix('.kicad_'+mode))],
                               check=True,capture_output=True)
                j=json.loads(out.read_text())
                if mode=='sch':issues.append(sum(len(q['violations']) for q in j['sheets']))
                else:issues.extend([len(j[k]) for k in ('violations','unconnected_items','schematic_parity')])
            audit.append([name,*issues,'HOLD'])
    write('BoardChecks.csv','Board ERC DRC Unconnected Parity Status',audit)
    assert not any(v for r in audit for v in r[1:5]),audit
    for p in read('studies/controller-architecture/Ports.csv'):
        if p['reference']=='J2201':continue
        assert (p['reference'],p['pin']) in {(z[1],z[2]) for z in term if z[0]=='Supervisor'}
    for ref,p in P.items():
        if p['kind']=='PORT' and p['role'].startswith(('Control R1','Power R1','S05 carrier')):
            assert any(z[1]==ref for z in term),ref
    write('Terminals.csv','Board Ref Pin PCB_net Partition Net Mapping Status',term)
    bindings=[]
    def put(scope,n,a,b,how='isolated per domain'):
        bindings.append([scope,n,a,b,how,'HOLD'])
    for q in read('consolidation/review/Harness.csv'):
        n=q['Signal'];r=q['Control'];s=q['Power']
        assert data['Control'][r,'1']==n and data['Power'][s,'1']==n
        put('station',n,'Control.'+r+'.1','Power.'+s+'.1',q['Constraint'])
    for j in range(1,4):put('head',P['J2205']['pins'][j-1][2],'Supervisor.J2205.'+str(j),'ClockHead.J3804.'+str(j))
    for j,(r,_,n) in enumerate(P['J2500']['pins']):
        put('head',n,'Carrier.J'+str(9001+j)+'.1','HeadBias.J2500.'+r,'rear 3.2 x 6 mm land, dedicated pair')
    for i,n in enumerate(['OUT_AN','PGND']):
        put('station',n,'Power.J'+str(553+i)+'.1',['SH-LF-02.R502.1','K_R.in'][i],'force')
    for m in read('studies/shunt-interfaces/Terminals.csv'):
        if m['ref'] in ['R502','R8400'] and m['pin'] in ('2','4'):
            put('station',m['net'],'SH-LF-02.'+m['ref']+'.'+m['pin'],m['destination'],'separate Kelvin finger')
    for row in read('studies/controller-architecture/Mating.csv'):
        j,i,n=row['Ref'],row['Pin'],row['Net']
        if j in ['J402','J403']:continue
        assert dict((p,m) for p,_,m in P[j]['pins'])[i]==('-' if n=='NC' else n),(j,i,n)
        if j=='J106':continue
        put('expansion' if j=='J406' else 'head',n,'Head.'+j+'.'+i,('Pod' if j=='J406' else 'Inverter')+'.'+j+'.'+i,'functional ID only. No cavity release')
    # Every seam explicitly. Through runs and contact breaks have separate endpoints.
    for size in (1,3,14,16):
        scope='N'+str(size)
        for i in range(size+1):
            last=i==size
            left='Head.J106' if i==0 else 'S%02d.J105B'%i
            right='Tail.J107' if last else 'S%02d.J105A'%(i+1)
            for p,_,n in P['J106']['pins']:
                if n=='-':continue
                guard=last and (p.startswith('P') or p in ['S3','S4','S5','S6'])
                target='insulated NC' if guard else right+'.'+p
                put(scope,n,left+'.'+p,target,'end well' if guard else 'contact alias, cavity proof open')
                if last and not guard:
                    r,pin={'S1':('J1301','1'),'S2':('J1301','2'),'S7':('J1302','1'),'S8':('J1302','2'),'S9':('J1303','1'),'S10':('J1303','2')}[p]
                    assert data['Tail'][r,pin]==n.replace('_F_A','_F_B')
                    put(scope,n,right+'.'+p,'Tail.'+r+'.'+pin,'only terminal pair')
                if not last:
                    st='S%02d.'%(i+1)
                    put(scope,n,right+'.'+p,st+'J105B.'+p,
                        {'S7':'two independent series health contacts','S9':'positive seat and latch contacts','P1':'protected branch tee','P2':'K_R return tee','P3':'fused local tees','P4':'separate AUX_R'}.get(p,'continuous trunk, no shield return'))
                    if p in ['S1','S2']:put(scope,n,right+'.'+p,st+'Control.J740'+('3' if p=='S1' else '2')+'.1','CAN stub, 30 mm target')
            for k,n in enumerate(('CLK5_ISO','CLK_A','CLK_B','CLK_R_ISO'),1):
                origin='ClockHead.J3801' if i==0 else 'S%02d.Control.J1802'%i
                target='S%02d.Control.J1801.%d'%(i+1,k) if not last else {2:'Tail.J1806.1',3:'Tail.J1806.2'}.get(k,'insulated NC')
                if last and k in [2,3]:assert data['Tail']['J1806',str(k-1)]==n
                put(scope,n,origin+'.'+str(k),target,'isolated clock sidecar')
    write('Bindings.csv','Scope Net From To Constraint Status ID Owner',[
        [*row,'B%04d'%(i+1),'harness / termination RFQ'] for i,row in enumerate(bindings)])
    # Connections away from board copper. Individual physical tails named here are obligations, not additional part counts.
    ports=[]
    for ref,p in P.items():
        if p['kind']!='PORT':continue
        for pin,fun,net in p['pins']:
            who=next((q[0] for q in term if (ref,pin)==tuple(q[1:3])),'internal')
            if net=='-':owner='insulated empty'
            elif ref.startswith('TP') and who=='internal':owner='test access RFQ'
            elif ref in ['J403']:owner='DNP option'
            elif ref=='J402':owner='local inverter plug RFQ'
            elif who!='internal' or ref in ['J101','J104','J106','J401','J404','J405','J406','J2500','J2501']:owner='harness RFQ'
            else:owner='assembly integration RFQ'
            ports.append([ref+'.'+pin,p['page'],who,net,p['role'],owner,'HOLD'])
    write('Handoff.csv','Endpoint Partition Copper Net Details Owner Status',ports)
    print('I1 bound',len(term),'PCB endpoints and',len(bindings),'link rows')
if __name__=='__main__':system();emit();copper()
