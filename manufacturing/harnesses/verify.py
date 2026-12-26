"""Independent review. Use Debian Python, pcbnew and the six final PCB files."""
import itertools,collections,math,hashlib
from stock import D,R,I,W,K,M,rows,out
from pathlib import Path
import pcbnew
SOURCE=R/'consolidation'
projects={'Control':SOURCE/'source-integration/Control','Power':SOURCE/'source-integration/Power',
    'Supervisor':SOURCE/'controller','Carrier':I/'Carrier','ClockHead':SOURCE/'head','Tail':SOURCE/'tail'}
projects={k:v/(k+'.kicad_pcb') for k,v in projects.items()}

def board_audit():
    actual={};values={};drills={}
    for label,fn in projects.items():
        board=pcbnew.LoadBoard(str(fn))
        for comp in board.GetFootprints():
            ref=comp.GetReference()
            values[label,ref]=comp.GetValue()
            for p in comp.Pads():
                k=(label,ref+'.'+p.GetNumber())
                actual[k]=p.GetNetname().lstrip('/')
                drills[k]=pcbnew.ToMM(p.GetDrillSize().x)
    data=[]
    for p in rows(I/'Terminals.csv'):
        name=p['Board'];ref=p['Ref']+'.'+p['Pin']
        assert actual[name,ref]==p['PCB_net']
        data.append([name,ref,actual[name,ref],p['Net'],drills[name,ref],p['Mapping']])
    assert len(data)==188
    for p in rows(M/'SignalPaths.csv'):
        for label,col in [('Power','power_land'),('Control','destination')]:
            ref=p[col]+'.1'
            assert actual[label,ref]==p['net']
            data.append([label,ref,p['net'],p['net'],drills[label,ref],'M01'])
    for name,ref,net in [('Power','J551.1','SW1'),('Power','J552.1','PGND'),('Control','J562.1','L_IN'),('Control','J563.1','PGND')]:
        assert actual[name,ref]==net
        data.append([name,ref,net,net,drills[name,ref],'W01'])
    tail=[]
    for jack,res,ohms,net1,net2 in [('J1301','R1301',120,'CANH','CANL'),('J1302','R1302',2200,'HEALTH_F_B','HEALTH_R'),
                                         ('J1303','R1303',3320,'DOCK_F_B','DOCK_R'),('J1806','R1803',120,'CLK_A','CLK_B')]:
        value=values['Tail',res]
        assert value.split()[0]=={120:'120R',2200:'2k20',3320:'3k32'}[ohms]
        for n,net in enumerate((net1,net2),1):
            ref=f'{jack}.{n}'
            assert actual['Tail',ref]==actual['Tail',f'{res}.{n}']==net
            assert sum(p['To']=='Tail.'+ref and p['Circuit']==net for p in rows(D/'Connections.csv'))==1
            data.append(['Tail',ref,net,net.replace('_F_B','_F_A'),drills['Tail',ref],
                'series segment alias review' if net.endswith('_F_B') else 'N3'])
        tail.append([jack,net1,net2,res,value,.99*ohms,1.01*ohms])
    out('Copper','PCB End Physical_net Interface_net Drill_mm Comparison',data)
    out('Tail','Jack Pin1 Pin2 Ref Candidate Min_ohm Max_ohm',tail)
def length(points):
    total=sum(math.dist(a[:3],b[:3]) for a,b in zip(points,points[1:]))
    for a,b,c in zip(points,points[1:],points[2:]):
        r=b[3]
        # Inputs have tangent intersections. Recompute turn angle by cosine law.
        i,j,k=(math.dist(p[:3],q[:3]) for p,q in [(a,b),(b,c),(a,c)])
        theta=math.acos(max(-1,min(1,(k*k-i*i-j*j)/(2*i*j))))
        total+=r*(theta-2*math.tan(theta/2))
    return total
def cut_audit():
    c={x['ID']:x for x in rows(D/'Cuts.csv')}
    result=[];totals=collections.defaultdict(float)
    paths=collections.defaultdict(list)
    for source in [M/'SignalBends.csv',W/'Vertices.csv']:
        for x in rows(source):
            paths[x.get('part',x.get('power_land'))].append(tuple(float(x[i]) for i in 'x_mm y_mm z_mm'.split())+
                (float(x.get('R_mm',x.get('bend_radius_mm'))),))
    for k,p in c.items():
        a=float(p['Axis_mm'])
        if k in paths:
            measured=length(paths[k])
            assert abs(measured-a)<.0001,(k,measured,a)
        elif k.startswith('J38'):
            measured=next(float(x['jacket_mm']) for x in rows(SOURCE/'head/Leads.csv') if x['lead']==k)
        elif k.startswith('L5'):
            measured=next(float(x['centerline_mm']) for x in rows(M/'Links.csv') if x['reference']=='J'+k[1:])
        else:
            assert k.startswith('LOOM-')
            measured=next(float(x['Length with boot mm']) for x in rows(R/'l32/mechanical/packing/Cable.csv') if x['Pole']==k[-1])-(24 if k[-1]=='P' else 7)
        end=sum(float(p[i]) for i in ['EndA_mm','EndB_mm','Extra_mm'])
        assert abs(measured+end-float(p['Target_mm']))<.0006
        totals[p['Stock_ID']]+=float(p['Target_mm'])
        result.append([k,round(measured,6),round(measured-a,7),p['Target_mm'],'rounded path' if k in paths else 'length source'])
    out('CutCheck','ID Axis_mm Delta_mm Proposed_mm Check',result)
    parts=rows(D/'Parts.csv')
    assert len(set(x['Ref'] for x in parts))==len(parts)
    for p in parts:
        assert p['Released_qty']=='0'
        if p['Unit']=='mm':
            assert math.isclose(float(p['Compact_qty']),totals[p['Ref']]*(3 if p['Ref']=='H05-30' else 1))
    assert sum(int(x['Compact_qty']) for x in parts if x['MPN'].startswith('BU-111-'))==6
    keys={p['Stock_ID'] for p in c.values()}
    assert keys.issubset({x['Ref'] for x in parts})
    assert all(not r['Cut_ID'] or r['Cut_ID'] in c for r in rows(D/'Connections.csv'))
    assert len(rows(D/'PortMap.csv'))==len(rows(I/'Handoff.csv'))==444
def placement():
    log=[];lay=[]
    for name in ('Packed','Deployed'):
        inventory=rows(K/(name+'.csv'))
        assert not rows(K/(name+'Clashes.csv'))
        xyz='x0 y0 z0 x1 y1 z1'.split()
        for i in range(3):
            source='Source'+str(i+1)
            shift=[86*i,0,0] if name=='Deployed' else [24+86*i,6,6]
            installed={r['key']:r for r in inventory if r['unit']==source}
            def audit(key,a,kind):
                b=installed[key]
                err=max(abs(float(b[k])-d-float(a[k])) for k,d in zip(xyz,shift*2))
                v=abs(float(b['volume_mm3'])-float(a['volume_mm3']))
                assert err<1e-4 and v<.001,(name,key,err,v)
                log.append([name,source,key,kind,round(err,7),round(v,7)])
            for p in rows(W/'Features.csv'):audit('W01_'+p['part'],p,'W01')
            for p in rows(R/'housings/source/Inventory.csv'):
                if p['group'] in ('Harness','Wiring') or p['label'].startswith(('SH-LF-02','J551','J552','J553','J554')):
                    audit(p['object'],p,'M01')
            unit='Harness'+str(i+1)
            for pol in 'PN':
                cable=next(p for p in inventory if p['unit']==unit and p['deck']=='Cable' and p['title'].startswith(pol))
                assert sum(p['unit']==unit and p['title'].startswith(pol+'  Brass') for p in inventory)==2
                hit=next(p for p in rows(R/'l32/mechanical/review'/(name+'_routing.csv')) if p['Harness']==unit and p['Pole']==pol)
                r=float(hit['Sampled min center radius mm'])
                length=float(hit['Loom length including boot mm'])-(24 if pol=='P' else 7)
                model=float(cable['volume_mm3'])/(math.pi*3.25**2)
                assert abs(length-model)<.2,(unit,pol,length,model)
                lay.append([name,unit,pol,cable['key'],round(length,5),round(model,5),round(r,4),round(r-26,4),round(r-32.5,4)])
        for p in rows(SOURCE/'tail/Leads.csv'):
            title=p['ref']+'.'+p['pin']+' land'
            q=next(p for p in inventory if p['unit']=='Tail' and p['title']==title)
            for t,col,j in [('y','Y_mm',1),('z','Z_mm',2)]:
                assert abs((float(q[t+'0'])+float(q[t+'1']))/2-shift[j]-float(p[col]))<.001
        assert sum(p['unit']=='Head' and p['key'].startswith('I1_Wire') for p in inventory)==4
    out('Poses','Pose Source Key Basis Max_corner_delta_mm Volume_delta_mm3',log)
    out('Coils','Pose Unit Pole CAD_key Jacket_mm Volume_over_area_mm R_mm Margin_4D_mm Margin_5D_mm',lay)
def reachable(graph,a,b):
    neighbors=collections.defaultdict(set)
    for x,y in graph:neighbors[x].add(y);neighbors[y].add(x)
    edges=[a];seen=set()
    while edges:
        node=edges.pop()
        if node==b:return True
        if node in seen:continue
        seen.add(node)
        edges.extend(neighbors[node]-seen)
    return False
def test():
    lines=rows(D/'Connections.csv')
    spans={r['Span']:(r['From'],r['To']) for r in lines if r['Evidence'] not in ('blind','series only')}
    assert len({x['ID'] for x in rows(D/'Ends.csv')})==len(spans)*2+10
    assert set(spans)=={x['Span'] for x in rows(D/'Tests.csv') if x['Mode']!='no contact'}
    # Return paths through parts, cable shields and PE are deliberately absent.
    loops=[];faults=[]
    def challenge(event,where,detected):
        assert detected,(event,where)
        faults.append([event,where,'REJECT'])
    for net,head,pair,tail,stop,pins in [
          ('HEALTH',['S90003','S90004'],[7,8],'J1302',['K90013','K90014'],[1,2]),
          ('DOCK',['S90001','S90002'],[9,10],'J1303',['S90015'],[3,4])]:
        switches=head+[f'S0{i}.'+ref for i in range(1,4) for ref in stop]
        contact=[(k+'.1',k+'.2') for k in switches]
        circuit=list(spans.values())+contact
        f,t=head[0]+'.1','Tail.'+tail+'.1'
        back=['Head.J106.S'+str(pair[1]),'Tail.'+tail+'.2']
        assert reachable(circuit,f,t) and reachable(circuit,*back) and not reachable(circuit,f,back[1])
        for i,p in enumerate(contact):
            trial=circuit.copy();trial.remove(p)
            assert not reachable(trial,f,t)
            loops.append([net,i+1,switches[i],p[0],p[1],t,back[0],back[1],'closed reaches tail','open isolates'])
            j=switches[i][:3]
            bypass=(j+'.J105A.S'+str(pair[0]),j+'.J105B.S'+str(pair[0])) if j.startswith('S0') else p
            challenge('bypassed contact',switches[i],reachable(trial+[bypass],f,t))
    for st in ['S01','S02','S03']:
        channels=['B0023','B0024','B0025','B0026','CLP0','CLN0','CLP1','CLP2','CLP3','CLP4','CLP5','CLN1','CLN2','CLN3','CLN4','CLN5']
        cables=[spans[st+'-'+k] for k in channels]
        def valid(g):
            return all(reachable(g,x,y)==(i==j) for i,(x,_) in enumerate(cables) for j,(_,y) in enumerate(cables))
        assert valid(cables)
        for idx,pair in enumerate(cables):
            challenge('open',st+'-'+channels[idx],not valid(cables[:idx]+cables[idx+1:]))
        for i,j in itertools.combinations(range(len(cables)),2):
            challenge('short',st+'-'+channels[i]+'/'+channels[j],not valid(cables+[(cables[i][0],cables[j][0])]))
        for i,j,event in [(0,1,'post Kelvin swapped'),(2,3,'output Kelvin swapped'),(4,5,'reversed plug')]:
            g=cables.copy()
            g[i],g[j]=(cables[i][0],cables[j][1]),(cables[j][0],cables[i][1])
            challenge(event,st,not valid(g))
    returns=['Head.J106.P2','Head.J106.P4','Head.J106.S8','Head.J106.S10','ClockHead.J3801.4','Head.J405.2','S01.J104.2','S01.Control.J561.1','S01.Control.J677.1']
    for a,b in itertools.combinations(returns,2):
        if set([a,b])=={'S01.J104.2','Head.J106.P2'}:
            assert reachable(spans.values(),a,b)
            continue
        assert not reachable(spans.values(),a,b)
        challenge('shared return',a+' to '+b,reachable(list(spans.values())+[(a,b)],a,b))
    out('Loops','Family Sequence Device In Out Tail_forward Head_return Tail_return Nominal Open_trial',loops)
    out('Challenges','Injected_fault Location Result',faults)
def timing():
    potential={p['PCB']:p for p in rows(D/'Tap.csv')}
    board=pcbnew.LoadBoard(str(projects['Control']))
    result=[]
    for ref,p in potential.items():
        net=p['Net']
        pin='6' if net=='CANL' else '7'
        ends=[(f.GetReference(),pad.GetNumber()) for f in board.GetFootprints()
                 for pad in f.Pads() if pad.GetNetname().strip('/')==net]
        assert sorted(ends)==sorted([(ref,'1'),('U707',pin)])
        tracks=[t for t in board.GetTracks() if t.GetNetname().strip('/')==net]
        assert len(tracks)==3 and all(t.GetLayerName()=='F.Cu' for t in tracks)
        board_mm=sum(pcbnew.ToMM(t.GetLength()) for t in tracks)
        lower=max(float(x['Lower_bound_mm']) for x in rows(D/'CAN.csv') if x['Pad'].endswith(ref+'.1'))
        for mode,lead in [('bundle lower bound',lower),('target',30),('long trial',60),('C01',float(p['Branch_mm']))]:
            td=lead/150+board_mm/140
            result.append([net,'U707.'+pin,mode,lead,round(board_mm,6),round(lead+board_mm,6),round(2*td,5),round(td*1000/120,5),
                           round(2*td/200*100,5),round(2*td/2*100,5)])
    out('Delay','Net Pin Case Lead_mm Board_mm Total_mm Echo_ns Stub_pF Pct_of_5M_bit Pct_of_2ns_edge',result)

if __name__=='__main__':
    board_audit();cut_audit();placement();test();timing()
    sources=list(projects.values())+[I/name for name in ['Parts.csv','Signals.csv','Pins.csv','Bindings.csv','Breakout.csv','Terminals.csv','Handoff.csv']]
    sources += [K/(name+'.csv') for name in ['Lands','Packed','Deployed']]+[W/'loom.py',R/'housings/source/Assembly.FCStd',W/'Vertices.csv',M/'SignalPaths.csv',M/'SignalBends.csv',M/'Links.csv',R/'studies/shunt-interfaces/Terminals.csv',R/'studies/dock-interface/Continuity.csv',SOURCE/'tail/Leads.csv',SOURCE/'head/Leads.csv']
    sources += [R/'studies/inverter-interface/Common.csv',R/'references/Battery_Module_Design_RevD.md',
                R/'l32/mechanical/packing/Cable.csv',R/'l32/mechanical/source/harness.py',R/'housings/source/Inventory.csv',
                K/'PackedClashes.csv',K/'DeployedClashes.csv',K/'model.py',W/'Interfaces.csv',W/'Features.csv',W/'Lengths.csv',
                R/'l32/mechanical/review/Packed_routing.csv',R/'l32/mechanical/review/Deployed_routing.csv']
    out('Inputs','Path SHA256',[[str(p.relative_to(R)),hashlib.sha256(p.read_bytes()).hexdigest()] for p in sources])
